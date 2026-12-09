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

PAGINA_CHAT = """
<!DOCTYPE html>
<html lang="es">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Asistente — Ferretería Hermanos Ruiz</title>
<style>
/* Identidad: «El mostrador de la ferretería». Una conversación con el
   dependiente que conoce la tienda: verde mostrador #1c4636, mostaza de
   herramienta #e8a317, fondo gris verdoso #e9efe9, terracota #9c3d1e solo
   para el «No lo sé». Titulares en sans redondeada y gruesa; el chat es
   el protagonista, el resto vive en la columna del mostrador. */
*{box-sizing:border-box}
body{font-family:system-ui,-apple-system,"Segoe UI",sans-serif;margin:0;color:#1f2a24;background:#e9efe9;line-height:1.5}
h1,h2,h3{font-family:"Trebuchet MS","Segoe UI",system-ui,sans-serif;letter-spacing:-.01em}
header{background:#1c4636;color:#fff;padding:1rem 1.25rem}
.cabecera{max-width:1100px;margin:0 auto;display:flex;gap:1rem;align-items:center}
.avatar{flex:none;width:3.2rem;height:3.2rem;border-radius:50%;background:#e8a317;color:#1c4636;
  display:flex;align-items:center;justify-content:center;font-weight:800;font-size:1.15rem}
.cabecera h1{font-size:1.35rem;margin:0}
.cabecera p{margin:.15rem 0 0;color:#cfe0d4;font-size:.95rem}
.en-linea{margin-left:auto;flex:none;background:#2a6b4d;color:#fff;border:1px solid #4a8a68;
  border-radius:999px;padding:.3rem .8rem;font-size:.85rem}
main{max-width:1100px;margin:0 auto;padding:1rem 1.25rem 2rem;display:grid;
  grid-template-columns:minmax(0,1.7fr) minmax(0,1fr);gap:1rem;align-items:start}
.tarjeta{background:#fff;border:1px solid #d3ddd3;border-radius:14px;padding:1rem}
.tarjeta h2{font-size:1.15rem;margin:.1rem 0 .6rem}
.ayuda{color:#55645a;font-size:.92rem;margin:.2rem 0 .8rem}
#chat{display:flex;flex-direction:column;gap:.6rem;min-height:340px;max-height:56vh;
  overflow-y:auto;padding:.5rem .2rem}
.msg{max-width:88%;padding:.65rem .85rem;border-radius:14px;line-height:1.45}
.msg.user{align-self:flex-end;background:#1c4636;color:#fff;border-bottom-right-radius:4px}
.msg.bot{align-self:flex-start;background:#f2f5f1;border:1px solid #d3ddd3;border-bottom-left-radius:4px}
.msg.escribiendo{color:#55645a;font-style:italic}
.citas{margin-top:.5rem;display:flex;flex-wrap:wrap;gap:.35rem}
.cita-fuente{background:#fff;border:1px solid #b9c9ba;color:#1c4636;border-radius:999px;
  padding:.15rem .6rem;font-size:.82rem}
.no-lo-se{margin-top:.5rem;background:#fdf0e8;border:1px solid #d98a63;color:#9c3d1e;
  border-radius:8px;padding:.45rem .6rem;font-size:.9rem}
.confianza{font-size:.82rem;color:#55645a;margin-top:.35rem}
.ejemplos{display:flex;flex-wrap:wrap;gap:.4rem;margin:.2rem 0 .8rem}
.ejemplos button{background:#fff8e1;border:1px solid #e8a317;color:#6b4d00;border-radius:999px;
  padding:.35rem .8rem;cursor:pointer;font-size:.9rem}
.ejemplos button:hover{background:#e8a317;color:#1c4636}
.compositor{position:sticky;bottom:0;background:#fff;padding-top:.6rem;border-top:1px solid #e6ece6}
form{display:flex;gap:.5rem;flex-wrap:wrap}
input,select{flex:1;padding:.7rem .8rem;border:1px solid #b9c9ba;border-radius:10px;min-width:8rem;font:inherit}
input:focus,select:focus,button:focus-visible{outline:3px solid #e8a317;outline-offset:2px}
button{padding:.7rem 1.1rem;border:0;border-radius:10px;background:#1c4636;color:#fff;cursor:pointer;font:inherit;font-weight:700}
button.secundario{background:#fff;color:#1c4636;border:1px solid #1c4636}
button.mostaza{background:#e8a317;color:#1c4636}
button:disabled{opacity:.55;cursor:wait}
.mensaje{margin:.5rem 0;padding:.6rem .8rem;border-radius:10px;background:#fff8e1;border:1px solid #ecd27a}
.accion{font-weight:700}
.ok{color:#1c4636}.falla{color:#9c3d1e}
ul{margin:.5rem 0;padding-left:1.2rem}
pre{white-space:pre-wrap;background:#f2f5f1;padding:.6rem;border-radius:8px;font:inherit}
.puntuacion{font-size:2.2rem;font-weight:800;color:#1c4636;line-height:1}
.puntuacion small{font-size:1rem;color:#55645a;font-weight:400}
.menu-botones{display:grid;grid-template-columns:1fr 1fr;gap:.4rem;margin:.5rem 0}
.menu-botones button{padding:.55rem .6rem;font-size:.92rem}
.estado-linea{display:flex;gap:.5rem;flex-wrap:wrap;margin:.4rem 0}
.estado-linea span{background:#eef4ee;border:1px solid #d3ddd3;border-radius:999px;padding:.2rem .7rem;font-size:.88rem}
.lateral{display:flex;flex-direction:column;gap:1rem}
@media (max-width:820px){
  main{grid-template-columns:1fr}
  #chat{min-height:300px;max-height:52vh}
  .en-linea{display:none}
}
@media (prefers-reduced-motion:reduce){*{scroll-behavior:auto!important}}
</style></head>
<body>
<header><div class="cabecera">
<div class="avatar" aria-hidden="true">HR</div>
<div><h1>Asistente de la ferretería</h1>
<p>Ferretería Hermanos Ruiz · Habla con el mostrador: responde solo con los documentos de la tienda.</p></div>
<span class="en-linea">● En línea</span>
</div></header>
<main>
<div class="tarjeta">
<h2>Chat</h2>
<p class="ayuda">Pregunta por horarios, tarifas, devoluciones o servicios. Cada respuesta trae sus fuentes, y si algo no está en los documentos, el asistente te lo dice en vez de inventarlo.</p>
<div class="ejemplos" id="ejemplos">
<button type="button" data-pregunta="¿Cuál es el horario entre semana?">¿Cuál es el horario?</button>
<button type="button" data-pregunta="¿Cuánto cuesta el envío a domicilio?">¿Cuánto cuesta el envío?</button>
<button type="button" data-pregunta="¿Puedo devolver un producto?">¿Puedo devolver un producto?</button>
<button type="button" data-pregunta="¿Cuál es la capital de Francia?">¿Cuál es la capital de Francia?</button>
</div>
<div id="chat" aria-live="polite"></div>
<div class="compositor">
<form id="form"><input id="q" placeholder="Escribe tu pregunta…" required autocomplete="off" aria-label="Tu pregunta">
<button type="submit" id="enviar">Enviar</button></form>
</div>
</div>

<div class="lateral">
<section class="tarjeta" id="estado">
<h2>Estado del asistente</h2>
<p class="ayuda">Lo que el asistente sabe hoy: los documentos de la tienda que tiene indexados.</p>
<p id="salud">Cargando estado…</p>
<div class="estado-linea" id="documentos-chips"></div>
<ul id="documentos"></ul>
</section>

<section class="tarjeta">
<h2>Subir un documento</h2>
<p class="ayuda">Añade un documento propio y el asistente ya podrá responder con su contenido.</p>
<form id="subida"><input id="archivo" type="file" accept=".txt,.md" required aria-label="Archivo .txt o .md">
<button type="submit">Subir e indexar</button></form>
<p id="subida-resultado"></p>
<p class="ayuda">Solo archivos <code>.txt</code> o <code>.md</code>.</p>
</section>

<section class="tarjeta">
<h2>Evaluación</h2>
<p class="ayuda">Las 8 preguntas de prueba con su respuesta esperada. La puntuación dice si el asistente responde bien, no solo si responde.</p>
<button id="evaluar" type="button" class="mostaza">Ejecutar evaluación</button>
<p id="evaluacion-resumen"></p>
<p class="puntuacion" id="evaluacion-puntuacion" hidden></p>
<ul id="evaluacion-resultados"></ul>
</section>

<section class="tarjeta">
<h2>Canal de mensajería</h2>
<p class="ayuda">Simula un mensaje entrante de un canal de mensajería (webhook). Prueba el menú numerado, el traspaso a una persona y el registro de citas.</p>
<form id="mensajeria-form">
<input id="remitente" value="cliente-web" aria-label="Remitente">
<input id="mensaje" placeholder="Escribe un mensaje…" autocomplete="off" aria-label="Mensaje">
<select id="tipo" aria-label="Tipo de mensaje">
<option value="texto">Texto</option><option value="audio">Audio</option><option value="imagen">Imagen</option>
</select>
<button type="submit">Enviar mensaje</button>
</form>
<div class="menu-botones">
<button id="menu" type="button" class="secundario">Ver menú</button>
<button type="button" class="secundario" data-opcion="1">1 · Horarios</button>
<button type="button" class="secundario" data-opcion="2">2 · Tarifas</button>
<button type="button" class="secundario" data-opcion="3">3 · Devoluciones</button>
<button type="button" class="secundario" data-opcion="4">4 · Hablar con una persona</button>
<button id="pedir-cita" type="button" class="secundario">Pedir una cita</button>
</div>
<div id="mensajeria-respuesta" aria-live="polite"></div>
<h3>Citas registradas</h3>
<button id="ver-citas" type="button" class="secundario">Ver citas registradas</button>
<ul id="citas"></ul>
</section>
</div>
</main>

<script>
const chat = document.getElementById('chat');
const form = document.getElementById('form');
const input = document.getElementById('q');
const botonEnviar = document.getElementById('enviar');
function add(text, cls, citas, extra){
  const d = document.createElement('div'); d.className = 'msg ' + cls;
  const cuerpo = document.createElement('div'); cuerpo.textContent = text; d.appendChild(cuerpo);
  if (extra){ const e = document.createElement('div'); e.className = 'cita'; e.textContent = extra; d.appendChild(e); }
  if (citas && citas.length){
    const c = document.createElement('div'); c.className = 'citas';
    const etiqueta = document.createElement('span'); etiqueta.textContent = 'Fuentes:';
    etiqueta.style.cssText = 'font-size:.82rem;color:#55645a;align-self:center';
    c.appendChild(etiqueta);
    citas.forEach(x => {
      const chip = document.createElement('span'); chip.className = 'cita-fuente';
      chip.textContent = x.documento + ' — ' + x.seccion; c.appendChild(chip);
    });
    d.appendChild(c);
  }
  chat.appendChild(d); chat.scrollTop = chat.scrollHeight;
}
function addNoLoSe(text){
  const d = document.createElement('div'); d.className = 'msg bot';
  const cuerpo = document.createElement('div'); cuerpo.textContent = text; d.appendChild(cuerpo);
  const aviso = document.createElement('div'); aviso.className = 'no-lo-se';
  aviso.textContent = 'No lo sé: eso no está en los documentos de la tienda, así que prefiero no inventarlo. Pregunta por horarios, tarifas, devoluciones o servicios.';
  d.appendChild(aviso);
  chat.appendChild(d); chat.scrollTop = chat.scrollHeight;
}
add('Hola, soy el asistente de la ferretería. Pregúntame por horarios, tarifas, devoluciones o servicios, y te respondo con lo que dicen nuestros documentos.', 'bot');
async function preguntar(pregunta){
  add(pregunta, 'user');
  const escribiendo = document.createElement('div');
  escribiendo.className = 'msg bot escribiendo'; escribiendo.textContent = 'El mostrador está consultando los documentos…';
  chat.appendChild(escribiendo); chat.scrollTop = chat.scrollHeight;
  botonEnviar.disabled = true;
  try {
    const r = await fetch('/preguntas', {method:'POST',
      headers:{'Content-Type':'application/json'},
      body: JSON.stringify({pregunta})});
    const data = await r.json();
    escribiendo.remove();
    if (data.sabe) {
      add(data.respuesta, 'bot', data.citas, 'Confianza: ' + data.confianza);
    } else {
      addNoLoSe(data.respuesta);
    }
  } catch (e) {
    escribiendo.remove();
    add('No he podido consultar los documentos ahora mismo. Comprueba que el servidor sigue en marcha y vuelve a intentarlo.', 'bot');
  } finally {
    botonEnviar.disabled = false; input.focus();
  }
}
form.addEventListener('submit', (e) => {
  e.preventDefault();
  const pregunta = input.value.trim(); if (!pregunta) return;
  input.value = ''; preguntar(pregunta);
});
document.getElementById('ejemplos').addEventListener('click', (e) => {
  const b = e.target.closest('[data-pregunta]'); if (!b) return;
  preguntar(b.dataset.pregunta);
});

async function cargarEstado(){
  const salud = await (await fetch('/salud')).json();
  document.getElementById('salud').textContent =
    'Estado: ' + salud.estado + ' · Documentos: ' + salud.documentos + ' · Fragmentos: ' + salud.fragmentos;
  const docs = await (await fetch('/documentos')).json();
  const lista = document.getElementById('documentos'); lista.textContent = '';
  const chips = document.getElementById('documentos-chips'); chips.textContent = '';
  docs.forEach(d => {
    const li = document.createElement('li');
    li.textContent = d.nombre + ' (' + d.fragmentos + ' fragmentos)';
    lista.appendChild(li);
    const chip = document.createElement('span'); chip.textContent = d.nombre; chips.appendChild(chip);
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
    p.textContent = 'Documento indexado: ' + d.nombre + ' (' + d.fragmentos + ' fragmentos). Ya puedes preguntar por su contenido.';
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
  const grande = document.getElementById('evaluacion-puntuacion');
  grande.hidden = false;
  grande.innerHTML = '';
  grande.appendChild(document.createTextNode(data.superadas + '/' + data.total + ' '));
  const etiqueta = document.createElement('small');
  etiqueta.textContent = 'preguntas superadas (' + data.puntuacion + ' %)';
  grande.appendChild(etiqueta);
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
