@echo off
cd /d "%~dp0"
set "PYTHON=%LocalAppData%\Programs\Python\Launcher\py.exe"
if not exist "%PYTHON%" set "PYTHON=%LocalAppData%\Programs\Python\Python313\python.exe"
if not exist "%PYTHON%" set "PYTHON=py"
set "PYTHONW=%LocalAppData%\Programs\Python\Launcher\pyw.exe"
if not exist "%PYTHONW%" set "PYTHONW=%LocalAppData%\Programs\Python\Python313\pythonw.exe"
"%PYTHON%" -m pip install --user --disable-pip-version-check -q hidapi
if errorlevel 1 (
  echo Nao foi possivel instalar a dependencia hid. Verifique se o Python esta instalado.
  pause
  exit /b 1
)
start "" "%PYTHONW%" "%~dp0hs80_aviso.py"
