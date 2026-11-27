$ErrorActionPreference = "Stop"

$env:Path = "$env:USERPROFILE\.cargo\bin;$env:Path"
$atelierDir = $PSScriptRoot
$desktopDir = [Environment]::GetFolderPath("Desktop")

if (-not (Get-Command cargo -ErrorAction SilentlyContinue)) {
    Write-Host "Cargo not found. Installing Rust via winget..." -ForegroundColor Yellow
    winget install Rustlang.Rustup --accept-package-agreements --accept-source-agreements
    $env:Path = "$env:USERPROFILE\.cargo\bin;$env:Path"
}

function Test-MsvcBuildTools {
    if (Get-Command link.exe -ErrorAction SilentlyContinue) { return $true }
    $vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
    if (Test-Path $vswhere) {
        $vsPath = & $vswhere -latest -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
        if ($vsPath) { return $true }
    }
    return $false
}

if (-not (Test-MsvcBuildTools)) {
    Write-Host "Installing Microsoft Visual C++ Build Tools (required once for Windows Rust linker)..." -ForegroundColor Yellow
    winget install Microsoft.VisualStudio.2022.BuildTools `
        --accept-package-agreements `
        --accept-source-agreements `
        --override "--wait --passive --add Microsoft.VisualStudio.Workload.VCTools --includeRecommended"
}

Set-Location $atelierDir
Write-Host "Building Atelier native desktop app (MSVC release)..." -ForegroundColor Cyan
cargo +stable-x86_64-pc-windows-msvc build --release
if ($LASTEXITCODE -ne 0) {
    throw "Cargo build failed with exit code $LASTEXITCODE"
}

& (Join-Path $atelierDir "create-desktop-shortcut.ps1")
$exePath = Join-Path $atelierDir "target\release\etsy-atelier.exe"
Start-Process -FilePath $exePath -WorkingDirectory $atelierDir
