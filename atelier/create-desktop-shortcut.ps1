$ErrorActionPreference = "Stop"

$atelierDir = $PSScriptRoot
$desktopDir = [Environment]::GetFolderPath("Desktop")

$pyw = $null
foreach ($candidate in @(
    "$env:LOCALAPPDATA\Programs\Python\Python313\pythonw.exe",
    "$env:LOCALAPPDATA\Programs\Python\Python312\pythonw.exe"
)) {
    if (Test-Path $candidate) { $pyw = $candidate; break }
}
if (-not $pyw) {
    $cmd = Get-Command pythonw.exe -ErrorAction SilentlyContinue
    if ($cmd) { $pyw = $cmd.Source }
}

$rustExe = Join-Path $atelierDir "target\release\etsy-atelier.exe"
$iconPath = Join-Path $atelierDir "assets\atelier.ico"
$shortcutPath = Join-Path $desktopDir "Atelier.lnk"

$wsh = New-Object -ComObject WScript.Shell
$shortcut = $wsh.CreateShortcut($shortcutPath)
if (Test-Path $rustExe) {
    $shortcut.TargetPath = $rustExe
    $shortcut.Arguments = ""
} elseif ($pyw) {
    $shortcut.TargetPath = $pyw
    $shortcut.Arguments = "`"$atelierDir\desktop_runtime.py`""
} else {
    $shortcut.TargetPath = Join-Path $atelierDir "launch-atelier.cmd"
    $shortcut.Arguments = ""
}
$shortcut.WorkingDirectory = $atelierDir
$shortcut.Description = "Atelier - Etsy Digital Press"
if (Test-Path $iconPath) {
    $shortcut.IconLocation = "$iconPath,0"
}
$shortcut.Save()

$oldCmd = Join-Path $desktopDir "Atelier.cmd"
if (Test-Path $oldCmd) {
    Remove-Item $oldCmd -Force -ErrorAction SilentlyContinue
}
Write-Host "Created Desktop shortcut: $shortcutPath" -ForegroundColor Green
