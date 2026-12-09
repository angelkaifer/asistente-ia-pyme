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
body{font-family:system-ui,sans-serif;max-width:760px;margin:2rem auto;padding:0 1rem;color:#222}
section{border:1px solid #ccc;border-radius:8px;padding:1rem;margin-bottom:1rem}
h1{font-size:1.5rem} h2{font-size:1.15rem;margin-top:0}
#chat{min-height:220px;margin-bottom:1rem}
.msg{margin:.5rem 0;padding:.6rem .8rem;border-radius:8px}
.user{background:#e3f0ff;text-align:right}
.bot{background:#f2f2f2}
.cita{font-size:.85em;color:#555}
.mensaje{margin:.5rem 0;padding:.6rem .8rem;border-radius:8px;background:#fff8e1}
.accion{font-weight:bold}
.ok{color:#14532d} .falla{color:#991b1b}
form{display:flex;gap:.5rem;flex-wrap:wrap}
input,select{flex:1;padding:.6rem;border:1px solid #ccc;border-radius:8px;min-width:8rem}
button{padding:.6rem 1rem;border:0;border-radius:8px;background:#14532d;color:#fff;cursor:pointer}
button.secundario{background:#475569}
ul{margin:.5rem 0;padding-left:1.2rem}
pre{white-space:pre-wrap;background:#f2f2f2;padding:.6rem;border-radius:8px}
</style></head>
<body>
<h1>Asistente de la ferretería</h1>
<p>Pregunta por horarios, tarifas, devoluciones o servicios. El asistente responde solo con lo que hay en los documentos de la empresa.</p>

<section id="estado">
<h2>Estado del asistente</h2>
<p id="salud">Cargando estado…</p>
<ul id="documentos"></ul>
</section>

<section>
<h2>Chat</h2>
<div id="chat" aria-live="polite"></div>
<form id="form"><input id="q" placeholder="Escribe tu pregunta…" required autocomplete="off">
<button type="submit">Enviar</button></form>
<p>Prueba: «¿Cuál es el horario entre semana?» o «¿Cuál es la capital de Francia?» (responde que no lo sabe).</p>
</section>

<section>
<h2>Subir un documento</h2>
<form id="subida"><input id="archivo" type="file" accept=".txt,.md" required>
<button type="submit">Subir e indexar</button></form>
<p id="subida-resultado"></p>
<p>Solo archivos <code>.txt</code> o <code>.md</code>. Al subirlo, el asistente ya puede responder con su contenido.</p>
</section>

<section>
<h2>Evaluación</h2>
<p>Ejecuta las 8 preguntas de prueba con respuesta esperada y muestra la puntuación.</p>
<button id="evaluar" type="button">Ejecutar evaluación</button>
<p id="evaluacion-resumen"></p>
<ul id="evaluacion-resultados"></ul>
</section>

<section>
<h2>Canal de mensajería</h2>
<p>Simula un mensaje entrante de un canal de mensajería (webhook). Prueba el menú numerado, el traspaso a una persona y el registro de citas.</p>
<form id="mensajeria-form">
<input id="remitente" value="cliente-web" aria-label="Remitente">
<input id="mensaje" placeholder="Escribe un mensaje…" autocomplete="off">
<select id="tipo" aria-label="Tipo de mensaje">
<option value="texto">Texto</option><option value="audio">Audio</option><option value="imagen">Imagen</option>
</select>
<button type="submit">Enviar mensaje</button>
</form>
<p>
<button id="menu" type="button" class="secundario">Ver menú</button>
<button type="button" class="secundario" data-opcion="1">1 · Horarios</button>
<button type="button" class="secundario" data-opcion="2">2 · Tarifas</button>
<button type="button" class="secundario" data-opcion="3">3 · Devoluciones</button>
<button type="button" class="secundario" data-opcion="4">4 · Hablar con una persona</button>
<button id="pedir-cita" type="button" class="secundario">Pedir una cita</button>
</p>
<div id="mensajeria-respuesta" aria-live="polite"></div>
<h3>Citas registradas</h3>
<button id="ver-citas" type="button" class="secundario">Ver citas registradas</button>
<ul id="citas"></ul>
</section>

<script>
const chat = document.getElementById('chat');
const form = document.getElementById('form');
const input = document.getElementById('q');
function add(text, cls, citas, extra){
  const d = document.createElement('div'); d.className = 'msg ' + cls;
  d.textContent = text;
  if (extra){ const e = document.createElement('div'); e.className = 'cita'; e.textContent = extra; d.appendChild(e); }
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
  add(data.respuesta, 'bot', data.citas,
    'Confianza: ' + data.confianza + (data.sabe ? '' : ' · No lo sabe'));
});

async function cargarEstado(){
  const salud = await (await fetch('/salud')).json();
  document.getElementById('salud').textContent =
    'Estado: ' + salud.estado + ' · Documentos: ' + salud.documentos + ' · Fragmentos: ' + salud.fragmentos;
  const docs = await (await fetch('/documentos')).json();
  const lista = document.getElementById('documentos'); lista.textContent = '';
  docs.forEach(d => {
    const li = document.createElement('li');
    li.textContent = d.nombre + ' (' + d.fragmentos + ' fragmentos)';
    lista.appendChild(li);
  });
}
cargarEstado();

document.getElementById('subida').addEventListener('submit', async (e) => {
  e.preventDefault();
  const archivo = document.getElementById('archivo').files[0];
  if (!archivo) return;
  const datos = new FormData(); datos.append('archivo', archivo);
  const r = await fetch('/documentos', {method:'POST', body: datos});
  const p = document.getElementById('subida-resultado');
  if (r.ok){
    const d = await r.json();
    p.textContent = 'Documento indexado: ' + d.nombre + ' (' + d.fragmentos + ' fragmentos).';
    cargarEstado();
  } else {
    const d = await r.json();
    p.textContent = 'Error: ' + (d.detail || r.status);
  }
});

document.getElementById('evaluar').addEventListener('click', async () => {
  const r = await fetch('/evaluacion', {method:'POST'});
  const data = await r.json();
  document.getElementById('evaluacion-resumen').textContent =
    'Puntuación: ' + data.puntuacion + ' · Superadas: ' + data.superadas + '/' + data.total;
  const lista = document.getElementById('evaluacion-resultados'); lista.textContent = '';
  data.resultados.forEach(x => {
    const li = document.createElement('li');
    li.textContent = (x.superada ? '✓ ' : '✗ ') + x.pregunta + ' — ' + x.detalle;
    li.className = x.superada ? 'ok' : 'falla';
    lista.appendChild(li);
  });
});

const respMensajeria = document.getElementById('mensajeria-respuesta');
async function enviarMensaje(texto, tipo){
  const remitente = document.getElementById('remitente').value.trim() || 'cliente-web';
  const r = await fetch('/mensajeria/webhook', {method:'POST',
    headers:{'Content-Type':'application/json'},
    body: JSON.stringify({remitente, texto, tipo: tipo || 'texto'})});
  const data = await r.json();
  respMensajeria.textContent = '';
  const d = document.createElement('div'); d.className = 'mensaje';
  const accion = document.createElement('p');
  accion.textContent = 'Acción: ' + data.accion; accion.className = 'accion';
  const textoEl = document.createElement('pre'); textoEl.textContent = data.respuesta;
  d.appendChild(accion); d.appendChild(textoEl);
  if (data.citas && data.citas.length){
    const c = document.createElement('p'); c.className = 'cita';
    c.textContent = 'Fuentes: ' + data.citas.map(x => x.documento + ' — ' + x.seccion).join(' | ');
    d.appendChild(c);
  }
  if (data.cita){
    const c = document.createElement('p');
    c.textContent = 'Cita registrada: ' + data.cita.fecha + ' · ' + data.cita.asunto;
    d.appendChild(c);
  }
  respMensajeria.appendChild(d);
  if (data.accion === 'cita_creada') cargarCitas();
}
document.getElementById('mensajeria-form').addEventListener('submit', (e) => {
  e.preventDefault();
  const texto = document.getElementById('mensaje').value;
  const tipo = document.getElementById('tipo').value;
  enviarMensaje(tipo === 'texto' ? texto : '', tipo);
  document.getElementById('mensaje').value = '';
});
document.getElementById('menu').addEventListener('click', () => enviarMensaje('menú'));
document.querySelectorAll('[data-opcion]').forEach(b =>
  b.addEventListener('click', () => enviarMensaje(b.dataset.opcion)));
document.getElementById('pedir-cita').addEventListener('click', () =>
  enviarMensaje('Quiero pedir una cita para el lunes'));
async function cargarCitas(){
  const citas = await (await fetch('/mensajeria/citas')).json();
  const lista = document.getElementById('citas'); lista.textContent = '';
  if (!citas.length){
    const li = document.createElement('li'); li.textContent = 'Sin citas registradas.'; lista.appendChild(li);
    return;
  }
  citas.forEach(c => {
    const li = document.createElement('li');
    li.textContent = c.fecha + ' · ' + c.asunto + ' (' + c.remitente + ')';
    lista.appendChild(li);
  });
}
document.getElementById('ver-citas').addEventListener('click', cargarCitas);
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
