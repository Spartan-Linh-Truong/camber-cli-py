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

    if not os.path.isfile(BINARY_PATH) or not os.access(BINARY_PATH, os.X_OK):
        print(
            f"camber: could not find binary at {BINARY_PATH} after install.",
            file=sys.stderr,
        )
        sys.exit(1)

    os.execv(BINARY_PATH, [BINARY_PATH] + sys.argv[1:])
