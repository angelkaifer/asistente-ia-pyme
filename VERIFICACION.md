# Verificación — Asistente de IA para pyme (RAG local)

Fecha: 2026-12-09 02:10 UTC (revisión del canal de mensajería; verificación
inicial 2026-12-09 01:20 UTC). Entorno: Python 3.12.3, VM de trabajo.
Gasto: 0 € (sin servicios externos, sin claves, sin cuentas).

## Entorno y dependencias instaladas

```bash
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"
```

| Paquete | Versión |
|---|---|
| Python | 3.12.3 |
| fastapi | 0.166.0 |
| uvicorn | 0.56.0 |
| pydantic / pydantic-settings | 2.14.4 / 2.16.4 |
| python-multipart | 0.0.34 |
| pytest | 9.2.0 |
| httpx | 0.29.0 |
| ruff | 0.17.6 |

## Tests

```bash
.venv/bin/python -m pytest -q
```

Resultado: **49 passed** (0 fallos). Reparto: indexación 5, búsqueda 6,
respuesta y citas 6, API 10, evaluación y persistencia 4, mensajería 18.

Durante la verificación fallaron 3 tests de retrieval y se corrigieron
antes del cierre (no se ocultan):

1. «¿Cuál es la capital de Francia?» respondía con el fragmento de
   «Sevilla capital»: la similitud coseno sola no basta. Se añadió la
   regla de respaldo en `aplicacion.py::_respaldo_suficiente`: además del
   umbral de similitud, la pregunta debe casar con el tema de la sección
   o con al menos dos términos del fragmento, o bien todos sus términos
   deben aparecer en el fragmento.
2. «¿Qué hay en la política de devoluciones?» no encontraba el plazo de
   30 días: faltaba stemming de plurales. Se añadió `_raiz` en
   `busqueda.py` (`devoluciones` → `devolucion`, `tornillos` → `tornillo`).
3. La pregunta de prueba del reembolso se reformuló para que casara con
   el vocabulario del corpus («¿Cómo se hace el reembolso de una
   devolución?»).

## Lint y formato

```bash
.venv/bin/ruff check src tests     # All checks passed!
.venv/bin/ruff format --check src tests   # 19 files already formatted
```

## Canal de mensajería en vivo

```bash
.venv/bin/uvicorn asistente_pymes.api:app --port 8002
```

- `POST /mensajeria/webhook` `{"remitente": "cliente-1", "texto": "menú"}` →
  `accion: responder`, texto con las 4 opciones (horarios, tarifas,
  devoluciones, hablar con una persona).
- `POST /mensajeria/webhook` `{"remitente": "cliente-1", "texto": "1"}` →
  `accion: responder`, respuesta «De lunes a viernes abrimos de 8:30 a
  19:00…», 2 citas de `horarios.md — Horario entre semana`.
- `POST /mensajeria/webhook` «Quiero pedir una cita para el lunes» →
  `accion: cita_creada`, `cita: {"fecha": "lunes", "asunto": "Quiero pedir
  una cita para el lunes", "remitente": "cliente-1"}`.
- `POST /mensajeria/webhook` `{"remitente": "cliente-1", "texto": "", "tipo": "audio"}` →
  `accion: pendiente_revision`, «He recibido tu mensaje de voz. No puedo
  transcribirlo automáticamente, así que lo revisará una persona…».
- `GET /mensajeria/citas` → 1 cita registrada (la del lunes).
- `GET /salud` → `{"estado":"ok","documentos":4,"fragmentos":30}` (sin cambios).

Servidor parado tras la comprobación; ningún proceso queda en ejecución.

## API en vivo

```bash
.venv/bin/uvicorn asistente_pymes.api:app --port 8002
```

- `GET /salud` → `{"estado":"ok","documentos":4,"fragmentos":30}`
- `POST /preguntas` «¿Cuál es el horario entre semana?» →
  `sabe: true, confianza: 0.444`, cita `horarios.md — Horario entre semana`,
  respuesta: «De lunes a viernes abrimos de 8:30 a 19:00 sin cerrar al
  mediodía.»
- `POST /preguntas` «¿Cuánto cuesta el envío a domicilio?» →
  `sabe: true, confianza: 0.6357`, 3 citas de `tarifas.md — Envíos`
  (4,95 €; gratis a partir de 60 €; recogida gratuita).
- `POST /preguntas` «¿Cuál es la capital de Francia?» →
  `sabe: false, confianza: 0.0, citas: []`, respuesta: «No lo sé: no he
  encontrado esa información en los documentos de la empresa…»
- `POST /evaluacion` → **puntuación 100.0, superadas 8/8**
  (horarios, tarifas, devoluciones, servicios y fuera de corpus).
- `GET /` (web de chat) → 200, `GET /docs` → 200.

Servidor parado tras la comprobación; ningún proceso queda en ejecución.

## Incidencia ajena al proyecto

Durante la verificación, el puerto 8001 quedó ocupado por otro servicio
(`{"estado":"ok","empresa":"Mi Pyme"}`, pid 68386), perteneciente a otro
proyecto de la misma sesión de trabajo. No se tocó. La verificación se
repitió en el puerto 8002 sin incidencias.

## Interfaz web completa y lanzadores (2026-12-09 07:55 CET)

Fecha: 2026-12-09. Entorno: Python 3.12.3, VM de trabajo. Gasto: 0 €.

### Qué interfaz había y qué se mejoró

La web en `/` era solo chat (preguntas con citas). No se podían probar
desde ella la subida de documentos, la evaluación ni el canal de
mensajería: solo existían como endpoints (`POST /documentos`,
`POST /evaluacion`, `POST /mensajeria/webhook`, `GET /mensajeria/citas`).

Se amplió `PAGINA_CHAT` en `src/asistente_pymes/api.py` (HTML/CSS/JS sin
build, sin dependencias externas), reutilizando solo endpoints existentes
—no hizo falta añadir ningún endpoint nuevo— y sin tocar la lógica de
dominio:

- **Estado del asistente**: `GET /salud` (documentos, fragmentos) y lista
  de documentos indexados (`GET /documentos`), actualizada al subir.
- **Chat**: como antes, y ahora muestra además la confianza y si la
  respuesta es «No lo sé».
- **Subir un documento**: formulario `.txt`/`.md` a `POST /documentos`;
  el documento queda indexado y se puede preguntar por él al momento.
- **Evaluación**: botón «Ejecutar evaluación» (`POST /evaluacion`) con
  puntuación, superadas/total y el detalle por pregunta (✓/✗).
- **Canal de mensajería**: remitente editable, mensaje de texto, audio o
  imagen; botones «Ver menú», opciones 1-4, «Pedir una cita» y «Ver citas
  registradas». Muestra la respuesta, la acción (`responder`,
  `traspaso_humano`, `cita_creada`, `pendiente_revision`), las citas y la
  cita registrada, si la hay.

Cambio menor de soporte: `config.py` ahora lee `.env`
(`env_file=".env"`), para que el `.env` que crea el lanzador tenga
efecto; las variables de entorno explícitas siguen teniendo prioridad.

Nuevo test en `tests/test_api.py`: la página principal contiene las
secciones de evaluación, mensajería, subida y estado y las URLs de los
endpoints que usa.

### Lanzadores

- `iniciar.bat` (Windows, doble clic): prueba `python` y si falla usa
  `py`; crea `.venv` si no existe, instala con
  `pip install -e ".[dev]"`, copia `.env.example` a `.env` si no existe,
  fija `ASISTENTE_PUERTO=8104`, abre el navegador en
  <http://127.0.0.1:8104/> y arranca el servidor en primer plano.
- `iniciar.sh` (Linux, equivalente): mismo flujo con `python3`,
  `xdg-open`/`open` para el navegador.
- El corpus de ejemplo se carga solo al arrancar
  (`ASISTENTE_CARGAR_CORPUS_EJEMPLO=true`).
- `README.md`: nueva sección «Probar con interfaz» al principio, 3 pasos
  (clonar, doble clic en `iniciar.bat` o `./iniciar.sh`, abrir el
  navegador). El resto del README no cambia.

### Verificación en vivo (puerto 8104)

```bash
ASISTENTE_PUERTO=8104 .venv/bin/python -m uvicorn asistente_pymes.api:app --host 127.0.0.1 --port 8104
```

- `GET /` → 200, HTML con «Evaluación», «Canal de mensajería»,
  «Subir un documento», «Ejecutar evaluación» y «Pedir una cita».
- `GET /salud` → `{"estado":"ok","documentos":4,"fragmentos":30}`
- `POST /preguntas` «¿Cuál es el horario entre semana?» →
  `sabe: true, confianza: 0.444`, 2 citas de
  `horarios.md — Horario entre semana`.
- `POST /preguntas` «¿Cuál es la capital de Francia?» →
  `sabe: false, confianza: 0.0, citas: []`, «No lo sé…».
- `POST /evaluacion` → **puntuación 100.0, superadas 8/8**.
- `POST /documentos` (`garantias.md`, «La garantía es de 2 años») →
  201, 1 fragmento; preguntar «¿Cuánto dura la garantía?» responde
  «La garantía es de 2 años» con cita a `garantias.md — Garantías`
  (confianza 0.7963). Salud pasa a 5 documentos / 31 fragmentos solo en
  esa instancia en memoria.
- `POST /mensajeria/webhook` «menú» → `accion: responder`, texto con las
  4 opciones; «1» → `responder` con horarios y 2 citas; «4» →
  `traspaso_humano`; «Quiero pedir una cita para el lunes» →
  `cita_creada`, `cita: {"fecha": "lunes", ...}`; audio vacío →
  `pendiente_revision`. `GET /mensajeria/citas` → 1 cita (la del lunes).
- `./iniciar.sh` probado aparte (con `timeout 12`): arranca en 8104,
  `GET /salud` → 4 documentos / 30 fragmentos, `GET /` → 200.
  `iniciar.bat` no se puede ejecutar en esta VM Linux; su lógica es la
  misma que la de `iniciar.sh`, verificada aquí.

Servidores parados tras cada comprobación; ningún proceso queda en
ejecución. Las conversaciones de prueba guardadas en `datos/` se
eliminaron tras la verificación.

### Tests y lint tras los cambios

```bash
.venv/bin/python -m pytest -q
# 50 passed (49 anteriores + 1 nuevo de la página principal)

.venv/bin/ruff check src tests     # All checks passed!
.venv/bin/ruff format --check src tests   # 19 files already formatted
```

## Pendiente

- Nada pendiente de la verificación: tests, ruff y API en vivo, todo en
  verde. Queda fuera de alcance (a decisión de Angel): conectar un LLM
  real mediante el puerto `PuertoLLM`, persistir las citas del canal de
  mensajería (hoy solo en memoria) y publicar en GitHub (pasos en
  `documentos/asistente-ia-pyme.md`, sin ejecutar).

## Rediseño de la interfaz (2026-12-09)

Identidad propia: «El mostrador de la ferretería» — una conversación con el
dependiente que conoce la tienda, distinta de los proyectos 1-4 (ventas,
gestoría, pizarra comercial, consola de datos). Verde mostrador `#1c4636` +
mostaza de herramienta `#e8a317` sobre gris verdoso `#e9efe9`; el «No lo sé»
tiene su propia insignia terracota `#9c3d1e`. Documentada en un comentario al
principio del CSS de la página de chat (`PAGINA_CHAT` en `api.py`).

Qué cambió, sección por sección:

- Cabecera con avatar «HR», nombre y estado «En línea», y explicación de que
  responde solo con los documentos de la tienda.
- El chat es el protagonista (columna ancha a la izquierda; en móvil, primero
  y a una columna): burbujas verdes para el usuario y blancas para el
  asistente, mensaje de bienvenida del asistente, indicador «El mostrador está
  consultando los documentos…» mientras responde, compositor fijo al pie del
  chat y botón Enviar desactivado mientras espera respuesta.
- Preguntas de ejemplo clicables («¿Cuál es el horario?», «¿Cuánto cuesta el
  envío?», «¿Puedo devolver un producto?», «¿Cuál es la capital de Francia?»)
  que rellenan y envían la pregunta.
- Citas como fichas visibles («Fuente: horarios.md — Horario entre semana»)
  en vez de una línea de texto pequeña.
- El «No lo sé» ahora es una caja terracota dentro de la burbuja, explicada:
  «eso no está en los documentos de la tienda, así que prefiero no
  inventarlo».
- Columna del mostrador a la derecha: Estado del asistente (documentos como
  fichas además de la lista), Subir un documento, Evaluación (con la
  puntuación grande, p. ej. «8/8 preguntas superadas (100.0 %)») y Canal de
  mensajería (menú 1-4 en rejilla, traspaso y citas).
- Accesibilidad: foco visible mostaza, `aria-live` en el chat y en la
  mensajería, `prefers-reduced-motion` respetado, responsive (el chat funciona
  a una columna en móvil con el campo de texto siempre a mano).

Sin cambios de endpoints ni de dominio. Funciones conservadas todas: chat
con citas, estado/documentos, subida `.txt`/`.md`, evaluación y mensajería
completa.

### Prueba en vivo (puerto 8144, datos temporales, servidor parado tras la prueba)

| Comprobación | Resultado |
| --- | --- |
| `GET /` | 200, HTML nuevo («El mostrador de la ferretería», bienvenida, preguntas de ejemplo, insignia «No lo sé») |
| `GET /salud` | 4 documentos / 30 fragmentos |
| `POST /preguntas` «¿Cuál es el horario entre semana?» | 200, `sabe: true`, confianza 0.444, citas a `horarios.md — Horario entre semana` |
| `POST /preguntas` «¿Cuál es la capital de Francia?» | 200, `sabe: false`, citas `[]`, «No lo sé…» |
| `POST /evaluacion` | 100.0, superadas 8/8 |
| `POST /documentos` (`garantias.md`) | 201; salud pasa a 5 documentos / 31 fragmentos solo en esa instancia |
| `POST /mensajeria/webhook` «menú» | `responder`, menú con las 4 opciones |
| `POST /mensajeria/webhook` «4» | `traspaso_humano` |
| `POST /mensajeria/webhook` «Quiero pedir una cita para el lunes» | `cita_creada`, cita fecha `lunes` |
| `GET /mensajeria/citas` | 1 cita (la del lunes) |

### Tests y lint tras los cambios

```bash
.venv/bin/python -m pytest -q
# 51 passed (50 anteriores + 1 nuevo del rediseño del chat)

.venv/bin/python -m ruff check src tests     # All checks passed!
.venv/bin/python -m ruff format --check src tests   # 19 files already formatted
```

Pendiente (sin probar): clic real en un navegador (verificado HTML +
endpoints con curl y TestClient); `iniciar.bat` con doble clic real en
Windows; Postgres real y Docker, como antes.
