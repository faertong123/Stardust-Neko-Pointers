@echo off
setlocal
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0Install-Cursors.ps1" -RootDir "%~dp0themes\60fps" -Action Menu
