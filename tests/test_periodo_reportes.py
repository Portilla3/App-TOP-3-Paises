"""El período de los reportes parte en el primer TOP (DECISIONES.md).

"Filtros para reportes analíticos" partía siempre en enero de hace cuatro años
(Ene 2022 en 2026). Ahora "Desde" es el mes del primer TOP del país o del
centro elegido, "Hasta" el mes actual, y la lista de años empieza en el año del
primer TOP.
"""
import os
import re
import sys

import pandas as pd

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
from pipeline.wide_top import primer_mes_top  # noqa: E402

# Mismos nombres de columna que la tabla que arma app.py (RENAME_MAP).
FECHA = 'Fecha entrevista TOP'
CENTRO = 'Código del centro de tratamiento'


def _df(filas):
    return pd.DataFrame(filas, columns=[CENTRO, FECHA])


def test_primer_mes_del_pais():
    df = _df([('A1', '2025-03-10'), ('B2', '2025-01-12'), ('A1', '2026-11-30')])
    assert primer_mes_top(df) == (2025, 1)


def test_primer_mes_del_centro_elegido():
    df = _df([('A1', '2025-03-10'), ('B2', '2025-01-12'), ('A1', '2026-11-30')])
    assert primer_mes_top(df, 'A1') == (2025, 3)
    assert primer_mes_top(df, ' B2 ') == (2025, 1)


def test_ignora_fechas_vacias_o_ilegibles():
    df = _df([('A1', None), ('A1', 'no es fecha'), ('A1', '2026-02-15')])
    assert primer_mes_top(df) == (2026, 2)


def test_sin_datos_devuelve_none():
    assert primer_mes_top(None) is None
    assert primer_mes_top(_df([])) is None
    assert primer_mes_top(_df([('A1', None)])) is None
    assert primer_mes_top(_df([('A1', '2025-01-12')]), 'OTRO') is None


def test_entiende_fechas_de_excel_y_con_mes_en_espanol():
    assert primer_mes_top(_df([('A1', '12 ene 2025'), ('A1', '2025-02-01')])) == (2025, 1)


def test_el_filtro_ya_no_tiene_un_anio_fijo():
    """En app.py los años salen del primer TOP, no de 'año actual menos 4', y
    las claves del período cambian con el centro."""
    with open(os.path.join(RAIZ, 'app.py'), encoding='utf-8') as f:
        app = f.read()
    assert '_anio_act - 4' not in app
    assert 'primer_mes_top(supabase_data, filtro_centro_val)' in app
    assert 'list(range(_anio_ini, _anio_act + 1))' in app
    for clave in ('rep_mes_d', 'rep_anio_d', 'rep_mes_h', 'rep_anio_h'):
        assert re.search(rf"key=f'{clave}_{{_clave_per}}'", app), clave
