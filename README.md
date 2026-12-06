# pheonix unlocker

[English](README.md) | [한국어](README.ko.md)

A local access-gate patcher for Discord Phoenix on macOS Apple Silicon and an experimental Windows x64 build.

**Download and install the original client yourself before using this tool.** This repository does not include, download, or distribute the original client. It is an independent tool and is not affiliated with or endorsed by Discord.

| Platform | Status |
| --- | --- |
| macOS · Apple Silicon (ARM64) | Available — tested with build 2498 |
| Windows · x64 | **Experimental** — exact 0.1.0.2383 executable only; app sign-in untested |
| macOS · Intel | Not supported |

## Windows (experimental)

**Download and install or extract the original Windows client yourself.** This repository includes no client executable or account data. The Windows script requires Windows PowerShell 5.1 or PowerShell 7; Python is not required.

Only the exact supplied **0.1.0.2383 x64** executable is supported. Its SHA-256 must match:

```text
2a88fbc673a73937c3995c189b8127b3477afee468479bbf14d9c30d1e0a2945
```

The matching access-gate function has been identified by static analysis. PowerShell 7 on macOS was used to test file editing, backup, restore, and failure rollback with Windows process enumeration mocked. Native Windows process checks, Windows PowerShell 5.1 execution, and **Windows app launch and sign-in have not been tested**. Treat this release as experimental. A different build is rejected without modification, even if its displayed version is the same.

Quit Phoenix completely, including its system tray icon. Run this in **PowerShell**:

```powershell
& ([scriptblock]::Create((Invoke-RestMethod 'https://raw.githubusercontent.com/ch1tmdgus/pheonix-unlocker/main/install.ps1').TrimStart([char]0xFEFF)))
```

The command strips the UTF-8 BOM before creating a script block. Keep this step: without it, remote text can cause an unexpected `CmdletBinding` / `param` parse error.

If the installation cannot be detected, specify the executable (or its containing folder):

```powershell
& ([scriptblock]::Create((Invoke-RestMethod 'https://raw.githubusercontent.com/ch1tmdgus/pheonix-unlocker/main/install.ps1').TrimStart([char]0xFEFF))) -ExePath 'C:\path\to\DiscordPhoenix\app\Discord.exe'
```

Add `-Check` to inspect compatibility without changing files, `-Lang ko` for Korean output, or `-Restore` to restore the latest backup for the specified executable path. These switches can be combined with `-ExePath`. `-Check` and `-Restore` cannot be combined.

Local examples after reviewing the downloaded source:

```powershell
.\install.ps1 -ExePath 'C:\path\to\DiscordPhoenix\app\Discord.exe' -Check
.\install.ps1 -ExePath 'C:\path\to\DiscordPhoenix\app\Discord.exe'
.\install.ps1 -ExePath 'C:\path\to\DiscordPhoenix\app\Discord.exe' -Restore
```

Only `Discord.exe` is changed. The script verifies the exact original hash, backs up the executable and recovery metadata under `%LOCALAPPDATA%\pheonix-unlocker\backups`, modifies a staged copy, verifies the expected output hash, and uses a same-directory atomic file replacement. If installation fails, it attempts rollback. DLLs, installers, account files, and caches are not changed or backed up.

`-BackupDir 'D:\PhoenixBackups'` overrides the backup root; use the same option when restoring. Restore creates a pre-restore backup, so repeating it can toggle between the latest states rather than step through history. If the app folder is protected, use a terminal with permission to write there; the script does not elevate itself or change execution policy.

Editing the executable invalidates its existing Authenticode signature. Windows may consequently warn about or block the modified file. The script does not disable Windows security protections. Future updates may overwrite the patch and require a new supported profile. Normal Discord login and two-factor authentication remain required.

The supplied archive contained account/cache files in addition to app binaries. Do not upload or redistribute that full archive as part of this repository.

## macOS one-line usage

Quit Discord Phoenix completely with **Command+Q**, then run:

```bash
curl -fsSL https://raw.githubusercontent.com/ch1tmdgus/pheonix-unlocker/main/install.sh | bash
```

> **Repository setup:** Upload these files to the public `ch1tmdgus/pheonix-unlocker` repository with `main` as the default branch. The commands will work after `install.sh` is available at the URLs shown below.

The default app path is `/Applications/Discord Phoenix.app`. Python 3 and the macOS `codesign` command are required. The installer does not install dependencies. If the app is still running, it stops and asks you to quit the app before retrying. It requests your Mac administrator password only if the app files require elevated write permission.

Normal Discord sign-in and two-factor authentication are still required. This tool changes a local client eligibility check; it does not create accounts or grant access to other people's data.

### Korean output

```bash
curl -fsSL https://raw.githubusercontent.com/ch1tmdgus/pheonix-unlocker/main/install.sh | bash -s -- --lang ko
```

### Check compatibility without making changes

```bash
curl -fsSL https://raw.githubusercontent.com/ch1tmdgus/pheonix-unlocker/main/install.sh | bash -s -- --check
```

### Custom app path

```bash
curl -fsSL https://raw.githubusercontent.com/ch1tmdgus/pheonix-unlocker/main/install.sh | bash -s -- --app "$HOME/Applications/Discord Phoenix.app"
```

## macOS backups and restore

Before changing the installed app, the tool creates a full backup here:

```text
~/Library/Application Support/pheonix-unlocker/backups/<timestamp>/
```

Restore the latest backup associated with the same app path:

```bash
curl -fsSL https://raw.githubusercontent.com/ch1tmdgus/pheonix-unlocker/main/install.sh | bash -s -- --restore
```

Add the same `--app` and `--backup-dir` options if you used custom paths. Restore also backs up the current app before overwriting it. Do not repeat restore expecting it to step backwards through history: the newest backup may be the pre-restore state. Older full app bundles remain in their timestamped folders for manual recovery.

## macOS compatibility and behavior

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

Windows script syntax check (PowerShell):

```powershell
.\tests\Test-WindowsScript.ps1
```

Optional file-operation integration test against a local copy of the supported executable:

```powershell
.\tests\Test-WindowsScript.ps1 -FixturePath 'C:\path\to\app\Discord.exe'
```

After changing `patcher.py`, regenerate and commit `install.sh` too. The installer embeds the Python source and makes no additional network requests.

## License

The tool's original scripts and documentation are provided under the MIT license. No ownership or licensing rights to the original client are granted by this repository.
