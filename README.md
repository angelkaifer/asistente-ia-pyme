# Asistente de IA para pyme (RAG local)

Asistente que responde preguntas sobre una empresa **citando los documentos
de la empresa** (manuales, tarifas, FAQs). Funciona 100 % en local: la
búsqueda es TF-IDF con la biblioteca estándar y las respuestas son
extractivas, a partir de los fragmentos recuperados. No llama a ninguna API
de IA externa ni necesita claves.

Cuando la pregunta no está en los documentos, dice explícitamente
**«No lo sé»** en lugar de inventar una respuesta.

## Probar con interfaz

1. Clona el repositorio:
   ```bash
   git clone https://github.com/angelkaifer/asistente-ia-pyme.git
   cd asistente-ia-pyme
   ```
2. Haz doble clic en `iniciar.bat` (Windows) o ejecuta `./iniciar.sh` (Linux).
3. Abre el navegador en <http://127.0.0.1:8104/> (se abre solo).

Desde la web se prueba todo: preguntas con citas, subir documentos,
evaluación (8 preguntas) y canal de mensajería (menú 1-4, traspaso a una
persona, citas, audio/imagen pendientes de revisión).

## Qué hace

- Sube documentos `.txt` y `.md` y los indexa (por secciones y párrafos).
- Responde preguntas citando el documento y la sección de origen.
- Dice que no lo sabe cuando la información no está en el corpus.
- Registra las conversaciones en JSON (`datos/`).
- Web sencilla de chat en `/` y API REST en `/docs`.
- Evaluación incluida: 8 preguntas de prueba con respuesta esperada y
  puntuación (`POST /evaluacion`).
- Canal de mensajería (`POST /mensajeria/webhook`): menú numerado,
  respuestas FAQ con citas, traspaso a una persona y registro de citas.

## Corpus de ejemplo

Empresa ficticia: **Ferretería Hermanos Ruiz S.L.** (Sevilla), en
`examples/corpus/`:

| Documento | Contenido |
|---|---|
| `horarios.md` | Horario entre semana, sábados, festivos y agosto |
| `tarifas.md` | Tornillería, herramientas y envíos |
| `devoluciones.md` | Plazo de 30 días, reembolso y excepciones |
| `faq.txt` | Corte de madera a medida y pedidos especiales |

## Instalación

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
```

## Uso

```bash
# Arrancar la API (carga el corpus de ejemplo)
asistente-api
# o bien:
uvicorn asistente_pymes.api:app --reload

# Preguntar (en otra terminal)
curl -X POST http://127.0.0.1:8000/preguntas \
  -H 'Content-Type: application/json' \
  -d '{"pregunta": "¿Cuál es el horario entre semana?"}'

# Pregunta fuera del corpus: responde que no lo sabe
curl -X POST http://127.0.0.1:8000/preguntas \
  -H 'Content-Type: application/json' \
  -d '{"pregunta": "¿Cuál es la capital de Francia?"}'

# Subir un documento
curl -X POST http://127.0.0.1:8000/documentos \
  -F "archivo=@examples/corpus/horarios.md"

# Evaluación (puntuación sobre 8 preguntas de prueba)
curl -X POST http://127.0.0.1:8000/evaluacion

# Canal de mensajería: pedir el menú y elegir la opción 1 (horarios)
curl -X POST http://127.0.0.1:8000/mensajeria/webhook \
  -H 'Content-Type: application/json' \
  -d '{"remitente": "cliente-1", "texto": "menú"}'
curl -X POST http://127.0.0.1:8000/mensajeria/webhook \
  -H 'Content-Type: application/json' \
  -d '{"remitente": "cliente-1", "texto": "1"}'

# Pedir una cita (queda registrada en memoria)
curl -X POST http://127.0.0.1:8000/mensajeria/webhook \
  -H 'Content-Type: application/json' \
  -d '{"remitente": "cliente-1", "texto": "Quiero pedir una cita para el lunes"}'
curl http://127.0.0.1:8000/mensajeria/citas
```

La web de chat está en <http://127.0.0.1:8000/> y la documentación
interactiva de la API en <http://127.0.0.1:8000/docs>.

## Canal de mensajería

El asistente también atiende por un canal de mensajería genérico, sin
depender de ningún proveedor concreto: cualquier canal puede reenviar los
mensajes entrantes al webhook y devolver la respuesta al remitente.

Contrato del webhook (`POST /mensajeria/webhook`):

```json
{"remitente": "cliente-1", "texto": "¿Cuál es el horario?", "tipo": "texto"}
```

- `remitente`: identificador del remitente (obligatorio).
- `texto`: texto del mensaje (obligatorio en mensajes de texto; puede
  venir vacío en audio o imagen).
- `tipo`: `texto` (por defecto), `audio` o `imagen`.

La respuesta incluye el texto, la acción a realizar y las citas:

```json
{"respuesta": "…", "accion": "responder", "citas": [{"documento": "…", "seccion": "…", "fragmento": "…"}], "cita": null}
```

Acciones posibles:

| Acción | Significado |
|---|---|
| `responder` | Enviar el texto al remitente (respuesta FAQ con citas, menú, o «No lo sé» con ofrecimiento de traspaso) |
| `traspaso_humano` | Derivar la conversación a una persona del equipo |
| `cita_creada` | Confirmar la cita registrada (en `cita`: fecha, asunto, remitente) |
| `pendiente_revision` | Audio o imagen recibido, a la espera de que lo revise una persona |

El menú numerado se abre escribiendo `menú`: 1 horarios, 2 tarifas,
3 devoluciones, 4 hablar con una persona. También se acepta el número
directo sin pedir el menú antes. Las palabras «persona», «humano» y
«agente» derivan a una persona en cualquier momento, y «cita» o
«reserva» registran una cita con la fecha mencionada (día de la semana,
«hoy», «mañana» o fecha `dd/mm`; si no hay fecha, «a convenir»).

El audio y la imagen **no** se transcriben ni se interpretan: el
asistente responde que lo revisará una persona, sin inventar contenido.
Las citas se guardan solo en memoria y se consultan en
`GET /mensajeria/citas`.

## Configuración

Variables de entorno con prefijo `ASISTENTE_` (ver `.env.example`):

| Variable | Defecto | Descripción |
|---|---|---|
| `ASISTENTE_PUERTO` | `8000` | Puerto de la API |
| `ASISTENTE_UMBRAL_CONFIANZA` | `0.15` | Similitud mínima para responder |
| `ASISTENTE_MAX_FRAGMENTOS` | `3` | Fragmentos citados por respuesta |
| `ASISTENTE_CARGAR_CORPUS_EJEMPLO` | `true` | Cargar `examples/corpus` al arrancar |
| `ASISTENTE_DIRECTORIO_DATOS` | `datos` | Donde se guardan las conversaciones |

## Arquitectura

```
src/asistente_pymes/
├── dominio.py        # Documento, Fragmento, Cita, Respuesta, Conversacion (puro)
├── validaciones.py   # Validación centralizada, una sola vez
├── busqueda.py       # Tokenización y TF-IDF (solo biblioteca estándar)
├── mensajeria.py     # Mensaje entrante, menú numerado, citas, traspaso (puro)
├── puertos.py        # PuertoLLM (opcional) y PuertoRepositorioConversaciones
├── aplicacion.py     # ServicioAsistente: indexar, responder, registrar, mensajería
├── persistencia.py   # Conversaciones en JSON
├── config.py         # Ajustes por entorno (pydantic-settings)
├── api.py            # FastAPI + web de chat (transporte fino)
└── main.py           # Punto de entrada (uvicorn)
```

El dominio no conoce FastAPI ni archivos: la lógica se prueba sin
servidor. El puerto `PuertoLLM` permite conectar después un LLM externo
(OpenAI, Anthropic, un modelo local...) sin tocar el dominio: el LLM solo
redactaría a partir de los fragmentos recuperados.

## Desarrollo

```bash
pytest            # pruebas (memoria, sin servicios externos)
ruff check src tests
ruff format --check src tests
```

## Licencia

EUPL-1.2. Autor: Angel.
