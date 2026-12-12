"""Monitor de la app (monitor/revisar_app.py y .github/workflows/monitor_app.yml).

DECISIONES.md, "La app vuelve a cargar pipeline/ sola y un monitor la revisa
cada 30 minutos". Estas pruebas no abren ningún navegador: revisan la decisión
de qué es una falla y que el monitor no use secretos.
"""
import os
import re
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(RAIZ, 'monitor'))
import revisar_app as m  # noqa: E402

MAIN = 'abcdef0123' + '9' * 54
ACCESO = 'TOP\nACCESO AL SISTEMA\nIngresar →\nVersión abcdef0123'


def _leer(*partes):
    with open(os.path.join(RAIZ, *partes), encoding='utf-8') as f:
        return f.read()


def test_pantalla_de_acceso_con_la_version_de_main_esta_bien():
    assert m.evaluar([ACCESO], False, MAIN, 600)[0] == 'ok'


def test_el_error_del_10_de_diciembre_es_falla():
    texto = ("ImportError: cannot import name 'ingresos_fuera_de_linea_base' "
             "from 'pipeline.validacion_top'\nTraceback:")
    estado, detalle = m.evaluar([texto], True, MAIN, 600)
    assert estado == 'error'
    assert 'ImportError' in detalle
    # Solo el tipo de error: el registro de Actions es público.
    assert 'ingresos_fuera_de_linea_base' not in detalle


def test_oh_no_de_streamlit_cloud_es_falla():
    assert m.evaluar(['Oh no.\nError running app.'], False, MAIN, 600)[0] == 'error'


def test_mientras_carga_se_sigue_esperando():
    assert m.evaluar(['Please wait...'], False, MAIN, 600)[0] == 'esperando'


def test_version_vieja_es_falla_pasado_el_plazo():
    estado, detalle = m.evaluar([ACCESO.replace('abcdef0123', '1111111111')], False, MAIN, 45)
    assert estado == 'error'
    assert 'código viejo' in detalle


def test_version_distinta_recien_cambiado_main_se_espera():
    assert m.evaluar([ACCESO.replace('abcdef0123', '1111111111')], False, MAIN, 10)[0] == 'ok'


def test_sin_version_en_el_pie_es_falla():
    assert m.evaluar(['ACCESO AL SISTEMA'], False, MAIN, 600)[0] == 'error'


def test_el_monitor_lee_lo_que_app_muestra():
    """El texto del pie de app.py y el patrón del monitor tienen que coincidir."""
    app = _leer('app.py')
    assert "st.caption(f'Versión {_pipeline_version.corta}')" in app
    assert m.PATRON_VERSION.search('Versión 0123456789')
    assert m.TEXTO_OK in app


def test_el_monitor_no_usa_secretos_ni_inicia_sesion():
    flujo = _leer('.github', 'workflows', 'monitor_app.yml')
    script = _leer('monitor', 'revisar_app.py')
    assert 'secrets.' not in flujo
    assert 'permissions:\n  contents: read' in flujo
    for prohibido in ('st.secrets', 'SUPABASE', 'password', 'Contraseña', '.fill(', 'screenshot'):
        assert prohibido not in script, prohibido


def test_el_monitor_corre_cada_30_minutos_con_playwright_fijo():
    flujo = _leer('.github', 'workflows', 'monitor_app.yml')
    minutos = re.search(r"cron: '([0-9,]+) \* \* \* \*'", flujo).group(1).split(',')
    assert len(minutos) == 2 and abs(int(minutos[1]) - int(minutos[0])) == 30
    assert re.search(r'playwright==[0-9]+\.[0-9]+\.[0-9]+', flujo)
    assert 'ref: main' in flujo


def test_el_monitor_calcula_la_version_con_la_misma_funcion_que_el_servidor():
    """La versión de main que el monitor compara con el pie sale de
    `recarga_pipeline.huella`, la misma función que usa app.py para el pie. Si
    alguien le da al monitor un cálculo propio, los dos números pueden no
    coincidir (2026-12-11, `c3264b2ef5` contra `06e5da4bd3`)."""
    import recarga_pipeline
    assert m.recarga_pipeline is recarga_pipeline
    codigo = _leer('monitor', 'revisar_app.py')
    assert "recarga_pipeline.huella(RAIZ / 'pipeline')" in codigo
    app = _leer('app.py')
    assert "intentos_de_importacion(os.path.join(_RAIZ, 'pipeline'))" in app
    assert "st.caption(f'Versión {_pipeline_version.corta}')" in app
