# mint-desktop

pyinfra deploy that automates a Linux desktop setup and configuration, targeting both
Linux Mint (apt) and Fedora (dnf) from a single codebase — see "Multi-distro support" below.
Rebuilt from [`../fedora-desktop`](../fedora-desktop) (Ansible, Fedora KDE) using pyinfra instead
of Ansible — same spirit and conventions where they still apply. **Lean core** rebuild, not a full
1:1 port; see "Scope" in README.md for what's deliberately not ported yet.

## Secrets model

`../desktop-secrets` (sibling dir) holds `secrets_data.py`: `privy`-encrypted string constants,
shared with other repos. `pyinfra/secrets_data.py` is a **symlink** into it, created by
`setup-repo.sh` — gitignored, doesn't exist in a fresh checkout/CI (`typings/secrets_data.pyi` is a
hand-written stub so pyright still type-checks). `pyinfra/vault.py`'s `reveal(hidden: str) ->
bytes` decrypts using `$VAULT_PASSWORD` env var → `~/Dropbox/ansible/.vault_pass` (shared with
`fedora-desktop`), fails loudly if neither is set. Not named `secrets.py` (would shadow stdlib).
`inventory.py`'s `_ssh_and_sudo_password = vault.reveal(...)` is reused for `mint_vm`/`dell_laptop`/
`raaf`'s SSH login and `localhost`'s local sudo (same real password). `.gitleaks.toml`/`.secrets.baseline` +
`secrets-detection.yml` catch leaks — don't bypass them. `setup-repo.sh` also sets
`core.hooksPath` to `.githooks/`, so `git commit` runs the same gitleaks/TruffleHog/
detect-secrets checks locally (`.githooks/pre-commit` → `.githooks/check-secrets`) before
`secrets-detection.yml` ever sees a push — mirrors `../ubuntu-desktop`'s setup. Never bypass
with `git commit --no-verify` to get around a real finding.

## Run modes

Same deploy (`pyinfra/all.py`) targets `localhost` (`@local`, reconfigure this machine) or
`mint_vm`/`dell_laptop`/`raaf` (SSH to a different machine):

```bash
cd pyinfra && /home/sebastiaan/python3-venv/pyinfra-latest/bin/pyinfra inventory.py all.py --limit <group> -y
```

`deploy.sh <host> [modules...] [pyinfra options...]` wraps that invocation, timestamping each
line and tee-ing output to a timestamped log under
`logs/`.

## Verification targets

- **`mint_vm`** — disposable Mint test VM, `192.168.88.188` (IP may change — check
  `pyinfra/inventory.py`'s `mint_vm` entry, or ask the user, if unreachable). Credentials:
  `secrets_data.SSH_PASSWORD`.
- **`dell_laptop`** — real physical laptop, `192.168.88.90`. Not a verification target.
- **`localhost`** — this dev machine (Fedora). Real, non-disposable — every run has real effects.
  Goal: eventually replace the user's Ansible-based `../fedora-desktop` with this repo here.
- **`raaf`** — real physical box, `Distro.UBUNTU`, not a verification target — just proves the
  package-manager abstraction generalizes to a third distro for free.

**Per-module dev loop** (one module at a time):

1. Write/port `pyinfra/modules/x.py`. Route any apt/dnf-specific fact through
   `pkgmgr.py`/`services.py`/`paths.py` — `modules/*.py` itself must never branch on `Distro`
   directly.
2. Preview: `pyinfra inventory.py modules/x.py --limit <group>` **without** `-y` shows a real
   "Detected changes" table then prompts — the actual `--check` equivalent. (`-y` disables change
   detection entirely per its own `--help` text; `--dry` alone shows nothing useful.)
3. Run for real (`-y`) against **both** `mint_vm` and `localhost`; run again — everything must show
   "No Change" on the second run or it's a real idempotency bug.
4. Add/update Inspec controls (`inspec/mint-desktop/controls/*.rb`) — prefer testing observable
   *behavior* over config-file syntax where the distros' native tooling differs (e.g.
   `command('localectl status')`, not a regex on `/etc/locale.conf`), so one control stays correct
   on both without a conditional inside it. Confirm via `./test-remote.sh mint_vm` + `./test-local.sh`.
5. Add `import modules.x  # pyright: ignore` to `all.py`; update README's "Scope" section.

## Multi-distro support (Mint/apt + Fedora/dnf)

`pkgmgr.py` owns `Distro → PackageManager` — the *only* place that switches on `Distro` directly.
Everything else dispatches on `PackageManager` instead, so a distro sharing an existing package
manager (e.g. `Distro.UBUNTU`, already added for `raaf`) is a one-line addition to
`DISTRO_PACKAGE_MANAGERS`. `PackageManager` means "packaging ecosystem" (Debian's apt archives vs
Fedora/RHEL's dnf/rpm archives), not "which CLI binary runs install" — package names, systemd unit
names, and packaged config-file paths are all baked into the package as built for a given archive,
so any distro pulling from the same archive shares the same answer (confirmed empirically, not
assumed — see gotchas).

- `pkgmgr.py`: `get_distro()`, `get_package_manager()`, `install()`, `update_cache()`,
  `PACKAGE_NAME_OVERRIDES` (verify against `dnf info`/`apt-cache policy` or `../fedora-desktop`'s
  working Ansible before adding — never guess), `ensure_en_us_locale()`, `get_en_us_locale_content()`.
- `services.py`: `Service` enum + `get_service_name()` (e.g. `ssh`/`sshd`).
- `paths.py`: `SystemPath` enum + `get_system_path()` (e.g. `/etc/bash.bashrc`/`/etc/bashrc`).
- `Distro` is **autodetected** via `DistroFact` (`/etc/os-release`'s `ID` field, matched against
  `OS_RELEASE_ID_TO_DISTRO`) — no per-host `group_data` var to keep in sync. A distro sharing an
  existing package manager is a one-line addition to both `DISTRO_PACKAGE_MANAGERS` and
  `OS_RELEASE_ID_TO_DISTRO`. Fails loudly (`ValueError`) if the live `ID` isn't recognized.
- Not named `distro.py`: pyinfra depends on the third-party `distro` PyPI package; a local
  `pyinfra/distro.py` would shadow it.
- `desktop_env.py`: `DesktopEnvironment` enum + `get_desktop_environment()` — same one-file-owns-
  the-dispatch, autodetected-via-custom-`FactBase` pattern as `pkgmgr.py`/`Distro`, but for desktop
  environment (`panel_pin.py`, `keyboard.py`'s Cinnamon compose-key branch). Detection checks
  whether `plasmashell`/`cinnamon` is on PATH — works whether or not a graphical session is
  currently active (`$XDG_CURRENT_DESKTOP` isn't set over a plain SSH exec, confirmed live against
  `mint_vm`). Fails loudly the same way if neither binary is found.

## Current status

README.md's **Scope** section is the source of truth for ported vs. deferred — keep it in sync.
Open to-dos: [TODO.md](TODO.md). Decisions: [decisions.md](decisions.md).
Done and verified (idempotent + Inspec-covered, both Mint and Fedora): `base`, `git`, `ssh`,
`bashrc`, `starship`, `go` (+ golangci-lint), `rust`, `vscode` (editor, extensions, config files - PowerShell/.NET
SDK deliberately excluded, see `pyinfra/modules/vscode.py`'s docstring for the Fedora/Microsoft
dotnet-sdk-8.0 package name collision that made it too risky for this pass), `python_venv`
(`~/python3-venv/*`, data-driven `VENVS` dict in `pyinfra/modules/python_venv.py` - ported all
four venvs from `fedora-desktop/ansible/tasks/python-venv.yml`, not just this repo's own
pyinfra-latest. Note: pyinfra's `pip.packages` is only idempotent for `==`-pinned versions - a
`<`/`<=`/`>`/`>=` spec makes it look up the literal spec version against what's installed, never
matches, and reinstalls every run; confirmed live against `mint_vm`. Use an exact pin instead),
`cinc_auditor` (branches on `PackageManager` directly like `vscode.py`, since
downloads.cinc.sh has no distro repo - just a pinned-version rpm/deb per release. Also ports the
docker-resource deprecation-regex fix from `fedora-desktop`'s Ansible task, and derives the apt
side's Ubuntu release from a live fact rather than a hardcoded `group_data` var - a hardcoded
`ubuntu_release = "22.04"` had gone stale unnoticed; Mint 22.3's `mint_vm` VM actually reports
`UBUNTU_CODENAME=noble` i.e. 24.04, see `pkgmgr.get_ubuntu_release()`'s docstring), `docker`
(Engine + Compose plugin from Docker's own apt/dnf repo, not docker.io/moby-engine; apt side uses
`pkgmgr.get_ubuntu_codename()` since Docker has no Mint archive. Two gotchas: `apt.update()`
after adding a repo must be gated behind a repo-file-exists check, it has no idempotency of its
own; on Fedora, dnf's Provides matching makes legacy package "docker" falsely match the already-
installed docker-ce, so the old-package cleanup is gated behind "docker not yet installed"), `k3s`
(developer/k3s-experiment-station goal), `dotnet` (.NET SDK + PowerShell), `claude_code`.

Verified on Fedora only, `mint_vm` still to do (see TODO.md): `hot_corners` (disables KDE's overview
hot corner).

**Next up**, one module + Inspec control at a time via the dev loop above — verify Fedora
immediately after Mint each time, don't leave a module Mint-only: `nodejs`,
`desktop` placeholder.

## Layout

- `pyinfra/all.py` — entrypoint, plain `import modules.X  # pyright: ignore` per module (each
  module self-invokes `deploy_x()` at the bottom — see gotchas for why).
- `pyinfra/modules/*.py` — one file per feature, mirrors `fedora-desktop/ansible/tasks/*.yml`.
- `pyinfra/pkgmgr.py`, `services.py`, `paths.py`, `desktop_env.py` — multi-distro/multi-DE
  abstraction (see above), plain shared modules at `pyinfra/` root alongside `vault.py`, not
  under `modules/`.
- `pyinfra/group_data/all.py` — shared vars; per-host overrides in `group_data/<host>.py`.
- `pyinfra/panel_pin.py` — pins an app's launcher to the panel/taskbar, dispatched on
  `desktop_env.DesktopEnvironment`.
- `inspec/mint-desktop/` — controls; `./test-local.sh` / `./test-remote.sh <group>`.
- `setup-repo.sh` — symlinks `secrets_data.py`, sets `core.hooksPath` to `.githooks/`.
  `prepare.sh` — bootstraps the pyinfra venv (incl. `detect-secrets`, used by the hooks).
  `.githooks/` — local pre-commit secret detection, see "Secrets model" above.
- `check.sh` — runs everything CI runs (pyright, unit tests, Inspec syntax check); source of truth
  for `.github/workflows/ci.yml`.

## CI

`ci.yml` and `secrets-detection.yml` both run on push/PR **and** nightly (`schedule:` cron, to
catch breakage from unpinned/updated tooling independent of code changes) — README badges use
`?event=push`/`?event=schedule` on the same 2 files rather than separate nightly workflows.

## Known pyinfra gotchas (verified against real Mint + Fedora targets)

- **`config.py`'s bare `SUDO = True` does nothing** — pyinfra's CLI discards `config.py`'s locals.
  Mutate the live object: `from pyinfra.context import config; config.SUDO = True`. Same for
  `host`/`deploy` imports — `from pyinfra.context import host`, `from pyinfra.api.deploy import deploy`.
- **Module self-invocation**: a `@deploy`-decorated function that's merely defined, never called,
  does nothing when pyinfra loads the file — every module calls its own `deploy_x()`
  unconditionally at the bottom. `all.py` then just imports each module for its side effect.
- **`git.config` keys must be lowercase** — git normalizes storage, so mixed-case keys never match
  and report "changed" every run.
- **`files.line` needs both `escape_regex_characters=True` *and* `extended_regex=True` together**,
  or the presence-check silently breaks and the line re-appends every run.
- **`Command` fact returns `None`, not `""`,** on zero output lines — guard with `if result and
  ...`, not just `if result...`.
- **`files.unarchive` needs an explicit `creates=`** for idempotency — not automatic. For
  download+extract in one go, prefer `pyinfra/archives.py`'s `download_and_extract`/
  `download_and_extract_latest_release` - a plain `files.download` into `files.unarchive` breaks
  preview mode instead (confirmed live: Helm/k9s, then TagUI).
- **`files.put` only compares content against regular files, not symlinks** (e.g. Mint's
  `/etc/default/locale` → `../locale.conf`) — write the real underlying file instead.
  `/etc/locale.conf` is Fedora's native (non-symlinked) file too, so only the *content* needs to
  differ by package manager (`pkgmgr.get_en_us_locale_content()`), not the destination.
- **Package names don't carry over between apt and dnf, in either direction** — confirmed:
  `samba-client`/`smbclient`, `ImageMagick`(!)/`imagemagick`, `powerline-fonts`/`fonts-powerline`.
  Neither manager reliably errors on a nonexistent name — check `dnf info`/`apt-cache policy`, or
  cross-check `../fedora-desktop`'s working Ansible task first.
- **`dnf.update()` is NOT the dnf analog of `apt.update()`** — it's a full `dnf update -y` system
  upgrade, not a cache refresh (dnf refreshes metadata on every install anyway). Never wire it into
  `pkgmgr.update_cache()`'s dnf branch "by analogy" — on `localhost`, a real machine, that would
  trigger an unintended full-system upgrade.
- **InSpec's `os.redhat?` is not true for Fedora** (`cinc-auditor detect` confirms Fedora's family
  is `['fedora', ...]`, no `'redhat'` entry — Train reserves that for RHEL-downstream distros).
  Use `os.debian?` for the Mint/Ubuntu side.
- **`-y` disables pyinfra's own change-detection preview**, and `--dry` alone doesn't restore it
  (`--dry -y` together shows nothing useful). Run **without** `-y` for a real "Detected changes"
  table + prompt — the actual `--check` equivalent.
- **A package's presence isn't the same fact as whether what it provides is already true.** Found
  on Fedora: `glibc-langpack-en` wasn't installed, but `locale -a` already listed (and confirmed
  functional) `en_US.utf8`, generated some other way. Check the actual behavior first
  (`pkgmgr.ensure_en_us_locale()`'s pattern) before falling through to a package-manager-specific
  fix mechanism — same principle for Inspec controls (behavior over presence).
- **CI can fail on things that work locally without you noticing** — `check.sh`'s `PYTHON` var
  must be an absolute path before `--pythonpath` (CI overrides it to bare `python3`, which pyright
  silently can't resolve, hiding every installed package). If a CI-only failure looks bizarre,
  reproduce with a clean venv + the exact CI env override rather than trusting local `./check.sh`.
- **`dnf.packages()` on a bare (unpinned) name checks the installed EVR against
  `dnf repoquery --whatprovides <name>`'s currently-repo-offered versions, not just "is it
  installed"** - if the installed version isn't among those (e.g. a superseded rc build), it
  reports "changed" and re-runs install every time, even though nothing's actually wrong.
  Confirmed on `localhost`'s `workrave-1.11.0~rc.4-1.fc43` vs. `modules/workrave.py`. Harmless
  (the re-run install is itself a no-op) and not fixable from this repo's code.
- **`privy`/`secrets_data` have hand-written stubs in `typings/`** (upstream `privy` ships none;
  `secrets_data` doesn't exist in a fresh checkout). Re-exports need redundant aliasing (`from X
  import y as y`) or pyright treats them as private. Pylance's unused-import warning needs `#
  pyright: ignore`, not `# noqa` (this repo doesn't run ruff).
- **`dnf.rpm()`'s idempotency check only recognizes an exact version match - a *different*
  installed version (not just "absent") is wrongly treated as "not installed" and gets a fresh
  `rpm -i`, which then fails with file conflicts against the already-installed files.** Confirmed
  live on `localhost`, which had VeraCrypt 1.26.24 left over from the old `fedora-desktop`
  Ansible repo - `dnf.rpm()` tried `rpm -i` for 1.26.29 and errored solid on every shared file
  (apt's `apt.deb()` doesn't have this problem - it always shells `dpkg -i`, which upgrades in
  place regardless of what's already installed). `modules/veracrypt.py` sidesteps this
  entirely rather than working around it: it only ever installs when VeraCrypt isn't present at
  all (`command -v veracrypt`), never upgrades an already-installed copy, so `dnf.rpm()` only
  ever sees the "absent" case it handles correctly. Any other module calling `dnf.rpm()` where
  an upgrade-in-place is actually needed would still hit this and need its own workaround (e.g.
  hand-rolled version check + `rpm -U --replacepkgs`) - `cinc_auditor.py` hasn't hit it in
  practice only because nothing else has ever installed a stale cinc-auditor rpm first.

## Conventions

- One module file per feature, mirrors `fedora-desktop`'s one-task-file-per-feature pattern.
- **TDD**: write the failing Inspec control first (commented out as a placeholder is fine until the
  module exists), confirm it fails, then write the pyinfra operations to make it pass. A clean "No
  Change" on the *second* run against a real target is the actual idempotency bar — see
  "Verification targets" above for the full dev loop.
- Use one empty line to separate blocks (for example functions).
- Use verb + noun(s) in function names.
- Apply Single Responsibility Principle, Don't Repeat Yourself, Easier To Change, don't mix levels of abstractions, keep functions small.
- When testing the result of a deploy, modify and run the Cinc Auditor scripts.
- Only comment why something is done, keep it succinct, only document what is actually necessary, don't explain yourself.
- When running multiple commands in sequence, before each give a short explanation why you're going to run it.
- Write unit tests using the Arrange-Act-Assert pattern, with a `# Arrange`/`# Act`/`# Assert`
  comment marking each section (omit a section's comment only when that section is empty, e.g. a
  test with no setup beyond fixtures already in `setUp`). When using mock, all mock setup belongs
  in the Arrange section.
- When a module writes config the user could plausibly hand-tweak on `localhost` afterwards
  (a dotfile, an app config file, a pinned `key=value` setting, a dconf key, a git-config value —
  anything that isn't purely secret-derived or a one-time install path), add a row for it to
  `.claude/skills/check-config-drift/manifest.md` in the same commit. That skill is how drift
  between live tweaks and this repo gets caught later — an unlisted module's settings can drift
  silently forever.
