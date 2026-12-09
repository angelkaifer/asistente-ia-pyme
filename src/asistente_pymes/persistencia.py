"""Persistencia JSON del historial de conversaciones.

Un archivo JSON por conversación dentro de un directorio de datos.
Sin base de datos externa: suficiente para una pyme y fácil de migrar
después a Postgres implementando el puerto correspondiente.
"""

from __future__ import annotations

import json
from pathlib import Path


class RepositorioConversacionesJSON:
    """Guarda conversaciones como archivos JSON en un directorio."""

    def __init__(self, directorio: str | Path) -> None:
        self.directorio = Path(directorio)
        self.directorio.mkdir(parents=True, exist_ok=True)

    def _ruta(self, conversacion_id: str) -> Path:
        return self.directorio / f"{conversacion_id}.json"

    def guardar(self, conversacion_id: str, datos: dict) -> None:
        """Escribe la conversación (escritura atómica mediante archivo temporal)."""
        ruta = self._ruta(conversacion_id)
        temporal = ruta.with_suffix(".tmp")
        temporal.write_text(json.dumps(datos, ensure_ascii=False, indent=2), encoding="utf-8")
        temporal.replace(ruta)

    def listar(self) -> list[dict]:
        """Todas las conversaciones, ordenadas por fecha de creación."""
        conversaciones = [
            json.loads(ruta.read_text(encoding="utf-8"))
            for ruta in sorted(self.directorio.glob("*.json"))
        ]
        conversaciones.sort(key=lambda c: c.get("creada_en", ""))
        return conversaciones

    def obtener(self, conversacion_id: str) -> dict | None:
        """Una conversación por id, o None si no existe."""
        ruta = self._ruta(conversacion_id)
        if not ruta.exists():
            return None
        return json.loads(ruta.read_text(encoding="utf-8"))
