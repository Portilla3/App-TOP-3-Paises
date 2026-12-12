# -*- coding: utf-8 -*-
"""
Cobertura y aviso de pocos pacientes en los tres informes de seguimiento
(pipeline/panel/seguimiento_core.py: textos_cobertura, aviso_pocos_pacientes).

El Excel decía "8 pacientes con ambas evaluaciones" y "26,9% de 26 elegibles",
que son 7, sin explicar la diferencia: la comparación usa a todos los que tienen
TOP 2 y la cobertura solo a los que llevan 90 días o más desde su primer TOP
(2026-12-11).
"""
import os
import re
import sys

import pandas as pd
import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from datos_sinteticos import base_sintetica  # noqa: E402
from test_reportes import _texto, _wide  # noqa: E402
from pipeline.panel.seguimiento_core import (N_MIN_COMPARACION,  # noqa: E402
                                             aviso_pocos_pacientes, textos_cobertura)
from pipeline.runner import run_script  # noqa: E402

AVISO = 'Con pocos pacientes, las diferencias pequeñas pueden deberse al azar.'


def test_el_caso_del_informe_de_rodrigo():
    t = textos_cobertura(8, 7, 26, 26.9)
    assert t['seguimiento'] == ('Seguimiento: 26,9% (7 de 26 pacientes con 90 días o más '
                                'desde su primer TOP).')
    assert t['aclaracion'] == ('La comparación usa los 8 con TOP 2; 1 tiene TOP 2 antes '
                               'de los 90 días.')


def test_plural_y_sin_diferencia():
    assert '; 3 tienen TOP 2 antes de los 90 días.' in textos_cobertura(10, 7, 26, 26.9)['aclaracion']
    assert textos_cobertura(7, 7, 26, 26.9)['aclaracion'] == ''


def test_aviso_bajo_30_pacientes():
    assert N_MIN_COMPARACION == 30
    assert aviso_pocos_pacientes(29) == AVISO
    assert aviso_pocos_pacientes(30) == ''


def test_el_minimo_esta_en_decisiones():
    with open(os.path.join(RAIZ, 'DECISIONES.md'), encoding='utf-8') as f:
        texto = f.read()
    assert re.search(rf'menos de {N_MIN_COMPARACION} pacientes con TOP 2', texto)


@pytest.fixture(scope='module')
def con_un_seguimiento_temprano():
    """Perú sintético, con un paciente que tiene TOP 2 antes de los 90 días."""
    base = base_sintetica('Perú')
    pac = base.groupby('codigo_paciente').size().loc[lambda s: s >= 2].index[0]
    filas = base.index[base['codigo_paciente'] == pac].tolist()
    hoy = pd.Timestamp.now().normalize()
    base.loc[filas, 'fecha_ingreso'] = (hoy - pd.Timedelta(days=45)).strftime('%Y-%m-%d')
    base.loc[filas[0], 'fecha_entrevista'] = (hoy - pd.Timedelta(days=40)).strftime('%Y-%m-%d')
    base.loc[filas[1:], 'fecha_entrevista'] = (hoy - pd.Timedelta(days=5)).strftime('%Y-%m-%d')
    return _wide(base)


@pytest.mark.parametrize('reporte', ['seg_excel', 'pdf_seg', 'pptx_seg'])
def test_los_tres_informes_explican_la_diferencia_y_avisan(con_un_seguimiento_temprano, reporte):
    buf, nombre, _ = run_script(reporte, con_un_seguimiento_temprano)
    texto = _texto(buf.getvalue(), nombre)
    m = re.search(r'Seguimiento: [0-9,]+% \((\d+) de (\d+) pacientes con 90 días o más '
                  r'desde su primer TOP\)\.', texto)
    assert m, nombre
    n_con = int(m.group(1))
    m2 = re.search(r'La comparación usa los (\d+) con TOP 2; 1 tiene TOP 2 antes de los 90 días\.', texto)
    assert m2, nombre
    assert int(m2.group(1)) == n_con + 1
    assert AVISO in texto, nombre
    assert 'elegibles)' not in texto, nombre


# ── Cambio en palabras, sin flechas (2026-12-12) ─────────────────────────────
# El Excel marcaba la columna "Cambio" con ↑/↓ y el Word decía "↑ Mejoró". En
# consumo y transgresión "↑" significaba que el valor bajó, y se leía al revés.

def test_la_columna_cambio_del_excel_dice_mejora_empeora_o_sin_cambio():
    from pipeline.seg_excel import cambio
    # Consumo: bajar es mejorar.
    assert cambio(12.0, 8.0, mejor_si_sube=False) == 'Mejora'
    assert cambio(8.0, 12.0, mejor_si_sube=False) == 'Empeora'
    # Salud: subir es mejorar.
    assert cambio(10.0, 13.5, mejor_si_sube=True) == 'Mejora'
    assert cambio(13.5, 10.0, mejor_si_sube=True) == 'Empeora'
    assert cambio(10.0, 10.0) == 'Sin cambio'
    # Sin uno de los dos valores no hay cambio que informar.
    assert cambio(float('nan'), 10.0) == '–'


def test_el_word_dice_mejoro_o_empeoro_sin_flecha():
    from pipeline.word_seg import sentido_cambio
    assert sentido_cambio(40.0, 50.0, True) == 'mejoró de 40.0 a 50.0'
    assert sentido_cambio(50.0, 40.0, True) == 'empeoró de 50.0 a 40.0'
    assert sentido_cambio(40.0, 40.0, True) == 'sin cambio'


FLECHAS = ('↑', '↓')


def test_el_excel_generado_no_tiene_flechas_y_usa_las_palabras(con_un_seguimiento_temprano):
    from openpyxl import load_workbook
    import io
    buf, nombre, _ = run_script('seg_excel', con_un_seguimiento_temprano)
    wb = load_workbook(io.BytesIO(buf.getvalue()))
    ws = wb.worksheets[0]
    valores = [c.value for fila in ws.iter_rows() for c in fila if isinstance(c.value, str)]
    assert not [v for v in valores if any(f in v for f in FLECHAS)]
    columna_cambio = [ws.cell(c.row, 7).value for fila in ws.iter_rows(min_col=7, max_col=7)
                      for c in fila]
    assert {'Mejora', 'Empeora', 'Sin cambio'} & set(columna_cambio)
    # Cada nota que explica la columna dice qué es una mejora en esa sección.
    notas = ' '.join(valores)
    for frase in ('Mejora = menos días de consumo.', 'Mejora = menos personas que consumen.',
                  'Mejora = puntaje más alto.', 'Mejora = más días de actividad.',
                  'Mejora = menos personas con ese tipo de transgresión.'):
        assert frase in notas, frase


def test_el_word_generado_no_tiene_flechas_de_mejora(con_un_seguimiento_temprano):
    buf, nombre, _ = run_script('pdf_seg', con_un_seguimiento_temprano)
    texto = _texto(buf.getvalue(), nombre)
    assert not any(f in texto for f in FLECHAS)
    cambio = r'\((?:(?:mejoró|empeoró) de [0-9.]+ a [0-9.]+|sin cambio)\)'
    assert re.search(r'Mayor mejora en [^(]+' + cambio, texto)
    assert re.search(r'Lugar estable: [0-9.]+% al ingreso → [0-9.]+% al seguimiento ' + cambio, texto)


def test_el_indice_de_cambio_fiable_no_aplica_a_la_columna_cambio_del_excel():
    """DECISIONES.md tiene las dos reglas: los rótulos por paciente no hablan de
    mejoría, y la columna "Cambio" del Excel dice "Mejora" o "Empeora". La
    primera tiene que decir que no aplica a la segunda (2026-12-12)."""
    with open(os.path.join(RAIZ, 'DECISIONES.md'), encoding='utf-8') as f:
        texto = f.read()
    ini = texto.index('### No se implementa el índice de cambio fiable')
    entrada = texto[ini:texto.index('\n### ', ini + 1)]
    assert 'No aplica a la columna\n"Cambio" del Excel de seguimiento' in entrada
