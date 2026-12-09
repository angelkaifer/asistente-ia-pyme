"""Tokenización y búsqueda TF-IDF en local.

Implementación propia con la biblioteca estándar: no depende de ningún
servicio externo ni de modelos de embeddings. La búsqueda es determinista
y explicable: la puntuación es la similitud coseno entre vectores TF-IDF.
"""

from __future__ import annotations

import math
import re
import unicodedata

from .dominio import Fragmento

# Palabras vacías en español: no aportan significado a la búsqueda.
PALABRAS_VACIAS = frozenset(
    """
    a al algo alguien algunos algún alguna algunas alguno algunos ambos ante antes
    aquel aquella aquellos aquellas aunque así cada cual cuales cuando cuanto
    cuanta cuantas cuantos de del dentro desde después donde dos durante e el
    ella ellas ello ellos en entre era eran es esa esas ese eso esos esta estas
    este esto estos está están fue ha han hasta hay la las le les lo los más me
    mi mis mucho muchos nada ni no nos nosotros nuestra nuestras nuestro nuestros
    o otra otras otro otros para pero por porque pues que qué quien quienes se
    sea sean según si sin sobre su sus también tampoco te ti tu tus un una unas
    uno unos y ya yo
    """.split()
)

_TOKEN = re.compile(r"[a-z0-9]+")


def normalizar(texto: str) -> str:
    """Minúsculas sin tildes ni diéresis, para comparar sin distinción de acentos."""
    descompuesto = unicodedata.normalize("NFKD", texto.lower())
    return "".join(c for c in descompuesto if not unicodedata.combining(c))


def _raiz(termino: str) -> str:
    """Reduce un término a una raíz simple quitando el plural.

    Solo plurales regulares (``tornillos`` -> ``tornillo``,
    ``devoluciones`` -> ``devolucion``): suficiente para que la pregunta
    y el documento casen aunque uno use singular y el otro plural.
    """
    if len(termino) > 4 and termino.endswith("es"):
        return termino[:-2]
    if len(termino) > 3 and termino.endswith("s"):
        return termino[:-1]
    return termino


def tokenizar(texto: str) -> list[str]:
    """Divide un texto en términos significativos (sin palabras vacías)."""
    return [_raiz(t) for t in _TOKEN.findall(normalizar(texto)) if t not in PALABRAS_VACIAS]


class IndiceTFIDF:
    """Índice TF-IDF sobre fragmentos, con búsqueda por similitud coseno.

    El índice se reconstruye cada vez que cambia el corpus: con el volumen
    de documentos de una pyme (decenas o cientos) la reconstrucción es
    instantánea y evita mantener estado incremental.
    """

    def __init__(self, fragmentos: list[Fragmento]) -> None:
        self._fragmentos = list(fragmentos)
        self._idf: dict[str, float] = {}
        self._vectores: list[dict[str, float]] = []
        self._normas: list[float] = []
        self._construir()

    def _construir(self) -> None:
        """Calcula IDF y vectores TF-IDF normalizados por fragmento."""
        total = len(self._fragmentos)
        if total == 0:
            return
        frecuencias_doc: dict[str, int] = {}
        tokens_por_fragmento: list[list[str]] = []
        for fragmento in self._fragmentos:
            # Se indexa la sección junto al párrafo: la pregunta suele
            # mencionar el tema ("horario") y el párrafo solo el dato.
            tokens = tokenizar(f"{fragmento.seccion} {fragmento.texto}")
            tokens_por_fragmento.append(tokens)
            for termino in set(tokens):
                frecuencias_doc[termino] = frecuencias_doc.get(termino, 0) + 1
        # IDF suavizado: un término en todos los documentos sigue valiendo algo.
        self._idf = {
            termino: math.log(1 + total / frecuencia)
            for termino, frecuencia in frecuencias_doc.items()
        }
        for tokens in tokens_por_fragmento:
            vector: dict[str, float] = {}
            for termino in tokens:
                vector[termino] = vector.get(termino, 0.0) + 1.0
            for termino in vector:
                vector[termino] = (1 + math.log(vector[termino])) * self._idf[termino]
            norma = math.sqrt(sum(v * v for v in vector.values()))
            self._vectores.append(vector)
            self._normas.append(norma or 1.0)

    def buscar(self, consulta: str, limite: int = 3) -> list[tuple[Fragmento, float]]:
        """Devuelve los ``limite`` fragmentos más relevantes con su puntuación (0-1).

        La puntuación es la similitud coseno entre la consulta y el fragmento.
        """
        if limite < 1:
            raise ValueError("limite debe ser al menos 1")
        tokens = tokenizar(consulta)
        if not tokens or not self._fragmentos:
            return []
        vector_consulta: dict[str, float] = {}
        for termino in tokens:
            if termino in self._idf:
                vector_consulta[termino] = vector_consulta.get(termino, 0.0) + 1.0
        if not vector_consulta:
            return []
        for termino in vector_consulta:
            vector_consulta[termino] = (1 + math.log(vector_consulta[termino])) * self._idf[termino]
        norma_consulta = math.sqrt(sum(v * v for v in vector_consulta.values())) or 1.0
        puntuaciones: list[tuple[float, int]] = []
        for i, vector in enumerate(self._vectores):
            producto = sum(
                peso * vector.get(termino, 0.0) for termino, peso in vector_consulta.items()
            )
            similitud = producto / (norma_consulta * self._normas[i])
            if similitud > 0:
                puntuaciones.append((similitud, i))
        puntuaciones.sort(key=lambda par: par[0], reverse=True)
        return [(self._fragmentos[i], round(p, 4)) for p, i in puntuaciones[:limite]]

    def __len__(self) -> int:
        return len(self._fragmentos)
