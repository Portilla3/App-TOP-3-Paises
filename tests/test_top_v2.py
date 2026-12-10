# -*- coding: utf-8 -*-
"""
TOP versión 2 en los reportes (DECISIONES.md, "TOP versión 2", 2026-11-17).

- La fecha de ingreso llega a la Base Wide con etiqueta legible.
- Días desde el ingreso: fecha de entrevista menos fecha de ingreso, vacía si
  no hay fecha de ingreso. Nunca se rellena con otro dato.
- El Excel de avance por centro usa los nombres nuevos de las etapas.

Estas pruebas no tocan la regla de 30 días: esa no está implementada.
"""
import io
import os
import sys
import tempfile

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from datos_sinteticos import base_sintetica, excel_bruto, rename_map  # noqa: E402
from pipeline.wide_top import (agregar_dias_desde_ingreso,  # noqa: E402
                               procesar_wide)
from pipeline.panel import avance_centros  # noqa: E402

FING = 'Fecha de ingreso'
FENT = 'Fecha entrevista TOP'
DIAS = 'Días desde el ingreso'


def _procesar(df):
    carpeta = tempfile.mkdtemp(prefix='qalat_top_v2_')
    return procesar_wide(excel_bruto(df, os.path.join(carpeta, 'bruto.xlsx')))


def _base():
    """Dos pacientes con TOP2, uno con fecha de ingreso y otro sin ella."""
    base = base_sintetica('Perú', n_pacientes=4, centros=('C01',))
    ing = base[base['etapa'] == 'ingreso'].index
    # Paciente 1: ingresó 30 días antes de la entrevista.
    base.loc[ing[0], 'fecha_ingreso'] = (
        pd.Timestamp(base.loc[ing[0], 'fecha_entrevista']) - pd.Timedelta(days=30)
    ).date().isoformat()
    # Paciente 2: TOP de antes del 18-nov, sin fecha de ingreso.
    base.loc[ing[1], 'fecha_ingreso'] = None
    return base, base.loc[ing[0], 'codigo_paciente'], base.loc[ing[1], 'codigo_paciente']


# ── 1. Etiqueta legible ──────────────────────────────────────────────────────

def test_rename_map_tiene_la_fecha_de_ingreso():
    assert rename_map()['fecha_ingreso'] == FING


def test_la_base_wide_muestra_la_fecha_de_ingreso_con_su_etiqueta():
    base, _, _ = _base()
    wide = _procesar(base)['wide']
    assert f'{FING}_TOP1' in wide.columns
    assert f'{FING}_TOP2' in wide.columns
    assert not any(c.startswith('fecha_ingreso') for c in wide.columns)


# ── 2. Días desde el ingreso ─────────────────────────────────────────────────

def test_dias_desde_el_ingreso_es_entrevista_menos_ingreso():
    base, con_fecha, _ = _base()
    wide = _procesar(base)['wide']
    fila = wide[wide['Código de identificación del paciente'] == con_fecha].iloc[0]
    assert fila[f'{DIAS}_TOP1'] == 30
    # El TOP2 se mide desde la fecha de ingreso del episodio (la del TOP1).
    esperado = (pd.Timestamp(fila[f'{FENT}_TOP2']) - pd.Timestamp(fila[f'{FING}_TOP1'])).days
    assert fila[f'{DIAS}_TOP2'] == esperado == 120


def test_sin_fecha_de_ingreso_los_dias_quedan_vacios():
    base, _, sin_fecha = _base()
    wide = _procesar(base)['wide']
    fila = wide[wide['Código de identificación del paciente'] == sin_fecha].iloc[0]
    assert pd.isna(fila[f'{FING}_TOP1'])
    assert pd.isna(fila[f'{DIAS}_TOP1'])
    assert pd.isna(fila[f'{DIAS}_TOP2'])


def test_las_columnas_van_al_lado_de_su_fecha_de_ingreso():
    base, _, _ = _base()
    cols = list(_procesar(base)['wide'].columns)
    for sfx in ('_TOP1', '_TOP2'):
        assert cols.index(f'{DIAS}{sfx}') == cols.index(f'{FING}{sfx}') + 1


def test_en_el_excel_la_celda_vacia_queda_vacia():
    from openpyxl import load_workbook
    base, _, sin_fecha = _base()
    res = _procesar(base)
    ws = load_workbook(io.BytesIO(res['excel_bytes'].getvalue()))['Base Wide']
    encabezados = [c.value for c in ws[2]]
    i_cod = encabezados.index('Código de identificación del paciente')
    i_dias = encabezados.index(f'{DIAS}_TOP1')
    filas = [r for r in ws.iter_rows(min_row=3, values_only=True) if r[i_cod] == sin_fecha]
    assert filas and filas[0][i_dias] is None


def test_sin_columna_de_fecha_de_ingreso_no_agrega_nada():
    """Una base sin la columna (respaldos viejos) sale igual que antes."""
    base, _, _ = _base()
    wide = _procesar(base.drop(columns='fecha_ingreso'))['wide']
    assert not any(c.startswith(DIAS) for c in wide.columns)


def test_fecha_de_ingreso_ilegible_no_se_inventa():
    wide = pd.DataFrame({FENT + '_TOP1': ['2026-11-20', '2026-11-20'],
                         FING + '_TOP1': ['no sé', None]})
    out = agregar_dias_desde_ingreso(wide, [FENT, FING], FENT)
    assert out[f'{DIAS}_TOP1'].isna().all()


# ── 3. Nombres de etapas en el avance por centro ─────────────────────────────

def _df_panel():
    return pd.DataFrame({
        'centro': ['C01'] * 4,
        'codigo_paciente': ['AAAA01011990'] * 4,
        'etapa': ['ingreso', 'en_tratamiento', 'egreso', 'seguimiento'],
        'fecha_entrevista': ['2026-09-01', '2026-10-01', '2026-11-01', '2026-12-01'],
    })


NOMBRES_V2 = ['Ingreso (inicio del tratamiento)', 'Revisión durante el tratamiento',
              'Egreso (alta o término)', 'Después del egreso']


def test_avance_usa_los_nombres_de_la_version_2():
    tabla = avance_centros._calcular_avance(_df_panel())
    for nombre in NOMBRES_V2:
        assert tabla.loc[0, nombre] == 1
    assert 'En tratamiento' not in tabla.columns
    assert 'Seguimiento' not in tabla.columns
    assert tabla.loc[0, 'Total'] == 4


def test_el_excel_de_avance_lleva_los_nombres_nuevos():
    from openpyxl import load_workbook
    tabla = avance_centros._calcular_avance(_df_panel())
    ws = load_workbook(io.BytesIO(avance_centros._generar_excel(tabla, 'Perú'))).active
    encabezados = [c.value for c in ws[4]]
    assert encabezados[1:5] == NOMBRES_V2
    assert [c.value for c in ws[5]][1:6] == [1, 1, 1, 1, 4]
