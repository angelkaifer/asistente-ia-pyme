"""Puertos: contratos que la infraestructura implementa y el dominio usa.

El puerto LLM es opcional y hoy no tiene implementación: el asistente
responde de forma extractiva a partir de los fragmentos recuperados.
Conectar un LLM externo después solo exige implementar este protocolo
y pasarlo al servicio; el dominio y los casos de uso no cambian.
"""

from __future__ import annotations

from typing import Protocol

from .dominio import Fragmento


class PuertoLLM(Protocol):
    """Contrato para un generador de respuestas basado en un modelo de lenguaje.

    La implementación recibe la pregunta y los fragmentos recuperados y
    debe devolver una respuesta redactada que use SOLO esa información.
    """

    def generar(self, pregunta: str, fragmentos: list[Fragmento]) -> str:
        """Genera una respuesta a partir de la pregunta y los fragmentos dados."""
        ...


class PuertoRepositorioConversaciones(Protocol):
    """Contrato de persistencia del historial de conversaciones."""

    def guardar(self, conversacion_id: str, datos: dict) -> None:
        """Guarda o actualiza una conversación serializada."""
        ...

    def listar(self) -> list[dict]:
        """Devuelve todas las conversaciones guardadas."""
        ...

    def obtener(self, conversacion_id: str) -> dict | None:
        """Devuelve una conversación por id, o None si no existe."""
        ...
