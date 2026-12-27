@echo off
setlocal
cd /d "%~dp0"
set "PYTHON=%LocalAppData%\Programs\Python\Launcher\py.exe"
if not exist "%PYTHON%" set "PYTHON=py"

"%PYTHON%" -m pip install --disable-pip-version-check -r requirements.txt pyinstaller
if errorlevel 1 exit /b 1

"%PYTHON%" -m PyInstaller --clean --noconfirm --windowed --onedir --name MonitorBateriaFones --icon icone_fones.ico --add-data "icone_fones.ico;." --add-data "alerta_bateria.wav;." --collect-all bleak monitor_bateria_fones.py
if errorlevel 1 exit /b 1

copy /Y README_INSTALACAO.txt dist\MonitorBateriaFones\README_INSTALACAO.txt >nul
echo Aplicativo criado em dist\MonitorBateriaFones
