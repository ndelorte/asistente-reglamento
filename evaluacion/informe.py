"""Corrige las respuestas guardadas y muestra los resultados. No llama a ningún modelo.

    python3 -m evaluacion.informe            # tabla de la medición
    python3 -m evaluacion.informe --fallas   # además, cada respuesta que no fue acierto
"""
from __future__ import annotations

import argparse
from collections import defaultdict
from statistics import median

from asistente.respuestas import FRAGMENTOS, controlar, elegir_fragmentos

from .correccion import corregir, resumir
from .correr import CON_IA, RESULTADOS, cargar_preguntas, leer, por_palabras

NOMBRES = {
    "palabras": "Búsqueda por palabras, sin IA",
    "minima": "Texto entero, instrucción mínima",
    "fragmentos": "Fragmentos buscados (RAG)",
    "completa": "Texto entero, reglas completas",
}


def filas_corregidas(grupo: str, nombre: str) -> dict[str, list[dict]]:
    preguntas = {p["id"]: p for p in cargar_preguntas(grupo)}
    filas = defaultdict(list)
    for p in preguntas.values():
        filas["palabras"].append({"pregunta": p, "salida": por_palabras(p["pregunta"])})
    for f in leer(RESULTADOS / f"{nombre}.jsonl"):
        filas[f["variante"]].append({"pregunta": preguntas[f["id"]], "salida": controlar(f)})
    for grupo_filas in filas.values():
        for f in grupo_filas:
            f["correccion"] = corregir(f["pregunta"], f["salida"])
    return {v: filas[v] for v in ["palabras", *CON_IA] if v in filas}


def fraccion(parte: int, total: int) -> str:
    porcentaje = f"{100 * parte / total:.1f}".replace(".", ",") if total else "-"
    return f"{parte}/{total} ({porcentaje} %)"


def tabla(filas: dict[str, list[dict]]) -> str:
    lineas = [
        "| Variante | Aciertos | Cita correcta | Sin respaldo | Se abstuvo de más | Dato incorrecto | Bloqueada "
        "| Citas que existen | Tokens de entrada | Segundos (mediana) |",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    for variante, grupo in filas.items():
        r = resumir(grupo)
        tokens = [f["salida"].get("tokens_entrada", 0) for f in grupo]
        segundos = f"{median(f['salida'].get('segundos', 0) for f in grupo):.1f}".replace(".", ",")
        lineas.append(
            f"| {NOMBRES[variante]} | {fraccion(r['aciertos'], r['respuestas'])} "
            f"| {fraccion(r['cita_correcta'], r['cita_esperada'])} | {r['sin respaldo']}/{r['sin_respuesta']} "
            f"| {r['se abstuvo']} | {r['incorrecta']} | {r['bloqueada']} "
            f"| {r['citas_existentes']}/{r['citas_total']} | {round(sum(tokens) / len(tokens))} | {segundos} |"
        )
    return "\n".join(lineas)


def tabla_por_tipo(filas: dict[str, list[dict]]) -> str:
    tipos = list(dict.fromkeys(f["pregunta"]["tipo"] for f in next(iter(filas.values()))))
    lineas = ["| Tipo | " + " | ".join(NOMBRES[v] for v in filas) + " |", "|---" * (len(filas) + 1) + "|"]
    for tipo in tipos:
        celdas = []
        for grupo in filas.values():
            r = resumir([f for f in grupo if f["pregunta"]["tipo"] == tipo])
            celdas.append(f"{r['aciertos']}/{r['respuestas']}")
        lineas.append(f"| {tipo.capitalize()} | " + " | ".join(celdas) + " |")
    return "\n".join(lineas)


def fragmentos_completos(grupo: str) -> str:
    """En cuántas preguntas la búsqueda trae todas las secciones que hacen falta para contestar."""
    preguntas = [p for p in cargar_preguntas(grupo) if p.get("citas")]
    completas = 0
    for p in preguntas:
        traidas = {s.id for s in elegir_fragmentos(p["pregunta"])}
        completas += all(traidas & set(alternativas) for alternativas in p["citas"])
    return f"Con {FRAGMENTOS} fragmentos, la búsqueda trae todo lo necesario en {completas}/{len(preguntas)} preguntas."


def main() -> None:
    opciones = argparse.ArgumentParser(description=__doc__)
    opciones.add_argument("grupo", nargs="?", choices=["ajuste", "medicion"], default="medicion")
    opciones.add_argument("--nombre", help="archivo de resultados; por defecto, el del grupo")
    opciones.add_argument("--fallas", action="store_true")
    args = opciones.parse_args()
    filas = filas_corregidas(args.grupo, args.nombre or args.grupo)
    print(tabla(filas), "\n\nAciertos por tipo de pregunta:\n", tabla_por_tipo(filas), "",
          fragmentos_completos(args.grupo), sep="\n")
    if args.fallas:
        for variante, grupo in filas.items():
            for f in grupo:
                c, s = f["correccion"], f["salida"]
                if c["resultado"] != "acierto" or c["cita_correcta"] is False:
                    citas = [(x["seccion"], x["problema"]) for x in s["citas"]]
                    print(f"\n[{variante}] {f['pregunta']['id']} {c['resultado']} cita_ok={c['cita_correcta']}\n"
                          f"  P: {f['pregunta']['pregunta']}\n  R: {s['respuesta']}\n  {citas}")


if __name__ == "__main__":
    main()
