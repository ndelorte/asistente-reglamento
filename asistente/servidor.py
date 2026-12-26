"""Página local. Escucha solo en esta computadora: cada pregunta gasta el uso de Claude de su dueño."""
from __future__ import annotations

import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .modelo import ErrorModelo
from .respuestas import POR_ID, responder

PAGINA = Path(__file__).with_name("pagina.html")
LARGO_MAXIMO = 500


def para_mostrar(salida: dict) -> dict:
    """Si una cita no se pudo comprobar, o falta, la respuesta no sale del servidor."""
    if salida["bloqueada"]:
        return {"estado": "bloqueada", "respuesta": "", "citas": []}
    citas = [
        {"seccion": c["seccion"], "frase": c["frase"], "titulo": POR_ID[c["seccion"]].titulo,
         "texto": POR_ID[c["seccion"]].texto}
        for c in salida["citas"]
    ]
    respuesta = salida["respuesta"].replace("**", "")  # a veces el modelo usa negritas de Markdown
    return {"estado": salida["estado"], "respuesta": respuesta, "citas": citas}


class Pedidos(BaseHTTPRequestHandler):
    timeout = 10  # corta conexiones que prometen un cuerpo y no lo mandan

    def do_GET(self) -> None:
        if self.path != "/":
            return self.enviar(404, {"error": "No existe."})
        self.enviar(200, PAGINA.read_bytes(), "text/html; charset=utf-8")

    def do_POST(self) -> None:
        if self.path != "/preguntar":
            return self.enviar(404, {"error": "No existe."})
        # Otra web abierta en el navegador podría mandar pedidos acá y gastar el uso de Claude.
        # El navegador no la deja usar este Content-Type, y el Host descarta dominios ajenos.
        anfitrion = self.headers.get("Host", "").rsplit(":", 1)[0]
        if anfitrion not in ("localhost", "127.0.0.1") or self.headers.get("Content-Type") != "application/json":
            return self.enviar(403, {"error": "Pedido no permitido."})
        try:
            largo = int(self.headers.get("Content-Length", 0))
            pregunta = json.loads(self.rfile.read(max(0, min(largo, 10_000))))["pregunta"].strip()
        except (ValueError, KeyError, TypeError, AttributeError):
            return self.enviar(400, {"error": "Pedido mal armado."})
        if not 0 < len(pregunta) <= LARGO_MAXIMO:
            return self.enviar(400, {"error": f"Escribí una pregunta de hasta {LARGO_MAXIMO} caracteres."})
        try:
            self.enviar(200, para_mostrar(responder(pregunta)))
        except ErrorModelo as error:
            self.enviar(502, {"error": f"No pude consultar a Claude: {error}"})

    def enviar(self, codigo: int, contenido: dict | bytes, tipo: str = "application/json") -> None:
        cuerpo = contenido if isinstance(contenido, bytes) else json.dumps(contenido, ensure_ascii=False).encode()
        self.send_response(codigo)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(cuerpo)))
        self.end_headers()
        self.wfile.write(cuerpo)

    def log_message(self, *_: object) -> None:
        pass


def crear_servidor(puerto: int) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("127.0.0.1", puerto), Pedidos)
