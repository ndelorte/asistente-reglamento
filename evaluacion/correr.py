"""Hace las preguntas a cada variante y guarda las respuestas crudas en evaluacion/resultados/.

    python3 -m evaluacion.correr ajuste
    python3 -m evaluacion.correr medicion --repeticiones 3

Consume el límite de uso de la suscripción de Claude de quien lo corre. Si se corta, al volver a
correrlo sigue desde donde quedó.
"""
from __future__ import annotations

import argparse
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path

from asistente.modelo import ErrorModelo
from asistente.respuestas import BUSCADOR, controlar, responder

CARPETA = Path(__file__).resolve().parent
RESULTADOS = CARPETA / "resultados"
CON_IA = ["minima", "fragmentos", "completa"]
UMBRAL = 6.0  # puntaje mínimo de la búsqueda por palabras; elegido con las preguntas de ajuste


def cargar_preguntas(grupo: str) -> list[dict]:
    preguntas = json.loads((CARPETA / "preguntas.json").read_text(encoding="utf-8"))
    return [p for p in preguntas if p["grupo"] == grupo]


def por_palabras(pregunta: str) -> dict:
    """Referencia sin IA: devuelve entera la sección más parecida, o "no figura" si se parece poco."""
    puntaje, seccion = BUSCADOR.buscar(pregunta, 1)[0]
    if puntaje < UMBRAL:
        return controlar({"estado": "no_figura", "respuesta": "No encontré nada parecido.", "citas": []})
    cita = {"seccion": seccion.id, "frase": seccion.texto}
    return controlar({"estado": "responde", "respuesta": seccion.texto, "citas": [cita]})


def leer(archivo: Path) -> list[dict]:
    if not archivo.exists():
        return []
    return [json.loads(linea) for linea in archivo.read_text(encoding="utf-8").splitlines()]


def main() -> None:
    opciones = argparse.ArgumentParser(description=__doc__)
    opciones.add_argument("grupo", choices=["ajuste", "medicion"])
    opciones.add_argument("--repeticiones", type=int, default=1)
    opciones.add_argument("--variantes", nargs="+", choices=CON_IA, default=CON_IA)
    opciones.add_argument("--nombre", help="nombre del archivo; por defecto, el del grupo")
    args = opciones.parse_args()

    archivo = RESULTADOS / f"{args.nombre or args.grupo}.jsonl"
    hechas = {(f["variante"], f["id"], f["repeticion"]) for f in leer(archivo)}
    pendientes = [
        (variante, p, r)
        for r in range(1, args.repeticiones + 1)
        for p in cargar_preguntas(args.grupo)
        for variante in args.variantes
        if (variante, p["id"], r) not in hechas
    ]
    print(f"{len(hechas)} respuestas guardadas, {len(pendientes)} por hacer.")

    def hacer(tarea):
        variante, p, r = tarea
        return variante, p, r, responder(p["pregunta"], variante)

    with archivo.open("a", encoding="utf-8") as salida, ThreadPoolExecutor(8) as hilos:
        try:
            for i, (variante, p, r, respuesta) in enumerate(hilos.map(hacer, pendientes), 1):
                fila = {"variante": variante, "id": p["id"], "repeticion": r,
                        "cuando": datetime.now().isoformat(timespec="seconds"), **respuesta}
                salida.write(json.dumps(fila, ensure_ascii=False) + "\n")
                salida.flush()
                if i % 20 == 0:
                    print(f"  {i}/{len(pendientes)}", flush=True)
        except ErrorModelo as error:
            hilos.shutdown(cancel_futures=True)
            raise SystemExit(f"Corte: {error}\nLo hecho quedó guardado; volvé a correr para seguir.")
    print(f"Listo: {archivo}")


if __name__ == "__main__":
    main()
