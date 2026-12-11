"""
monitor/revisar_app.py — revisa que la app TOP cargue y corra el código de main.

Lo corre GitHub Actions cada 30 minutos (.github/workflows/monitor_app.yml). Si
falla, GitHub avisa por correo. Ver INCIDENTES.md, 2026-12-10: la app estuvo
caída unas 5,5 horas y nadie se enteró hasta que un país escribió por WhatsApp.

Qué revisa, solo en la pantalla de acceso (nunca inicia sesión, no usa claves y
no ve datos de pacientes):

1. Que la pantalla de acceso cargue ("ACCESO AL SISTEMA") y no haya un error de
   Streamlit a la vista.
2. Que la versión del pie ("Versión xxxxxxxxxx", la huella de pipeline/) sea la
   de main. Si main cambió hace menos de GRACIA_MIN minutos, una versión
   distinta solo se anota: Streamlit puede estar desplegando todavía.

El repositorio es público y el registro de Actions también: el script anota
solo el tipo de error, sin capturas de pantalla.

Uso: python monitor/revisar_app.py [URL]
"""
import os
import re
import subprocess
import sys
import time
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
import recarga_pipeline  # noqa: E402

URL = 'https://monitoreo-tratamiento-top3.streamlit.app'
ESPERA_MAX_S = 150      # una app dormida tarda en despertar
GRACIA_MIN = 30         # tiempo que se le da a Streamlit para desplegar main
PAUSA_REINTENTO_S = int(os.environ.get('MONITOR_PAUSA_S', '120'))

TEXTO_OK = 'ACCESO AL SISTEMA'
PATRON_VERSION = re.compile(r'Versi[oó]n ([0-9a-f]{10})\b')
TEXTOS_ERROR = ('Traceback', 'ImportError', 'ModuleNotFoundError', 'KeyError',
                'Error running app', 'Oh no.')
BOTONES_DESPERTAR = ('Yes, get this app back up', 'get this app back up')


def evaluar(textos, hay_excepcion, version_main, minutos_desde_main):
    """Decide a partir de lo que se vio en la página. Devuelve (estado, detalle),
    con estado 'ok', 'error' o 'esperando' (todavía cargando)."""
    todo = '\n'.join(textos)
    if hay_excepcion:
        return 'error', 'Streamlit muestra un error: ' + _tipo_error(todo)
    for t in TEXTOS_ERROR:
        if t in todo:
            return 'error', f'La página muestra "{t}": ' + _tipo_error(todo)
    if TEXTO_OK not in todo:
        return 'esperando', 'La pantalla de acceso todavía no aparece'
    m = PATRON_VERSION.search(todo)
    if not m:
        return 'error', 'Carga la pantalla de acceso, pero no se ve la versión del pie'
    version_app = m.group(1)
    if version_app != version_main[:10]:
        if minutos_desde_main is not None and minutos_desde_main < GRACIA_MIN:
            return 'ok', (f'Versión {version_app}, main tiene {version_main[:10]}: main cambió '
                          f'hace {minutos_desde_main:.0f} min, se espera el despliegue')
        return 'error', (f'La app corre código viejo: versión {version_app}, '
                         f'main tiene {version_main[:10]}')
    return 'ok', f'Pantalla de acceso con la versión de main ({version_app})'


def _tipo_error(texto):
    """Solo la primera línea que nombra el error, sin el detalle."""
    for linea in texto.splitlines():
        m = re.search(r'\b([A-Z][A-Za-z]*Error)\b', linea)
        if m:
            return m.group(1)
    return 'sin tipo reconocible'


def _minutos_desde_main():
    try:
        ts = subprocess.run(['git', 'log', '-1', '--format=%ct'], cwd=RAIZ,
                            capture_output=True, text=True, check=True).stdout.strip()
        return (time.time() - int(ts)) / 60
    except Exception:  # noqa: BLE001
        return None


def _mirar(pagina):
    """Texto visible de la página y de sus marcos (la app va dentro de uno)."""
    textos, hay_excepcion = [], False
    for marco in pagina.frames:
        try:
            textos.append(marco.locator('body').inner_text(timeout=2000))
            if marco.locator('[data-testid="stException"]').count():
                hay_excepcion = True
        except Exception:  # noqa: BLE001  (marco que se recarga)
            pass
    return textos, hay_excepcion


def _despertar(pagina):
    for marco in pagina.frames:
        for texto in BOTONES_DESPERTAR:
            try:
                boton = marco.get_by_role('button', name=re.compile(texto, re.I))
                if boton.count():
                    boton.first.click(timeout=5000)
                    return True
            except Exception:  # noqa: BLE001
                pass
    return False


def revisar(url, version_main, minutos_desde_main):
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        navegador = p.chromium.launch()
        pagina = navegador.new_page()
        pagina.goto(url, wait_until='domcontentloaded', timeout=60000)
        limite = time.time() + ESPERA_MAX_S
        estado, detalle = 'esperando', 'La pantalla de acceso no apareció'
        while time.time() < limite:
            if _despertar(pagina):
                print('La app estaba dormida: se pidió despertarla.')
            textos, hay_excepcion = _mirar(pagina)
            estado, detalle = evaluar(textos, hay_excepcion, version_main, minutos_desde_main)
            if estado != 'esperando':
                break
            time.sleep(5)
        navegador.close()
    if estado == 'esperando':
        estado, detalle = 'error', f'La pantalla de acceso no apareció en {ESPERA_MAX_S} s'
    return estado, detalle


def main():
    url = sys.argv[1] if len(sys.argv) > 1 else URL
    version_main = recarga_pipeline.huella(RAIZ / 'pipeline')
    minutos = _minutos_desde_main()
    for intento in (1, 2):
        estado, detalle = revisar(url, version_main, minutos)
        print(f'Intento {intento}: {estado}. {detalle}')
        if estado == 'ok':
            break
        if intento == 1:
            time.sleep(PAUSA_REINTENTO_S)
    resumen = os.environ.get('GITHUB_STEP_SUMMARY')
    if resumen:
        with open(resumen, 'a', encoding='utf-8') as f:
            f.write(f'**{"Bien" if estado == "ok" else "FALLA"}.** {detalle}\n')
    sys.exit(0 if estado == 'ok' else 1)


if __name__ == '__main__':
    main()
