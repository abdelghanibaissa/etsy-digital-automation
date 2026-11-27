@echo off
setlocal
set "ATELIER_DIR=%~dp0"
if "%ATELIER_DIR:~-1%"=="\" set "ATELIER_DIR=%ATELIER_DIR:~0,-1%"
set "ATELIER_EXE=%ATELIER_DIR%\target\release\etsy-atelier.exe"

REM 1. If the compiled Rust native binary exists, launch it directly.
if exist "%ATELIER_EXE%" (
    start "" /D "%ATELIER_DIR%" "%ATELIER_EXE%"
    exit /b 0
)

REM 2. Launch via signed Windows pythonw.exe + Edge App Window (works with Smart App Control ON).
set "PYW="
if exist "%LOCALAPPDATA%\Programs\Python\Python313\pythonw.exe" set "PYW=%LOCALAPPDATA%\Programs\Python\Python313\pythonw.exe"
if not defined PYW if exist "%LOCALAPPDATA%\Programs\Python\Python312\pythonw.exe" set "PYW=%LOCALAPPDATA%\Programs\Python\Python312\pythonw.exe"
if not defined PYW for %%I in (pythonw.exe) do set "PYW=%%~$PATH:I"

if defined PYW (
    start "" /D "%ATELIER_DIR%" "%PYW%" "%ATELIER_DIR%\desktop_runtime.py"
    exit /b 0
)

python "%ATELIER_DIR%\desktop_runtime.py"
exit /b 0
