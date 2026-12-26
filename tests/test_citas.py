import pytest

from asistente.citas import comprobar
from asistente.respuestas import POR_ID


def probar(seccion, frase):
    return comprobar({"seccion": seccion, "frase": frase}, POR_ID)


@pytest.mark.parametrize("seccion, frase", [
    ("4.b", "El valor de la inscripción será de $150.000 por equipo"),
    ("4.b", "el valor de la  inscripción será de $150.000 por equipo."),  # espacios, mayúscula y punto final
    ("9.c", 'completar la "Planilla de Resultados" con el puesto'),  # otras comillas
    ("11", "Partido ganado: 2 puntos. Partido perdido y jugado: 1 punto."),  # cruza un salto de línea
    ("F4.1", "Drop contra Slice"),
])
def test_acepta_frases_que_estan(seccion, frase):
    assert probar(seccion, frase) is None


@pytest.mark.parametrize("seccion, frase, problema", [
    ("12", "El valor de la inscripción", "la sección no existe"),
    ("4.c", "El valor de la inscripción será de $150.000", "la frase no está en esa sección"),  # es de 4.b
    ("4.b", "El valor de la inscripción será de $50.000", "la frase no está en esa sección"),
    ("4.b", "El valor de la inscripción ... antes del inicio", "la frase no está en esa sección"),
    ("4.b", "50.000 por equipo", "la frase no está en esa sección"),  # recorta "$150.000"
    ("4.b", "El valor de la inscripción será de $150", "la frase no está en esa sección"),
    ("4.b", "000 por equipo", "la frase no está en esa sección"),
    ("4.b", "de", "la frase es demasiado corta"),
    ("4.b", "", "la frase es demasiado corta"),
])
def test_rechaza_lo_que_no_se_puede_comprobar(seccion, frase, problema):
    assert probar(seccion, frase) == problema
