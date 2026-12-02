@echo off
cd /d "%~dp0"

echo === Passo 1: Build do executável ===
call build.bat

echo.
echo === Passo 2: Gerando instalador com Inno Setup ===
"C:\Program Files (x86)\Inno Setup 6\ISCC.exe" installer.iss

echo.
echo Setup gerado em installer_output\GeradorDeAgendas-Setup.exe
pause