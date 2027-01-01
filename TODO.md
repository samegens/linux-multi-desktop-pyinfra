# TODO

Known idempotency bugs, found live against `mint_vm` (2026-09-08) via a full `all.py -y` run
repeated twice - unrelated to any in-progress work at the time, just surfaced along the way.

- **`~/.config/autostart` mode conflict** - `pyinfra/modules/base.py`'s bulk directory-creation
  loop (around line 33) creates it with `mode="775"` (falls into that loop's generic
  `else` branch, since it's only special-cased for `path == ".config"`), while
  `pyinfra/modules/workrave.py`'s `_install_autostart_entry()` (around line 47) creates the same
  directory with `mode="755"`. Two operations targeting the identical path with different
  desired modes - confirmed live: they alternate "Success" forever across repeated `-y` runs,
  each one "correcting" the mode the other just set, never reaching a stable "No Change". Likely
  fix: drop `.config/autostart` from `base.py`'s loop and let `workrave.py` own it exclusively,
  since `workrave.py` is the one that actually cares about that directory's permissions.

- **Claude Code reinstalls every run** - `pyinfra/modules/claude_code.py`'s "Install Claude
  Code" operation showed "Success" (not "No Change") on every one of several consecutive `-y`
  runs against `mint_vm`. Not yet root-caused - needs investigation into why its idempotency
  check never reports the binary as already present/current.

- **Report the `files.block` SELinux context bug upstream** - found while writing
  `pyinfra/modules/hosts.py` (2026-09-08): `files.block()` silently drops a file's SELinux
  context (replaces it with the temp dir's default, e.g. `net_conf_t` -> `user_tmp_t` for
  `/etc/hosts`), confirmed live via `systemd-resolved` AVC denials on `localhost`; `hosts.py`
  now works around it with a Fedora-only `restorecon` follow-up. Root cause, minimal repro, and
  a proposed fix are written up in
  `/home/sebastiaan/git/pyinfra-files.block-selinux-context-bug` (a separate repo, not a sibling
  of this one) - still needs to actually be filed as a GitHub issue against `pyinfra-dev/pyinfra`
  (confirmed via search: no existing issue covers this; #1119 is related but distinct - same
  code path, different symptom).

## Planned: disable KDE's overview hot corner

Moving the mouse into the top-left corner opens KWin's Overview. Goal: turn off that corner only;
Meta+W keeps opening Overview.

Setting: `~/.config/kwinrc`, group `Effect-overview`, `BorderActivate=9`. Checked against KWin
6.8.4's source: an absent key means the default `ElectricTopLeft` (7), so the key must be written
explicitly; 9 is `ElectricNone`, which matches no screen edge. The grid view and touch-edge keys
default to empty and need no change.

1. **Failing Inspec control** in `inspec/mint-desktop/controls/system.rb`, for non-Debian hosts:
   `kreadconfig6 --file /home/<username>/.config/kwinrc --group Effect-overview --key BorderActivate`
   outputs `9`. Confirm it fails via `./test-local.sh`.
2. **New module `pyinfra/modules/hot_corners.py`**, structured like `lock_screen.py`: `match` on
   `get_desktop_environment()`, `pass` for Cinnamon. The KDE branch:
   - reads the value with `kreadconfig6` through a `Command` fact, and calls `host.noop` if it is
     already `9`;
   - otherwise runs one `server.shell` (`_sudo=False`) that writes it with `kwriteconfig6`, then
     applies it to the running session, prefixed with `dbus_session.get_write_command_prefix()`:
     `busctl --user call org.kde.KWin /Effects org.kde.kwin.Effects reconfigureEffect s overview`.
     This is the same call System Settings makes; no logout or KWin restart needed.
3. **Register it**: import in `all.py` after `modules.lock_screen`, a row in
   `.claude/skills/check-config-drift/manifest.md`, and README's "Scope" section.
4. **Verify**: preview without `-y`, then run twice with `-y` on `localhost` (second run must show
   "No Change") and on `mint_vm` (must do nothing). Run `./test-local.sh`,
   `./test-remote.sh mint_vm` and `./check.sh`. By hand on `localhost`: the top-left corner does
   nothing, Meta+W still opens Overview.

## Planned: configure the Raspberry Pis with pyinfra

Port `playbook-homedisplaypi.yml` first, then `playbook-meterkastpi.yml`, both in
`../homeserverconfig/ansible`. The pyinfra code belongs in `../homeserverconfig/pyinfra`. pyinfra
needs no Python on the target, so `homedisplaypi`'s Python 3.7 doesn't limit the version used.

`~/python3-venv/ansible-homedisplay` must stay after the port: `../blauwe-lucht.nl/deploy.sh` uses
it too.
