"""Tests de respuesta: citas, desconocimiento y registro de conversaciones."""

from __future__ import annotations

from asistente_pymes.aplicacion import ServicioAsistente
from asistente_pymes.dominio import Conversacion


def test_respuesta_incluye_cita_con_documento_y_seccion(servicio: ServicioAsistente):
    respuesta = servicio.responder("¿Cuánto cuesta el envío a domicilio?")
    assert respuesta.sabe
    assert respuesta.citas
    documentos = {c.documento for c in respuesta.citas}
    assert "tarifas.md" in documentos
    assert any("Envíos" in c.seccion for c in respuesta.citas)
    assert "tarifas.md" in respuesta.citas[0].referencia()


def test_pregunta_fuera_de_corpus_dice_que_no_lo_sabe(servicio: ServicioAsistente):
    respuesta = servicio.responder("¿Cuál es la capital de Francia?")
    assert not respuesta.sabe
    assert respuesta.citas == ()
    assert "No lo sé" in respuesta.texto
    assert respuesta.confianza == 0.0


def test_sin_documentos_avisa_de_que_hay_que_subirlos(servicio_vacio: ServicioAsistente):
    respuesta = servicio_vacio.responder("¿Cuál es el horario?")
    assert not respuesta.sabe
    assert "no hay documentos" in respuesta.texto


def test_pregunta_vacia_es_error(servicio: ServicioAsistente):
    import pytest

    with pytest.raises(ValueError, match="no puede estar vacío"):
        servicio.responder("   ")


def test_responder_registra_el_intercambio_en_la_conversacion(servicio: ServicioAsistente):
    conversacion = Conversacion()
    servicio.responder("¿Abrís los sábados?", conversacion)
    assert len(conversacion.mensajes) == 1
    assert conversacion.mensajes[0].pregunta == "¿Abrís los sábados?"
    assert "9:00" in conversacion.mensajes[0].respuesta.texto


def test_confianza_entre_cero_y_uno(servicio: ServicioAsistente):
    respuesta = servicio.responder("¿Hacéis cortes de madera a medida?")
    assert 0.0 <= respuesta.confianza <= 1.0
    assert respuesta.confianza > 0
