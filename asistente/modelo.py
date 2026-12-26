"""Llama a Claude a través de Claude Code (`claude -p`), con el login de quien lo corre."""
from __future__ import annotations

import json
import os
import subprocess
import tempfile
from pathlib import Path

MODELO = "claude-sonnet-5-6"
ESFUERZO = "low"
ESPERA = 120

ESQUEMA = {
    "type": "object",
    "properties": {
        "estado": {"type": "string", "enum": ["responde", "no_figura"]},
        "respuesta": {"type": "string"},
        "citas": {
            "type": "array",
            "items": {
                "type": "object",
                "properties": {"seccion": {"type": "string"}, "frase": {"type": "string"}},
                "required": ["seccion", "frase"],
                "additionalProperties": False,
            },
        },
    },
    "required": ["estado", "respuesta", "citas"],
    "additionalProperties": False,
}


class ErrorModelo(Exception):
    """No hubo una respuesta usable: falta el programa, no hay login, límite de uso, etc."""


def entorno_sin_claves(entorno: dict[str, str]) -> dict[str, str]:
    """Una API key en el entorno le ganaría a la suscripción y cobraría aparte: se saca."""
    limpio = {k: v for k, v in entorno.items() if not k.startswith(("ANTHROPIC_", "CLAUDE_CODE_USE_"))}
    limpio["ENABLE_CLAUDEAI_MCP_SERVERS"] = "false"
    return limpio


def comando(archivo_instrucciones: str) -> list[str]:
    return [
        "claude", "-p",
        "--model", MODELO,
        "--effort", ESFUERZO,
        "--system-prompt-file", archivo_instrucciones,
        "--output-format", "json",
        "--json-schema", json.dumps(ESQUEMA),
        # Sin herramientas, memoria, CLAUDE.md, plugins ni sesión guardada: solo el texto que mandamos.
        "--safe-mode", "--restricted",
        "--tools", "",
        "--strict-mcp-config", "--disallowedTools", "mcp__*",
        "--no-session-persistence",
    ]


def leer_salida(salida: str) -> dict:
    """Separa la respuesta del modelo de los datos de consumo. Falla si no hay respuesta estructurada."""
    try:
        datos = json.loads(salida)
    except json.JSONDecodeError as error:
        raise ErrorModelo("Claude Code no devolvió un JSON.") from error
    if not isinstance(datos, dict):
        raise ErrorModelo("Claude Code devolvió un JSON inesperado.")
    if datos.get("is_error") or not isinstance(datos.get("structured_output"), dict):
        raise ErrorModelo(str(datos.get("result") or datos.get("subtype") or "respuesta vacía"))
    uso = next(iter(datos.get("modelUsage", {}).items()), ("desconocido", {}))
    return {
        **datos["structured_output"],
        "modelo": uso[0],
        "tokens_entrada": sum(
            uso[1].get(k, 0) for k in ("inputTokens", "cacheReadInputTokens", "cacheCreationInputTokens")
        ),
        "tokens_salida": uso[1].get("outputTokens", 0),
        "segundos": round(datos.get("duration_ms", 0) / 1000, 1),
    }


def preguntar(instrucciones: str, pregunta: str) -> dict:
    with tempfile.TemporaryDirectory() as carpeta:
        archivo = Path(carpeta) / "instrucciones.txt"
        archivo.write_text(instrucciones, encoding="utf-8")
        try:
            proceso = subprocess.run(
                comando(str(archivo)), input=pregunta, capture_output=True, text=True, encoding="utf-8",
                timeout=ESPERA, cwd=carpeta, env=entorno_sin_claves(dict(os.environ)),
            )
        except FileNotFoundError as error:
            raise ErrorModelo("No encontré Claude Code. Instalalo e iniciá sesión con `claude`.") from error
        except subprocess.TimeoutExpired as error:
            raise ErrorModelo(f"Claude tardó más de {ESPERA} segundos.") from error
    if not proceso.stdout.strip():
        raise ErrorModelo(proceso.stderr.strip()[:300] or "Claude Code no respondió.")
    return leer_salida(proceso.stdout)
