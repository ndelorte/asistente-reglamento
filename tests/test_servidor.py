import json
import threading
from http.client import HTTPConnection

import pytest

from asistente import servidor
from asistente.modelo import ErrorModelo
from asistente.respuestas import controlar

JSON = {"Content-Type": "application/json"}


@pytest.fixture
def pedir(monkeypatch):
    def falso(pregunta):
        if pregunta == "error":
            raise ErrorModelo("límite de uso")
        frase = "un invento cualquiera" if pregunta == "cita falsa" else "$150.000 por equipo"
        return controlar({"estado": "responde", "respuesta": "Sale **$150.000**", "citas": [{"seccion": "4.b", "frase": frase}]})

    monkeypatch.setattr(servidor, "responder", falso)
    http = servidor.crear_servidor(0)
    threading.Thread(target=http.serve_forever, daemon=True).start()

    def hacer(metodo, ruta, cuerpo=None, encabezados=JSON):
        conexion = HTTPConnection("127.0.0.1", http.server_port, timeout=5)
        conexion.request(metodo, ruta, None if cuerpo is None else json.dumps(cuerpo), encabezados)
        r = conexion.getresponse()
        return r.status, r.read().decode()

    yield hacer
    http.shutdown()
    http.server_close()


def test_escucha_solo_en_esta_computadora():
    http = servidor.crear_servidor(0)
    http.server_close()
    assert http.server_address[0] == "127.0.0.1"


def test_sirve_la_pagina(pedir):
    codigo, html = pedir("GET", "/")
    assert codigo == 200 and "Preguntale al reglamento" in html


def test_devuelve_la_respuesta_con_el_texto_citado(pedir):
    codigo, cuerpo = pedir("POST", "/preguntar", {"pregunta": "¿Cuánto sale?"})
    r = json.loads(cuerpo)
    assert r["respuesta"] == "Sale $150.000"
    assert codigo == 200 and r["citas"][0]["texto"].startswith("El valor de la inscripción")


def test_una_cita_falsa_no_llega_a_la_pagina(pedir):
    _, cuerpo = pedir("POST", "/preguntar", {"pregunta": "cita falsa"})
    assert json.loads(cuerpo) == {"estado": "bloqueada", "respuesta": "", "citas": []}


@pytest.mark.parametrize("cuerpo", [{"pregunta": "  "}, {"pregunta": "a" * 501}, {"pregunta": 3}, {}, []])
def test_rechaza_pedidos_mal_armados(pedir, cuerpo):
    assert pedir("POST", "/preguntar", cuerpo)[0] == 400


@pytest.mark.parametrize("encabezados", [
    {"Content-Type": "text/plain"},
    {**JSON, "Host": "otra-web.com"},
])
def test_rechaza_pedidos_de_otras_paginas(pedir, encabezados):
    assert pedir("POST", "/preguntar", {"pregunta": "hola"}, encabezados)[0] == 403


def test_avisa_si_claude_falla(pedir):
    codigo, cuerpo = pedir("POST", "/preguntar", {"pregunta": "error"})
    assert codigo == 502 and "límite de uso" in cuerpo
