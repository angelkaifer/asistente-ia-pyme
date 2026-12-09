"""Tests del canal de mensajería: menú, FAQ, traspaso, citas y multimedia."""

from __future__ import annotations

import pytest
from fastapi.testclient import TestClient

from asistente_pymes.aplicacion import ServicioAsistente
from asistente_pymes.mensajeria import MensajeEntrante


def test_pedir_menu_muestra_las_cuatro_opciones(servicio: ServicioAsistente):
    respuesta = servicio.responder_mensaje(
        {"remitente": "cliente-1", "texto": "menú", "tipo": "texto"}
    )
    assert respuesta.accion == "responder"
    assert "1. Horarios" in respuesta.texto
    assert "2. Tarifas" in respuesta.texto
    assert "3. Devoluciones" in respuesta.texto
    assert "4. Hablar con una persona" in respuesta.texto


def test_menu_opcion_1_responde_horarios_con_cita(servicio: ServicioAsistente):
    servicio.responder_mensaje({"remitente": "cliente-1", "texto": "menú"})
    respuesta = servicio.responder_mensaje({"remitente": "cliente-1", "texto": "1"})
    assert respuesta.accion == "responder"
    assert "8:30" in respuesta.texto
    assert respuesta.citas
    assert respuesta.citas[0].documento == "horarios.md"


def test_menu_opcion_2_responde_tarifas_con_cita(servicio: ServicioAsistente):
    respuesta = servicio.responder_mensaje({"remitente": "cliente-1", "texto": "2"})
    assert respuesta.accion == "responder"
    assert "4,95" in respuesta.texto
    assert any(c.documento == "tarifas.md" for c in respuesta.citas)


def test_menu_opcion_3_responde_devoluciones_con_cita(servicio: ServicioAsistente):
    servicio.responder_mensaje({"remitente": "cliente-1", "texto": "menú"})
    respuesta = servicio.responder_mensaje({"remitente": "cliente-1", "texto": "3"})
    assert respuesta.accion == "responder"
    assert "30 días" in respuesta.texto
    assert any(c.documento == "devoluciones.md" for c in respuesta.citas)


def test_menu_opcion_4_deriva_a_una_persona(servicio: ServicioAsistente):
    servicio.responder_mensaje({"remitente": "cliente-1", "texto": "menú"})
    respuesta = servicio.responder_mensaje({"remitente": "cliente-1", "texto": "4"})
    assert respuesta.accion == "traspaso_humano"
    assert "persona" in respuesta.texto


def test_opcion_no_valida_con_menu_abierto_repite_el_menu(servicio: ServicioAsistente):
    servicio.responder_mensaje({"remitente": "cliente-1", "texto": "menú"})
    respuesta = servicio.responder_mensaje({"remitente": "cliente-1", "texto": "9"})
    assert respuesta.accion == "responder"
    assert "No he entendido" in respuesta.texto
    assert "1. Horarios" in respuesta.texto


def test_pregunta_faq_responde_con_citas(servicio: ServicioAsistente):
    respuesta = servicio.responder_mensaje(
        {"remitente": "cliente-1", "texto": "¿Cuánto cuesta el envío a domicilio?"}
    )
    assert respuesta.accion == "responder"
    assert "4,95" in respuesta.texto
    assert respuesta.citas
    assert respuesta.citas[0].documento == "tarifas.md"


def test_pedir_hablar_con_una_persona_deriva(servicio: ServicioAsistente):
    for texto in ("Quiero hablar con una persona", "¿Hay algún humano?", "Pásame con un agente"):
        respuesta = servicio.responder_mensaje({"remitente": "cliente-1", "texto": texto})
        assert respuesta.accion == "traspaso_humano", texto


def test_pedir_cita_la_registra_y_la_devuelve(servicio: ServicioAsistente):
    respuesta = servicio.responder_mensaje(
        {"remitente": "cliente-1", "texto": "Quiero pedir una cita para el lunes"}
    )
    assert respuesta.accion == "cita_creada"
    assert respuesta.cita is not None
    assert respuesta.cita.fecha == "lunes"
    assert "cita" in respuesta.cita.asunto.lower()
    assert respuesta.cita.remitente == "cliente-1"
    citas = servicio.listar_citas()
    assert len(citas) == 1
    assert citas[0] == respuesta.cita


def test_cita_sin_fecha_queda_a_convenir(servicio: ServicioAsistente):
    respuesta = servicio.responder_mensaje(
        {"remitente": "cliente-1", "texto": "Quiero reservar una cita"}
    )
    assert respuesta.accion == "cita_creada"
    assert respuesta.cita is not None
    assert respuesta.cita.fecha == "a convenir"


def test_audio_queda_pendiente_de_revision_sin_transcribir(servicio: ServicioAsistente):
    respuesta = servicio.responder_mensaje({"remitente": "cliente-1", "texto": "", "tipo": "audio"})
    assert respuesta.accion == "pendiente_revision"
    assert "revisará una persona" in respuesta.texto


def test_imagen_queda_pendiente_de_revision_sin_interpretar(servicio: ServicioAsistente):
    respuesta = servicio.responder_mensaje(MensajeEntrante(remitente="cliente-1", tipo="imagen"))
    assert respuesta.accion == "pendiente_revision"
    assert "revisará una persona" in respuesta.texto


def test_pregunta_sin_respuesta_dice_que_no_lo_sabe_y_ofrece_traspaso(
    servicio: ServicioAsistente,
):
    respuesta = servicio.responder_mensaje(
        {"remitente": "cliente-1", "texto": "¿Cuál es la capital de Francia?"}
    )
    assert respuesta.accion == "responder"
    assert "No lo sé" in respuesta.texto
    assert "persona" in respuesta.texto
    assert respuesta.citas == ()


def test_mensaje_sin_remitente_es_error(servicio: ServicioAsistente):
    with pytest.raises(ValueError, match="remitente"):
        servicio.responder_mensaje({"texto": "Hola"})


def test_tipo_no_admitido_es_error(servicio: ServicioAsistente):
    with pytest.raises(ValueError, match="tipo"):
        servicio.responder_mensaje({"remitente": "cliente-1", "texto": "Hola", "tipo": "vídeo"})


def test_webhook_recibe_mensaje_y_lista_citas(cliente: TestClient):
    respuesta = cliente.post(
        "/mensajeria/webhook",
        json={"remitente": "cliente-9", "texto": "Quiero pedir una cita para el lunes"},
    )
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["accion"] == "cita_creada"
    assert datos["cita"]["fecha"] == "lunes"
    assert datos["cita"]["remitente"] == "cliente-9"

    citas = cliente.get("/mensajeria/citas")
    assert citas.status_code == 200
    assert len(citas.json()) == 1
    assert citas.json()[0]["asunto"]


def test_webhook_con_texto_vacio_es_400(cliente: TestClient):
    respuesta = cliente.post("/mensajeria/webhook", json={"remitente": "cliente-9", "texto": "   "})
    assert respuesta.status_code == 400


def test_webhook_audio_devuelve_pendiente_revision(cliente: TestClient):
    respuesta = cliente.post(
        "/mensajeria/webhook",
        json={"remitente": "cliente-9", "texto": "", "tipo": "audio"},
    )
    assert respuesta.status_code == 200
    assert respuesta.json()["accion"] == "pendiente_revision"
