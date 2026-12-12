# -*- coding: utf-8 -*-
"""
Frase "Mayor mejora en …" del Word de seguimiento (pipeline/word_seg.py,
frase_mayor_mejora).

Elegía la dimensión de salud con el promedio más alto en TOP 2, no la que más
subió, y podía decir "Mayor mejora en Salud Física (empeoró de 12.0 a 11.5)"
(2026-12-12).
"""
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from datos_sinteticos import base_sintetica  # noqa: E402
from test_reportes import _texto, _wide  # noqa: E402
from pipeline.runner import run_script  # noqa: E402
from pipeline.word_seg import frase_mayor_mejora  # noqa: E402


def _dim(label, m1, m2, nv1=20, nv2=20):
    return {'label': label, 'm1': m1, 'm2': m2, 'nv1': nv1, 'nv2': nv2}


def test_elige_la_que_mas_subio_y_no_la_de_promedio_mas_alto():
    salud = [_dim('Salud Psicológica', 8.0, 11.0),   # +3,0
             _dim('Salud Física', 12.0, 11.5),       # la más alta en TOP 2, pero bajó
             _dim('Calidad de Vida', 9.0, 10.0)]     # +1,0
    frase = frase_mayor_mejora(salud)
    assert frase.startswith('Mayor mejora en Salud Psicológica (mejoró de 8.0 a 11.0).')
    assert 'empeoró' not in frase


def test_si_ninguna_subio_no_habla_de_mejora():
    salud = [_dim('Salud Psicológica', 10.0, 9.0),
             _dim('Salud Física', 12.0, 12.0),
             _dim('Calidad de Vida', 11.0, 10.5)]
    frase = frase_mayor_mejora(salud)
    assert frase.startswith('Ninguna dimensión mejoró entre el ingreso y el seguimiento.')
    assert 'Mayor mejora' not in frase


def test_una_dimension_sin_top2_no_compite():
    salud = [_dim('Salud Psicológica', 8.0, 9.0),
             _dim('Salud Física', 5.0, 0, nv2=0)]   # sin TOP 2: el 0 no es un dato
    assert frase_mayor_mejora(salud).startswith('Mayor mejora en Salud Psicológica')


def test_sin_datos_queda_solo_la_escala():
    assert frase_mayor_mejora([]) == 'Escala 0–20; línea punteada = punto medio (10).'


def _base_con_salud_fisica_alta_que_baja():
    """Perú sintético donde Salud Física es la más alta en TOP 2 pero bajó, y
    Salud Psicológica es la que más subió: el caso que el código anterior
    escribía como "Mayor mejora en Salud Física (empeoró …)"."""
    base = base_sintetica('Perú').sort_values(['codigo_paciente', 'fecha_entrevista'])
    primero = ~base.duplicated('codigo_paciente')
    for col, top1, top2 in (('salud_fisica', 15, 14),
                            ('salud_psicologica', 5, 9),
                            ('calidad_vida', 6, 8)):
        assert col in base.columns, col
        base[col] = [top1 if p else top2 for p in primero]
    return base


def test_el_word_generado_nombra_la_que_mas_subio():
    buf, nombre, _ = run_script('pdf_seg', _wide(_base_con_salud_fisica_alta_que_baja()))
    texto = _texto(buf.getvalue(), nombre)
    assert 'Mayor mejora en Salud Psicológica (mejoró de 5.0 a 9.0).' in texto
    assert not re.search(r'Mayor mejora en [^(]+\((empeoró|sin cambio)', texto)
