# pheonix unlocker

[English](README.md) | [한국어](README.ko.md)

A local access-gate patcher for the macOS Apple Silicon build of Discord Phoenix.

**Download and install the original client yourself before using this tool.** This repository does not include, download, or distribute the original client. It is an independent tool and is not affiliated with or endorsed by Discord.

| Platform | Status |
| --- | --- |
| macOS · Apple Silicon (ARM64) | Available — tested with build 2498 |
| Windows | **Coming soon** |
| macOS · Intel | Not supported |

## One-line usage

Quit Discord Phoenix completely with **Command+Q**, then run:

```bash
curl -fsSL https://raw.githubusercontent.com/YOUR_USERNAME/pheonix-unlocker/main/install.sh | bash
```

> **Repository setup:** Replace `YOUR_USERNAME` in both README files with your GitHub username after uploading. The default branch must be `main`, or the URLs must be updated. The command will work after your repository is publicly accessible.

The default app path is `/Applications/Discord Phoenix.app`. Python 3 and the macOS `codesign` command are required. The installer does not install dependencies. If the app is still running, it stops and asks you to quit the app before retrying. It requests your Mac administrator password only if the app files require elevated write permission.

Normal Discord sign-in and two-factor authentication are still required. This tool changes a local client eligibility check; it does not create accounts or grant access to other people's data.

### Korean output

```bash
curl -fsSL https://raw.githubusercontent.com/YOUR_USERNAME/pheonix-unlocker/main/install.sh | bash -s -- --lang ko
```

### Check compatibility without making changes

```bash
curl -fsSL https://raw.githubusercontent.com/YOUR_USERNAME/pheonix-unlocker/main/install.sh | bash -s -- --check
```

### Custom app path

```bash
curl -fsSL https://raw.githubusercontent.com/YOUR_USERNAME/pheonix-unlocker/main/install.sh | bash -s -- --app "$HOME/Applications/Discord Phoenix.app"
```

## Backups and restore

Before changing the installed app, the tool creates a full backup here:

```text
~/Library/Application Support/pheonix-unlocker/backups/<timestamp>/
```

Restore the latest backup associated with the same app path:

```bash
curl -fsSL https://raw.githubusercontent.com/YOUR_USERNAME/pheonix-unlocker/main/install.sh | bash -s -- --restore
```

Add the same `--app` and `--backup-dir` options if you used custom paths. Restore also backs up the current app before overwriting it. Do not repeat restore expecting it to step backwards through history: the newest backup may be the pre-restore state. Older full app bundles remain in their timestamped folders for manual recovery.

## Compatibility and behavior

- Tested on Discord Phoenix **0.1.0, build 2498**, macOS ARM64. Other versions and devices have not been verified.
- Finds the known function by an instruction signature rather than a fixed file offset. Known relocation fields are masked; a different compiler layout or code change can still make it incompatible.
- Requires exactly one matching function. Unknown or ambiguous code is rejected before modifying the app.
- Skips an already patched app. Updates may overwrite the patch; rerun the compatibility check afterward. Future versions are not guaranteed to work.
- Stages changes in a temporary copy, applies an ad-hoc signature, verifies it, and then installs it. If installation fails, it attempts to restore the backup.
- Does not read or upload passwords, tokens, account databases, or messages. Account data is not included in backups; only the app bundle is copied.
- Re-signing changes the app's signature. macOS or the app may prompt again for permissions. Server-side changes may independently prevent use.

The embedded payload checksum catches accidental installer corruption; it does not authenticate the GitHub publisher. You can review the source and run it locally instead of piping a download to a shell:

```bash
python3 patcher.py --check
python3 patcher.py
```

## Repository maintenance

```bash
python3 -m unittest discover -s tests -v
python3 build_installer.py
bash -n install.sh
```

After changing `patcher.py`, regenerate and commit `install.sh` too. The installer embeds the Python source and makes no additional network requests.

## License

The tool's original scripts and documentation are provided under the MIT license. No ownership or licensing rights to the original client are granted by this repository.
