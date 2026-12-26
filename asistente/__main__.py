"""python3 -m asistente  →  abre la página en http://127.0.0.1:8000"""
from __future__ import annotations

import argparse
import webbrowser

from .servidor import crear_servidor


def main() -> None:
    opciones = argparse.ArgumentParser(prog="python3 -m asistente")
    opciones.add_argument("--puerto", type=int, default=8000)
    opciones.add_argument("--sin-navegador", action="store_true")
    args = opciones.parse_args()
    try:
        servidor = crear_servidor(args.puerto)
    except OSError:
        raise SystemExit(f"El puerto {args.puerto} está ocupado. Probá con --puerto 8001.")
    direccion = f"http://127.0.0.1:{args.puerto}"
    print(f"Asistente en {direccion} (Ctrl+C para cortar)")
    if not args.sin_navegador:
        webbrowser.open(direccion)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        print("\nListo.")


if __name__ == "__main__":
    main()
