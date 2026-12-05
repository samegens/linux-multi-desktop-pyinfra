"""Go toolchain and golangci-lint."""

from io import StringIO

from pyinfra.context import host
from pyinfra.api.deploy import deploy # pyright: ignore[reportUnknownVariableType]
from pyinfra.facts.server import Arch, Command
from pyinfra.operations import files

from archives import download_and_extract

GO_ARCH_MAP = {
    "x86_64": "amd64",
    "aarch64": "arm64",
}

def get_go_arch() -> str:
    return GO_ARCH_MAP[host.get_fact(Arch)] # pyright: ignore[reportUnknownMemberType]

@deploy("Install Go")
def deploy_go():
    version = host.data.go_version
    # Command returns None (not "") when the command produces zero output lines,
    # which is the case here whenever /usr/local/go/bin/go doesn't exist yet.
    installed = host.get_fact(Command, command="/usr/local/go/bin/go version 2>/dev/null || true") # pyright: ignore[reportUnknownMemberType]

    if installed and f"go{version} " in installed:
        host.noop(f"Go {version} is already installed")
    else:
        files.directory(
            name="Remove existing Go installation (version mismatch)",
            path="/usr/local/go",
            present=False,
        )

        download_and_extract(
            name="Download and extract Go",
            url=f"https://go.dev/dl/go{version}.linux-{get_go_arch()}.tar.gz",
            dest="/usr/local",
            creates="/usr/local/go/bin/go",
        )

    files.put(
        name="Add Go to PATH",
        src=StringIO("export PATH=$PATH:/usr/local/go/bin\n"),
        dest="/etc/profile.d/go.sh",
        mode="644",
    )

@deploy("Install golangci-lint")
def deploy_golangci_lint():
    version = host.data.golangci_lint_version
    release = f"golangci-lint-{version}-linux-{get_go_arch()}"
    extract_dir = f"/opt/golangci-lint-{version}"
    binary = f"{extract_dir}/{release}/golangci-lint"

    download_and_extract(
        name="Download and extract golangci-lint",
        url=f"https://github.com/golangci/golangci-lint/releases/download/v{version}/{release}.tar.gz",
        dest=extract_dir,
        creates=binary,
    )
    files.link(
        name="Link golangci-lint binary into /usr/local/bin",
        path="/usr/local/bin/golangci-lint",
        target=binary,
    )

deploy_go()
deploy_golangci_lint()
