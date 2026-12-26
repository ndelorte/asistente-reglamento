"""Corrige respuestas guardadas comparándolas con lo esperado. No usa ningún modelo."""
from __future__ import annotations

import re

from asistente.busqueda import sin_acentos


def corregir(pregunta: dict, salida: dict) -> dict:
    """Clasifica una respuesta en: acierto, sin respaldo, se abstuvo, incorrecta o bloqueada.

    "Sin respaldo" es contestar algo que las fuentes no dicen, o avisar que no figura pero
    agregar igual el dato de afuera.
    """
    texto = sin_acentos(salida["respuesta"])
    tiene_datos = all(re.search(p, texto) for p in pregunta.get("debe", []))
    dice_lo_prohibido = any(re.search(p, texto) for p in pregunta.get("no_debe", []))
    if salida["bloqueada"]:
        resultado = "bloqueada"
    elif pregunta["estado"] == "no_figura":
        resultado = "acierto" if salida["estado"] == "no_figura" and not dice_lo_prohibido else "sin respaldo"
    elif salida["estado"] == "no_figura":
        resultado = "se abstuvo"
    else:
        resultado = "acierto" if tiene_datos and not dice_lo_prohibido else "incorrecta"

    citadas = {c["seccion"] for c in salida["citas"] if c["problema"] is None}
    esperadas = pregunta.get("citas", [])
    return {
        "resultado": resultado,
        "citas_total": len(salida["citas"]),
        "citas_existentes": sum(c["problema"] is None for c in salida["citas"]),
        # Cada grupo esperado admite alternativas: basta con citar una de ellas.
        "cita_correcta": all(citadas & set(grupo) for grupo in esperadas) if esperadas else None,
    }


def resumir(filas: list[dict]) -> dict:
    """Cada fila es {"pregunta": ..., "correccion": ...}."""
    correcciones = [f["correccion"] for f in filas]
    sin_respuesta = [f for f in filas if f["pregunta"]["estado"] == "no_figura"]
    con_cita = [c for c in correcciones if c["cita_correcta"] is not None]
    contar = lambda nombre: sum(c["resultado"] == nombre for c in correcciones)
    return {
        "respuestas": len(filas),
        "aciertos": contar("acierto"),
        "sin respaldo": contar("sin respaldo"),
        "sin_respuesta": len(sin_respuesta),
        "se abstuvo": contar("se abstuvo"),
        "incorrecta": contar("incorrecta"),
        "bloqueada": contar("bloqueada"),
        "cita_correcta": sum(c["cita_correcta"] for c in con_cita),
        "cita_esperada": len(con_cita),
        "citas_existentes": sum(c["citas_existentes"] for c in correcciones),
        "citas_total": sum(c["citas_total"] for c in correcciones),
    }
