# -*- coding: utf-8 -*-
"""
Nombre y período en los informes (pipeline/encabezado_informe.py).

El informe de caracterización a nivel país decía "en Servicio de Tratamiento,
durante el período RESUMEN · Febrero–Diciembre 2026": el país no se encontraba
y el período se tomaba del título de la hoja "Resumen". Los seis informes, en
todos los países, tienen que decir el país o la institución y el período solo
con meses y años.
"""
import os
import sys

import pandas as pd
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from datos_sinteticos import base_sintetica  # noqa: E402
from test_reportes import PAISES, REPORTES, _texto, _wide  # noqa: E402
from pipeline.encabezado_informe import (NOMBRE_EN_INFORME,  # noqa: E402
                                         VARIOS_PAISES, encabezado_informe,
                                         periodo_titulo, texto_periodo)
from pipeline.runner import run_script  # noqa: E402
from pipeline.validacion_top import CATEGORIAS_POR_PAIS  # noqa: E402

# Las instituciones de México tienen su propio nombre en la plataforma.
INSTITUCIONES = [p for p in ('México CIJ', 'México Monte Fénix', 'México Mahanaim')
                 if p in CATEGORIAS_POR_PAIS]
TODOS = PAISES + INSTITUCIONES


# ── Unidad ───────────────────────────────────────────────────────────────────

def test_texto_periodo():
    hoy = '2026-12-11'
    assert texto_periodo(['2026-02-03', '2026-12-01'], hoy) == 'febrero a diciembre de 2026'
    assert texto_periodo(['2026-03-03', '2026-03-30'], hoy) == 'marzo de 2026'
    assert texto_periodo(['2025-11-03', '2026-02-01'], hoy) == 'noviembre de 2025 a febrero de 2026'


def test_periodo_con_mayuscula_inicial_solo_donde_va_solo():
    assert periodo_titulo('febrero a diciembre de 2026') == 'Febrero a diciembre de 2026'
    assert periodo_titulo('') == ''


def test_las_instituciones_se_nombran_por_la_institucion():
    for perfil, nombre in [('México CIJ', 'CIJ (México)'),
                           ('México Monte Fénix', 'Monte Fénix (México)'),
                           ('México Mahanaim', 'Mahanaim (México)'),
                           ('México', 'México')]:
        df = pd.DataFrame({'pais_TOP1': [perfil]})
        assert encabezado_informe(df)[0] == nombre
        assert encabezado_informe(df, 'X1')[0] == f'{nombre} · Centro X1'


def test_sin_fechas_el_periodo_queda_vacio_y_no_se_inventa():
    assert texto_periodo([], '2026-12-11') == ''
    assert texto_periodo([None, 'no sé'], '2026-12-11') == ''


def test_nombre_del_pais_desde_la_columna_pais():
    df = pd.DataFrame({'pais_TOP1': ['Perú', 'Perú'], 'pais_TOP2': ['Perú', None],
                       'Fecha entrevista TOP_TOP1': ['2026-02-01', '2026-05-01']})
    assert encabezado_informe(df, hoy='2026-12-11') == ('Perú', 'febrero a mayo de 2026')
    assert encabezado_informe(df, 'C01', hoy='2026-12-11')[0] == 'Perú · Centro C01'


def test_varios_paises_no_toma_el_mas_frecuente():
    df = pd.DataFrame({'pais_TOP1': ['Perú', 'Ecuador', 'Perú']})
    assert encabezado_informe(df)[0] == VARIOS_PAISES


# ── Los seis informes, en todos los países e instituciones ──────────────────

@pytest.fixture(scope='module', params=TODOS)
def wide_y_base(request):
    base = base_sintetica(request.param)
    return request.param, base, _wide(base)


@pytest.mark.parametrize('reporte', REPORTES)
def test_cada_informe_dice_el_pais_y_el_periodo(wide_y_base, reporte):
    perfil, base, ruta = wide_y_base
    pais = NOMBRE_EN_INFORME.get(perfil, perfil)
    buf, nombre, _ = run_script(reporte, ruta)
    texto = _texto(buf.getvalue(), nombre)
    periodo = texto_periodo(base['fecha_entrevista'])
    assert periodo
    assert pais in texto or pais.upper() in texto, f'{nombre}: falta "{pais}"'
    assert periodo in texto or periodo.upper() in texto, f'{nombre}: falta "{periodo}"'
    assert 'Servicio de Tratamiento' not in texto, nombre
    assert 'RESUMEN' not in texto.upper().replace('RESUMEN POR', ''), nombre


def test_la_frase_del_word_de_caracterizacion():
    base = base_sintetica('Perú')
    buf, nombre, _ = run_script('pdf_caract', _wide(base))
    texto = _texto(buf.getvalue(), nombre)
    periodo = texto_periodo(base['fecha_entrevista'])
    assert (f'por consumo de sustancias en Perú, durante el período de {periodo}, '
            'a través del instrumento TOP') in texto
    # Solo meses y años, en texto corrido: "febrero a octubre de 2026".
    assert '–' not in periodo and periodo == periodo.lower()
    # La portada lo lleva con mayúscula inicial.
    assert periodo_titulo(periodo) in texto


def test_la_frase_del_word_de_una_institucion():
    base = base_sintetica('México Monte Fénix')
    buf, nombre, _ = run_script('pdf_caract', _wide(base))
    texto = _texto(buf.getvalue(), nombre)
    assert 'por consumo de sustancias en Monte Fénix (México), durante el período de ' in texto
    assert 'México Monte Fénix' not in texto


@pytest.mark.parametrize('reporte', REPORTES)
def test_el_informe_de_un_centro_lleva_pais_y_centro(reporte):
    ruta = _wide(base_sintetica('Ecuador'), filtro_centro='C01')
    buf, nombre, _ = run_script(reporte, ruta, filtro_centro='C01')
    texto = _texto(buf.getvalue(), nombre)
    assert 'Ecuador · Centro C01' in texto or 'ECUADOR · CENTRO C01' in texto, nombre
    assert '—' not in texto.split('Centro C01')[0][-5:], nombre
