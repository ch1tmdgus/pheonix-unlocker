# Syntax check everywhere; optional file-operation integration test with a supplied fixture.
# On non-Windows hosts the integration test mocks only Windows process enumeration.
param([string]$FixturePath)
$ErrorActionPreference = 'Stop'
$scriptPath = Join-Path (Split-Path $PSScriptRoot -Parent) 'install.ps1'
$tokens = $null
$parseErrors = $null
$null = [System.Management.Automation.Language.Parser]::ParseFile($scriptPath, [ref]$tokens, [ref]$parseErrors)
if ($parseErrors.Count -gt 0) { throw ($parseErrors | Out-String) }
# Invoke-RestMethod can preserve the BOM as U+FEFF in a returned string.
$remoteText = [Text.Encoding]::UTF8.GetString([IO.File]::ReadAllBytes($scriptPath))
$null = [scriptblock]::Create($remoteText.TrimStart([char]0xFEFF))
Write-Host 'Remote text / BOM regression check passed.'
Write-Host 'PowerShell syntax passed.'
if ([string]::IsNullOrWhiteSpace($FixturePath)) { return }
$sourceFile = (Get-Item -LiteralPath $FixturePath).FullName
$testRoot = Join-Path ([IO.Path]::GetTempPath()) ('pheonix-test-' + [Guid]::NewGuid().ToString('N'))
$null = New-Item -ItemType Directory -Path $testRoot
$testFile = Join-Path $testRoot 'Discord.exe'
$testBackups = Join-Path $testRoot 'backups'
Copy-Item -LiteralPath $sourceFile -Destination $testFile
$previousOS = $env:OS
try {
    $source = Get-Content -LiteralPath $scriptPath -Raw
    $source = [regex]::Replace($source, '(?m)^Main\s*\z', '')
    $env:OS = 'Windows_NT'
    . ([scriptblock]::Create($source)) -ExePath $testFile -BackupDir $testBackups
    # Never inspect or stop real processes in this fixture test.
    function Get-CimInstance { param($ClassName, $Filter) return @() }
    $before = Hash-File $testFile
    if ($before -ne $PatchProfile.OriginalHash) { throw 'The supplied fixture does not match the supported profile.' }
    $Check = $true
    Main
    if ((Hash-File $testFile) -ne $before) { throw 'Check mode modified the fixture.' }
    $Check = $false
    Main
    if ((Hash-File $testFile) -ne $PatchProfile.PatchedHash) { throw 'Patch hash mismatch.' }
    $firstBackupCount = @(Get-ChildItem -LiteralPath $testBackups -Directory).Count
    Main
    if (@(Get-ChildItem -LiteralPath $testBackups -Directory).Count -ne $firstBackupCount) { throw 'Already-patched mode created a new backup.' }
    $Restore = $true
    Main
    if ((Hash-File $testFile) -ne $before) { throw 'Restore hash mismatch.' }
    $Restore = $false
    # Inject a failure after replacement to exercise restoration of the original.
    $script:RealAtomic = ${function:Atomic-Install}
    $script:InjectedFailure = $false
    function Atomic-Install {
        param($Source, $Destination, $ExpectedHash)
        & $script:RealAtomic $Source $Destination $ExpectedHash
        if (-not $script:InjectedFailure) {
            $script:InjectedFailure = $true
            throw 'Injected post-install failure.'
        }
    }
    $failed = $false
    try { Main } catch { $failed = $true }
    if (-not $failed -or (Hash-File $testFile) -ne $before) { throw 'Rollback after installation failure failed.' }
    Set-Item -Path function:Atomic-Install -Value $script:RealAtomic
    function Get-CimInstance { param($ClassName, $Filter) return @([pscustomobject]@{ ExecutablePath = $testFile }) }
    $rejected = $false
    try { Main } catch { $rejected = $true }
    if (-not $rejected -or (Hash-File $testFile) -ne $before) { throw 'Running-app rejection failed.' }
    function Get-CimInstance { param($ClassName, $Filter) return @() }
    $stream = [IO.File]::Open($testFile, [IO.FileMode]::Open, [IO.FileAccess]::ReadWrite)
    try { $stream.Position = 400; $stream.WriteByte(0x42) } finally { $stream.Dispose() }
    $unknownHash = Hash-File $testFile
    $rejected = $false
    try { Main } catch { $rejected = $true }
    if (-not $rejected -or (Hash-File $testFile) -ne $unknownHash) { throw 'Unknown-build rejection failed.' }
    Write-Host 'Check, patch, idempotency, restore, failure rollback, running-app rejection and unknown-build rejection passed.'
    Write-Host 'This tests file operations only; it does not launch the Windows client or validate sign-in.'
} finally {
    $env:OS = $previousOS
    Remove-Item -LiteralPath $testRoot -Recurse -Force
}
