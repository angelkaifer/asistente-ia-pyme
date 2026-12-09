"""Tests de la API: salud, subida de documentos, chat y evaluación."""

from __future__ import annotations

from fastapi.testclient import TestClient


def test_salud_informa_documentos_y_fragmentos(cliente: TestClient):
    respuesta = cliente.get("/salud")
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["estado"] == "ok"
    assert datos["documentos"] == 4
    assert datos["fragmentos"] > 10


def test_pagina_principal_devuelve_el_chat(cliente: TestClient):
    respuesta = cliente.get("/")
    assert respuesta.status_code == 200
    assert "Asistente de la ferretería" in respuesta.text


def test_pagina_principal_incluye_evaluacion_mensajeria_y_subida(cliente: TestClient):
    """La web permite probar evaluación, mensajería y subida sin curl."""
    respuesta = cliente.get("/")
    assert respuesta.status_code == 200
    texto = respuesta.text
    assert "Evaluación" in texto
    assert "Ejecutar evaluación" in texto
    assert "Canal de mensajería" in texto
    assert "Ver menú" in texto
    assert "Pedir una cita" in texto
    assert "Ver citas registradas" in texto
    assert "Subir un documento" in texto
    assert "Estado del asistente" in texto
    assert "/evaluacion" in texto
    assert "/mensajeria/webhook" in texto
    assert "/mensajeria/citas" in texto


def test_rediseno_chat_preguntas_ejemplo_y_no_lo_se(cliente: TestClient):
    """Rediseño: el chat es el protagonista, con ejemplos y el «No lo sé» visible."""
    texto = cliente.get("/").text
    assert "Hola, soy el asistente de la ferretería" in texto  # mensaje de bienvenida
    assert "¿Cuál es el horario entre semana?" in texto  # pregunta de ejemplo
    assert "¿Cuánto cuesta el envío a domicilio?" in texto
    assert "No lo sé: eso no está en los documentos de la tienda" in texto
    assert 'id="chat"' in texto
    assert 'id="ejemplos"' in texto
    assert "El mostrador de la ferretería" in texto  # identidad documentada en el CSS


def test_pregunta_por_api_responde_con_citas(cliente: TestClient):
    respuesta = cliente.post("/preguntas", json={"pregunta": "¿Cuál es el horario entre semana?"})
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["sabe"] is True
    assert "8:30" in datos["respuesta"]
    assert datos["citas"]
    assert datos["citas"][0]["documento"] == "horarios.md"
    assert datos["conversacion_id"]


def test_pregunta_fuera_de_corpus_por_api_no_lo_sabe(cliente: TestClient):
    respuesta = cliente.post("/preguntas", json={"pregunta": "¿Quién ganó el mundial de 1982?"})
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["sabe"] is False
    assert datos["citas"] == []
    assert "No lo sé" in datos["respuesta"]


def test_subir_documento_txt_lo_indexa(cliente: TestClient):
    respuesta = cliente.post(
        "/documentos",
        files={"archivo": ("nuevo.md", "# Garantías\nLa garantía es de 2 años.", "text/markdown")},
    )
    assert respuesta.status_code == 201
    assert respuesta.json()["nombre"] == "nuevo.md"
    pregunta = cliente.post("/preguntas", json={"pregunta": "¿Cuánto dura la garantía?"})
    assert "2 años" in pregunta.json()["respuesta"]


def test_subir_documento_pdf_es_rechazado(cliente: TestClient):
    respuesta = cliente.post(
        "/documentos", files={"archivo": ("manual.pdf", b"%PDF", "application/pdf")}
    )
    assert respuesta.status_code == 400


def test_listar_documentos(cliente: TestClient):
    respuesta = cliente.get("/documentos")
    assert respuesta.status_code == 200
    nombres = {d["nombre"] for d in respuesta.json()}
    assert {"horarios.md", "tarifas.md", "devoluciones.md", "faq.txt"} <= nombres


def test_misma_conversacion_reutiliza_el_id(cliente: TestClient):
    primera = cliente.post("/preguntas", json={"pregunta": "¿Abrís los sábados?"})
    conversacion_id = primera.json()["conversacion_id"]
    segunda = cliente.post(
        "/preguntas",
        json={"pregunta": "¿Y los domingos?", "conversacion_id": conversacion_id},
    )
    assert segunda.json()["conversacion_id"] == conversacion_id


def test_conversacion_inexistente_devuelve_404(cliente: TestClient):
    respuesta = cliente.post("/preguntas", json={"pregunta": "Hola", "conversacion_id": "noexiste"})
    assert respuesta.status_code == 404


def test_evaluacion_por_api_supera_el_75_porciento(cliente: TestClient):
    respuesta = cliente.post("/evaluacion")
    assert respuesta.status_code == 200
    datos = respuesta.json()
    assert datos["total"] == 8
    assert datos["puntuacion"] >= 75.0, datos["resultados"]
