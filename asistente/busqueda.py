"""Búsqueda por palabras (BM25), sin IA. Se usa como referencia y en la variante con fragmentos."""
from __future__ import annotations

import math
import re
import unicodedata
from collections import Counter

from .fuentes import Seccion

VACIAS = set(
    "a al algo ante antes como con cual cuando cuanto de del el en entre es esta este hay la las le lo los "
    "mas me mi muy no nos o para pero por porque que quien se si sin sobre son su sus tiene un una uno y ya".split()
)


def sin_acentos(texto: str) -> str:
    descompuesto = unicodedata.normalize("NFD", texto.lower())
    return "".join(c for c in descompuesto if unicodedata.category(c) != "Mn")


def palabras(texto: str) -> list[str]:
    """Raíz aproximada: las primeras 5 letras, así "inscribir" e "inscripción" quedan cerca."""
    return [p[:5] for p in re.findall(r"[a-z0-9]+", sin_acentos(texto)) if p not in VACIAS]


class Buscador:
    K1, B = 1.5, 0.75  # valores habituales de BM25, sin ajustar

    def __init__(self, secciones: list[Seccion]):
        self.secciones = secciones
        self.conteos = [Counter(palabras(f"{s.titulo} {s.texto}")) for s in secciones]
        self.largos = [sum(c.values()) for c in self.conteos]
        self.promedio = sum(self.largos) / len(self.largos)
        apariciones = Counter(p for c in self.conteos for p in c)
        n = len(secciones)
        self.idf = {p: math.log(1 + (n - a + 0.5) / (a + 0.5)) for p, a in apariciones.items()}

    def buscar(self, consulta: str, cuantas: int) -> list[tuple[float, Seccion]]:
        terminos = set(palabras(consulta))
        puntajes = []
        for seccion, conteo, largo in zip(self.secciones, self.conteos, self.largos):
            ajuste = self.K1 * (1 - self.B + self.B * largo / self.promedio)
            puntaje = sum(
                self.idf[p] * conteo[p] * (self.K1 + 1) / (conteo[p] + ajuste) for p in terminos if p in conteo
            )
            puntajes.append((puntaje, seccion))
        return sorted(puntajes, key=lambda x: -x[0])[:cuantas]
