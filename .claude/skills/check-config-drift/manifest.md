# Config drift manifest

Every place on `localhost` where this repo writes a setting that the user could plausibly
hand-tweak afterwards and forget to port back. `check-config-drift` walks this list top to
bottom. Each row: how to read the **live** value, what the **repo** currently says, and where
to write a fix if the user wants the live value ported back.

Package/flatpak/VS Code extension *lists* (`group_data/all.py`'s `packages`, `flatpaks`,
`vscode_extensions`) are deliberately **out of scope** — this manifest only covers config
*content*, not software inventory.

## Kind: file (repo file byte-diff against live file, verbatim copy)

| # | Module | Live path | Repo source | Notes |
|---|--------|-----------|--------------|-------|
| 1 | starship.py | `/etc/starship.toml` | `pyinfra/files/etc/starship.toml` | |
| 2 | vscode.py | `~/.config/Code/User/keybindings.json` | `pyinfra/files/vscode/keybindings.json` | |
| 3 | vscode.py | `~/.config/Code/User/settings.json` | `pyinfra/files/vscode/settings.json` | |
| 4 | vscode.py | `~/.config/Code/User/snippets/csharp.json` | `pyinfra/files/vscode/snippets/csharp.json` | |
| 5 | doublecmd.py | `~/.config/doublecmd/doublecmd.xml` | `pyinfra/files/doublecmd/doublecmd.xml` | |
| 6 | doublecmd.py | `~/.config/doublecmd/multiarc.ini` | `pyinfra/files/doublecmd/multiarc.ini` | |
| 7 | doublecmd.py | `~/.config/doublecmd/shortcuts.scf` | `pyinfra/files/doublecmd/shortcuts.scf` | |
| 8 | doublecmd.py | `~/.config/doublecmd/localconfig.xml` | `pyinfra/files/doublecmd/localconfig.xml` | Holds the saved hotdir list (`DirectoryHotList`) as of Double Commander 1.2.x — it used to live inside `doublecmd.xml` on 1.1.x, moved here on upgrade. `~/.config/doublecmd/session.ini` was dropped from this manifest and from `CONFIG_FILES` — it's pure window/session state (open tabs, last paths, geometry), never a deliberate setting; confirmed nothing worth tracking in it. |
| 27 | local_bin_scripts.py | `~/.local/bin/cl.sh` | `pyinfra/files/local_bin/cl.sh` | Check each entry in `local_bin_scripts.py`'s `SCRIPTS` list, not just this one — the file is a plain 1:1 copy per entry. |
| 28 | claude_code.py | `~/.claude/settings.json` | `pyinfra/files/claude/settings.json` | Claude Code rewrites this file itself (`/config`, "always allow" permissions, effort level) — expect frequent drift. |
| 29 | claude_code.py | `~/.claude/CLAUDE.md` | `pyinfra/files/claude/CLAUDE.md` | |

## Kind: generated (module renders content from a Python template/dict — compare live file
against what the template *would* currently produce; a fix means editing the module's source,
not a `files/` file)

| # | Module | Live path | Repo source | Notes |
|---|--------|-----------|--------------|-------|
| 9 | bashrc.py | `~/.bashrc` | `pyinfra/modules/bashrc.py`'s `aliases` dict + the Cargo `PATH` line + the `EDITOR` line | Only check whether each dict entry's line is still present in the live file, and whether the live file has *new* alias-shaped lines (`alias x=...` or simple shell functions) not in the dict — full-file diff would be noisy since `.bashrc` also carries distro/desktop-added boilerplate this repo doesn't own. |
| 10 | bashrc.py | `~/.inputrc` | `pyinfra/modules/bashrc.py`'s `StringIO(...)` content | Whole-file diff is fine here — this repo owns the entire file. |
| 11 | go.py | `/etc/profile.d/go.sh` | `pyinfra/modules/go.py`'s `StringIO(...)` content | Low churn expected. |
| 12 | obsidian.py | `~/.var/app/md.obsidian.Obsidian/config/obsidian/obsidian.json` | `pyinfra/modules/obsidian.py`'s `OBSIDIAN_CONFIG_TEMPLATE` | Real Obsidian config grows extra keys (recent files, plugin state) the template doesn't set — only check whether the `vaults` entry (path) still matches; ignore everything else in the JSON. |
| 13 | workrave.py | `~/.config/autostart/workrave.desktop` | `pyinfra/modules/workrave.py`'s `AUTOSTART_DESKTOP_ENTRY` | Low churn expected. |
| 14 | starship.py | System bashrc's `# {mark} PYINFRA MANAGED BLOCK - STARSHIP` block (path via `paths.get_system_path(SystemPath.SYSTEM_BASHRC)`) | `pyinfra/modules/starship.py`'s `files.block(content=...)` | Low churn expected. |
| 25 | hosts.py | `/etc/hosts`'s `# {mark} PYINFRA MANAGED BLOCK - HOSTS` block | `pyinfra/group_data/all.py`'s `hosts_entries` list | The block is appended after the distro-managed loopback lines, which this repo never touches - only diff the content between the BEGIN/END markers. |

## Kind: keyvalue (module pins only specific `key=value` lines inside an otherwise
upstream-owned config file, via `keyfile.set_key_value` — only check those exact keys, never
the surrounding file)

| # | Module | Live path | Repo source | Notes |
|---|--------|-----------|--------------|-------|
| 15 | darktable.py | `~/.var/app/org.darktable.Darktable/config/darktable/darktablerc` | `pyinfra/modules/darktable.py`'s `DARKTABLERC_SETTINGS` dict | Check each key's live value against the dict; also worth a quick look for other settings the user may have changed near those keys, but don't treat every other line in the file as a candidate — the module's own docstring explains why (session/window state noise). |
| 16 | ghostty.py | `~/.config/ghostty/config.ghostty` | `pyinfra/modules/ghostty.py`'s `GHOSTTY_CONFIG_SETTINGS` dict | Same pattern. Ghostty's config file may have many more lines the user added by hand (theme, font, keybinds) — those are candidates to promote into `GHOSTTY_CONFIG_SETTINGS`, not just the pinned key. |
| 17 | sysctl.py | `/etc/sysctl.conf` | `pyinfra/modules/sysctl.py`'s `SYSCTL_SETTINGS` dict | Check each key's live value via `sysctl -n <key>` (not just the file — a live value only takes effect after `sysctl -p`/reboot). |
| 21 | betterbird.py | `~/.var/app/eu.betterbird.Betterbird/.thunderbird/<profile>/user.js` (profile dir name is a random salt, not fixed — find it via `find ~/.var/app/eu.betterbird.Betterbird/.thunderbird -mindepth 1 -maxdepth 1 -type d -exec test -e '{}/prefs.js' \; -print`) | `pyinfra/modules/betterbird.py`'s `DATE_FORMAT_PREFS` dict | Only the 4 `intl.date_time.pattern_override.date_*` keys are pinned; Betterbird itself owns the rest of `prefs.js`, which this repo never touches. No profile exists until Betterbird's first launch — nothing to check on a fresh host. |
| 30 | hot_corners.py | KDE only: `kreadconfig6 --file ~/.config/kwinrc --group Effect-overview --key BorderActivate` | `pyinfra/modules/hot_corners.py`'s `NO_CORNER` constant | Written with `kwriteconfig6`, not `keyfile.set_key_value`. An empty result means KWin's default, the top-left corner. |

## Kind: xmlparam (module folds only specific `FCText` leaf values into an otherwise
upstream-owned nested `FCParamGroup` XML file, via `xmlfile.set_element_text` — only check
those exact leaves, never the surrounding file)

| # | Module | Live path | Repo source | Notes |
|---|--------|-----------|--------------|-------|
| 24 | freecad.py | `~/.var/app/org.freecad.FreeCAD/config/FreeCAD/user.cfg` | `pyinfra/modules/freecad.py`'s `FCPARAM_SETTINGS` list | Check each entry's live `FCText` value against the list — the module's own docstring explains why the rest of the file (~99% window/color/session state) isn't tracked. `xmlfile.py` is a generic, reusable "set an XML element's text, creating any missing ancestor elements (including the document root)" helper — it knows nothing about FreeCAD; `freecad.py` reads the current file's content (or `""` if it doesn't exist yet, since no file ships until FreeCAD's first launch) and folds each setting into it before writing the result back via `files.put`. Because the write always goes through a full parse-and-reserialize, the *first* real write reformats the whole file cosmetically (attribute spacing, XML declaration quoting) even though only the 3 pinned leaves' values actually change — expected and harmless, matches how FreeCAD itself reformats the file on its own next write. |

## Kind: dconf (GSettings/dconf key, read via `dconf read <path>` or `gsettings get`, no file
involved)

| # | Module | Live key | Repo source | Notes |
|---|--------|----------|--------------|-------|
| 17 | workrave.py | `/org/workrave/<key>` for each key in `DCONF_SETTINGS` | `pyinfra/modules/workrave.py`'s `DCONF_SETTINGS` dict | Read with `dconf read /org/workrave/<key>`. |
| 18 | keyboard.py | Compose-key XKB option (Cinnamon: `gsettings get org.cinnamon.desktop.input-sources xkb-options`; dnf: `localectl status`'s `X11 Options` line) | `pyinfra/modules/keyboard.py`'s `COMPOSE_OPTION` constant | Binary present/absent check, not really "tweakable" beyond on/off — low priority. |
| 22 | lock_screen.py | Cinnamon only: `gsettings get org.cinnamon.desktop.keybindings looking-glass-keybinding` (should not contain `<Super>l`) and `gsettings get org.cinnamon.desktop.keybindings.media-keys screensaver` (should contain `<Super>l`) | `pyinfra/modules/lock_screen.py`'s `SUPER_L` constant | KDE Plasma already binds Meta+L to "Lock Session" by default — nothing this repo manages there, so no drift to check on Fedora/`localhost`. |

## Kind: git-config (global git config values)

| # | Module | Live command | Repo source | Notes |
|---|--------|--------------|--------------|-------|
| 19 | git.py | `git config --global --get <key>` for `core.filemode`, `push.autosetupremote`, `init.defaultbranch`, `push.default` | `pyinfra/modules/git.py`'s `config` dict | `user.name`/`user.email` are identity, not tweakable settings — skip those two keys. |
| 26 | jj.py | `jj config get <key>` for `ui.default-command` | `pyinfra/modules/jj.py`'s `_configure_jj_settings`'s `config` dict | `user.name`/`user.email` are identity, not tweakable settings — skip those two keys, same as git.py above. |

## Kind: panel pin (each desktop environment's own taskbar-pin storage - KDE: a comma-separated
`launchers=` value inside the Task Manager applet's own group in
`~/.config/plasma-org.kde.plasma.desktop-appletsrc`, group path varies per install, see
`panel_pin.py`'s `_read_kde_taskmanager`. Cinnamon: `pinned-apps.value` inside the
grouped-window-list applet's own per-instance xlet settings JSON at
`~/.config/cinnamon/spices/grouped-window-list@cinnamon.org/<id>.json` - NOT `org.cinnamon
favorite-apps`, which is a wholly unrelated "Favorites" quick-launch applet, confirmed live
against mint_vm: pinning Firefox to the real taskbar never touched favorite-apps)

| # | Module | Live key | Repo source | Notes |
|---|--------|----------|--------------|-------|
| 20 | panel_pin.py (called from ghostty.py, vscode.py, doublecmd.py, obsidian.py, keepassxc.py, betterbird.py) | KDE: `launchers=` in the Task Manager applet's `[Configuration][General]` group. Cinnamon: `pinned-apps.value` in the grouped-window-list applet's settings JSON | `panel_pin.pin_to_panel`'s callers, each passing one `desktop_file_id` | Only checks whether each pinned-by-this-repo entry is still present in the live list — the user reordering pins or adding their own unrelated pins isn't drift. |

## Kind: CUPS printer queue (read via `lpstat -v <name>` for the device URI, `lpstat -d` for
the default destination - reads CUPS's own stored queue config, doesn't need the physical
printer powered on)

| # | Module | Live command | Repo source | Notes |
|---|--------|--------------|--------------|-------|
| 23 | printer.py | `lpstat -v <name>` per entry in `PRINTERS`; `lpstat -d` for the default | `pyinfra/modules/printer.py`'s `PRINTERS` list, `DEFAULT_PRINTER` constant, and each entry's `ppd` file under `pyinfra/files/cups/` | Only checks the device URI/location/info this repo set - the user adding an unrelated printer through the desktop's own "Add Printer" UI isn't drift. The PPD itself is only re-captured by hand (`lpadmin -m everywhere` while the device is reachable, then copy `/etc/cups/ppd/<name>.ppd` back into the repo) if the printer's driverless capabilities actually change - the deploy itself never needs the printer powered on, since it registers the queue from the repo's stored PPD via `lpadmin -P`. |

## Adding a new row

See CLAUDE.md's "Conventions" section — every new module gets checked at write-time for
whether it belongs here, not left for someone to notice later.
