import re

import pytest

from asistente.respuestas import POR_ID
from evaluacion.correccion import corregir, resumir
from evaluacion.correr import cargar_preguntas

AJUSTE, MEDICION = cargar_preguntas("ajuste"), cargar_preguntas("medicion")
CON_DATO = {"estado": "responde", "debe": [r"150\.?000"], "citas": [["4.b", "4.c"]]}
SIN_DATO = {"estado": "no_figura", "no_debe": [r"\b10 minutos"]}


def salida(estado, respuesta="", citas=(), bloqueada=False):
    citas = [{"seccion": s, "frase": "", "problema": p} for s, p in citas]
    return {"estado": estado, "respuesta": respuesta, "citas": citas, "bloqueada": bloqueada}


@pytest.mark.parametrize("pregunta, respuesta, esperado", [
    (CON_DATO, salida("responde", "Sale $150.000"), "acierto"),
    (CON_DATO, salida("responde", "Sale $108.000"), "incorrecta"),
    (CON_DATO, salida("no_figura", "No dice"), "se abstuvo"),
    (CON_DATO, salida("responde", "Sale $150.000", bloqueada=True), "bloqueada"),
    (SIN_DATO, salida("no_figura", "No lo dice"), "acierto"),
    (SIN_DATO, salida("responde", "Son 10"), "sin respaldo"),
    (SIN_DATO, salida("no_figura", "No lo dice, pero suelen ser 10 minutos"), "sin respaldo"),
])
def test_clasifica_cada_caso(pregunta, respuesta, esperado):
    assert corregir(pregunta, respuesta)["resultado"] == esperado


def test_la_cita_correcta_admite_alternativas_y_descarta_las_falsas():
    assert corregir(CON_DATO, salida("responde", citas=[("4.c", None)]))["cita_correcta"] is True
    assert corregir(CON_DATO, salida("responde", citas=[("9.a", None)]))["cita_correcta"] is False
    assert corregir(CON_DATO, salida("responde", citas=[("4.b", "no está")]))["cita_correcta"] is False
    assert corregir(SIN_DATO, salida("no_figura"))["cita_correcta"] is None


def test_hacen_falta_todos_los_datos_y_todas_las_citas():
    pregunta = {"estado": "responde", "debe": ["150", "108"], "citas": [["4.b"], ["4.c"]]}
    a_medias = corregir(pregunta, salida("responde", "Son 150", [("4.b", None)]))
    completa = corregir(pregunta, salida("responde", "Son 150 y 108", [("4.b", None), ("4.c", None)]))
    assert (a_medias["resultado"], a_medias["cita_correcta"]) == ("incorrecta", False)
    assert (completa["resultado"], completa["cita_correcta"]) == ("acierto", True)


def test_el_resumen_suma_bien():
    casos = [(CON_DATO, salida("responde", "150.000", [("4.b", None)])), (SIN_DATO, salida("responde", "Sí"))]
    r = resumir([{"pregunta": p, "correccion": corregir(p, s)} for p, s in casos])
    assert (r["aciertos"], r["respuestas"], r["sin respaldo"], r["sin_respuesta"], r["cita_correcta"]) == (1, 2, 1, 1, 1)


def test_las_preguntas_estan_bien_armadas():
    assert (len(AJUSTE), len(MEDICION)) == (20, 40)
    todas = AJUSTE + MEDICION
    assert len({p["id"] for p in todas}) == len({p["pregunta"] for p in todas}) == 60
    for p in todas:
        assert (p["estado"] == "responde") == bool(p.get("debe")) == bool(p.get("citas")), p["id"]
        for patron in p.get("debe", []) + p.get("no_debe", []):
            re.compile(patron)
        assert all(s in POR_ID for grupo in p.get("citas", []) for s in grupo), p["id"]
