"""Asistente de IA para pyme: RAG local sobre los documentos de la empresa."""

from .aplicacion import ServicioAsistente
from .dominio import Conversacion, Documento, Fragmento, Respuesta

__all__ = ["ServicioAsistente", "Documento", "Fragmento", "Respuesta", "Conversacion"]
__version__ = "1.0.0"
