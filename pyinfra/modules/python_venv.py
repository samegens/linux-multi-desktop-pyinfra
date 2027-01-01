"""Python virtualenvs under ~/python3-venv, keyed by name -> pip packages. Ports the mechanism
from fedora-desktop's ansible/tasks/python-venv.yml (root dir + per-venv `python3 -m venv` +
pip-install a package list) - all four venvs that task manages, not just the one this repo
depends on, since this module is now the general replacement for that part of fedora-desktop's
Ansible.

pyinfra-latest is the venv this repo's own deploy runs from - prepare.sh bootstraps it manually
on a fresh box (chicken-and-egg: pyinfra isn't available to manage it before it exists), and
this module takes over keeping it present/up to date on every run after that. The other three
(ansible-latest, blauwe-lucht-rpa, ansible-homedisplay) are unrelated tools/projects with no
other connection to this repo - ported here only because this is where their venv management
mechanism now lives.
"""

from pyinfra.context import host
from pyinfra.api.deploy import deploy # pyright: ignore[reportUnknownVariableType]
from pyinfra.facts.server import Command
from pyinfra.operations import files, pip, server

import pkgmgr

VENVS: dict[str, list[str]] = {
    "pyinfra-latest": ["pyinfra", "privy", "detect-secrets"],
    # homeserverconfig's update-servers.sh runs pyinfra from this venv, with an inventory that
    # imports ansible.
    "ansible-latest": [
        "ansible", "ansible-lint", "librouteros", "detect-secrets", "passlib", "pyinfra",
    ],
    "blauwe-lucht-rpa": ["rpa", "gspread", "oauth2client", "reportlab", "pypdf"],
    # Since homedisplay is running an old Raspbian, it needs an old version of Ansible.
    "ansible-homedisplay": ["ansible==9.13.0", "passlib"],
}

def _is_venv_broken(venv_path: str, username: str) -> bool:
    result = host.get_fact( # pyright: ignore[reportUnknownMemberType]
        Command,
        command=(
            f"test -f {venv_path}/bin/activate "
            f"&& ! {venv_path}/bin/python -m pip --version >/dev/null 2>&1 "
            "&& echo broken || true"
        ),
        _sudo_user=username,
    )
    return result == "broken"

def _rebuild_broken_venv(venv_name: str, venv_path: str, username: str):
    """A minor upgrade of the system Python breaks existing venvs: their packages stay in the old
    version's lib/python3.X directory. pip.packages only checks that bin/activate exists, then
    crashes on the broken pip."""
    if not _is_venv_broken(venv_path, username):
        return

    server.shell( # pyright: ignore[reportUnknownMemberType]
        name=f"Rebuild broken {venv_name} venv",
        commands=[f"python3 -m venv --clear {venv_path}"],
        _sudo_user=username,
    )

@deploy("Python virtualenvs")
def deploy_python_venv():
    username = host.data.username
    pkgmgr.install_venv_prerequisites(name="Install Python venv prerequisites")

    files.directory(
        name="Create ~/python3-venv",
        path=f"/home/{username}/python3-venv",
        user=username,
        group=username,
        mode="755",
        _sudo_user=username,
    )

    for venv_name, packages in VENVS.items():
        venv_path = f"/home/{username}/python3-venv/{venv_name}"
        _rebuild_broken_venv(venv_name, venv_path, username)
        pip.packages( # pyright: ignore[reportUnknownMemberType]
            name=f"Install {venv_name} venv packages",
            packages=packages,
            virtualenv=venv_path,
            virtualenv_kwargs={"venv": True, "python": "python3"},
            _sudo_user=username,
        )

deploy_python_venv()
