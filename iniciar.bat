@echo off
REM Arranca el asistente en http://127.0.0.1:8104/ (doble clic).
setlocal
cd /d %~dp0

where python >nul 2>nul
if %errorlevel% neq 0 (
  set "PY=py"
) else (
  set "PY=python"
)

if not exist .venv (
  echo Creando entorno virtual...
  %PY% -m venv .venv
  if %errorlevel% neq 0 (
    echo No se pudo crear el entorno virtual con %PY%.
    pause
    exit /b 1
  )
)

call .venv\Scripts\activate.bat

if not exist .env copy .env.example .env >nul

echo Instalando dependencias...
python -m pip install -e ".[dev]"
if %errorlevel% neq 0 (
  echo La instalacion fallo. Revisa el mensaje anterior.
  pause
  exit /b 1
)

set ASISTENTE_PUERTO=8104
echo.
echo Abriendo el navegador en http://127.0.0.1:8104/ ...
start "" cmd /c "timeout /t 4 /nobreak >nul & start http://127.0.0.1:8104/"
echo Servidor en marcha en http://127.0.0.1:8104/ (Ctrl+C para pararlo).
python -m uvicorn asistente_pymes.api:app --host 127.0.0.1 --port 8104
