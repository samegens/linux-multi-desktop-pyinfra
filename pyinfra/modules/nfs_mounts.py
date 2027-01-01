"""NFS client mounts - persisted in /etc/fstab as systemd automounts and activated immediately
(not just left for the next boot), so a run of this module leaves the share usable right away.

The share mounts on first access ("x-systemd.automount"), boot doesn't wait for it ("nofail"),
and it is a "soft" mount with a short timeout: a "hard" mount on an unreachable server makes
every process that touches it (even a file manager or image viewer listing its places) hang
forever in uninterruptible sleep. With these options it gets an I/O error after about 15 s.

The client package name differs by manager - not a real functional difference, just a naming
one (confirmed via `dnf info`/`apt-cache policy`: Fedora's nfs-utils vs Debian/Ubuntu's
nfs-common; both ship the same rpcbind/nfs-client.target systemd units under those identical
names on both, confirmed live against mint_vm and localhost, so no services.py entry needed -
same reasoning as k3s.py hardcoding its own service name directly).

The options are only written into /etc/fstab, never passed to server.mount: "_netdev"/"nofail"/
"x-systemd.*" are fstab-only pseudo-options (systemd mount-generator hints) that the kernel never
reports back, so server.mount would report "changed" and remount on every run. The automount
unit is checked and started directly instead. A changed fstab line needs a daemon-reload, and a
share still mounted directly (from before it was an automount) is unmounted first, because
systemd refuses to start an automount on a path that is already a mount point.

nfs-client.target is enabled/started via a manual is-active/is-enabled check + server.shell,
not server.service - pyinfra's SystemdStatus fact only recognizes SubState values "running/
waiting/exited/listening/mounted" as "active" (see pyinfra's systemd facts module), but an
active .target unit's own SubState is literally "active", which isn't in that list. That makes
server.service(running=True) treat an already-active target as not running and re-issue
`systemctl start` on every single run - confirmed live against localhost (rpcbind, a regular
.service with SubState "running", was correctly idempotent; nfs-client.target was not).
"""

from pyinfra.context import host
from pyinfra.api.deploy import deploy # pyright: ignore[reportUnknownVariableType]
from pyinfra.facts.server import Command
from pyinfra.operations import files, server

import pkgmgr

NFS_MOUNTS = [
    {
        "src": "cubi:/data/public",
        "mount_point": "/mnt/homeserver-public",
        "opts": "_netdev,nofail,x-systemd.automount,x-systemd.mount-timeout=10,soft,timeo=50,retrans=2",
    },
]

def _ensure_nfs_client_target():
    is_active = host.get_fact( # pyright: ignore[reportUnknownMemberType]
        Command, command="systemctl is-active nfs-client.target || true"
    )
    is_enabled = host.get_fact( # pyright: ignore[reportUnknownMemberType]
        Command, command="systemctl is-enabled nfs-client.target || true"
    )
    if is_active and is_active.strip() == "active" and is_enabled and is_enabled.strip() == "enabled":
        host.noop("nfs-client.target is already active and enabled")
        return

    server.shell(
        name="Enable and start nfs-client.target",
        commands=["systemctl enable --now nfs-client.target"],
    )

def _automount_unit(mount_point: str) -> str:
    return f'"$(systemd-escape -p --suffix=automount {mount_point})"'

def _apply_changed_fstab_line(mount_point: str):
    server.shell(
        name=f"Reload systemd and switch {mount_point} to an automount",
        commands=[
            "systemctl daemon-reload",
            f"systemctl stop {_automount_unit(mount_point)}",
            f"! mountpoint -q {mount_point} || umount {mount_point}",
            f"systemctl start {_automount_unit(mount_point)}",
        ],
    )

def _ensure_automount_active(mount_point: str):
    is_active = host.get_fact( # pyright: ignore[reportUnknownMemberType]
        Command, command=f"systemctl is-active {_automount_unit(mount_point)} || true"
    )
    if is_active and is_active.strip() == "active":
        host.noop(f"{mount_point} automount is already active")
        return

    server.shell(
        name=f"Start {mount_point} automount",
        commands=[f"systemctl start {_automount_unit(mount_point)}"],
    )

@deploy("Configure NFS mounts")
def deploy_nfs_mounts():
    pkgmgr.install(name="Install NFS client packages", packages=["nfs-common", "rpcbind"])

    server.service(name="Enable rpcbind service", service="rpcbind", running=True, enabled=True)
    _ensure_nfs_client_target()

    for mount in NFS_MOUNTS:
        files.directory(
            name=f"Create {mount['mount_point']}",
            path=mount["mount_point"],
            mode="755",
        )

        fstab_line = files.line(
            name=f"Add {mount['mount_point']} to fstab",
            path="/etc/fstab",
            line=rf"^\S+\s+{mount['mount_point']}\s+nfs\s+.*$",
            replace=f"{mount['src']}  {mount['mount_point']}  nfs  {mount['opts']}  0  0",
            extended_regex=True,
        )

        if fstab_line.will_change:
            _apply_changed_fstab_line(mount["mount_point"])
        else:
            _ensure_automount_active(mount["mount_point"])

deploy_nfs_mounts()
