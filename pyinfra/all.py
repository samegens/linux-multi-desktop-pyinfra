"""Entrypoint. Runs every module in order.

Each module calls its own deploy_*() at the bottom, so pyinfra also accepts a subset of
module files directly as separate CLI args instead of this file - that's the native
--tags equivalent:
    pyinfra inventory.py modules/git.py modules/ssh.py --limit localhost
"""

# pyright: ignore suppresses Pylance's unused-import warning - these are intentional
# side-effect imports (each module deploys itself on import).
import modules.base  # pyright: ignore
import modules.hosts  # pyright: ignore
import modules.sysctl  # pyright: ignore
import modules.ssh  # pyright: ignore
import modules.bashrc  # pyright: ignore
import modules.python_venv  # pyright: ignore
import modules.keyboard  # pyright: ignore
import modules.lock_screen  # pyright: ignore
import modules.hot_corners  # pyright: ignore
import modules.fonts  # pyright: ignore
import modules.nfs_mounts  # pyright: ignore
import modules.sshfs_mounts  # pyright: ignore
import modules.printer  # pyright: ignore

import modules.fastfetch  # pyright: ignore
import modules.dropbox  # pyright: ignore
import modules.git  # pyright: ignore
import modules.jj  # pyright: ignore
import modules.gitleaks  # pyright: ignore
import modules.trufflehog  # pyright: ignore
import modules.starship  # pyright: ignore
import modules.vim  # pyright: ignore
import modules.go  # pyright: ignore
import modules.rust  # pyright: ignore
import modules.cinc_auditor  # pyright: ignore
import modules.veracrypt  # pyright: ignore
import modules.docker  # pyright: ignore
import modules.k3s  # pyright: ignore
import modules.firefox  # pyright: ignore
import modules.workrave  # pyright: ignore
import modules.darktable  # pyright: ignore
import modules.freecad  # pyright: ignore
import modules.balena_etcher  # pyright: ignore
import modules.dotnet  # pyright: ignore
import modules.claude_code  # pyright: ignore
import modules.tagui  # pyright: ignore
import modules.protonmail_bridge  # pyright: ignore

# These six will be pinned to the taskbar, the order is important (to me).
import modules.obsidian  # pyright: ignore
import modules.betterbird  # pyright: ignore
import modules.ghostty  # pyright: ignore
import modules.keepassxc  # pyright: ignore
import modules.doublecmd  # pyright: ignore
import modules.vscode  # pyright: ignore

import modules.local_bin_scripts  # pyright: ignore
