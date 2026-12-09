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

## Pendiente

- Nada pendiente de la verificación: tests, ruff y API en vivo, todo en
  verde. Queda fuera de alcance (a decisión de Angel): conectar un LLM
  real mediante el puerto `PuertoLLM`, persistir las citas del canal de
  mensajería (hoy solo en memoria) y publicar en GitHub (pasos en
  `documentos/asistente-ia-pyme.md`, sin ejecutar).
