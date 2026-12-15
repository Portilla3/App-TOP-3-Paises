"""
República Dominicana, país nuevo de la plataforma TOP (2026-12-15).

Las mismas pruebas que Honduras (tests/test_honduras.py), ahora para República
Dominicana. Dos riesgos que cierran:

1. El TOP de República Dominicana (versión 2, noviembre 2026) es el mismo de
   Honduras: mismas sustancias, unidades, transgresión y salud. Por eso ninguna
   combinación de sustancias dice cuál de los dos es. Los datos de República
   Dominicana nunca pueden quedar como Honduras ni al revés: el país sale de la
   columna `pais`, o de los códigos de centro de su formulario, o queda
   desconocido.

2. República Dominicana entra a la plataforma sin ningún TOP. El perfil tiene
   que funcionar con cero registros: login, panel, pestañas y reportes sin
   ningún error en pantalla, solo avisos de que todavía no hay datos.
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
    CATEGORIAS_POR_PAIS, ETIQUETAS_POR_PAIS, categorias_pais, centros_por_pais,
    clasificar_sustancia, detectar_pais, etiqueta_sustancia,
)
from test_bolivia import (  # noqa: E402
    _abrir_app, _entrar, _pestania, _sin_errores, base_vacia,  # noqa: F401
)

RD = 'República Dominicana'
FORMULARIO = 'index_republicadominicana.html'
SECRETO = 'PASSWORD_REPUBLICA_DOMINICANA'

# Código y nombre corto que muestra el selector (2026-12-15).
CENTROS_RD = {
    'FUNCA':  'Dios es Fiel',
    'CHUEC':  'Hermanos Unidos en Cristo',
    'DJTCHI': 'Desafío Juvenil',
}
CODIGOS = list(CENTROS_RD)


def _leer(nombre):
    with open(os.path.join(RAIZ, nombre), encoding='utf-8') as f:
        return f.read()


def _sin_comentarios(html):
    return re.sub(r'<!--.*?-->', '', html, flags=re.S)


# ── El formulario ───────────────────────────────────────────────────────────

def test_el_formulario_guarda_republica_dominicana():
    html = _leer(FORMULARIO)
    assert "pais: 'República Dominicana'" in html
    assert 'Honduras' not in html, 'quedó un resto del formulario de Honduras'
    assert 'Salvador' not in html, 'quedó un resto del formulario de El Salvador'


def test_el_formulario_tiene_los_tres_centros_con_su_nombre():
    from pipeline.panel.gestion_claves import codigos_del_formulario
    assert codigos_del_formulario(RD) == CODIGOS
    m = re.search(r'<select id="centro" required>(.*?)</select>', _leer(FORMULARIO), re.S)
    opciones = re.findall(r'<option value="([^"]+)">([^<]*)</option>', _sin_comentarios(m.group(1)))
    assert opciones == [(c, f'{c} · {n}') for c, n in CENTROS_RD.items()]


def test_el_formulario_usa_el_selector_de_centros():
    html = _leer(FORMULARIO)
    assert '// ── Selector de centros con búsqueda' in html
    assert re.search(r"if \(typeof validarCentroLista === 'function' && !validarCentroLista\(\)\)", html)


def test_el_formulario_es_el_de_honduras_salvo_el_pais_y_los_centros():
    """El TOP v2 de los dos países es el mismo en papel; el HTML también."""
    def normalizar(html, pais):
        html = re.sub(r'<select id="centro" required>.*?</select>', '', html, flags=re.S)
        return html.replace('🇩🇴', '').replace('🇭🇳', '').replace(pais, 'PAIS')
    assert normalizar(_leer(FORMULARIO), RD) == normalizar(_leer('index_honduras.html'), 'Honduras')


def test_sustancias_y_unidades_del_top_de_republica_dominicana():
    """TOP República Dominicana v2 en papel (noviembre 2026), Sección 1."""
    html = _leer(FORMULARIO)
    filas = re.findall(r'<tr>\s*<td>(?:<em[^>]*>)?([^<]+)(?:</em>)?</td>\s*<td><input[^>]*data-sust="([a-z_]+)"',
                       html)
    assert filas == [('Alcohol', 'alcohol'), ('Marihuana', 'marihuana'), ('Crack', 'crack'),
                     ('Cocaína', 'cocaina'), ('Metanfetamina (cristal)', 'metanfetamina'),
                     ('Otra sustancia problema', 'otra_sust')]
    assert not re.search('sedantes|pasta|hero[ií]na', html, re.I)


def test_republica_dominicana_tiene_sus_sustancias():
    assert CATEGORIAS_POR_PAIS[RD] == ['Alcohol', 'Marihuana', 'Crack', 'Cocaína',
                                       'Metanfetamina', 'Otra sustancia']
    assert CATEGORIAS_POR_PAIS[RD] == CATEGORIAS_POR_PAIS['Honduras']
    assert ETIQUETAS_POR_PAIS[RD] == ETIQUETAS_POR_PAIS['Honduras']
    assert categorias_pais(RD) == CATEGORIAS_POR_PAIS[RD]
    assert clasificar_sustancia('cristal', RD) == 'Metanfetamina'
    assert clasificar_sustancia('Crack', RD) == 'Crack'
    assert clasificar_sustancia('Sedantes', RD) == 'Otra sustancia'
    assert etiqueta_sustancia('Metanfetamina', RD) == 'Metanfetamina (cristal)'


def test_correccion_lee_los_mismos_campos_que_honduras():
    from pipeline.panel.correccion import campos_del_formulario
    assert campos_del_formulario(RD) == campos_del_formulario('Honduras')


def test_ningun_codigo_de_republica_dominicana_esta_en_otro_pais():
    c = centros_por_pais()
    assert set(c[RD]) == set(CODIGOS)
    for pais, codigos in c.items():
        if pais != RD:
            assert not (codigos & set(CODIGOS)), f'{pais} comparte códigos con República Dominicana'


# ── República Dominicana y Honduras no se confunden ─────────────────────────

@pytest.mark.parametrize('centro', CODIGOS)
@pytest.mark.parametrize('columna', ['centro', 'Código del centro de tratamiento',
                                     'Código del centro de tratamiento_TOP1', 'centro_TOP1'])
def test_sin_columna_de_pais_los_centros_dicen_republica_dominicana(centro, columna):
    df = pd.DataFrame({columna: [centro, centro.lower() + ' '], 'crack_total': [5, 3],
                       'metanfetamina_total': [2, None]})
    assert detectar_pais(df) == RD


def test_una_base_completa_sin_columna_de_pais():
    df = base_sintetica(RD, centros=('FUNCA', 'DJTCHI'))
    assert detectar_pais(df) == RD
    assert detectar_pais(df.drop(columns=['pais'])) == RD


def test_el_base_wide_sin_columna_de_pais(tmp_path):
    from pipeline.wide_top import procesar_wide
    from datos_sinteticos import excel_bruto
    df = base_sintetica(RD, centros=('CHUEC', 'FUNCA')).drop(columns=['pais'])
    res = procesar_wide(excel_bruto(df, str(tmp_path / 'bruto.xlsx')))
    wide = pd.read_excel(io.BytesIO(res['excel_bytes'].getvalue()), sheet_name=0, header=1)
    assert detectar_pais(wide) == RD


def test_crack_con_metanfetamina_ya_no_dice_el_pais():
    """Es el formulario de Honduras y el de República Dominicana."""
    df = pd.DataFrame({'crack_total': [4, None], 'metanfetamina_total': [None, 2]})
    assert detectar_pais(df) is None


def test_la_columna_de_pais_manda():
    df = pd.DataFrame({'pais': [RD] * 2, 'centro': ['CAIDT01', 'CERE07']})
    assert detectar_pais(df) == RD


def test_los_reportes_toman_el_nombre_republica_dominicana():
    from pipeline import pptx_caract, pptx_seg, word_caract, word_seg
    for m in (pptx_caract, pptx_seg, word_caract, word_seg):
        assert m._extraer_pais('Supabase_República_Dominicana') == RD
        assert m._extraer_pais('TOP República Dominicana · Resumen') == RD


# ── El perfil República Dominicana con cero registros ───────────────────────

def test_republica_dominicana_aparece_en_el_login(base_vacia):
    at = _abrir_app({})
    at.run()
    assert not at.exception
    assert any(o.endswith(RD) for o in at.selectbox(key='login_pais').options)


def test_sin_el_secreto_el_login_se_niega_sin_romperse(base_vacia):
    """Mientras el secreto no esté en Streamlit, nadie entra, y no hay error técnico."""
    at = _entrar(_abrir_app({}), RD, 'cualquiera')
    assert not at.exception
    assert any('Contraseña incorrecta' in e.value for e in at.error)


def test_clave_equivocada_no_entra(base_vacia):
    at = _entrar(_abrir_app({SECRETO: 'correcta'}), RD, 'equivocada')
    assert not at.exception
    assert any('Contraseña incorrecta' in e.value for e in at.error)


def test_perfil_con_cero_registros(base_vacia):
    at = _entrar(_abrir_app({SECRETO: 'correcta'}), RD, 'correcta')
    _sin_errores(at)
    assert at.session_state['rol_pais'] == RD

    etiquetas = [t.label for t in at.tabs]
    for nombre in ('Panel de gestión', 'Reportes', 'Corrección de registros', 'Claves de centros'):
        assert any(nombre in e for e in etiquetas), f'falta la pestaña {nombre}'

    panel = _pestania(at, 'Panel de gestión')
    assert any(f'Aún no hay registros para {RD}' in i.value for i in panel.info)

    reportes = _pestania(at, 'Reportes')
    assert any(f'Aún no hay registros para {RD}' in i.value for i in reportes.info)
    assert not any('Generar' in b.label for b in reportes.button)

    corr = _pestania(at, 'Corrección de registros')
    corr.text_input[0].input('ROPE15031985')
    corr.button[0].click()
    at.run()
    _sin_errores(at)
    corr = _pestania(at, 'Corrección de registros')
    assert any(f'No hay TOP de {RD}' in i.value for i in corr.info)

    claves = _pestania(at, 'Claves de centros')
    claves.text_input[0].input('admin')
    claves.button[0].click()
    at.run()
    _sin_errores(at)
    claves = _pestania(at, 'Claves de centros')
    assert any('0 centros' in m.value for m in claves.markdown)
    assert list(claves.selectbox[0].options) == CODIGOS
    assert any('No hay claves activas' in c.value for c in claves.caption)


def test_unodc_ve_a_republica_dominicana_sin_datos(base_vacia):
    at = _entrar(_abrir_app({'PASSWORD_UNODC': 'unodc'}), 'UNODC', 'unodc')
    _sin_errores(at)
    at.selectbox(key='panel_pais_sb').set_value(RD).run()
    _sin_errores(at)
    panel = _pestania(at, 'Panel de gestión')
    assert any(f'Aún no hay registros para {RD}' in i.value for i in panel.info)
    assert RD in at.selectbox(key='corr_pais_sel').options
    assert RD in at.selectbox(key='claves_pais_sel').options
