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


# ── Plazo desde la publicación y revisión después de un push (2026-12-12) ────

def test_la_hora_de_publicacion_es_la_primera_ejecucion_en_main():
    """Con el merge en dos pasos, el commit se prueba primero en su rama y se
    publica después. Cuenta solo cuando llegó a main."""
    sha = 'e16893c' + '0' * 33
    runs = [
        {'head_sha': sha, 'head_branch': 'fix/x', 'event': 'push', 'created_at': '2026-12-12T15:50:28Z'},
        {'head_sha': sha, 'head_branch': 'main', 'event': 'push', 'created_at': '2026-12-12T15:56:13Z'},
        {'head_sha': sha, 'head_branch': 'main', 'event': 'dynamic', 'created_at': '2026-12-12T15:56:12Z'},
        {'head_sha': 'otro', 'head_branch': 'main', 'event': 'push', 'created_at': '2026-12-12T10:00:00Z'},
    ]
    from datetime import datetime, timezone
    esperado = datetime(2026, 12, 12, 15, 56, 12, tzinfo=timezone.utc).timestamp()
    assert m.publicado_en_desde_runs(runs, sha) == esperado
    assert m.publicado_en_desde_runs(runs[:1], sha) is None


def _revisor(respuestas):
    """Imita `revisar`: devuelve las respuestas en orden y anota los minutos."""
    vistos = []

    def revisar(url, version_main, minutos, gracia):
        vistos.append(round(minutos))
        version = respuestas[min(len(vistos), len(respuestas)) - 1]
        texto = ACCESO.replace('abcdef0123', version) if version != 'error' else 'Traceback ImportError'
        return m.evaluar([texto], version == 'error', MAIN, minutos, gracia)
    return revisar, vistos


def test_tras_publicar_termina_bien_cuando_aparece_la_version_nueva():
    revisar, vistos = _revisor(['1111111111', '1111111111', 'abcdef0123'])
    esperas = []
    estado, detalle = m.tras_publicar('u', MAIN, 1, revisar, esperas.append, lambda t: None)
    assert estado == 'ok' and 'versión de main' in detalle
    assert vistos == [5, 10, 15]          # a los 5 min y cada 5
    assert esperas[0] == 4 * 60           # espera hasta los 5 min


def test_tras_publicar_falla_si_a_los_35_min_sigue_la_version_vieja():
    """Es el caso de las caídas: se publicó y no se hizo el Reboot."""
    revisar, vistos = _revisor(['1111111111'])
    estado, detalle = m.tras_publicar('u', MAIN, 0, revisar, lambda s: None, lambda t: None)
    assert estado == 'error' and 'código viejo' in detalle
    assert vistos[-1] == m.LIMITE_TRAS_PUBLICAR_MIN == 35


def test_tras_publicar_un_error_de_un_instante_se_mira_de_nuevo():
    revisar, vistos = _revisor(['error', 'abcdef0123'])
    estado, _ = m.tras_publicar('u', MAIN, 5, revisar, lambda s: None, lambda t: None)
    assert estado == 'ok' and len(vistos) == 2


def test_tras_publicar_un_error_que_sigue_es_falla():
    revisar, vistos = _revisor(['error'])
    estado, detalle = m.tras_publicar('u', MAIN, 5, revisar, lambda s: None, lambda t: None)
    assert estado == 'error' and 'ImportError' in detalle and len(vistos) == 2


def test_el_monitor_corre_despues_de_cada_push_a_main():
    flujo = _leer('.github', 'workflows', 'monitor_app.yml')
    assert re.search(r'on:\n  push:\n    branches: \[main\]', flujo)
    assert '--tras-publicar' in flujo
    assert 'github.event.repository.pushed_at' in flujo
    # Cola propia por tipo de ejecución, y tiempo para la revisión completa.
    assert 'group: monitor-app-${{ github.event_name }}' in flujo
    limite = int(re.search(r'timeout-minutes: (\d+)', flujo).group(1))
    assert limite > m.LIMITE_TRAS_PUBLICAR_MIN + 5
