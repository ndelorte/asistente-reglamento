"""Comprueba que cada cita exista: que la sección esté en las fuentes y contenga esa frase."""
from __future__ import annotations

import re

from .fuentes import Seccion

LARGO_MINIMO = 8  # una frase de dos letras "existe" en cualquier lado y no prueba nada


def normalizar(texto: str) -> str:
    """Ignora solo diferencias de escritura: espacios, comillas, viñetas y mayúsculas."""
    texto = re.sub(r"[“”«»\"'‘’]", "", texto)
    texto = re.sub(r"(^|\n)\s*- ", " ", texto)
    return re.sub(r"\s+", " ", texto).strip().rstrip(".").lower()


def comprobar(cita: dict, secciones: dict[str, Seccion]) -> str | None:
    """Devuelve None si la cita es válida, o el motivo por el que no lo es."""
    seccion = secciones.get(cita["seccion"])
    if seccion is None:
        return "la sección no existe"
    frase = normalizar(cita["frase"])
    if len(frase) < LARGO_MINIMO:
        return "la frase es demasiado corta"
    # Sin letras ni cifras pegadas a los lados: "50.000 por equipo" no vale si el texto dice "$150.000".
    if not re.search(rf"(?<!\w)(?<!\d[.,]){re.escape(frase)}(?!\w)(?![.,]\d)", normalizar(seccion.texto)):
        return "la frase no está en esa sección"
    return None
