"""
monitor/revisar_app.py — revisa que la app TOP cargue y corra el código de main.

Lo corre GitHub Actions cada 30 minutos y después de cada push a main
(.github/workflows/monitor_app.yml). Si falla, GitHub avisa por correo. Ver INCIDENTES.md, 2026-12-10: la app estuvo
caída unas 5,5 horas y nadie se enteró hasta que un país escribió por WhatsApp.

Qué revisa, solo en la pantalla de acceso (nunca inicia sesión, no usa claves y
no ve datos de pacientes):

1. Que la pantalla de acceso cargue ("ACCESO AL SISTEMA") y no haya un error de
   Streamlit a la vista.
2. Que la versión del pie ("Versión xxxxxxxxxx", la huella de pipeline/) sea la
   de main. Si main se publicó hace menos de GRACIA_MIN minutos, una versión
   distinta solo se anota: Streamlit puede estar desplegando todavía. El plazo
   corre desde que el commit llegó a main, no desde la fecha del commit: con el
   merge en dos pasos, el commit puede publicarse horas después de creado.

Con --tras-publicar (push a main), espera ESPERA_TRAS_PUBLICAR_MIN minutos y
mira cada INTERVALO_TRAS_PUBLICAR_MIN hasta ver la versión nueva. Si a los
LIMITE_TRAS_PUBLICAR_MIN minutos sigue la vieja, falla: falta el Reboot. Es el
caso de las caídas del 2026-10-30, 2026-11-01 y 2026-12-10.

El repositorio es público y el registro de Actions también: el script anota
solo el tipo de error, sin capturas de pantalla.

Uso: python monitor/revisar_app.py [URL] [--tras-publicar]
"""
import json
import os
import re
import subprocess
import sys
import time
import urllib.request
from datetime import datetime
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ))
import recarga_pipeline  # noqa: E402

URL = 'https://monitoreo-tratamiento-top3.streamlit.app'
ESPERA_MAX_S = 150      # una app dormida tarda en despertar
GRACIA_MIN = 30         # tiempo que se le da a Streamlit para desplegar main
PAUSA_REINTENTO_S = int(os.environ.get('MONITOR_PAUSA_S', '120'))
REPO = os.environ.get('GITHUB_REPOSITORY', 'Portilla3/App-TOP-3-Paises')

# Revisión después de publicar en main.
ESPERA_TRAS_PUBLICAR_MIN = 5
INTERVALO_TRAS_PUBLICAR_MIN = 5
LIMITE_TRAS_PUBLICAR_MIN = 35

# Texto del detalle cuando la versión todavía no cambió, pero está en plazo.
ESPERA_DESPLIEGUE = 'se espera el despliegue'

TEXTO_OK = 'ACCESO AL SISTEMA'
PATRON_VERSION = re.compile(r'Versi[oó]n ([0-9a-f]{10})\b')
TEXTOS_ERROR = ('Traceback', 'ImportError', 'ModuleNotFoundError', 'KeyError',
                'Error running app', 'Oh no.')
BOTONES_DESPERTAR = ('Yes, get this app back up', 'get this app back up')


def evaluar(textos, hay_excepcion, version_main, minutos_desde_main, gracia_min=GRACIA_MIN):
    """Decide a partir de lo que se vio en la página. Devuelve (estado, detalle),
    con estado 'ok', 'error' o 'esperando' (todavía cargando). `minutos_desde_main`
    cuenta desde que el commit se publicó en main."""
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
        if minutos_desde_main is not None and minutos_desde_main < gracia_min:
            return 'ok', (f'Versión {version_app}, main tiene {version_main[:10]}: main se publicó '
                          f'hace {minutos_desde_main:.0f} min, {ESPERA_DESPLIEGUE}')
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


def _git(*args):
    return subprocess.run(['git', *args], cwd=RAIZ, capture_output=True, text=True,
                          check=True).stdout.strip()


def publicado_en_desde_runs(runs, sha):
    """Hora (segundos epoch) en que `sha` llegó a main: la primera ejecución de
    Actions que GitHub creó por un push de ese commit a main. None si no hay."""
    horas = [datetime.fromisoformat(r['created_at'].replace('Z', '+00:00')).timestamp()
             for r in runs
             if r.get('head_sha') == sha and r.get('head_branch') == 'main'
             and r.get('event') in ('push', 'dynamic')]
    return min(horas) if horas else None


def _publicado_en(sha):
    """Cuándo llegó `sha` a main. En un push lo da GitHub en
    MONITOR_PUBLICADO_EN; si no, se pregunta a la API pública de Actions (con el
    token de solo lectura que GitHub da a cada ejecución, si está, para no
    chocar con el límite de consultas). None si no se puede saber."""
    valor = os.environ.get('MONITOR_PUBLICADO_EN', '').strip()
    if valor:
        try:
            return float(valor)
        except ValueError:
            pass
    try:
        url = (f'https://api.github.com/repos/{REPO}/actions/runs'
               f'?head_sha={sha}&per_page=100')
        pedido = urllib.request.Request(url, headers={'User-Agent': 'qalat-monitor',
                                                      'Accept': 'application/vnd.github+json'})
        token = os.environ.get('GITHUB_TOKEN')
        if token:
            pedido.add_header('Authorization', f'Bearer {token}')
        with urllib.request.urlopen(pedido, timeout=30) as resp:
            runs = json.load(resp).get('workflow_runs', [])
        return publicado_en_desde_runs(runs, sha)
    except Exception:  # noqa: BLE001
        return None


def _minutos_desde_main():
    """Minutos desde que main se publicó. Si no se puede saber, desde la fecha
    del commit, como antes."""
    try:
        sha = _git('rev-parse', 'HEAD')
        desde = _publicado_en(sha)
        if desde is None:
            desde = int(_git('log', '-1', '--format=%ct'))
        return (time.time() - desde) / 60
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


def revisar(url, version_main, minutos_desde_main, gracia_min=GRACIA_MIN):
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
            estado, detalle = evaluar(textos, hay_excepcion, version_main, minutos_desde_main,
                                      gracia_min)
            if estado != 'esperando':
                break
            time.sleep(5)
        navegador.close()
    if estado == 'esperando':
        estado, detalle = 'error', f'La pantalla de acceso no apareció en {ESPERA_MAX_S} s'
    return estado, detalle


def tras_publicar(url, version_main, minutos_ya, revisar_fn=None, dormir=time.sleep,
                  avisar=print):
    """Revisión después de un push a main. `minutos_ya`: minutos desde la
    publicación cuando empieza. Devuelve (estado, detalle) como `revisar`."""
    revisar_fn = revisar_fn or revisar
    transcurrido = minutos_ya
    if transcurrido < ESPERA_TRAS_PUBLICAR_MIN:
        dormir((ESPERA_TRAS_PUBLICAR_MIN - transcurrido) * 60)
        transcurrido = ESPERA_TRAS_PUBLICAR_MIN
    reintentado = False
    while True:
        estado, detalle = revisar_fn(url, version_main, transcurrido,
                                     LIMITE_TRAS_PUBLICAR_MIN)
        avisar(f'A los {transcurrido:.0f} min de publicar: {estado}. {detalle}')
        if estado == 'error' and not reintentado and 'código viejo' not in detalle:
            # Un error de un instante mientras Streamlit carga el cambio no es
            # una caída (INCIDENTES.md, 2026-12-11): se mira una vez más.
            reintentado = True
            dormir(PAUSA_REINTENTO_S)
            transcurrido += PAUSA_REINTENTO_S / 60
            continue
        if estado != 'ok' or ESPERA_DESPLIEGUE not in detalle:
            return estado, detalle
        dormir(INTERVALO_TRAS_PUBLICAR_MIN * 60)
        transcurrido += INTERVALO_TRAS_PUBLICAR_MIN


def main():
    argumentos = [a for a in sys.argv[1:] if not a.startswith('--')]
    url = argumentos[0] if argumentos else URL
    version_main = recarga_pipeline.huella(RAIZ / 'pipeline')
    minutos = _minutos_desde_main()
    if '--tras-publicar' in sys.argv:
        estado, detalle = tras_publicar(url, version_main, minutos or 0)
        if estado == 'error' and 'código viejo' in detalle:
            detalle += f' {LIMITE_TRAS_PUBLICAR_MIN} min después de publicar: falta el Reboot'
    else:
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
