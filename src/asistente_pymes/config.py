"""Configuración por variables de entorno (prefijo ASISTENTE_)."""

from __future__ import annotations

from pydantic_settings import BaseSettings, SettingsConfigDict


class Ajustes(BaseSettings):
    """Ajustes de la aplicación, todos con valor por defecto seguro."""

    model_config = SettingsConfigDict(env_prefix="ASISTENTE_", env_file=".env")

    host: str = "127.0.0.1"
    puerto: int = 8000
    umbral_confianza: float = 0.15
    max_fragmentos: int = 3
    directorio_datos: str = "datos"
    directorio_corpus: str = "examples/corpus"
    cargar_corpus_ejemplo: bool = True
