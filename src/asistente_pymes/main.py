"""Punto de entrada: arranca la API con uvicorn."""

from __future__ import annotations

import uvicorn

from .api import crear_app
from .config import Ajustes


def main() -> None:
    """Arranca el servidor con los ajustes de entorno."""
    ajustes = Ajustes()
    app = crear_app(ajustes)
    uvicorn.run(app, host=ajustes.host, port=ajustes.puerto)


if __name__ == "__main__":
    main()
