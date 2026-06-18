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
