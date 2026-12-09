"""Dominio puro del asistente: documentos, fragmentos, citas y conversaciones.

Sin imports de FastAPI, de persistencia ni de ninguna librería externa.
El dominio no sabe cómo se guarda ni cómo se sirve: solo modela las reglas.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone
from uuid import uuid4

from .validaciones import _is_str, validar_rango, validar_texto


@dataclass(frozen=True)
class Cita:
    """Referencia a la fuente de un fragmento usado en una respuesta."""

    documento: str
    seccion: str
    fragmento: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "documento", validar_texto(self.documento, "documento"))
        object.__setattr__(self, "seccion", validar_texto(self.seccion, "seccion"))
        object.__setattr__(self, "fragmento", validar_texto(self.fragmento, "fragmento"))

    def referencia(self) -> str:
        """Referencia legible, p. ej. ``tarifas.md — Precios de tornillería``."""
        return f"{self.documento} — {self.seccion}"


@dataclass(frozen=True)
class Fragmento:
    """Unidad mínima de búsqueda: un párrafo de un documento, con su sección."""

    documento: str
    seccion: str
    texto: str

    def __post_init__(self) -> None:
        object.__setattr__(self, "documento", validar_texto(self.documento, "documento"))
        object.__setattr__(self, "seccion", validar_texto(self.seccion, "seccion"))
        object.__setattr__(self, "texto", validar_texto(self.texto, "texto"))

    def cita(self) -> Cita:
        """Cita que identifica el origen exacto de este fragmento."""
        return Cita(documento=self.documento, seccion=self.seccion, fragmento=self.texto)


@dataclass
class Documento:
    """Documento de la empresa subido al asistente (manual, tarifa, FAQ...)."""

    nombre: str
    contenido: str
    id: str = field(default_factory=lambda: uuid4().hex[:12])
    creado_en: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def __post_init__(self) -> None:
        self.nombre = validar_texto(self.nombre, "nombre")
        self.contenido = _is_str(self.contenido, "contenido")

    def secciones(self) -> list[tuple[str, str]]:
        """Divide el contenido en secciones por encabezados Markdown o líneas en mayúsculas.

        Devuelve una lista de pares (título de sección, texto de la sección).
        El contenido sin encabezado queda en la sección «General».
        """
        secciones: list[tuple[str, list[str]]] = [("General", [])]
        for linea in self.contenido.splitlines():
            linea = linea.strip()
            if not linea:
                continue
            if linea.startswith("#"):
                titulo = linea.lstrip("#").strip()
                if titulo:
                    secciones.append((titulo, []))
                    continue
            secciones[-1][1].append(linea)
        return [(titulo, "\n".join(lineas)) for titulo, lineas in secciones if lineas]

    def fragmentos(self) -> list[Fragmento]:
        """Divide el documento en fragmentos (un párrafo por fragmento)."""
        resultado: list[Fragmento] = []
        for titulo, texto in self.secciones():
            for parrafo in texto.split("\n"):
                parrafo = parrafo.strip()
                if parrafo:
                    resultado.append(
                        Fragmento(documento=self.nombre, seccion=titulo, texto=parrafo)
                    )
        return resultado


@dataclass(frozen=True)
class Respuesta:
    """Respuesta del asistente a una pregunta, con sus citas y su confianza."""

    texto: str
    citas: tuple[Cita, ...] = ()
    confianza: float = 0.0
    sabe: bool = False

    def __post_init__(self) -> None:
        object.__setattr__(self, "texto", validar_texto(self.texto, "texto"))
        object.__setattr__(self, "confianza", validar_rango(self.confianza, "confianza", 0.0, 1.0))

    @classmethod
    def sin_respuesta(cls) -> Respuesta:
        """Respuesta explícita de desconocimiento: nunca se inventa contenido."""
        return cls(
            texto=(
                "No lo sé: no he encontrado esa información en los documentos "
                "de la empresa. Prueba a reformular la pregunta o consulta "
                "directamente con el personal."
            ),
            citas=(),
            confianza=0.0,
            sabe=False,
        )


@dataclass
class Mensaje:
    """Un intercambio dentro de una conversación: pregunta y su respuesta."""

    pregunta: str
    respuesta: Respuesta
    creado_en: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def __post_init__(self) -> None:
        self.pregunta = validar_texto(self.pregunta, "pregunta")


@dataclass
class Conversacion:
    """Historial de una sesión de chat con el asistente."""

    id: str = field(default_factory=lambda: uuid4().hex[:12])
    mensajes: list[Mensaje] = field(default_factory=list)
    creada_en: datetime = field(default_factory=lambda: datetime.now(timezone.utc))

    def registrar(self, pregunta: str, respuesta: Respuesta) -> Mensaje:
        """Añade un intercambio al historial y lo devuelve."""
        mensaje = Mensaje(pregunta=pregunta, respuesta=respuesta)
        self.mensajes.append(mensaje)
        return mensaje

    def a_diccionario(self) -> dict:
        """Representación serializable para persistencia JSON."""
        return {
            "id": self.id,
            "creada_en": self.creada_en.isoformat(),
            "mensajes": [
                {
                    "pregunta": m.pregunta,
                    "respuesta": m.respuesta.texto,
                    "sabe": m.respuesta.sabe,
                    "confianza": m.respuesta.confianza,
                    "citas": [c.referencia() for c in m.respuesta.citas],
                    "creado_en": m.creado_en.isoformat(),
                }
                for m in self.mensajes
            ],
        }
