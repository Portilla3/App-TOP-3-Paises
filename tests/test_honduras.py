"""
Honduras, país nuevo de la plataforma TOP (2026-12-08).

Las mismas pruebas que Bolivia (tests/test_bolivia.py), ahora para Honduras.
Dos riesgos que cierran:

1. Honduras comparte sustancias con otros países: el crack con El Salvador y
   la metanfetamina con México. Antes, un conjunto de registros sin columna de
   país y con crack se declaraba "El Salvador", y con metanfetamina "México".
   Los datos de Honduras nunca pueden quedar como otro país: el país sale de la
   columna `pais`, o de los códigos de centro de su formulario, o queda
   desconocido. Crack con metanfetamina dijo Honduras hasta el 2026-12-15;
   desde entonces República Dominicana usa el mismo formulario y esa
   combinación ya no dice el país (tests/test_republica_dominicana.py).

2. Honduras entra a la plataforma sin ningún TOP. El perfil tiene que funcionar
   con cero registros: login, panel, pestañas y reportes sin ningún error en
   pantalla, solo avisos de que todavía no hay datos.

El formulario sigue el TOP Honduras versión 2 en papel, de noviembre de 2026.
"""
import io
import os
import re
import sys

import pandas as pd
import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from datos_sinteticos import base_sintetica  # noqa: E402
from pipeline.validacion_top import (  # noqa: E402
    CATEGORIAS_POR_PAIS, categorias_pais, centros_por_pais, clasificar_sustancia,
    detectar_pais, etiqueta_sustancia,
)
from test_bolivia import (  # noqa: E402
    _abrir_app, _entrar, _pestania, _sin_errores, base_vacia,  # noqa: F401
)

# Aprobados por la coordinadora del país el 28-nov-2026.
CENTROS_HONDURAS = {
    'CAIDT01': 'CAID Tegucigalpa',
    'CAIDS02': 'CAID San Pedro Sula',
    'CICR03':  'Centro Integral Casa Restauración',
    'HSR04':   'Hospital Psiquiátrico Santa Rosita',
    'CREA05':  'Hogares CREA Honduras',
    'FENIX06': 'Comunidad Terapéutica Fénix',
    'CERE07':  'CEREPA',
}
CODIGOS = list(CENTROS_HONDURAS)


def _leer(nombre):
    with open(os.path.join(RAIZ, nombre), encoding='utf-8') as f:
        return f.read()


def _promedio(html, sust):
    """Unidad que el formulario muestra bajo el promedio de una sustancia."""
    m = re.search(r'id="%s_prom"[^>]*>.*?<small[^>]*>([^<]*)</small>' % sust, html, re.S)
    assert m, f'falta el promedio de {sust}'
    return m.group(1)


# ── El formulario ───────────────────────────────────────────────────────────

def test_el_formulario_guarda_honduras_y_no_el_salvador():
    html = _leer('index_honduras.html')
    assert "pais: 'Honduras'" in html
    assert 'Salvador' not in html, 'quedó un resto del formulario de El Salvador'


def test_el_formulario_tiene_los_siete_centros_con_su_nombre():
    from pipeline.panel.gestion_claves import codigos_del_formulario
    assert codigos_del_formulario('Honduras') == CODIGOS
    m = re.search(r'<select id="centro" required>(.*?)</select>', _leer('index_honduras.html'), re.S)
    opciones = re.findall(r'<option value="([^"]+)">([^<]*)</option>', m.group(1))
    assert opciones == [(c, f'{c} · {n}') for c, n in CENTROS_HONDURAS.items()]


def test_el_formulario_usa_el_selector_de_centros():
    html = _leer('index_honduras.html')
    assert '// ── Selector de centros con búsqueda' in html
    assert re.search(r"if \(typeof validarCentroLista === 'function' && !validarCentroLista\(\)\)", html)


def test_sustancias_y_unidades_del_top_de_honduras():
    """TOP Honduras v2 en papel (noviembre 2026), Sección 1."""
    html = _leer('index_honduras.html')
    filas = re.findall(r'<tr>\s*<td>(?:<em[^>]*>)?([^<]+)(?:</em>)?</td>\s*<td><input[^>]*data-sust="([a-z_]+)"',
                       html)
    assert filas == [('Alcohol', 'alcohol'), ('Marihuana', 'marihuana'), ('Crack', 'crack'),
                     ('Cocaína', 'cocaina'), ('Metanfetamina (cristal)', 'metanfetamina'),
                     ('Otra sustancia problema', 'otra_sust')]
    assert {s: _promedio(html, s) for s in ('alcohol', 'marihuana', 'crack', 'cocaina',
                                            'metanfetamina', 'otra_sust')} == {
        'alcohol': 'Tragos/día', 'marihuana': 'Cigarrillos/día', 'crack': 'Piedras/día',
        'cocaina': 'Gramos/día', 'metanfetamina': 'Gramos/día', 'otra_sust': 'Medida/día'}
    assert not re.search('sedantes', html, re.I), 'en Honduras los sedantes van en Otra sustancia'


def test_la_sustancia_principal_ofrece_las_de_honduras():
    m = re.search(r'<select id="sustancia_principal"[^>]*>(.*?)</select>', _leer('index_honduras.html'), re.S)
    valores = [v for v in re.findall(r'<option value="([^"]*)"', m.group(1)) if v]
    assert valores == ['Alcohol', 'Marihuana', 'Crack', 'Cocaína', 'Metanfetamina', 'Otra']


def test_el_formulario_lleva_los_rotulos_del_top_de_honduras():
    html = re.sub(r'\s+', ' ', _leer('index_honduras.html'))
    assert '<title>QALAT — Formulario TOP · Honduras</title>' in html
    for rotulo in ('<label>a. Hurto</label>', '<label>b. Robo</label>',
                   '<label>c. Venta de droga</label>', '<label>d. Riña</label>',
                   'e. Violencia Intrafamiliar (Maltrato físico o psicológico)',
                   '<label>f. Otra acción</label>',
                   'a. Calificación del estado de salud psicológica del usuario',
                   'b. Días de trabajo remunerado',
                   'c. Días asistidos al Colegio o Instituto o Universidad o Centro de capacitación, etc.',
                   'd. Calificación del estado de salud física del usuario',
                   'e. ¿Tiene un lugar estable para vivir?',
                   'f. ¿Habita en una vivienda que cumple con las condiciones básicas?',
                   'g. Calificación global de calidad de vida del usuario'):
        assert rotulo in html, f'falta el rótulo {rotulo!r}'
    for viejo in ('Peleas', 'menudeo o reventa', 'Bolsa, línea'):
        assert viejo not in html, f'quedó el rótulo de El Salvador {viejo!r}'


def test_el_formulario_guarda_metanfetamina_donde_el_salvador_guarda_sedantes():
    """Mismos campos que El Salvador, salvo sedantes que pasa a metanfetamina."""
    from pipeline.panel.correccion import campos_del_formulario
    hn = campos_del_formulario('Honduras')
    sv = campos_del_formulario('El Salvador')
    assert [c.replace('metanfetamina', 'sedantes') for c in hn] == sv
    assert 'metanfetamina_total' in hn and 'crack_total' in hn


def test_honduras_tiene_sus_sustancias():
    assert CATEGORIAS_POR_PAIS['Honduras'] == ['Alcohol', 'Marihuana', 'Crack', 'Cocaína',
                                               'Metanfetamina', 'Otra sustancia']
    assert categorias_pais('Honduras') == CATEGORIAS_POR_PAIS['Honduras']
    assert clasificar_sustancia('Metanfetamina', 'Honduras') == 'Metanfetamina'
    assert clasificar_sustancia('cristal', 'Honduras') == 'Metanfetamina'
    assert clasificar_sustancia('Crack', 'Honduras') == 'Crack'
    assert clasificar_sustancia('Sedantes', 'Honduras') == 'Otra sustancia'
    assert etiqueta_sustancia('Metanfetamina', 'Honduras') == 'Metanfetamina (cristal)'
    assert etiqueta_sustancia('Cocaína', 'Honduras') == 'Cocaína'


def test_ningun_codigo_de_honduras_esta_en_otro_pais():
    c = centros_por_pais()
    assert set(c['Honduras']) == set(CODIGOS)
    for pais, codigos in c.items():
        if pais != 'Honduras':
            assert not (codigos & set(CODIGOS)), f'{pais} comparte códigos con Honduras'


# ── Honduras nunca se clasifica como otro país ──────────────────────────────

@pytest.mark.parametrize('centro', CODIGOS)
@pytest.mark.parametrize('columna', ['centro', 'Código del centro de tratamiento',
                                     'Código del centro de tratamiento_TOP1', 'centro_TOP1'])
def test_sin_columna_de_pais_los_centros_dicen_honduras(centro, columna):
    df = pd.DataFrame({columna: [centro, centro.lower() + ' '], 'crack_total': [5, 3],
                       'cocaina_total': [2, None]})
    assert detectar_pais(df) == 'Honduras'


def test_una_base_completa_de_honduras_sin_columna_de_pais():
    df = base_sintetica('Honduras', centros=('CAIDT01', 'HSR04', 'CERE07'))
    assert detectar_pais(df) == 'Honduras'
    assert detectar_pais(df.drop(columns=['pais'])) == 'Honduras'


def test_el_base_wide_de_honduras_sin_columna_de_pais(tmp_path):
    """El Wide renombra y agrega sufijos; el país se sigue leyendo bien."""
    from pipeline.wide_top import procesar_wide
    from datos_sinteticos import excel_bruto
    df = base_sintetica('Honduras', centros=('CAIDS02', 'FENIX06')).drop(columns=['pais'])
    res = procesar_wide(excel_bruto(df, str(tmp_path / 'bruto.xlsx')))
    wide = pd.read_excel(io.BytesIO(res['excel_bytes'].getvalue()), sheet_name=0, header=1)
    assert detectar_pais(wide) == 'Honduras'


def test_solo_crack_ya_no_es_el_salvador():
    df = pd.DataFrame({'crack_total': [4, 2], 'alcohol_total': [1, 0]})
    assert detectar_pais(df) is None


def test_solo_metanfetamina_ya_no_es_mexico():
    df = pd.DataFrame({'metanfetamina_total': [4, 2], 'alcohol_total': [1, 0]})
    assert detectar_pais(df) is None


def test_crack_con_metanfetamina_ya_no_es_honduras():
    """Desde 2026-12-15 es también el formulario de República Dominicana."""
    df = pd.DataFrame({'crack_total': [4, None], 'metanfetamina_total': [None, 2]})
    assert detectar_pais(df) is None


def test_la_columna_de_pais_manda():
    df = pd.DataFrame({'pais': ['Honduras'] * 2, 'centro': ['CJR', 'SJA']})
    assert detectar_pais(df) == 'Honduras'


def test_el_salvador_y_mexico_se_siguen_reconociendo_por_sus_centros():
    assert detectar_pais(pd.DataFrame({'centro': ['CJR', 'SJA'], 'crack_total': [5, 3]})) == 'El Salvador'
    assert detectar_pais(pd.DataFrame({'centro': ['SLIMB000615'], 'metanfetamina_total': [5]})) == 'México'


def test_los_reportes_toman_el_nombre_honduras():
    from pipeline import pptx_caract, pptx_seg, word_caract, word_seg
    for m in (pptx_caract, pptx_seg, word_caract, word_seg):
        assert m._extraer_pais('Supabase_Honduras') == 'Honduras'
        assert m._extraer_pais('TOP Honduras · Resumen') == 'Honduras'


# ── El perfil Honduras con cero registros ───────────────────────────────────

def test_honduras_aparece_en_el_login(base_vacia):
    at = _abrir_app({})
    at.run()
    assert not at.exception
    assert any(o.endswith('Honduras') for o in at.selectbox(key='login_pais').options)


def test_sin_el_secreto_de_honduras_el_login_se_niega_sin_romperse(base_vacia):
    """Mientras PASSWORD_HONDURAS no esté en Streamlit, nadie entra, y no hay error técnico."""
    at = _entrar(_abrir_app({}), 'Honduras', 'cualquiera')
    assert not at.exception
    assert any('Contraseña incorrecta' in e.value for e in at.error)


def test_clave_equivocada_no_entra(base_vacia):
    at = _entrar(_abrir_app({'PASSWORD_HONDURAS': 'correcta'}), 'Honduras', 'equivocada')
    assert not at.exception
    assert any('Contraseña incorrecta' in e.value for e in at.error)


def test_perfil_honduras_con_cero_registros(base_vacia):
    at = _entrar(_abrir_app({'PASSWORD_HONDURAS': 'correcta'}), 'Honduras', 'correcta')
    _sin_errores(at)
    assert at.session_state['rol_pais'] == 'Honduras'

    etiquetas = [t.label for t in at.tabs]
    for nombre in ('Panel de gestión', 'Reportes', 'Corrección de registros', 'Claves de centros'):
        assert any(nombre in e for e in etiquetas), f'falta la pestaña {nombre}'

    panel = _pestania(at, 'Panel de gestión')
    assert any('Aún no hay registros para Honduras' in i.value for i in panel.info)

    reportes = _pestania(at, 'Reportes')
    assert any('Aún no hay registros para Honduras' in i.value for i in reportes.info)
    assert not any('Generar' in b.label for b in reportes.button)

    corr = _pestania(at, 'Corrección de registros')
    corr.text_input[0].input('ROPE15031985')
    corr.button[0].click()
    at.run()
    _sin_errores(at)
    corr = _pestania(at, 'Corrección de registros')
    assert any('No hay TOP de Honduras' in i.value for i in corr.info)

    claves = _pestania(at, 'Claves de centros')
    claves.text_input[0].input('admin')
    claves.button[0].click()
    at.run()
    _sin_errores(at)
    claves = _pestania(at, 'Claves de centros')
    assert any('0 centros' in m.value for m in claves.markdown)
    assert list(claves.selectbox[0].options) == CODIGOS
    assert any('No hay claves activas' in c.value for c in claves.caption)


def test_unodc_ve_a_honduras_sin_datos(base_vacia):
    at = _entrar(_abrir_app({'PASSWORD_UNODC': 'unodc'}), 'UNODC', 'unodc')
    _sin_errores(at)
    at.selectbox(key='panel_pais_sb').set_value('Honduras').run()
    _sin_errores(at)
    panel = _pestania(at, 'Panel de gestión')
    assert any('Aún no hay registros para Honduras' in i.value for i in panel.info)
    assert 'Honduras' in at.selectbox(key='corr_pais_sel').options
    assert 'Honduras' in at.selectbox(key='claves_pais_sel').options
