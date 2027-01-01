# Decisions

- **Rebuild venvs when broken** (2027-01-01): `pyinfra/modules/python_venv.py` runs
  `python3 -m venv --clear` on a venv whose pip doesn't work, because a minor upgrade of the system
  Python breaks existing venvs. Packages that aren't in `VENVS` are lost in a rebuild.
- **Repair `pyinfra-latest` by hand** (2027-01-01): pyinfra runs from this venv, so it can't repair
  it. Run `python3 -m venv --clear ~/python3-venv/pyinfra-latest`, then
  `~/python3-venv/pyinfra-latest/bin/pip install -r requirements.txt`.
- **Configure the Raspberry Pis with pyinfra** (2027-01-01): Ansible needs a supported Python on the
  target, which ties `homedisplaypi` (Python 3.7) to an old Ansible. pyinfra only needs a shell.
- **Install `openssl3-libs` for .NET on Fedora** (2027-01-01): Microsoft's .NET and PowerShell builds
  look for `libssl.so.3` or older, but Fedora 45 defaults to OpenSSL 4. The compat package fixes the
  SDK, all side-by-side runtimes and PowerShell at once.
