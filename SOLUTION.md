# camber-pip — Solution Design

## Goal

Allow users to install the Camber CLI via:

```bash
pip install git+https://github.com/cambercloud/camber-pip
```

After installation, the `camber` command works in their terminal.

The Go source repository is **not touched**. This is a thin Python wrapper that delegates to the existing install script.

---

## How It Works

```
pip install git+https://...
        │
        ▼
setup.py PostInstall hook runs
        │
        ▼
curl -sL https://cli.cambercloud.com/install-v2.sh | bash
        │
        ▼
Go binary installed to ~/.camber/bin/camber
        │
        ▼  (simultaneously, pip installs a Python shim named `camber`)
        │
User runs `camber`
        │
        ▼
Python shim detects ~/.camber/bin/camber  →  os.execv() into the real binary
```

Two mechanisms work in concert:

1. **Eager install** — `setup.py` post-install hook runs the curl script at `pip install` time so the binary is ready immediately.
2. **Lazy shim** — A Python `camber` entry point is always registered by pip. On first call it checks for the binary, installs if missing, then `exec`s into it. This is the safety net for pip versions that skip post-install hooks.

---

## Repository Structure

```
camber-pip/
├── SOLUTION.md          ← this file
├── pyproject.toml       ← package metadata (no [build-system] table = legacy install path)
├── setup.py             ← custom post-install hook + entry point declaration
└── camber_cli/
    ├── __init__.py
    └── main.py          ← Python shim that finds and exec's the real binary
```

---

## Why No `[build-system]` in pyproject.toml

Modern pip (21+) uses the `[build-system]` table to select a build backend and create a wheel. The wheel install path **skips** `setup.py install` and its custom command classes.

Without a `[build-system]` table, pip falls back to **legacy install mode** which calls `setup.py install` directly — our post-install hook fires reliably.

The Python shim covers any pip version where this still doesn't trigger.

---

## Binary Location

The existing install script (`install-v2.sh`) puts the binary at:

```
~/.camber/bin/camber
```

And appends `~/.camber/bin` to `~/.bashrc` / `~/.zshrc`. The Python shim checks this exact path first, so there is no PATH ordering ambiguity.

---

## Conflict: Two `camber` executables?

After installation there are two things named `camber`:

| Item | Location | Type |
|------|----------|------|
| Python shim (from pip) | `~/.local/bin/camber` or virtualenv `bin/` | Python wrapper |
| Real binary (from curl) | `~/.camber/bin/camber` | Go binary |

The shim **always wins the console_scripts slot** — pip owns that entry point. The shim finds the real binary at the hardcoded path `~/.camber/bin/camber` and `exec`s into it, so from the user's perspective it is transparent. The Go binary is never directly in PATH collision with the shim.

---

## Files Detail

### `pyproject.toml`

Metadata only. No `[build-system]` table on purpose.

```toml
[project]
name = "camber-cli"
version = "0.1.0"
description = "Camber CLI installer"
requires-python = ">=3.7"
readme = "README.md"
```

### `setup.py`

Runs the curl install script during `pip install`, and registers the Python shim.

```python
import subprocess
import sys
from setuptools import setup, find_packages
from setuptools.command.install import install


INSTALL_SCRIPT = "https://cli.cambercloud.com/install-v2.sh"


class PostInstall(install):
    def run(self):
        super().run()
        print("Installing Camber CLI binary...")
        result = subprocess.run(
            f"curl -sL {INSTALL_SCRIPT} | bash",
            shell=True,
        )
        if result.returncode != 0:
            print(
                "Warning: binary install failed. Run `camber` once to retry.",
                file=sys.stderr,
            )


setup(
    name="camber-cli",
    version="0.1.0",
    packages=find_packages(),
    cmdclass={"install": PostInstall},
    entry_points={
        "console_scripts": [
            "camber=camber_cli.main:run",
        ],
    },
)
```

### `camber_cli/main.py`

The Python shim. Finds the real binary and `exec`s into it; installs on demand if missing.

```python
import os
import sys
import subprocess

INSTALL_SCRIPT = "https://cli.cambercloud.com/install-v2.sh"
BINARY_PATH = os.path.expanduser("~/.camber/bin/camber")


def _install():
    print("camber: binary not found, installing...", file=sys.stderr)
    result = subprocess.run(
        f"curl -sL {INSTALL_SCRIPT} | bash",
        shell=True,
    )
    if result.returncode != 0:
        print("camber: installation failed.", file=sys.stderr)
        sys.exit(1)


def run():
    if not os.path.isfile(BINARY_PATH) or not os.access(BINARY_PATH, os.X_OK):
        _install()

    if not os.path.isfile(BINARY_PATH):
        print(
            f"camber: could not find binary at {BINARY_PATH} after install.",
            file=sys.stderr,
        )
        sys.exit(1)

    os.execv(BINARY_PATH, [BINARY_PATH] + sys.argv[1:])
```

`os.execv` replaces the Python process entirely, so the binary runs with no Python overhead and correct signal/TTY behavior.

---

## User Workflow

```bash
# Install
pip install git+https://github.com/cambercloud/camber-pip

# Use (works immediately, no shell restart needed if pip scripts dir is in PATH)
camber --help
camber login
```

If the user's pip scripts directory is not in PATH, pip will print a warning at install time. This is a standard pip behavior and not specific to this package.

---

## Updating

Because the shim always checks for the binary at `~/.camber/bin/camber`, updating the CLI is done the same way as before:

```bash
curl -sL https://cli.cambercloud.com/install-v2.sh | bash
```

Or via any update mechanism built into `camber` itself. The pip package version does not need to change when the CLI version changes.

---

## Caveats

| Caveat | Impact | Mitigation |
|--------|--------|------------|
| Requires `curl` and `bash` on the host | Linux/macOS only; no Windows support | Same limitation as the existing install script |
| pip legacy install mode may be removed in a future pip release | Post-install hook would stop firing | Python shim handles this as a fallback |
| First run may be slow if post-install hook was skipped | One-time delay while curl script runs | Print a progress message in the shim |
| Binary path is hardcoded to `~/.camber/bin/camber` | Breaks if install script changes the path | Update shim if install script changes |

---

## Next Steps

1. Create the GitHub repository `cambercloud/camber-pip`
2. Copy this folder's files into it
3. Tag a release (e.g. `v0.1.0`) so pip can reference a stable version
4. Users install with:
   ```bash
   pip install git+https://github.com/cambercloud/camber-pip
   # or pin to a tag:
   pip install git+https://github.com/cambercloud/camber-pip@v0.1.0
   ```
5. Optionally publish to PyPI so users can do `pip install camber-cli`
