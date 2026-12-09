"""Evaluación del asistente con preguntas de prueba y respuesta esperada.

Cada pregunta de prueba indica las palabras clave que la respuesta
correcta debe contener. La puntuación es el porcentaje de preguntas
superadas; el informe detalla qué falló para poder mejorar el corpus.
"""

from __future__ import annotations

from dataclasses import dataclass

from .aplicacion import ServicioAsistente

# Palabras clave en minúsculas y sin tildes: la comparación normaliza igual.
PREGUNTAS_EVALUACION: list[dict] = [
    {
        "pregunta": "¿Cuál es el horario de la ferretería entre semana?",
        "esperado": ["lunes", "viernes", "8:30", "19:00"],
        "tema": "horarios",
    },
    {
        "pregunta": "¿Abrís los sábados?",
        "esperado": ["sábado", "9:00", "13:00"],
        "tema": "horarios",
    },
    {
        "pregunta": "¿Cuánto cuesta un tornillo de acero?",
        "esperado": ["0,15", "tornillo"],
        "tema": "tarifas",
    },
    {
        "pregunta": "¿Cuánto cuesta el envío a domicilio?",
        "esperado": ["4,95", "gratis", "60"],
        "tema": "tarifas",
    },
    {
        "pregunta": "¿Puedo devolver un producto si no me sirve?",
        "esperado": ["30 días", "devolver"],
        "tema": "devoluciones",
    },
    {
        "pregunta": "¿Cómo se hace el reembolso de una devolución?",
        "esperado": ["reembolso", "mismo método"],
        "tema": "devoluciones",
    },
    {
        "pregunta": "¿Hacéis cortes de madera a medida?",
        "esperado": ["corte", "madera", "gratis"],
        "tema": "servicios",
    },
    {
        "pregunta": "¿Cuál es la capital de Francia?",
        "esperado": [],
        "tema": "fuera de corpus",
        "debe_no_saber": True,
    },
]


@dataclass
class ResultadoEvaluacion:
    """Resultado de una pregunta de la evaluación."""

    pregunta: str
    tema: str
    superada: bool
    respuesta: str
    detalle: str


def evaluar(servicio: ServicioAsistente) -> dict:
    """Ejecuta las preguntas de prueba y devuelve el informe de puntuación."""
    from .busqueda import normalizar

    resultados: list[ResultadoEvaluacion] = []
    for caso in PREGUNTAS_EVALUACION:
        respuesta = servicio.responder(caso["pregunta"])
        texto = normalizar(respuesta.texto)
        if caso.get("debe_no_saber"):
            superada = not respuesta.sabe
            detalle = (
                "dice que no lo sabe" if superada else "respondió en vez de decir que no lo sabe"
            )
        else:
            faltan = [clave for clave in caso["esperado"] if normalizar(clave) not in texto]
            superada = not faltan and respuesta.sabe
            detalle = (
                "contiene todas las claves esperadas"
                if superada
                else f"faltan claves: {', '.join(faltan) or 'respuesta sin citas'}"
            )
        resultados.append(
            ResultadoEvaluacion(
                pregunta=caso["pregunta"],
                tema=caso["tema"],
                superada=superada,
                respuesta=respuesta.texto,
                detalle=detalle,
            )
        )
    superadas = sum(1 for r in resultados if r.superada)
    return {
        "total": len(resultados),
        "superadas": superadas,
        "puntuacion": round(100 * superadas / len(resultados), 1) if resultados else 0.0,
        "resultados": [
            {
                "pregunta": r.pregunta,
                "tema": r.tema,
                "superada": r.superada,
                "detalle": r.detalle,
                "respuesta": r.respuesta,
            }
            for r in resultados
        ],
    }
