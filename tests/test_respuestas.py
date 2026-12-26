import json
from pathlib import Path
from types import SimpleNamespace

import pytest

from asistente import modelo
from asistente.respuestas import FRAGMENTOS, POR_ID, SECCIONES, armar_fuentes, controlar, elegir_fragmentos, responder

BUENA = {"seccion": "4.b", "frase": "$150.000 por equipo"}
MALA = {"seccion": "4.b", "frase": "gratis para equipos nuevos"}


def salida(estado="responde", citas=()):
    return {"estado": estado, "respuesta": "texto", "citas": list(citas)}


@pytest.mark.parametrize("respuesta, bloqueada", [
    (salida(citas=[BUENA]), False),
    (salida(citas=[BUENA, MALA]), True),  # una sola cita falsa alcanza para bloquear
    (salida(citas=[]), True),  # afirma algo sin citar nada
    (salida("no_figura"), False),
    (salida("no_figura", [MALA]), True),
])
def test_bloquea_lo_que_no_tiene_respaldo(respuesta, bloqueada):
    assert controlar(respuesta)["bloqueada"] is bloqueada


def test_cada_variante_manda_lo_que_dice():
    pedidos = {}
    for variante in ("completa", "minima", "fragmentos"):
        def falso(instrucciones, pregunta, variante=variante):
            pedidos[variante] = instrucciones
            return salida(citas=[BUENA])
        responder("¿Cuánto sale la inscripción?", variante, falso)
    assert armar_fuentes(SECCIONES) in pedidos["completa"]
    assert armar_fuentes(SECCIONES) in pedidos["minima"]
    assert "Reglas:" in pedidos["completa"] and "Reglas:" not in pedidos["minima"]
    assert pedidos["fragmentos"].count("\n[") <= FRAGMENTOS


def test_los_fragmentos_traen_lo_buscado():
    assert POR_ID["F4.1"] in elegir_fragmentos("¿Cuándo juega Drop contra Slice?")
    assert elegir_fragmentos("xyzxyz") == []


def test_saca_las_claves_que_cobrarian_aparte():
    limpio = modelo.entorno_sin_claves({"ANTHROPIC_API_KEY": "x", "CLAUDE_CODE_USE_BEDROCK": "1", "PATH": "/bin"})
    assert limpio == {"PATH": "/bin", "ENABLE_CLAUDEAI_MCP_SERVERS": "false"}


def test_la_llamada_va_aislada_y_sin_claves(monkeypatch):
    visto = {}

    def falso(comando, **opciones):
        archivo = Path(comando[comando.index("--system-prompt-file") + 1])
        visto.update(opciones, comando=comando, instrucciones=archivo.read_text(encoding="utf-8"))
        return SimpleNamespace(stdout=json.dumps({"structured_output": salida()}), stderr="")

    monkeypatch.setenv("ANTHROPIC_API_KEY", "x")
    monkeypatch.setattr(modelo.subprocess, "run", falso)
    modelo.preguntar("reglas", "¿Cuánto sale?")

    assert "ANTHROPIC_API_KEY" not in visto["env"]
    assert (visto["input"], visto["instrucciones"]) == ("¿Cuánto sale?", "reglas")
    assert not Path(visto["cwd"]).exists()  # carpeta temporal: Claude Code no arranca dentro de un proyecto
    comando = visto["comando"]
    assert {"--safe-mode", "--restricted", "--strict-mcp-config"} <= set(comando)
    assert comando[comando.index("--tools") + 1] == ""


def test_lee_la_salida_de_claude_code():
    cruda = {"is_error": False, "structured_output": salida(citas=[BUENA]), "duration_ms": 2040,
             "modelUsage": {"claude-x": {"inputTokens": 2, "cacheReadInputTokens": 90, "outputTokens": 7}}}
    leida = modelo.leer_salida(json.dumps(cruda))
    assert (leida["estado"], leida["modelo"], leida["tokens_entrada"], leida["segundos"]) == ("responde", "claude-x", 92, 2.0)


@pytest.mark.parametrize("cruda", [
    "no es json",
    json.dumps({"is_error": True, "result": "límite de uso"}),
    json.dumps({"is_error": False, "result": "texto suelto"}),
    "[]",
])
def test_una_salida_sin_respuesta_es_un_error(cruda):
    with pytest.raises(modelo.ErrorModelo):
        modelo.leer_salida(cruda)
