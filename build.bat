@echo off
cd /d "%~dp0"

echo Iniciando build...
python -m PyInstaller --onefile --windowed --exclude-module matplotlib --exclude-module PyMuPDF gui.py

if exist dist (
    if not exist dist\config mkdir dist\config
    xcopy /E /I /Y config dist\config

    if not exist dist\templates mkdir dist\templates
    xcopy /E /I /Y templates dist\templates

    if not exist dist\output mkdir dist\output
)

echo.
echo Build concluído! O executável está em dist\gui.exe
pause