"""
Bolivia, país nuevo de la plataforma TOP (2026-11-24).

Dos riesgos que estas pruebas cierran:

1. Bolivia usa el mismo formulario de sustancias que Perú. Antes, un conjunto
   de registros sin columna de país y con pasta base se declaraba "Perú". Los
   datos de Bolivia nunca pueden quedar como Perú: el país sale de la columna
   `pais`, o de los códigos de centro de su formulario, o queda desconocido.

2. Bolivia entra a la plataforma sin ningún TOP, para que el Ministerio de
   Salud la conozca. El perfil tiene que funcionar con cero registros: login,
   panel, pestañas y reportes sin ningún error en pantalla, solo avisos de que
   todavía no hay datos.
"""
import io
import json
import os
import re
import sys
from unittest import mock

import pandas as pd
import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from datos_sinteticos import base_sintetica  # noqa: E402
from pipeline.validacion_top import (  # noqa: E402
    CATEGORIAS_POR_PAIS, FORMULARIO_POR_PAIS, categorias_pais, centros_por_pais,
    clasificar_sustancia, detectar_pais,
)

CENTROS_BOLIVIA = ['TJ1PP126', 'CH1PP126', 'LP1PP126', 'LP2PP126', 'LP3PP126',
                   'LP4PP126', 'SC1PP126', 'SC2PP126', 'CBA1PP126', 'CBA2PP126']


def _leer(nombre):
    with open(os.path.join(RAIZ, nombre), encoding='utf-8') as f:
        return f.read()


# ── El formulario ───────────────────────────────────────────────────────────

def test_el_formulario_guarda_bolivia_y_no_peru():
    html = _leer('index_bolivia.html')
    assert "pais:'Bolivia'" in html
    assert "pais:'Perú'" not in html, 'el formulario de Bolivia guardaría los TOP como Perú'


def test_el_formulario_tiene_solo_los_diez_centros_de_bolivia():
    from pipeline.panel.gestion_claves import codigos_del_formulario
    assert codigos_del_formulario('Bolivia') == CENTROS_BOLIVIA


def test_el_formulario_lleva_los_rotulos_del_top_de_bolivia():
    html = _leer('index_bolivia.html')
    assert '<title>TOP Bolivia</title>' in html
    for rotulo in ('Hurto (sin violencia)', 'Robo (con violencia)', '<label>Riña</label>',
                   'Días asistidos al Colegio, Instituto, Universidad o Centro de capacitación'):
        assert rotulo in html, f'falta el rótulo {rotulo!r}'
    assert 'Riña / Pelea' not in html


def test_el_formulario_guarda_los_mismos_campos_que_peru():
    """Los rótulos cambian; los nombres de los campos en la base no."""
    from pipeline.panel.correccion import campos_del_formulario
    assert campos_del_formulario('Bolivia') == campos_del_formulario('Perú')


def test_bolivia_tiene_las_sustancias_de_peru():
    assert CATEGORIAS_POR_PAIS['Bolivia'] == CATEGORIAS_POR_PAIS['Perú']
    assert categorias_pais('Bolivia') == categorias_pais('Perú')
    assert clasificar_sustancia('pasta base', 'Bolivia') == 'Pasta Base'
    assert clasificar_sustancia('heroina', 'Bolivia') == 'Otra sustancia'


def test_la_lista_de_formularios_es_una_sola():
    """La detección por centro y la corrección miran los mismos formularios."""
    from pipeline.panel import correccion, gestion_claves
    assert FORMULARIO_POR_PAIS == correccion.FORMULARIO_POR_PAIS
    for pais, archivo in gestion_claves.FORMULARIO_POR_PAIS.items():
        assert FORMULARIO_POR_PAIS[pais] == archivo


def test_ningun_codigo_de_centro_esta_en_dos_paises():
    c = centros_por_pais()
    assert set(c['Bolivia']) == set(CENTROS_BOLIVIA)
    paises = list(c)
    for i, a in enumerate(paises):
        for b in paises[i + 1:]:
            assert not (c[a] & c[b]), f'{a} y {b} comparten códigos: {sorted(c[a] & c[b])}'


# ── Bolivia nunca se clasifica como Perú ────────────────────────────────────

@pytest.mark.parametrize('centro', CENTROS_BOLIVIA)
@pytest.mark.parametrize('columna', ['centro', 'Código del centro de tratamiento',
                                     'Código del centro de tratamiento_TOP1', 'centro_TOP1'])
def test_sin_columna_de_pais_los_centros_dicen_bolivia(centro, columna):
    df = pd.DataFrame({columna: [centro, centro.lower() + ' '], 'pastabase_total': [5, 3],
                       'cocaina_total': [2, None]})
    assert detectar_pais(df) == 'Bolivia'


def test_una_base_completa_de_bolivia_sin_columna_de_pais():
    df = base_sintetica('Bolivia', centros=('LP1PP126', 'SC1PP126', 'CBA2PP126'))
    assert detectar_pais(df) == 'Bolivia'
    assert detectar_pais(df.drop(columns=['pais'])) == 'Bolivia'


def test_el_base_wide_de_bolivia_sin_columna_de_pais(tmp_path):
    """El Wide renombra y agrega sufijos; el país se sigue leyendo bien."""
    from pipeline.wide_top import procesar_wide
    sys.path.insert(0, RAIZ)
    from datos_sinteticos import excel_bruto
    df = base_sintetica('Bolivia', centros=('LP1PP126', 'TJ1PP126')).drop(columns=['pais'])
    res = procesar_wide(excel_bruto(df, str(tmp_path / 'bruto.xlsx')))
    wide = pd.read_excel(io.BytesIO(res['excel_bytes'].getvalue()), sheet_name=0, header=1)
    assert detectar_pais(wide) != 'Perú'
    assert detectar_pais(wide) == 'Bolivia'


def test_solo_pasta_base_ya_no_es_peru():
    """Sin país ni centro, la pasta base es de Perú y de Bolivia: no se sabe."""
    df = pd.DataFrame({'pastabase_total': [4, 2], 'alcohol_total': [1, 0]})
    assert detectar_pais(df) is None


def test_la_columna_de_pais_manda():
    df = pd.DataFrame({'pais': ['Bolivia'] * 2, 'centro': ['EESS02SB', 'EESS13C']})
    assert detectar_pais(df) == 'Bolivia'


def test_peru_se_sigue_reconociendo_por_sus_centros():
    df = pd.DataFrame({'centro': ['EESS02SB', 'EESS13C'], 'pastabase_total': [5, 3]})
    assert detectar_pais(df) == 'Perú'


def test_los_reportes_toman_el_nombre_bolivia():
    """Las portadas de PowerPoint y Word sacan el país del texto del Wide."""
    from pipeline import pptx_caract, pptx_seg, word_caract, word_seg
    for m in (pptx_caract, pptx_seg, word_caract, word_seg):
        assert m._extraer_pais('Supabase_Bolivia') == 'Bolivia'
        assert m._extraer_pais('TOP Bolivia · Resumen') == 'Bolivia'


# ── El perfil Bolivia con cero registros ────────────────────────────────────

class _Respuesta(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *a):
        return False


def _supabase_vacio(req, *a, **k):
    """Supabase sin ningún registro de Bolivia y con la clave de administrador 'admin'."""
    url = req.full_url if hasattr(req, 'full_url') else str(req)
    if '/rpc/admin_listar_centros' in url:
        datos = json.loads(req.data.decode('utf-8'))
        cuerpo = ({'ok': True, 'centros': []} if datos.get('p_clave') == 'admin'
                  else {'ok': False, 'error': 'clave'})
    elif '/rpc/' in url:
        cuerpo = {'ok': False}
    else:
        cuerpo = []
    return _Respuesta(json.dumps(cuerpo).encode('utf-8'))


def _abrir_app(secretos):
    pytest.importorskip('streamlit')
    from streamlit.testing.v1 import AppTest
    from pipeline.panel.data import cargar_datos_pais
    cargar_datos_pais.clear()
    at = AppTest.from_file(os.path.join(RAIZ, 'app.py'), default_timeout=120)
    at.secrets['SUPABASE_URL'] = 'https://supabase.invalid'
    at.secrets['SUPABASE_KEY'] = 'llave-de-prueba'
    for k, v in secretos.items():
        at.secrets[k] = v
    return at


def _entrar(at, perfil, clave):
    at.run()
    assert not at.exception, at.exception
    at.selectbox(key='login_pais').set_value(perfil)
    at.text_input(key='login_clave').set_value(clave)
    at.button(key='btn_login').click().run()
    return at


def _sin_errores(at):
    assert not at.exception, [e.value for e in at.exception]
    assert not at.error, [e.value for e in at.error]
    assert not at.warning, [e.value for e in at.warning]


def _pestania(at, nombre):
    return next(t for t in at.tabs if nombre in t.label)


@pytest.fixture
def base_vacia():
    with mock.patch('urllib.request.urlopen', _supabase_vacio):
        yield


def test_bolivia_aparece_en_el_login(base_vacia):
    at = _abrir_app({})
    at.run()
    assert not at.exception
    assert any(o.endswith('Bolivia') for o in at.selectbox(key='login_pais').options)


def test_sin_el_secreto_de_bolivia_el_login_se_niega_sin_romperse(base_vacia):
    """Mientras PASSWORD_BOLIVIA no esté en Streamlit, nadie entra, y no hay error técnico."""
    at = _entrar(_abrir_app({}), 'Bolivia', 'cualquiera')
    assert not at.exception
    assert any('Contraseña incorrecta' in e.value for e in at.error)
    assert not at.session_state['autenticado'] if 'autenticado' in at.session_state else True


def test_clave_equivocada_no_entra(base_vacia):
    at = _entrar(_abrir_app({'PASSWORD_BOLIVIA': 'correcta'}), 'Bolivia', 'equivocada')
    assert not at.exception
    assert any('Contraseña incorrecta' in e.value for e in at.error)


def test_perfil_bolivia_con_cero_registros(base_vacia):
    at = _entrar(_abrir_app({'PASSWORD_BOLIVIA': 'correcta'}), 'Bolivia', 'correcta')
    _sin_errores(at)
    assert at.session_state['rol_pais'] == 'Bolivia'

    etiquetas = [t.label for t in at.tabs]
    for nombre in ('Panel de gestión', 'Reportes', 'Corrección de registros', 'Claves de centros'):
        assert any(nombre in e for e in etiquetas), f'falta la pestaña {nombre}'

    panel = _pestania(at, 'Panel de gestión')
    assert any('Aún no hay registros para Bolivia' in i.value for i in panel.info)

    reportes = _pestania(at, 'Reportes')
    assert any('Aún no hay registros para Bolivia' in i.value for i in reportes.info)
    assert not any('Generar' in b.label for b in reportes.button), \
        'con cero registros no se ofrecen reportes que no se pueden armar'

    # Corrección: buscar un código devuelve "no hay TOP", no un error.
    corr = _pestania(at, 'Corrección de registros')
    corr.text_input[0].input('ROPE15031985')
    corr.button[0].click()
    at.run()
    _sin_errores(at)
    corr = _pestania(at, 'Corrección de registros')
    assert any('No hay TOP de Bolivia' in i.value for i in corr.info)

    # Claves de centros: con la clave de administrador, cero centros y la lista
    # de los diez códigos del formulario para crear claves.
    claves = _pestania(at, 'Claves de centros')
    claves.text_input[0].input('admin')
    claves.button[0].click()
    at.run()
    _sin_errores(at)
    claves = _pestania(at, 'Claves de centros')
    assert any('0 centros' in m.value for m in claves.markdown)
    assert list(claves.selectbox[0].options) == CENTROS_BOLIVIA
    assert any('No hay claves activas' in c.value for c in claves.caption)


def test_unodc_ve_a_bolivia_sin_datos(base_vacia):
    at = _entrar(_abrir_app({'PASSWORD_UNODC': 'unodc'}), 'UNODC', 'unodc')
    _sin_errores(at)
    at.selectbox(key='panel_pais_sb').set_value('Bolivia').run()
    _sin_errores(at)
    panel = _pestania(at, 'Panel de gestión')
    assert any('Aún no hay registros para Bolivia' in i.value for i in panel.info)
    assert 'Bolivia' in at.selectbox(key='corr_pais_sel').options
    assert 'Bolivia' in at.selectbox(key='claves_pais_sel').options
