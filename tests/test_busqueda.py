"""Tests de búsqueda TF-IDF: relevancia, orden y casos límite."""

from __future__ import annotations

from asistente_pymes.aplicacion import ServicioAsistente
from asistente_pymes.busqueda import IndiceTFIDF, normalizar, tokenizar
from asistente_pymes.dominio import Fragmento


def test_busqueda_devuelve_el_fragmento_mas_relevante_primero(servicio: ServicioAsistente):
    respuesta = servicio.responder("¿Cuál es el horario entre semana?")
    assert respuesta.sabe
    assert "8:30" in respuesta.texto
    assert "19:00" in respuesta.texto


def test_busqueda_ignora_tildes_y_mayusculas(servicio: ServicioAsistente):
    respuesta = servicio.responder("¿CUANTO CUESTA EL TORNILLO?")
    assert respuesta.sabe
    assert "0,15" in respuesta.texto


def test_busqueda_usa_el_titulo_de_seccion_como_contexto(servicio: ServicioAsistente):
    respuesta = servicio.responder("¿Qué hay en la política de devoluciones?")
    assert respuesta.sabe
    assert "30 días" in respuesta.texto


def test_indice_vacio_no_devuelve_resultados():
    indice = IndiceTFIDF([])
    assert indice.buscar("horario") == []
    assert len(indice) == 0


def test_tokenizar_elimina_palabras_vacias_y_normaliza():
    assert tokenizar("¿Cuál es el horario?") == ["horario"]
    assert normalizar("Tornillería") == "tornilleria"


def test_busqueda_respeta_el_limite():
    fragmentos = [Fragmento(documento="a.md", seccion="S", texto="tornillo acero")]
    indice = IndiceTFIDF(fragmentos)
    assert len(indice.buscar("tornillo", limite=1)) == 1
