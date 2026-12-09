"""Tests de evaluación y de persistencia JSON de conversaciones."""

from __future__ import annotations

from pathlib import Path

from asistente_pymes.aplicacion import ServicioAsistente
from asistente_pymes.dominio import Conversacion
from asistente_pymes.evaluacion import PREGUNTAS_EVALUACION, evaluar
from asistente_pymes.persistencia import RepositorioConversacionesJSON


def test_evaluacion_cubre_todos_los_temas(servicio: ServicioAsistente):
    informe = evaluar(servicio)
    assert informe["total"] == len(PREGUNTAS_EVALUACION) == 8
    assert informe["superadas"] >= 6
    assert informe["puntuacion"] >= 75.0


def test_evaluacion_detecta_la_pregunta_fuera_de_corpus(servicio: ServicioAsistente):
    informe = evaluar(servicio)
    fuera = [r for r in informe["resultados"] if r["tema"] == "fuera de corpus"]
    assert len(fuera) == 1
    assert fuera[0]["superada"] is True


def test_repositorio_guarda_y_recupera_conversaciones(tmp_path: Path):
    repositorio = RepositorioConversacionesJSON(tmp_path)
    conversacion = Conversacion()
    repositorio.guardar(conversacion.id, conversacion.a_diccionario())
    assert repositorio.obtener(conversacion.id)["id"] == conversacion.id
    assert len(repositorio.listar()) == 1
    assert repositorio.obtener("inexistente") is None


def test_servicio_persiste_la_conversacion_al_responder(tmp_path: Path):
    repositorio = RepositorioConversacionesJSON(tmp_path)
    servicio = ServicioAsistente(repositorio=repositorio)
    servicio.indexar_documento("a.md", "# Tema\nEl dato es 42.")
    conversacion = servicio.nueva_conversacion()
    servicio.responder("¿Cuál es el dato?", conversacion)
    guardada = repositorio.obtener(conversacion.id)
    assert guardada is not None
    assert len(guardada["mensajes"]) == 1
    assert "42" in guardada["mensajes"][0]["respuesta"]
