"""Tests de indexación: documentos, secciones y fragmentos."""

from __future__ import annotations

import pytest

from asistente_pymes.aplicacion import ServicioAsistente
from asistente_pymes.dominio import Documento

TEXTO = """# Horarios

De lunes a viernes de 8:30 a 19:00.
Los sábados de 9:00 a 13:00.

# Precios

El tornillo cuesta 0,15 euros.
"""


def test_indexar_documento_txt_guarda_nombre_y_fragmentos(servicio_vacio: ServicioAsistente):
    documento = servicio_vacio.indexar_documento("horarios.md", TEXTO)
    assert documento.nombre == "horarios.md"
    assert servicio_vacio.fragmentos_indexados == 3
    assert len(servicio_vacio.listar_documentos()) == 1


def test_indexar_rechaza_extension_no_admitida(servicio_vacio: ServicioAsistente):
    with pytest.raises(ValueError, match="Extensión no admitida"):
        servicio_vacio.indexar_documento("manual.pdf", "contenido")


def test_indexar_rechaza_contenido_vacio(servicio_vacio: ServicioAsistente):
    with pytest.raises(ValueError, match="no puede estar vacío"):
        servicio_vacio.indexar_documento("vacio.md", "   ")


def test_documento_separa_secciones_por_encabezado():
    documento = Documento(nombre="a.md", contenido=TEXTO)
    titulos = [titulo for titulo, _ in documento.secciones()]
    assert titulos == ["Horarios", "Precios"]


def test_documento_sin_encabezado_queda_en_seccion_general():
    documento = Documento(nombre="a.txt", contenido="Una línea.\nOtra línea.")
    assert documento.secciones()[0][0] == "General"
    assert len(documento.fragmentos()) == 2
