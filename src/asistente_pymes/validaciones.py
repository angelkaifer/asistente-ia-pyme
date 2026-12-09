"""Validación centralizada.

Toda la validación de tipos y valores vive aquí, una sola vez.
Las propiedades y los constructores delegan en estas funciones.
"""

from __future__ import annotations

import re


def _is_str(valor: object, campo: str) -> str:
    """Devuelve ``valor`` si es una cadena no vacía, si no lanza TypeError/ValueError."""
    if not isinstance(valor, str):
        raise TypeError(f"{campo} debe ser una cadena, no {type(valor).__name__}")
    if not valor.strip():
        raise ValueError(f"{campo} no puede estar vacío")
    return valor.strip()


def _is_float(valor: object, campo: str) -> float:
    """Devuelve ``valor`` como float si es numérico, si no lanza TypeError."""
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        raise TypeError(f"{campo} debe ser un número, no {type(valor).__name__}")
    return float(valor)


def validar_texto(valor: object, campo: str) -> str:
    """Valida una cadena no vacía y la devuelve sin espacios sobrantes."""
    return _is_str(valor, campo)


def validar_rango(valor: object, campo: str, minimo: float, maximo: float) -> float:
    """Valida que un número esté dentro de [minimo, maximo] y lo devuelve."""
    numero = _is_float(valor, campo)
    if not (minimo <= numero <= maximo):
        raise ValueError(f"{campo} debe estar entre {minimo} y {maximo}, no {numero}")
    return numero


def validar_extension(nombre_archivo: str, permitidas: tuple[str, ...]) -> str:
    """Valida que el nombre de archivo tenga una extensión permitida."""
    nombre = _is_str(nombre_archivo, "nombre_archivo")
    extension = nombre.rsplit(".", 1)[-1].lower() if "." in nombre else ""
    if extension not in permitidas:
        raise ValueError(
            f"Extensión no admitida: .{extension or '(sin extensión)'}; "
            f"permitidas: {', '.join('.' + e for e in permitidas)}"
        )
    return nombre


def validar_identificador(valor: object, campo: str) -> str:
    """Valida un identificador (letras, dígitos, guiones y guiones bajos)."""
    texto = _is_str(valor, campo)
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", texto):
        raise ValueError(f"{campo} tiene caracteres no admitidos: {texto!r}")
    return texto


def validar_opcion(valor: object, campo: str, permitidas: tuple[str, ...]) -> str:
    """Valida que una cadena sea una de las opciones permitidas."""
    texto = _is_str(valor, campo)
    if texto not in permitidas:
        raise ValueError(f"{campo} debe ser una de {', '.join(permitidas)}, no {texto!r}")
    return texto
