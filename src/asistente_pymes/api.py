"""API FastAPI del asistente: transporte fino sobre los casos de uso.

La API solo valida la entrada, llama al servicio y formatea la salida.
Toda la lógica vive en aplicacion.py y en el dominio.
"""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from fastapi import FastAPI, File, HTTPException, UploadFile
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field

from .aplicacion import ServicioAsistente
from .config import Ajustes
from .dominio import Conversacion
from .evaluacion import evaluar
from .mensajeria import MensajeEntrante
from .persistencia import RepositorioConversacionesJSON

PAGINA_CHAT = """<!DOCTYPE html>
<html lang="es">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Asistente — Ferretería Hermanos Ruiz</title>
<style>
body{font-family:system-ui,sans-serif;max-width:720px;margin:2rem auto;padding:0 1rem;color:#222}
#chat{border:1px solid #ccc;border-radius:8px;padding:1rem;min-height:300px;margin-bottom:1rem}
.msg{margin:.5rem 0;padding:.6rem .8rem;border-radius:8px}
.user{background:#e3f0ff;text-align:right}
.bot{background:#f2f2f2}
.cita{font-size:.85em;color:#555}
form{display:flex;gap:.5rem}
input{flex:1;padding:.6rem;border:1px solid #ccc;border-radius:8px}
button{padding:.6rem 1rem;border:0;border-radius:8px;background:#14532d;color:#fff;cursor:pointer}
</style></head>
<body>
<h1>Asistente de la ferretería</h1>
<p>Pregunta por horarios, tarifas, devoluciones o servicios. El asistente responde solo con lo que hay en los documentos de la empresa.</p>
<div id="chat" aria-live="polite"></div>
<form id="form"><input id="q" placeholder="Escribe tu pregunta…" required autocomplete="off">
<button type="submit">Enviar</button></form>
<script>
const chat = document.getElementById('chat');
const form = document.getElementById('form');
const input = document.getElementById('q');
function add(text, cls, citas){
  const d = document.createElement('div'); d.className = 'msg ' + cls;
  d.textContent = text;
  if (citas && citas.length){
    const c = document.createElement('div'); c.className = 'cita';
    c.textContent = 'Fuentes: ' + citas.map(x => x.documento + ' — ' + x.seccion).join(' | ');
    d.appendChild(c);
  }
  chat.appendChild(d); chat.scrollTop = chat.scrollHeight;
}
form.addEventListener('submit', async (e) => {
  e.preventDefault();
  const pregunta = input.value.trim(); if (!pregunta) return;
  add(pregunta, 'user'); input.value = '';
  const r = await fetch('/preguntas', {method:'POST',
    headers:{'Content-Type':'application/json'},
    body: JSON.stringify({pregunta})});
  const data = await r.json();
  add(data.respuesta, 'bot', data.citas);
});
</script>
</body></html>
"""


class PreguntaEntrada(BaseModel):
    """Cuerpo de una pregunta al asistente."""

    pregunta: str = Field(min_length=1, max_length=1000)
    conversacion_id: str | None = None


class CitaSalida(BaseModel):
    """Cita devuelta por la API."""

    documento: str
    seccion: str
    fragmento: str


class RespuestaSalida(BaseModel):
    """Respuesta del asistente con citas, confianza y marca de desconocimiento."""

    respuesta: str
    citas: list[CitaSalida]
    confianza: float
    sabe: bool
    conversacion_id: str


class DocumentoSalida(BaseModel):
    """Documento indexado."""

    id: str
    nombre: str
    fragmentos: int


class MensajeEntranteAPI(BaseModel):
    """Mensaje entrante genérico de un canal de mensajería (webhook).

    ``texto`` puede venir vacío cuando ``tipo`` es ``audio`` o ``imagen``:
    esos mensajes no se transcriben ni se interpretan, quedan pendientes
    de revisión humana.
    """

    remitente: str = Field(min_length=1, max_length=200)
    texto: str = Field(default="", max_length=2000)
    tipo: Literal["texto", "audio", "imagen"] = "texto"


class CitaRegistradaSalida(BaseModel):
    """Cita o reserva registrada por el asistente."""

    fecha: str
    asunto: str
    remitente: str
    creada_en: str


class RespuestaMensajeSalida(BaseModel):
    """Respuesta del asistente a un mensaje entrante, con su acción."""

    respuesta: str
    accion: Literal["responder", "traspaso_humano", "cita_creada", "pendiente_revision"]
    citas: list[CitaSalida]
    cita: CitaRegistradaSalida | None = None


def crear_app(ajustes: Ajustes | None = None, servicio: ServicioAsistente | None = None) -> FastAPI:
    """Crea la aplicación FastAPI con su servicio ya configurado."""
    ajustes = ajustes or Ajustes()
    if servicio is None:
        repositorio = RepositorioConversacionesJSON(ajustes.directorio_datos)
        servicio = ServicioAsistente(
            umbral_confianza=ajustes.umbral_confianza,
            max_fragmentos=ajustes.max_fragmentos,
            repositorio=repositorio,
        )
        if ajustes.cargar_corpus_ejemplo:
            corpus = Path(ajustes.directorio_corpus)
            if corpus.is_dir():
                for ruta in sorted(corpus.glob("*")):
                    if ruta.suffix.lower() in {".txt", ".md"}:
                        servicio.indexar_documento(ruta.name, ruta.read_text(encoding="utf-8"))

    app = FastAPI(
        title="Asistente de IA para pyme",
        description="Responde preguntas citando los documentos de la empresa (RAG local).",
        version="1.0.0",
    )
    conversaciones: dict[str, Conversacion] = {}

    @app.get("/", response_class=HTMLResponse)
    def pagina_chat() -> str:
        """Web sencilla de chat."""
        return PAGINA_CHAT

    @app.get("/salud")
    def salud() -> dict:
        """Estado del servicio y del índice."""
        return {
            "estado": "ok",
            "documentos": len(servicio.listar_documentos()),
            "fragmentos": servicio.fragmentos_indexados,
        }

    @app.get("/documentos", response_model=list[DocumentoSalida])
    def listar_documentos() -> list[DocumentoSalida]:
        """Documentos indexados y su número de fragmentos."""
        return [
            DocumentoSalida(id=d.id, nombre=d.nombre, fragmentos=len(d.fragmentos()))
            for d in servicio.listar_documentos()
        ]

    @app.post("/documentos", response_model=DocumentoSalida, status_code=201)
    async def subir_documento(archivo: UploadFile = File(...)) -> DocumentoSalida:
        """Sube un documento .txt o .md y lo indexa."""
        nombre = archivo.filename or ""
        if not nombre.lower().endswith((".txt", ".md")):
            raise HTTPException(status_code=400, detail="Solo se admiten archivos .txt o .md")
        contenido = (await archivo.read()).decode("utf-8", errors="strict")
        documento = servicio.indexar_documento(nombre, contenido)
        return DocumentoSalida(
            id=documento.id, nombre=documento.nombre, fragmentos=len(documento.fragmentos())
        )

    @app.post("/preguntas", response_model=RespuestaSalida)
    def preguntar(entrada: PreguntaEntrada) -> RespuestaSalida:
        """Responde una pregunta citando las fuentes, o dice que no lo sabe."""
        conversacion = None
        if entrada.conversacion_id:
            conversacion = conversaciones.get(entrada.conversacion_id)
            if conversacion is None:
                raise HTTPException(status_code=404, detail="Conversación no encontrada")
        else:
            conversacion = servicio.nueva_conversacion()
            conversaciones[conversacion.id] = conversacion
        respuesta = servicio.responder(entrada.pregunta, conversacion)
        return RespuestaSalida(
            respuesta=respuesta.texto,
            citas=[CitaSalida(**c.__dict__) for c in respuesta.citas],
            confianza=respuesta.confianza,
            sabe=respuesta.sabe,
            conversacion_id=conversacion.id,
        )

    @app.get("/conversaciones")
    def listar_conversaciones() -> list[dict]:
        """Historial de conversaciones guardadas."""
        return servicio.listar_conversaciones()

    @app.post("/mensajeria/webhook", response_model=RespuestaMensajeSalida)
    def webhook_mensajeria(entrada: MensajeEntranteAPI) -> RespuestaMensajeSalida:
        """Recibe un mensaje de un canal de mensajería y devuelve respuesta y acción.

        El cuerpo es genérico (``remitente``, ``texto``, ``tipo``) para que
        cualquier canal pueda enviarlo; la lógica vive en el servicio.
        """
        try:
            entrante = MensajeEntrante.desde_diccionario(entrada.model_dump())
        except (TypeError, ValueError) as error:
            raise HTTPException(status_code=400, detail=str(error)) from error
        resultado = servicio.responder_mensaje(entrante)
        return RespuestaMensajeSalida.model_validate(resultado.a_diccionario())

    @app.get("/mensajeria/citas", response_model=list[CitaRegistradaSalida])
    def listar_citas_mensajeria() -> list[CitaRegistradaSalida]:
        """Citas y reservas registradas por el canal de mensajería."""
        return [CitaRegistradaSalida(**cita.a_diccionario()) for cita in servicio.listar_citas()]

    @app.post("/evaluacion")
    def ejecutar_evaluacion() -> dict:
        """Ejecuta las preguntas de prueba y devuelve la puntuación."""
        return evaluar(servicio)

    return app


app = crear_app()
