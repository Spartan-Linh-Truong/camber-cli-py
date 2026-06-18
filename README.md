# camber-cli-py

Install the [Camber](https://cambercloud.com) CLI via pip.

## Installation

```bash
pip install git+https://github.com/cambercloud/camber-pip
```

## Usage

```bash
camber --help
```

## How it works

This package is a thin Python wrapper around the Camber CLI binary (written in Go).
Installing via pip triggers the official install script which downloads the binary for your platform to `~/.camber/bin/camber`.
The `camber` command installed by pip delegates directly to that binary with no overhead.

## Requirements

- macOS or Linux
- `curl` and `bash` available on the system

## Updating the CLI

```bash
curl -sL https://cli.cambercloud.com/install-v2.sh | bash
```
