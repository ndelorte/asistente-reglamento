"""Lee el reglamento y el fixture, y los parte en secciones que se pueden citar.

Cada sección tiene un identificador corto: "10.b" es el artículo 10, inciso b;
"F4.2" es el segundo partido de la fecha 4; "TABLA" es la tabla de posiciones.
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import date
from pathlib import Path

DATOS = Path(__file__).resolve().parent.parent / "datos"
DIAS = ["lunes", "martes", "miércoles", "jueves", "viernes", "sábado", "domingo"]


@dataclass(frozen=True)
class Seccion:
    id: str
    titulo: str
    texto: str


def leer_reglamento(contenido: str) -> list[Seccion]:
    """Formato: "# 10 TÍTULO" abre un artículo y "[10.b] texto" abre una sección."""
    secciones: list[Seccion] = []
    titulo = ""
    for bloque in re.split(r"\n\s*\n", contenido.strip()):
        if bloque.startswith("# "):
            numero, nombre = bloque[2:].split(" ", 1)
            titulo = f"Artículo {numero}: {nombre.capitalize()}"
            continue
        encabezado = re.match(r"\[(\d+(?:\.[a-z])?)\] ", bloque)
        if not encabezado:
            raise ValueError(f"Bloque sin identificador: {bloque[:60]!r}")
        secciones.append(Seccion(encabezado[1], titulo, bloque[encabezado.end():]))
    return secciones


def dia_legible(iso: str) -> str:
    dia = date.fromisoformat(iso)
    return f"{DIAS[dia.weekday()]} {dia:%d/%m/%Y}"


def tabla_de_posiciones(fixture: dict) -> list[dict]:
    """Puntos del artículo 11 (2 ganado, 1 perdido, 0 si no se presenta).

    El primer desempate, "partidos ganados y perdidos", se cuenta en parciales (dobles),
    como lo aplica el club. El fixture de ejemplo no trae sets ni games. La calcula el código para no pedirle cuentas al modelo.
    """
    tabla = {
        e: {"equipo": e, "jugados": 0, "ganados": 0, "perdidos": 0, "puntos": 0, "diferencia": 0}
        for e in fixture["equipos"]
    }
    for partido in fixture["partidos"]:
        if "parciales" not in partido:
            continue
        a, b = partido["parciales"]
        for equipo, propios, ajenos in zip(partido["equipos"], (a, b), (b, a)):
            fila = tabla[equipo]
            gano = propios > ajenos
            falto = partido.get("no_se_presento") == equipo
            fila["jugados"] += 1
            fila["ganados"] += gano
            fila["perdidos"] += not gano
            fila["puntos"] += 2 if gano else 0 if falto else 1
            fila["diferencia"] += propios - ajenos
    return sorted(tabla.values(), key=lambda f: (-f["puntos"], -f["diferencia"], f["equipo"]))


def leer_fixture(fixture: dict) -> list[Seccion]:
    categoria = fixture["categoria"]
    secciones: list[Seccion] = []
    orden: dict[int, int] = {}
    for partido in fixture["partidos"]:
        fecha = partido["fecha"]
        orden[fecha] = orden.get(fecha, 0) + 1
        a, b = partido["equipos"]
        texto = f"Fecha {fecha}, {dia_legible(partido['dia'])}, {partido['hora']} hs: {a} contra {b}. "
        if "parciales" not in partido:
            texto += "Pendiente."
        else:
            pa, pb = partido["parciales"]
            ganador, resultado = (a, f"{pa} a {pb}") if pa > pb else (b, f"{pb} a {pa}")
            texto += f"Ganó {ganador} {resultado} en parciales."
            if "no_se_presento" in partido:
                texto += f" {partido['no_se_presento']} no se presentó (WO general)."
        secciones.append(Seccion(f"F{fecha}.{orden[fecha]}", f"Fixture de {categoria}", texto))

    filas = [
        f"{i}. {f['equipo']}: {f['puntos']} puntos, {f['jugados']} jugados, {f['ganados']} ganados, "
        f"{f['perdidos']} perdidos, diferencia de parciales {f['diferencia']:+d}."
        for i, f in enumerate(tabla_de_posiciones(fixture), 1)
    ]
    al = dia_legible(fixture["actualizado_al"])
    criterio = "Se ordena por puntos y, si hay empate, por diferencia entre parciales ganados y perdidos."
    secciones.append(Seccion("TABLA", f"Posiciones de {categoria} al {al}", "\n".join([criterio, *filas])))
    return secciones


def cargar() -> tuple[list[Seccion], str]:
    """Devuelve todas las secciones y la fecha a la que están actualizados los datos."""
    fixture = json.loads((DATOS / "fixture.json").read_text(encoding="utf-8"))
    reglamento = leer_reglamento((DATOS / "reglamento.txt").read_text(encoding="utf-8"))
    return reglamento + leer_fixture(fixture), dia_legible(fixture["actualizado_al"])
