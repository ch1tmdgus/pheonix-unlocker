# pheonix unlocker - Windows x64 experimental release.
# The original client is not downloaded or distributed by this script.
[CmdletBinding()]
param(
    [string]$ExePath,
    [ValidateSet('en', 'ko')][string]$Lang = 'en',
    [switch]$Check,
    [switch]$Restore,
    [string]$BackupDir
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
$PatchProfile = @{
    Version = '0.1.0.2383'
    Size = 512091064L
    Offset = 155340460L
    OriginalHash = '2a88fbc673a73937c3995c189b8127b3477afee468479bbf14d9c30d1e0a2945'
    PatchedHash = 'c5d1c0fb55d716ba74ea2abdcdd23737cb69619cd10225b28a8f79b1dc826c00'
    OriginalBytes = [byte[]](0x41, 0x57, 0x41, 0x56, 0x56, 0x57)
    PatchBytes = [byte[]](0xb8, 0x01, 0x00, 0x00, 0x00, 0xc3)
}

function Say([string]$English, [string]$Korean) {
    if ($Lang -eq 'ko') { Write-Host $Korean } else { Write-Host $English }
}
function Fail([string]$English, [string]$Korean) {
    if ($Lang -eq 'ko') { throw $Korean } else { throw $English }
}
function Hash-File([string]$Path) {
    return (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash.ToLowerInvariant()
}
function Assert-Closed([string]$Path) {
    $processes = @(Get-CimInstance -ClassName Win32_Process -Filter "Name = 'Discord.exe'")
    foreach ($process in $processes) {
        if ([string]::IsNullOrWhiteSpace($process.ExecutablePath)) {
            Fail 'Cannot inspect a running Discord.exe. Close all Discord clients and retry.' '실행 중인 Discord.exe 경로를 확인할 수 없습니다. 모든 Discord 앱을 종료하고 다시 실행하세요.'
        }
        if ([string]::Equals($process.ExecutablePath, $Path, [StringComparison]::OrdinalIgnoreCase)) {
            Fail 'Quit Discord Phoenix completely, including its tray icon, then retry.' '트레이 아이콘을 포함해 Discord Phoenix를 완전히 종료한 뒤 다시 실행하세요.'
        }
    }
}
function Resolve-Target {
    if (-not [string]::IsNullOrWhiteSpace($ExePath)) {
        $target = $ExePath
        if (Test-Path -LiteralPath $target -PathType Container) {
            if (Test-Path -LiteralPath (Join-Path $target 'Discord.exe')) {
                $target = Join-Path $target 'Discord.exe'
            } else { $target = Join-Path $target 'app\Discord.exe' }
        }
        return (Get-Item -LiteralPath $target).FullName
    }
    $candidates = @(
        (Join-Path $env:LOCALAPPDATA 'DiscordPhoenix\app\Discord.exe'),
        (Join-Path $env:LOCALAPPDATA 'Discord Phoenix\app\Discord.exe'),
        (Join-Path $env:LOCALAPPDATA 'DiscordPhoenix\Discord.exe'),
        (Join-Path $env:LOCALAPPDATA 'Programs\Discord Phoenix\Discord.exe'),
        (Join-Path $env:ProgramFiles 'Discord Phoenix\Discord.exe'),
        (Join-Path (Get-Location).Path 'app\Discord.exe'),
        (Join-Path (Get-Location).Path 'Discord.exe')
    )
    $found = @($candidates | Where-Object { Test-Path -LiteralPath $_ -PathType Leaf } |
        ForEach-Object { (Get-Item -LiteralPath $_).FullName } | Sort-Object -Unique)
    if ($found.Count -ne 1) {
        Fail 'Could not identify exactly one installation. Pass -ExePath with the full path to app\Discord.exe.' '설치 경로를 하나로 확인하지 못했습니다. -ExePath로 app\Discord.exe의 전체 경로를 지정하세요.'
    }
    return $found[0]
}
function Assert-PE([string]$Path) {
    $stream = [IO.File]::OpenRead($Path)
    $reader = [IO.BinaryReader]::new($stream)
    try {
        if ($stream.Length -lt 64 -or $reader.ReadUInt16() -ne 0x5a4d) {
            Fail 'Not a Windows PE executable.' 'Windows PE 실행 파일이 아닙니다.'
        }
        $stream.Position = 0x3c
        $peOffset = $reader.ReadUInt32()
        if ($peOffset + 26 -gt $stream.Length) { throw 'Invalid PE header.' }
        $stream.Position = $peOffset
        if ($reader.ReadUInt32() -ne 0x4550 -or $reader.ReadUInt16() -ne 0x8664) {
            Fail 'Only the supported Windows x64 binary can be patched.' '지원되는 Windows x64 실행 파일만 수정할 수 있습니다.'
        }
    } finally { $reader.Dispose() }
}
function Make-Backup([string]$Path, [string]$Root) {
    $stamp = [DateTime]::UtcNow.ToString('yyyyMMddTHHmmssfffffffZ') + '-' + [Guid]::NewGuid().ToString('N').Substring(0, 8)
    $folder = Join-Path $Root $stamp
    [void](New-Item -ItemType Directory -Path $folder)
    $copy = Join-Path $folder 'Discord.exe'
    Copy-Item -LiteralPath $Path -Destination $copy
    $hash = Hash-File $Path
    if ((Hash-File $copy) -ne $hash) { throw 'Backup verification failed.' }
    $record = @{ Format = 1; ExePath = $Path; Sha256 = $hash; Utc = $stamp }
    $record | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $folder 'backup.json') -Encoding UTF8
    return $copy
}
function Atomic-Install([string]$Source, [string]$Destination, [string]$ExpectedHash) {
    # Same-directory staging allows File.Replace to perform an atomic replacement.
    $temp = Join-Path ([IO.Path]::GetDirectoryName($Destination)) ('.pheonix-unlocker-' + [Guid]::NewGuid().ToString('N') + '.tmp')
    try {
        Copy-Item -LiteralPath $Source -Destination $temp
        if ((Hash-File $temp) -ne $ExpectedHash) { throw 'Staged executable verification failed.' }
        Assert-Closed $Destination
        [IO.File]::Replace($temp, $Destination, [System.Management.Automation.Language.NullString]::Value)
        if ((Hash-File $Destination) -ne $ExpectedHash) { throw 'Installed executable verification failed.' }
    } finally {
        if (Test-Path -LiteralPath $temp) { Remove-Item -LiteralPath $temp -Force }
    }
}
function Restore-Backup([string]$Path, [string]$Root) {
    $selected = $null
    if (Test-Path -LiteralPath $Root) {
        $folders = @(Get-ChildItem -LiteralPath $Root -Directory | Sort-Object Name -Descending)
        foreach ($folder in $folders) {
            $recordPath = Join-Path $folder.FullName 'backup.json'
            if (-not (Test-Path -LiteralPath $recordPath)) { continue }
            $record = Get-Content -LiteralPath $recordPath -Raw | ConvertFrom-Json
            if ($record.Format -eq 1 -and [string]::Equals($record.ExePath, $Path, [StringComparison]::OrdinalIgnoreCase)) {
                $candidate = Join-Path $folder.FullName 'Discord.exe'
                if ((Hash-File $candidate) -ne $record.Sha256) { throw 'Backup integrity check failed.' }
                $selected = $candidate
                break
            }
        }
    }
    if ($null -eq $selected) { Fail 'No backup found for this executable path.' '이 실행 파일 경로에 해당하는 백업이 없습니다.' }
    Assert-Closed $Path
    $current = Make-Backup $Path $Root
    try { Atomic-Install $selected $Path (Hash-File $selected) }
    catch {
        try { Atomic-Install $current $Path (Hash-File $current) }
        catch { Write-Warning ('Rollback failed. Restore manually from: ' + $current) }
        throw
    }
    Say ('Restored: ' + $selected) ('복원 완료: ' + $selected)
    Say ('Pre-restore backup: ' + $current) ('복원 직전 백업: ' + $current)
}
function Main {
    if ($env:OS -ne 'Windows_NT') { Fail 'Windows only. Use install.sh on macOS.' 'Windows 전용입니다. macOS에서는 install.sh를 사용하세요.' }
    if ($Check -and $Restore) { throw '-Check and -Restore cannot be combined.' }
    $target = Resolve-Target
    if ([IO.Path]::GetFileName($target) -ine 'Discord.exe') { throw 'Expected a Discord.exe target.' }
    Assert-PE $target
    if ([string]::IsNullOrWhiteSpace($BackupDir)) {
        $root = Join-Path $env:LOCALAPPDATA 'pheonix-unlocker\backups'
    } else { $root = [IO.Path]::GetFullPath($BackupDir) }
    Say 'pheonix unlocker | Windows x64 | experimental' 'pheonix unlocker | Windows x64 | 실험적 지원'
    Say ('Target: ' + $target) ('대상: ' + $target)
    if ($Restore) { Restore-Backup $target $root; return }
    $hash = Hash-File $target
    if ($hash -eq $PatchProfile.PatchedHash) { Say 'Already patched. No changes needed.' '이미 적용되어 있습니다. 변경하지 않았습니다.'; return }
    if ($hash -ne $PatchProfile.OriginalHash -or (Get-Item -LiteralPath $target).Length -ne $PatchProfile.Size) {
        Fail 'Unsupported executable. Only the exact supplied 0.1.0.2383 x64 build is supported. Nothing was changed.' '지원하지 않는 실행 파일입니다. 제공된 0.1.0.2383 x64 파일과 정확히 일치해야 합니다. 변경하지 않았습니다.'
    }
    Say ('Compatible: ' + $PatchProfile.Version) ('호환 버전: ' + $PatchProfile.Version)
    if ($Check) { return }
    Assert-Closed $target
    $backup = Make-Backup $target $root
    if ((Hash-File $target) -ne $PatchProfile.OriginalHash -or (Hash-File $backup) -ne $PatchProfile.OriginalHash) { throw 'The app changed during backup.' }
    $stage = Join-Path ([IO.Path]::GetDirectoryName($backup)) 'patched.tmp'
    try {
        Copy-Item -LiteralPath $backup -Destination $stage
        $stream = [IO.File]::Open($stage, [IO.FileMode]::Open, [IO.FileAccess]::ReadWrite, [IO.FileShare]::None)
        try {
            $stream.Position = $PatchProfile.Offset
            $original = New-Object byte[] 6
            if ($stream.Read($original, 0, 6) -ne 6 -or [BitConverter]::ToString($original) -ne [BitConverter]::ToString($PatchProfile.OriginalBytes)) { throw 'Unexpected original instructions.' }
            $stream.Position = $PatchProfile.Offset
            $stream.Write($PatchProfile.PatchBytes, 0, $PatchProfile.PatchBytes.Length)
            $stream.Flush($true)
        } finally { $stream.Dispose() }
        if ((Hash-File $stage) -ne $PatchProfile.PatchedHash) { throw 'Patched executable verification failed.' }
        if ((Hash-File $target) -ne $PatchProfile.OriginalHash) { throw 'The installed executable changed before installation.' }
        try { Atomic-Install $stage $target $PatchProfile.PatchedHash }
        catch {
            try { Atomic-Install $backup $target $PatchProfile.OriginalHash }
            catch { Write-Warning ('Rollback failed. Restore manually from: ' + $backup) }
            throw
        }
    } finally {
        if (Test-Path -LiteralPath $stage) { Remove-Item -LiteralPath $stage -Force }
    }
    Say 'Patch complete. Launch Discord Phoenix to test sign-in.' '패치 완료. Discord Phoenix를 실행해 로그인을 확인하세요.'
    Say ('Backup: ' + $backup) ('백업: ' + $backup)
}

Main
