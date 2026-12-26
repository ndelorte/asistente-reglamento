import json

import pytest

from asistente.fuentes import DATOS, leer_reglamento, tabla_de_posiciones
from asistente.respuestas import POR_ID, SECCIONES

FIXTURE = json.loads((DATOS / "fixture.json").read_text(encoding="utf-8"))


def test_estan_los_once_articulos_sin_identificadores_repetidos():
    assert len(POR_ID) == len(SECCIONES)
    articulos = {s.id.split(".")[0] for s in SECCIONES if s.id[0].isdigit()}
    assert articulos == {str(n) for n in range(1, 12)}


def test_el_identificador_lleva_al_inciso_correcto():
    assert POR_ID["10.b"].texto.startswith("Si el WO de cancha se avisa con menos de 24 hs")
    assert "Partido perdido y jugado: 1 punto." in POR_ID["11"].texto


def test_un_bloque_sin_identificador_es_un_error():
    with pytest.raises(ValueError):
        leer_reglamento("# 1 TÍTULO\n\n[1.a] Bien.\n\nSuelto.")


def test_tabla_de_posiciones():
    tabla = [(f["equipo"], f["puntos"], f["diferencia"]) for f in tabla_de_posiciones(FIXTURE)]
    assert tabla == [
        ("Volea", 6, 7), ("Globo", 6, 5), ("Drop", 5, 3), ("Slice", 4, -1),
        ("Passing", 3, -7), ("Revés", 2, -7),  # Revés tiene un WO, que da 0 puntos en vez de 1
    ]


def test_el_fixture_es_todos_contra_todos_y_respeta_el_reglamento():
    cruces = [frozenset(p["equipos"]) for p in FIXTURE["partidos"]]
    assert len(set(cruces)) == len(cruces) == 15
    jugados = [p["parciales"] for p in FIXTURE["partidos"] if "parciales" in p]
    assert all(sum(p) == 3 for p in jugados)  # artículo 3.i: tres dobles
    turnos = {"sábado": {"14:00", "16:00", "18:00"}, "domingo": {"09:00", "10:30", "15:00", "16:30", "18:00"}}
    for s in SECCIONES:  # artículo 6.b
        if s.id.startswith("F"):
            _, dia, hora = s.texto.split(", ", 2)
            assert hora[:5] in turnos[dia.split()[0]]
