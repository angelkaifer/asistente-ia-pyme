"""Canal de mensajería: lógica pura, sin FastAPI ni persistencia.

Un mensaje entrante genérico de un canal de mensajería (remitente, texto,
tipo) se clasifica en: menú numerado, traspaso a una persona, petición de
cita o reserva, mensaje de audio o imagen, o pregunta frecuente que se
responde con el RAG del servicio.

El audio y la imagen nunca se transcriben ni se interpretan aquí: quedan
pendientes de revisión humana, sin inventar contenido. El módulo no conoce
ningún canal concreto: el transporte (webhook) vive en ``api.py`` y el
caso de uso (responder con el RAG y registrar citas) en ``aplicacion.py``.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from datetime import datetime, timezone

from .busqueda import normalizar
from .dominio import Cita
from .validaciones import _is_str, validar_opcion, validar_texto

TIPOS_MENSAJE = ("texto", "audio", "imagen")

ACCIONES_MENSAJE = ("responder", "traspaso_humano", "cita_creada", "pendiente_revision")

TEXTO_MENU = (
    "Menú de la empresa:\n"
    "1. Horarios\n"
    "2. Tarifas\n"
    "3. Devoluciones\n"
    "4. Hablar con una persona\n"
    "Responde con el número de la opción que quieres."
)

TEXTO_TRASPASO = (
    "Te paso con una persona del equipo: te atenderá en cuanto esté disponible. "
    "Si prefieres, deja tu mensaje y te respondemos por este mismo canal."
)

TEXTO_PENDIENTE_AUDIO = (
    "He recibido tu mensaje de voz. No puedo transcribirlo automáticamente, "
    "así que lo revisará una persona del equipo y te responderá por este canal."
)

TEXTO_PENDIENTE_IMAGEN = (
    "He recibido tu imagen. No puedo interpretarla automáticamente, "
    "así que la revisará una persona del equipo y te responderá por este canal."
)

TEXTO_OPCION_NO_VALIDA = (
    "No he entendido esa opción. Responde con un número del 1 al 4, o escribe "
    "«menú» para ver el menú de nuevo."
)

OFRECIMIENTO_TRASPASO = (
    "Si quieres, puedo pasarte con una persona del equipo: escribe «hablar con una persona»."
)

# Pregunta del corpus que responde cada opción del menú. La opción 2 usa la
# pregunta de tarifas que el corpus responde (envíos); el resto de precios
# está en el mismo documento y se cita como fuente.
PREGUNTAS_MENU = {
    "1": "¿Cuál es el horario entre semana?",
    "2": "¿Cuánto cuesta el envío a domicilio?",
    "3": "¿Cuál es el plazo de devolución?",
}

_PALABRAS_TRASPASO = ("persona", "humano", "agente")
_PALABRAS_CITA = ("cita", "reserva", "reservar")
_DIAS_SEMANA = ("lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo")
_FECHA_NUMERICA = re.compile(r"\b\d{1,2}/\d{1,2}(/\d{2,4})?\b")


def _contiene_palabra(texto_normalizado: str, palabras: tuple[str, ...]) -> bool:
    """True si alguna palabra aparece como palabra completa en el texto."""
    return any(re.search(rf"\b{re.escape(p)}\b", texto_normalizado) for p in palabras)


def detectar_traspaso(texto: str) -> bool:
    """True si el mensaje pide hablar con una persona («persona», «humano», «agente»)."""
    return _contiene_palabra(normalizar(_is_str(texto, "texto")), _PALABRAS_TRASPASO)


def detectar_cita(texto: str) -> bool:
    """True si el mensaje pide una cita o una reserva."""
    return _contiene_palabra(normalizar(_is_str(texto, "texto")), _PALABRAS_CITA)


def es_peticion_menu(texto: str) -> bool:
    """True si el mensaje pide ver el menú («menú», «opciones»)."""
    return normalizar(_is_str(texto, "texto")).strip() in ("menu", "opciones")


def extraer_fecha(texto: str) -> str:
    """Fecha mencionada en el mensaje (día de la semana, «hoy», «mañana» o dd/mm).

    Devuelve la fecha tal como la escribió el remitente, sin interpretarla
    como fecha de calendario: «a convenir» si no menciona ninguna.
    """
    normalizado = normalizar(_is_str(texto, "texto"))
    coincidencia = _FECHA_NUMERICA.search(normalizado)
    if coincidencia:
        return coincidencia.group(0)
    for palabra in ("pasado mañana", "mañana", "hoy", *_DIAS_SEMANA):
        if re.search(rf"\b{re.escape(palabra)}\b", normalizado):
            return palabra
    return "a convenir"


def extraer_asunto(texto: str) -> str:
    """Asunto de la cita: el texto del mensaje, sin espacios sobrantes (máx. 120)."""
    asunto = _is_str(texto, "texto")
    return asunto if len(asunto) <= 120 else asunto[:117] + "..."


@dataclass(frozen=True)
class MensajeEntrante:
    """Mensaje entrante de un canal de mensajería, ya validado.

    El texto es obligatorio para mensajes de texto; para audio e imagen
    puede venir vacío, porque no se transcribe ni se interpreta su contenido.
    """

    remitente: str
    texto: str = ""
    tipo: str = "texto"

    def __post_init__(self) -> None:
        object.__setattr__(self, "remitente", validar_texto(self.remitente, "remitente"))
        object.__setattr__(self, "tipo", validar_opcion(self.tipo, "tipo", TIPOS_MENSAJE))
        if self.tipo == "texto":
            object.__setattr__(self, "texto", validar_texto(self.texto, "texto"))
        elif not isinstance(self.texto, str):
            raise TypeError(f"texto debe ser una cadena, no {type(self.texto).__name__}")
        else:
            object.__setattr__(self, "texto", self.texto.strip())

    @classmethod
    def desde_diccionario(cls, datos: dict) -> MensajeEntrante:
        """Construye el mensaje desde el cuerpo genérico de un webhook.

        Acepta las claves ``remitente``, ``texto`` y ``tipo``; ``texto`` y
        ``tipo`` son opcionales (por defecto ``""`` y ``"texto"``).
        """
        if not isinstance(datos, dict):
            raise TypeError(f"mensaje debe ser un diccionario, no {type(datos).__name__}")
        if "remitente" not in datos:
            raise ValueError("mensaje debe incluir 'remitente'")
        return cls(
            remitente=datos["remitente"],
            texto=datos.get("texto", "") or "",
            tipo=datos.get("tipo", "texto") or "texto",
        )


@dataclass(frozen=True)
class CitaRegistrada:
    """Cita o reserva registrada por el asistente, en memoria.

    ``fecha`` es la fecha tal como la escribió el remitente (o «a convenir»);
    ``creada_en`` es el instante de registro, en UTC.
    """

    fecha: str
    asunto: str
    remitente: str
    creada_en: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def __post_init__(self) -> None:
        object.__setattr__(self, "fecha", validar_texto(self.fecha, "fecha"))
        object.__setattr__(self, "asunto", validar_texto(self.asunto, "asunto"))
        object.__setattr__(self, "remitente", validar_texto(self.remitente, "remitente"))

    def a_diccionario(self) -> dict:
        """Representación serializable para la API."""
        return {
            "fecha": self.fecha,
            "asunto": self.asunto,
            "remitente": self.remitente,
            "creada_en": self.creada_en.isoformat(),
        }


@dataclass(frozen=True)
class RespuestaMensaje:
    """Respuesta del asistente a un mensaje entrante, con su acción.

    La acción indica qué debe hacer el transporte con la respuesta:
    ``responder`` (enviar el texto), ``traspaso_humano`` (derivar a una
    persona), ``cita_creada`` (confirmar la cita registrada en ``cita``)
    o ``pendiente_revision`` (audio o imagen a la espera de una persona).
    """

    texto: str
    accion: str
    citas: tuple[Cita, ...] = ()
    cita: CitaRegistrada | None = None

    def __post_init__(self) -> None:
        object.__setattr__(self, "texto", validar_texto(self.texto, "texto"))
        object.__setattr__(self, "accion", validar_opcion(self.accion, "accion", ACCIONES_MENSAJE))

    def a_diccionario(self) -> dict:
        """Representación serializable para la API."""
        return {
            "respuesta": self.texto,
            "accion": self.accion,
            "citas": [
                {"documento": c.documento, "seccion": c.seccion, "fragmento": c.fragmento}
                for c in self.citas
            ],
            "cita": self.cita.a_diccionario() if self.cita is not None else None,
        }


class MaquinaMenu:
    """Máquina de estados del menú numerado, por remitente.

    Estados: sin menú (el remitente aún no lo ha pedido) y esperando una
    opción del 1 al 4. Pedir el menú pone al remitente en espera; una
    opción válida lo saca de la espera. Un número del 1 al 4 también se
    acepta sin haber pedido el menú antes, porque es la forma habitual de
    responder en un canal de mensajería.
    """

    def __init__(self) -> None:
        self._esperando: set[str] = set()

    def mostrar(self, remitente: str) -> str:
        """Pone al remitente en espera de opción y devuelve el texto del menú."""
        self._esperando.add(validar_texto(remitente, "remitente"))
        return TEXTO_MENU

    def esperando_opcion(self, remitente: str) -> bool:
        """True si el remitente tiene el menú abierto y aún no ha elegido."""
        return validar_texto(remitente, "remitente") in self._esperando

    def resolver(self, remitente: str, texto: str) -> str | None:
        """Opción elegida (``"1"``-``"4"``) o None si el texto no es una opción.

        Una opción válida saca al remitente de la espera; cualquier otro
        texto lo deja esperando, para que pueda corregir el número.
        """
        remitente = validar_texto(remitente, "remitente")
        opcion = _is_str(texto, "texto").strip()
        if opcion in PREGUNTAS_MENU or opcion == "4":
            self._esperando.discard(remitente)
            return opcion
        return None

    def cancelar(self, remitente: str) -> None:
        """Saca al remitente de la espera (p. ej. al pedir hablar con una persona)."""
        self._esperando.discard(validar_texto(remitente, "remitente"))
