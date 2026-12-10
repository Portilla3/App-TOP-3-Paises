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


# ── 4. Regla de 30 días ──────────────────────────────────────────────────────
# DECISIONES.md, "Ingreso es el primer TOP de este tratamiento, y la regla de
# 30 días decide la línea base". Más de 30 días: fuera. Exactamente 30: dentro.
# Sin fecha de ingreso: dentro, como antes. Ilegible o posterior a la
# entrevista: fuera, con "Fecha de ingreso inválida".

from pipeline.validacion_top import (MOTIVO_FECHA_INVALIDA,  # noqa: E402
                                     etiqueta_etapa, ingresos_fuera_de_linea_base,
                                     lineas_base, motivo_fuera_linea_base)
from pipeline.panel import fuera_linea_base as panel_fuera_lb  # noqa: E402
from pipeline.panel import metricas  # noqa: E402


def test_el_limite_es_30_dias_inclusive():
    assert motivo_fuera_linea_base('2026-11-01', '2026-12-01') is None          # 30
    assert motivo_fuera_linea_base('2026-10-31', '2026-12-01') == \
        'Más de 30 días entre el ingreso y la entrevista (31 días)'


def test_sin_fecha_de_ingreso_la_regla_no_se_aplica():
    for vacio in (None, '', float('nan'), pd.NaT):
        assert motivo_fuera_linea_base(vacio, '2026-12-01') is None


def test_fecha_ilegible_o_posterior_es_invalida():
    # El caso real del 2026-12-09: año de cinco cifras.
    assert motivo_fuera_linea_base('20226-12-09', '2026-12-09') == MOTIVO_FECHA_INVALIDA
    assert motivo_fuera_linea_base('2026-12-10', '2026-12-09') == MOTIVO_FECHA_INVALIDA
    assert motivo_fuera_linea_base('no sé', '2026-12-09') == MOTIVO_FECHA_INVALIDA
    assert motivo_fuera_linea_base('2026-12-09', '2026-12-09') is None          # mismo día


def _base_regla():
    """Cuatro pacientes con TOP2: 31 días, 30 días, sin fecha y fecha inválida."""
    base = base_sintetica('Perú', n_pacientes=8, centros=('C01',))
    ing = base[base['etapa'] == 'ingreso'].index
    con_top2 = [i for i in ing
                if (base['codigo_paciente'] == base.loc[i, 'codigo_paciente']).sum() > 1][:4]
    def fe(i, dias):
        return (pd.Timestamp(base.loc[i, 'fecha_entrevista'])
                - pd.Timedelta(days=dias)).date().isoformat()
    tardio, justo, sin_fecha, invalido = con_top2
    base.loc[tardio, 'fecha_ingreso'] = fe(tardio, 31)
    base.loc[justo, 'fecha_ingreso'] = fe(justo, 30)
    base.loc[sin_fecha, 'fecha_ingreso'] = None
    base.loc[invalido, 'fecha_ingreso'] = '20226-12-09'
    cod = lambda i: base.loc[i, 'codigo_paciente']  # noqa: E731
    return base, cod(tardio), cod(justo), cod(sin_fecha), cod(invalido)


COD = 'Código de identificación del paciente'


def test_la_base_wide_saca_el_episodio_entero_del_ingreso_tardio():
    base, tardio, justo, sin_fecha, invalido = _base_regla()
    res = _procesar(base)
    codigos = set(res['wide'][COD])
    assert tardio not in codigos and invalido not in codigos
    assert justo in codigos and sin_fecha in codigos
    # El TOP siguiente no pasa a ser línea base: el paciente no aparece con
    # su TOP2 como TOP1.
    assert res['stats']['N_fuera_linea_base'] == 2
    sin_regla = _procesar(base.assign(fecha_ingreso=None))
    assert res['stats']['N_total'] == sin_regla['stats']['N_total'] - 2


def test_la_hoja_nueva_lista_el_motivo():
    from openpyxl import load_workbook
    base, tardio, _, _, invalido = _base_regla()
    res = _procesar(base)
    wb = load_workbook(io.BytesIO(res['excel_bytes'].getvalue()))
    assert wb.sheetnames[-2:] == ['TOP sin ingreso', 'Ingresos fuera de línea base']
    ws = wb['Ingresos fuera de línea base']
    enc = [c.value for c in ws[3]]
    assert enc == ['Centro', 'Código del paciente', 'Fecha de entrevista', 'Fecha de ingreso',
                   'Días desde el ingreso', 'Motivo', 'Otros TOP del episodio', 'N.º de registro']
    filas = {r[1]: r for r in ws.iter_rows(min_row=4, values_only=True) if r[0]}
    assert filas[tardio][5] == 'Más de 30 días entre el ingreso y la entrevista (31 días)'
    assert filas[tardio][4] == 31
    assert filas[tardio][6] >= 1          # su TOP2 tampoco entra
    assert filas[invalido][5] == MOTIVO_FECHA_INVALIDA
    assert filas[invalido][3] == '20226-12-09'
    # No se mezcla con la hoja de TOP sin ingreso.
    assert res['sin_ingreso'] == []


def test_sin_casos_la_hoja_nueva_lo_dice():
    from openpyxl import load_workbook
    res = _procesar(base_sintetica('Perú', n_pacientes=6))
    ws = load_workbook(io.BytesIO(res['excel_bytes'].getvalue()))['Ingresos fuera de línea base']
    assert 'Todos los TOP de ingreso sirven' in str(ws['A4'].value)


def test_el_panel_usa_la_misma_regla():
    base, tardio, justo, sin_fecha, invalido = _base_regla()
    lb = set(lineas_base(base)['codigo_paciente'])
    assert tardio not in lb and invalido not in lb
    assert justo in lb and sin_fecha in lb
    tabla = ingresos_fuera_de_linea_base(base)
    assert set(tabla['Código del paciente']) == {tardio, invalido}
    # Panel y Base Wide cuentan la misma población.
    assert len(lineas_base(base)) == _procesar(base)['stats']['N_total']


def test_el_aviso_del_panel():
    assert panel_fuera_lb.texto_aviso(0) is None
    assert panel_fuera_lb.texto_aviso(1).startswith('1 TOP de ingreso no entra ')
    assert panel_fuera_lb.texto_aviso(3).startswith('3 TOP de ingreso no entran ')


# ── 5. Nombres de etapas en el resto del panel ───────────────────────────────

def test_etiqueta_etapa_solo_cambia_el_texto():
    assert [etiqueta_etapa(v) for v in ('ingreso', 'en_tratamiento', 'egreso', 'seguimiento')] \
        == NOMBRES_V2
    assert etiqueta_etapa('En tratamiento') == 'Revisión durante el tratamiento'
    assert etiqueta_etapa('seguimiento1') == 'Seguimiento1'     # valor viejo, se deja
    assert etiqueta_etapa(None) == '(sin etapa)'


def test_la_tarjeta_de_metricas_usa_los_nombres_nuevos():
    m = metricas._calcular_metricas(_df_panel())
    texto = metricas._texto_desglose(m['desglose_etapas'])
    assert texto == ('1 ingreso (inicio del tratamiento) · 1 revisión durante el tratamiento'
                     ' · 1 egreso (alta o término) · 1 después del egreso')


def test_el_ranking_ya_no_muestra_los_nombres_viejos():
    fuente = open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                               'pipeline', 'panel', 'ranking.py'), encoding='utf-8').read()
    assert 'ingreso + en tratamiento' not in fuente
    assert 'revisión durante el tratamiento + egreso + después del egreso' in fuente


# ── 6. Tarjetas de actividad de carga ────────────────────────────────────────
# DECISIONES.md, 2026-12-10: "Pacientes ingresados" e "Ingresos del mes" cuentan
# todos los ingresos registrados, también los tardíos. Los gráficos del perfil
# al ingreso siguen solo con línea base.

from pipeline.panel import kpis_centro  # noqa: E402


def test_la_tarjeta_del_pais_cuenta_tambien_los_ingresos_tardios():
    base, *_ = _base_regla()
    m = metricas._calcular_metricas(base)
    assert m['pacientes_ingresados'] == len(lineas_base(base, regla_30_dias=False))
    assert m['pacientes_ingresados'] == len(lineas_base(base)) + 2


def test_las_tarjetas_del_centro_cuentan_todos_los_ingresos():
    base, *_ = _base_regla()
    k = kpis_centro._calcular_kpis(base)
    assert k['pacientes_ingresados'] == len(lineas_base(base)) + 2


def test_ingresos_del_mes_cuenta_el_ingreso_tardio():
    df = pd.DataFrame({
        'centro': ['C01', 'C01'], 'codigo_paciente': ['AAAA01011990', 'BBBB01011990'],
        'etapa': ['ingreso', 'ingreso'],
        'fecha_entrevista': ['2026-12-05', '2026-12-06'],
        'fecha_ingreso': ['2026-12-01', '2026-09-01'],   # el segundo, tardío
    })
    k = kpis_centro._calcular_kpis(df, hoy='2026-12-10')
    assert k['ingresos_mes'] == 2
    assert len(lineas_base(df)) == 1


def test_los_indicadores_de_los_graficos_siguen_con_linea_base():
    base, *_ = _base_regla()
    assert kpis_centro._indicadores_ingreso(base)['n'] == len(lineas_base(base))


def test_el_aviso_explica_la_diferencia():
    nota = panel_fuera_lb.NOTA_DIFERENCIA
    assert 'Pacientes ingresados' in nota and 'Ingresos del mes' in nota
    assert 'línea base' in nota and '30 días' in nota
