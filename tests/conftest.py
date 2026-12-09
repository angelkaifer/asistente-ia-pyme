"""Fixtures compartidas: servicio con el corpus de ejemplo y cliente de la API."""

from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from asistente_pymes.api import crear_app
from asistente_pymes.aplicacion import ServicioAsistente
from asistente_pymes.config import Ajustes

CORPUS = Path(__file__).parent.parent / "examples" / "corpus"


@pytest.fixture()
def servicio() -> ServicioAsistente:
    """Servicio con los cuatro documentos del corpus ficticio indexados."""
    servicio = ServicioAsistente()
    for ruta in sorted(CORPUS.glob("*")):
        servicio.indexar_documento(ruta.name, ruta.read_text(encoding="utf-8"))
    return servicio


@pytest.fixture()
def servicio_vacio() -> ServicioAsistente:
    """Servicio sin ningún documento indexado."""
    return ServicioAsistente()


@pytest.fixture()
def cliente(servicio: ServicioAsistente, tmp_path: Path) -> TestClient:
    """Cliente de pruebas sobre la API con el corpus cargado."""
    ajustes = Ajustes(directorio_datos=str(tmp_path), cargar_corpus_ejemplo=False)
    return TestClient(crear_app(ajustes, servicio))
