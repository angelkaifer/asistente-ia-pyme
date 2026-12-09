"""Casos de uso: indexar documentos, responder preguntas y evaluar.

La clase ServicioAsistente orquesta el dominio: divide los documentos en
fragmentos, los indexa con TF-IDF, responde citando las fuentes y registra
cada intercambio en una conversación. No conoce HTTP ni archivos.
"""

from __future__ import annotations

from .busqueda import IndiceTFIDF, tokenizar
from .dominio import Conversacion, Documento, Fragmento, Respuesta
from .mensajeria import (
    OFRECIMIENTO_TRASPASO,
    PREGUNTAS_MENU,
    TEXTO_MENU,
    TEXTO_OPCION_NO_VALIDA,
    TEXTO_PENDIENTE_AUDIO,
    TEXTO_PENDIENTE_IMAGEN,
    TEXTO_TRASPASO,
    CitaRegistrada,
    MaquinaMenu,
    MensajeEntrante,
    RespuestaMensaje,
    detectar_cita,
    detectar_traspaso,
    es_peticion_menu,
    extraer_asunto,
    extraer_fecha,
)
from .puertos import PuertoLLM, PuertoRepositorioConversaciones
from .validaciones import validar_extension, validar_rango, validar_texto

EXTENSIONES_PERMITIDAS = (".txt", ".md")
MENSAJE_SIN_DOCUMENTOS = (
    "Todavía no hay documentos indexados. Sube primero los manuales, tarifas o FAQs de la empresa."
)


class ServicioAsistente:
    """Caso de uso principal del asistente de la pyme."""

    def __init__(
        self,
        umbral_confianza: float = 0.15,
        max_fragmentos: int = 3,
        llm: PuertoLLM | None = None,
        repositorio: PuertoRepositorioConversaciones | None = None,
    ) -> None:
        self.umbral_confianza = validar_rango(umbral_confianza, "umbral_confianza", 0, 1)
        self.max_fragmentos = max(1, int(max_fragmentos))
        self._llm = llm
        self._repositorio = repositorio
        self._documentos: dict[str, Documento] = {}
        self._indice = IndiceTFIDF([])
        self._menu = MaquinaMenu()
        self._citas: list[CitaRegistrada] = []

    # -- Indexación ------------------------------------------------------

    def indexar_documento(self, nombre: str, contenido: str) -> Documento:
        """Valida, guarda y reindexa un documento .txt o .md.

        Reindexar reconstruye el índice completo: simple y correcto para
        el volumen de una pyme.
        """
        validar_extension(nombre, ("txt", "md"))
        documento = Documento(nombre=validar_texto(nombre, "nombre"), contenido=contenido)
        self._documentos[documento.id] = documento
        self._reconstruir_indice()
        return documento

    def indexar_texto(self, nombre: str, contenido: str) -> Documento:
        """Atajo de indexar_documento para contenido ya leído en memoria."""
        return self.indexar_documento(nombre, contenido)

    def listar_documentos(self) -> list[Documento]:
        """Documentos indexados, en orden de subida."""
        return list(self._documentos.values())

    def _reconstruir_indice(self) -> None:
        fragmentos: list[Fragmento] = []
        for documento in self._documentos.values():
            fragmentos.extend(documento.fragmentos())
        self._indice = IndiceTFIDF(fragmentos)

    @property
    def fragmentos_indexados(self) -> int:
        """Número de fragmentos en el índice actual."""
        return len(self._indice)

    # -- Respuesta -------------------------------------------------------

    def responder(self, pregunta: str, conversacion: Conversacion | None = None) -> Respuesta:
        """Responde una pregunta citando los documentos o dice que no lo sabe.

        Si no hay documentos, o el mejor fragmento no supera el umbral de
        confianza, la respuesta es un «no lo sé» explícito, sin citas.
        """
        pregunta = validar_texto(pregunta, "pregunta")
        if not self._documentos:
            respuesta = Respuesta(texto=MENSAJE_SIN_DOCUMENTOS, sabe=False)
        else:
            resultados = self._indice.buscar(pregunta, limite=self.max_fragmentos)
            if not resultados or not self._respaldo_suficiente(pregunta, resultados):
                respuesta = Respuesta.sin_respuesta()
            else:
                respuesta = self._construir_respuesta(pregunta, resultados)
        if conversacion is not None:
            conversacion.registrar(pregunta, respuesta)
            if self._repositorio is not None:
                self._repositorio.guardar(conversacion.id, conversacion.a_diccionario())
        return respuesta

    def _respaldo_suficiente(
        self, pregunta: str, resultados: list[tuple[Fragmento, float]]
    ) -> bool:
        """Decide si el mejor fragmento respalda de verdad la pregunta.

        La similitud coseno sola no basta: una sola palabra coincidente
        por casualidad («capital» en «Sevilla capital» para la pregunta
        por la capital de Francia) puede dar una similitud alta. Se exige
        además una de estas tres condiciones: que la pregunta case con el
        tema de la sección (título o nombre del documento), que case con
        al menos dos términos del fragmento, o que todos los términos de
        la pregunta aparezcan en el fragmento (pregunta corta y precisa).
        """
        mejor, similitud = resultados[0]
        if similitud < self.umbral_confianza:
            return False
        terminos = set(tokenizar(pregunta))
        en_seccion = terminos & set(tokenizar(f"{mejor.seccion} {mejor.documento}"))
        en_fragmento = terminos & set(tokenizar(f"{mejor.seccion} {mejor.texto}"))
        return bool(en_seccion) or len(en_fragmento) >= 2 or terminos <= en_fragmento

    def _construir_respuesta(
        self, pregunta: str, resultados: list[tuple[Fragmento, float]]
    ) -> Respuesta:
        fragmentos = [f for f, _ in resultados]
        confianza = resultados[0][1]
        if self._llm is not None:
            # El LLM solo redacta a partir de los fragmentos recuperados.
            texto = self._llm.generar(pregunta, fragmentos)
        else:
            # Respuesta extractiva: el texto de los fragmentos, citado.
            partes = [f"Según {f.documento} ({f.seccion}): {f.texto}" for f in fragmentos]
            texto = " ".join(partes)
        return Respuesta(
            texto=texto,
            citas=tuple(f.cita() for f in fragmentos),
            confianza=confianza,
            sabe=True,
        )

    # -- Conversaciones --------------------------------------------------

    def nueva_conversacion(self) -> Conversacion:
        """Crea una conversación vacía y la persiste si hay repositorio."""
        conversacion = Conversacion()
        if self._repositorio is not None:
            self._repositorio.guardar(conversacion.id, conversacion.a_diccionario())
        return conversacion

    def listar_conversaciones(self) -> list[dict]:
        """Historial guardado (vacío si no hay repositorio configurado)."""
        if self._repositorio is None:
            return []
        return self._repositorio.listar()

    # -- Canal de mensajería ---------------------------------------------

    def responder_mensaje(self, mensaje: MensajeEntrante | dict) -> RespuestaMensaje:
        """Responde un mensaje entrante de un canal de mensajería.

        Orden de clasificación: audio o imagen (pendiente de revisión
        humana, sin transcribir ni interpretar), traspaso a una persona,
        menú numerado, cita o reserva, y por último pregunta frecuente
        respondida con el RAG existente. Si el RAG no sabe la respuesta,
        dice que no lo sabe y ofrece el traspaso a una persona.
        """
        entrante = (
            mensaje
            if isinstance(mensaje, MensajeEntrante)
            else MensajeEntrante.desde_diccionario(mensaje)
        )
        if entrante.tipo == "audio":
            return RespuestaMensaje(texto=TEXTO_PENDIENTE_AUDIO, accion="pendiente_revision")
        if entrante.tipo == "imagen":
            return RespuestaMensaje(texto=TEXTO_PENDIENTE_IMAGEN, accion="pendiente_revision")
        texto = entrante.texto
        if detectar_traspaso(texto):
            self._menu.cancelar(entrante.remitente)
            return RespuestaMensaje(texto=TEXTO_TRASPASO, accion="traspaso_humano")
        if es_peticion_menu(texto):
            return RespuestaMensaje(
                texto=self._menu.mostrar(entrante.remitente), accion="responder"
            )
        opcion = self._menu.resolver(entrante.remitente, texto)
        if opcion == "4":
            return RespuestaMensaje(texto=TEXTO_TRASPASO, accion="traspaso_humano")
        if opcion is not None:
            respuesta = self.responder(PREGUNTAS_MENU[opcion])
            return self._respuesta_faq_a_mensaje(respuesta)
        if self._menu.esperando_opcion(entrante.remitente):
            return RespuestaMensaje(
                texto=f"{TEXTO_OPCION_NO_VALIDA}\n\n{TEXTO_MENU}", accion="responder"
            )
        if detectar_cita(texto):
            cita = CitaRegistrada(
                fecha=extraer_fecha(texto),
                asunto=extraer_asunto(texto),
                remitente=entrante.remitente,
            )
            self._citas.append(cita)
            return RespuestaMensaje(
                texto=(
                    f"Te apunto la cita para {cita.fecha}: «{cita.asunto}». "
                    "Te confirmaremos por este mismo canal. Si quieres cambiarla, "
                    "escribe «hablar con una persona»."
                ),
                accion="cita_creada",
                cita=cita,
            )
        return self._respuesta_faq_a_mensaje(self.responder(texto))

    def _respuesta_faq_a_mensaje(self, respuesta: Respuesta) -> RespuestaMensaje:
        """Convierte una respuesta del RAG en respuesta de mensajería.

        Con citas si el RAG sabe; si no sabe, añade el ofrecimiento de
        traspaso a una persona al «no lo sé» del RAG.
        """
        if respuesta.sabe:
            return RespuestaMensaje(
                texto=respuesta.texto, accion="responder", citas=respuesta.citas
            )
        return RespuestaMensaje(
            texto=f"{respuesta.texto} {OFRECIMIENTO_TRASPASO}", accion="responder"
        )

    def listar_citas(self) -> list[CitaRegistrada]:
        """Citas y reservas registradas en esta sesión (en memoria)."""
        return list(self._citas)
