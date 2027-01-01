"""Stop the top-left screen corner from opening KDE's Overview. Meta+W still opens it.

KWin falls back to the top-left corner when BorderActivate is absent from kwinrc, so "no corner"
has to be written explicitly.
"""

from typing import assert_never

from pyinfra.context import host
from pyinfra.api.deploy import deploy # pyright: ignore[reportUnknownVariableType]
from pyinfra.facts.server import Command
from pyinfra.operations import server

from dbus_session import get_write_command_prefix
from desktop_env import DesktopEnvironment, get_desktop_environment

OVERVIEW_GROUP = "Effect-overview"
OVERVIEW_CORNER_KEY = "BorderActivate"
# ElectricNone in KWin's ElectricBorder enum.
NO_CORNER = "9"

def _read_overview_corner(kwinrc: str) -> str | None:
    return host.get_fact( # pyright: ignore[reportUnknownMemberType]
        Command,
        command=(
            f"kreadconfig6 --file {kwinrc} --group {OVERVIEW_GROUP} --key {OVERVIEW_CORNER_KEY}"
        ),
        _sudo=False,
    )

def _disable_overview_corner_kde(username: str):
    kwinrc = f"/home/{username}/.config/kwinrc"
    if _read_overview_corner(kwinrc) == NO_CORNER:
        host.noop("KDE's overview hot corner is already disabled")
        return

    prefix = get_write_command_prefix(username)
    server.shell(
        name="Disable KDE's overview hot corner",
        commands=[
            f"kwriteconfig6 --file {kwinrc} --group {OVERVIEW_GROUP} "
            f"--key {OVERVIEW_CORNER_KEY} {NO_CORNER}",
            # KWin only rereads kwinrc when told to.
            f"{prefix} busctl --user call org.kde.KWin /Effects org.kde.kwin.Effects "
            "reconfigureEffect s overview",
        ],
        _sudo=False,
    )

@deploy("Disable the overview hot corner")
def deploy_hot_corners():
    desktop_environment = get_desktop_environment()
    match desktop_environment:
        case DesktopEnvironment.KDE_PLASMA:
            _disable_overview_corner_kde(host.data.username)
        case DesktopEnvironment.CINNAMON:
            pass
        case _:
            assert_never(desktop_environment)

deploy_hot_corners()
