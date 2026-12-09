#!/bin/sh
# Arranca el asistente en http://127.0.0.1:8104/
set -e
cd "$(dirname "$0")"

if [ ! -d .venv ]; then
  echo "Creando entorno virtual..."
  python3 -m venv .venv
fi

# shellcheck disable=SC1091
. .venv/bin/activate

[ -f .env ] || cp .env.example .env

echo "Instalando dependencias..."
pip install -e ".[dev]"

export ASISTENTE_PUERTO=8104
echo "Servidor en marcha en http://127.0.0.1:8104/ (Ctrl+C para pararlo)."
( sleep 3; xdg-open http://127.0.0.1:8104/ 2>/dev/null || open http://127.0.0.1:8104/ 2>/dev/null || true ) &
exec python -m uvicorn asistente_pymes.api:app --host 127.0.0.1 --port 8104
