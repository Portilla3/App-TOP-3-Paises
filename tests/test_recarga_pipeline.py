"""La app vuelve a cargar pipeline/ cuando su código cambió (recarga_pipeline.py).

INCIDENTES.md, 2026-12-10: después de un merge sin Reboot, Streamlit siguió con
`pipeline.validacion_top` viejo en memoria y el módulo nuevo que importaba una
función nueva de él dio ImportError. La app quedó caída unas 5,5 horas.

Estas pruebas usan un paquete de mentira en una carpeta temporal, con nombre
propio, para no tocar el `pipeline` real ni el estado de la app.
"""
import ast
import importlib
import os
import sys
import threading
import types
import uuid

import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)
import recarga_pipeline as rp  # noqa: E402


@pytest.fixture
def paquete(tmp_path, monkeypatch):
    """Paquete `pl_<azar>` con validacion.py, como pipeline/validacion_top.py."""
    nombre = 'pl_' + uuid.uuid4().hex[:8]
    carpeta = tmp_path / nombre
    (carpeta / 'panel').mkdir(parents=True)
    (carpeta / '__init__.py').write_text('', encoding='utf-8')
    (carpeta / 'panel' / '__init__.py').write_text('', encoding='utf-8')
    (carpeta / 'validacion.py').write_text('def vieja():\n    return 1\n', encoding='utf-8')
    monkeypatch.syspath_prepend(str(tmp_path))
    estado = '_estado_' + nombre
    yield nombre, carpeta, estado
    rp.descartar(nombre)
    sys.modules.pop(estado, None)


def _importar(nombre, carpeta, estado, *modulos):
    with rp.pipeline_al_dia(carpeta, paquete=nombre, nombre_estado=estado) as r:
        mods = [importlib.import_module(f'{nombre}.{m}') for m in modulos]
    return r, mods


def test_la_primera_vez_no_descarta_nada(paquete):
    nombre, carpeta, estado = paquete
    r, _ = _importar(nombre, carpeta, estado, 'validacion')
    assert not r.recargado
    assert r.anterior is None


def test_sin_cambios_no_se_recarga(paquete):
    nombre, carpeta, estado = paquete
    _, (v1,) = _importar(nombre, carpeta, estado, 'validacion')
    r, (v2,) = _importar(nombre, carpeta, estado, 'validacion')
    assert not r.recargado
    assert v1 is v2


def test_el_caso_del_10_de_diciembre_carga_sin_importerror(paquete):
    """Cambia validacion.py con una función nueva y aparece un módulo que la
    importa. Sin la recarga, esto es el ImportError del 2026-12-10."""
    nombre, carpeta, estado = paquete
    _, (v1,) = _importar(nombre, carpeta, estado, 'validacion')

    (carpeta / 'validacion.py').write_text(
        'def vieja():\n    return 1\n\ndef nueva():\n    return 2\n', encoding='utf-8')
    (carpeta / 'panel' / 'fuera_linea_base.py').write_text(
        f'from {nombre}.validacion import nueva\n', encoding='utf-8')

    # Sin la recarga, el módulo viejo sigue en memoria y falla igual que en producción.
    with pytest.raises(ImportError):
        importlib.import_module(f'{nombre}.panel.fuera_linea_base')

    r, (flb,) = _importar(nombre, carpeta, estado, 'panel.fuera_linea_base')
    assert r.recargado
    assert flb.nueva() == 2
    assert sys.modules[f'{nombre}.validacion'] is not v1


def test_descarta_todo_el_paquete_y_nada_mas(paquete):
    nombre, carpeta, estado = paquete
    _importar(nombre, carpeta, estado, 'validacion', 'panel')
    otro = sys.modules['json'] if 'json' in sys.modules else importlib.import_module('json')

    (carpeta / 'validacion.py').write_text('def vieja():\n    return 3\n', encoding='utf-8')
    with rp.pipeline_al_dia(carpeta, paquete=nombre, nombre_estado=estado) as r:
        assert rp.modulos_cargados(nombre) == []
    assert r.descartados == 3  # el paquete, validacion y panel
    assert sys.modules['json'] is otro


def test_si_ya_habia_modulos_cargados_sin_huella_los_descarta(paquete):
    """Cuando este cambio llegue con un merge sin Reboot, pipeline/ puede estar
    viejo en memoria y todavía no hay huella anterior con qué comparar."""
    nombre, carpeta, estado = paquete
    importlib.import_module(f'{nombre}.validacion')
    r, _ = _importar(nombre, carpeta, estado, 'validacion')
    assert r.recargado


def test_la_huella_depende_del_contenido_y_no_de_la_fecha(paquete):
    nombre, carpeta, estado = paquete
    h1 = rp.huella(carpeta)
    ruta = carpeta / 'validacion.py'
    os.utime(ruta, (1, 1))
    assert rp.huella(carpeta) == h1
    ruta.write_text(ruta.read_text(encoding='utf-8') + '# cambio\n', encoding='utf-8')
    assert rp.huella(carpeta) != h1


def test_la_huella_es_la_misma_con_fines_de_linea_de_windows(paquete):
    """2026-12-11: la versión del pie calculada en un clon de Windows dio
    `c3264b2ef5` y el servidor mostraba `06e5da4bd3`. Mismo código con CRLF
    tiene que dar la misma huella que con LF."""
    nombre, carpeta, estado = paquete
    ruta = carpeta / 'validacion.py'
    ruta.write_bytes(b'def vieja():\n    return 1\n')
    h_lf = rp.huella(carpeta)
    ruta.write_bytes(b'def vieja():\r\n    return 1\r\n')
    assert rp.huella(carpeta) == h_lf


def test_la_huella_ignora_pycache(paquete):
    nombre, carpeta, estado = paquete
    h1 = rp.huella(carpeta)
    (carpeta / '__pycache__').mkdir(exist_ok=True)
    (carpeta / '__pycache__' / 'x.py').write_text('x = 1\n', encoding='utf-8')
    assert rp.huella(carpeta) == h1


def test_dos_sesiones_a_la_vez_no_importan_a_medias(paquete):
    """Mientras una sesión tiene el candado (descartando e importando), otra
    no puede entrar."""
    nombre, carpeta, estado = paquete
    _importar(nombre, carpeta, estado, 'validacion')
    dentro, liberar, orden = threading.Event(), threading.Event(), []

    def primera():
        with rp.pipeline_al_dia(carpeta, paquete=nombre, nombre_estado=estado):
            orden.append('primera entra')
            dentro.set()
            liberar.wait(5)
            orden.append('primera sale')

    def segunda():
        dentro.wait(5)
        with rp.pipeline_al_dia(carpeta, paquete=nombre, nombre_estado=estado):
            orden.append('segunda entra')

    h1, h2 = threading.Thread(target=primera), threading.Thread(target=segunda)
    h1.start(); h2.start()
    dentro.wait(5)
    h2.join(0.3)          # la segunda debe seguir esperando
    liberar.set()
    h1.join(5); h2.join(5)
    assert orden == ['primera entra', 'primera sale', 'segunda entra']


# ── Carreras entre sesiones (INCIDENTES.md, 2026-12-11) ─────────────────────

@pytest.fixture
def lento(paquete, monkeypatch):
    """Agrega `panel/data.py`, que al importarse avisa que está a mitad de
    camino y espera una señal. Así la prueba elige el momento exacto en que
    otra sesión saca los módulos de la memoria, sin depender del reloj."""
    nombre, carpeta, estado = paquete
    sync = types.ModuleType('_sync_' + nombre)
    sync.dentro, sync.seguir, sync.veces = threading.Event(), threading.Event(), [0]
    monkeypatch.setitem(sys.modules, sync.__name__, sync)
    (carpeta / 'panel' / 'data.py').write_text(
        f'import {sync.__name__} as s\n'
        's.veces[0] += 1\n'
        's.dentro.set()\n'
        's.seguir.wait(5)\n'
        'X = 1\n', encoding='utf-8')
    return nombre, carpeta, estado, sync


def _streamlit_limpia(nombre, sync):
    """Lo que hace Streamlit al empezar la ejecución de otra sesión después de
    un cambio (LocalSourcesWatcher.flush_pending_evictions): saca los módulos
    del proyecto de sys.modules, sin pasar por nuestro candado."""
    sync.dentro.wait(5)
    rp.descartar(nombre)
    sync.seguir.set()


def _importar_con_reintento(nombre, carpeta, estado, intentos=3, avisos=None):
    for intento in rp.intentos_de_importacion(
            carpeta, paquete=nombre, nombre_estado=estado, intentos=intentos,
            pausa_s=0, avisar=(avisos.append if avisos is not None else lambda t: None)):
        with intento as r:
            mod = importlib.import_module(f'{nombre}.panel.data')
    return r, mod


def test_sin_reintento_se_repite_el_keyerror_del_11_de_diciembre(lento):
    """Reproduce el error del log: otra sesión saca el módulo mientras este se
    importa y Python da KeyError con su nombre."""
    nombre, carpeta, estado, sync = lento
    otra = threading.Thread(target=_streamlit_limpia, args=(nombre, sync))
    otra.start()
    with pytest.raises(KeyError, match=f'{nombre}.panel.data'):
        _importar_con_reintento(nombre, carpeta, estado, intentos=1)
    otra.join(5)


def test_con_reintento_la_importacion_termina_bien(lento):
    nombre, carpeta, estado, sync = lento
    avisos = []
    otra = threading.Thread(target=_streamlit_limpia, args=(nombre, sync))
    otra.start()
    r, mod = _importar_con_reintento(nombre, carpeta, estado, avisos=avisos)
    otra.join(5)
    assert mod.X == 1
    assert sys.modules[f'{nombre}.panel.data'] is mod
    assert sync.veces[0] == 2           # se cargó una segunda vez, limpia
    assert len(avisos) == 1 and 'KeyError' in avisos[0]
    # El aviso del log no lleva datos: solo el tipo de error y el nombre del módulo.
    assert 'intento 1' in avisos[0]


def test_un_error_de_codigo_no_se_esconde(paquete):
    """Si el código está mal de verdad, el error se ve después del último
    intento, igual que antes."""
    nombre, carpeta, estado = paquete
    (carpeta / 'roto.py').write_text(f'from {nombre}.validacion import no_existe\n',
                                     encoding='utf-8')
    avisos = []
    with pytest.raises(ImportError, match='no_existe'):
        for intento in rp.intentos_de_importacion(
                carpeta, paquete=nombre, nombre_estado=estado, intentos=3,
                pausa_s=0, avisar=avisos.append):
            with intento:
                importlib.import_module(f'{nombre}.roto')
    assert len(avisos) == 2


def test_otros_errores_no_se_reintentan(paquete):
    nombre, carpeta, estado = paquete
    vueltas = []
    with pytest.raises(ValueError):
        for intento in rp.intentos_de_importacion(
                carpeta, paquete=nombre, nombre_estado=estado, pausa_s=0):
            with intento:
                vueltas.append(1)
                raise ValueError('otro error')
    assert vueltas == [1]


def test_la_limpieza_de_otra_sesion_espera_a_que_termine_la_importacion(lento):
    """La segunda carrera, del lado nuestro: una sesión llega con código nuevo
    y descarta `pipeline` mientras otra todavía importa. El candado la hace
    esperar, así que la importación no se corta ni necesita reintento. Esto
    vale solo para lo que se importa dentro del bloque de app.py: por eso
    ninguna importación de pipeline va dentro de funciones (prueba siguiente)."""
    nombre, carpeta, estado, sync = lento
    _importar(nombre, carpeta, estado, 'validacion')
    rp.descartar(nombre)                       # para que data.py se cargue de nuevo
    (carpeta / 'validacion.py').write_text('def vieja():\n    return 9\n', encoding='utf-8')
    entro = threading.Event()
    avisos = []

    def otra_sesion():
        sync.dentro.wait(5)
        with rp.pipeline_al_dia(carpeta, paquete=nombre, nombre_estado=estado):
            entro.set()

    otra = threading.Thread(target=otra_sesion)
    otra.start()
    resultado = {}

    def esta_sesion():
        resultado['r'] = _importar_con_reintento(nombre, carpeta, estado, avisos=avisos)

    esta = threading.Thread(target=esta_sesion)
    esta.start()
    sync.dentro.wait(5)
    assert not entro.wait(0.3)       # la otra sesión espera el candado
    sync.seguir.set()
    esta.join(5); otra.join(5)
    assert entro.is_set()
    assert resultado['r'][1].X == 1
    assert avisos == []              # no hizo falta reintentar


# ── Ninguna importación de pipeline fuera del bloque de app.py ──────────────

# Se ejecutan en otro proceso (runner.run_script con subprocess): no comparten
# sys.modules con la app.
_EN_OTRO_PROCESO = {'word_caract.py', 'word_seg.py', 'pptx_caract.py', 'pptx_seg.py'}
# Se ejecutan dentro de la app al generar el Excel (runner._load_mod): todo lo
# que importan tiene que quedar cargado por el bloque de app.py.
_EXCEL_EN_LA_APP = {'caract_excel.py', 'seg_excel.py'}


def _modulos_pipeline(nodo):
    """Módulos `pipeline.*` que importa un nodo del árbol, con su nombre completo."""
    if isinstance(nodo, ast.Import):
        return [a.name for a in nodo.names if a.name.split('.')[0] == 'pipeline']
    if isinstance(nodo, ast.ImportFrom) and nodo.module and nodo.module.split('.')[0] == 'pipeline':
        salida = [nodo.module]
        for a in nodo.names:      # `from pipeline.panel import edad` trae un submódulo
            sub = os.path.join(RAIZ, *nodo.module.split('.'), a.name + '.py')
            if os.path.exists(sub):
                salida.append(f'{nodo.module}.{a.name}')
        return salida
    return []


def _arbol(ruta):
    with open(ruta, encoding='utf-8') as f:
        return ast.parse(f.read())


def _bloque_de_app(arbol):
    return next(n for n in arbol.body if isinstance(n, ast.For)
                and 'intentos_de_importacion' in ast.unparse(n.iter))


def _importaciones_dentro_de_funciones(arbol):
    malas = []
    for f in ast.walk(arbol):
        if isinstance(f, (ast.FunctionDef, ast.AsyncFunctionDef)):
            for n in ast.walk(f):
                malas += [(m, n.lineno) for m in _modulos_pipeline(n)]
    return malas


def test_app_importa_pipeline_solo_dentro_del_bloque_con_reintento():
    arbol = _arbol(os.path.join(RAIZ, 'app.py'))
    bloque = _bloque_de_app(arbol)
    dentro = {id(n) for n in ast.walk(bloque)}
    fuera = [(m, n.lineno) for n in ast.walk(arbol) if id(n) not in dentro
             for m in _modulos_pipeline(n)]
    assert fuera == [], f'importaciones de pipeline fuera del bloque de app.py: {fuera}'
    with open(os.path.join(RAIZ, 'app.py'), encoding='utf-8') as f:
        assert "st.caption(f'Versión {_pipeline_version.corta}')" in f.read()


def test_pipeline_no_importa_pipeline_dentro_de_funciones():
    """Una importación dentro de una función corre cuando se llama, fuera del
    candado. Si el módulo no está en memoria porque otra sesión acaba de
    descartarlo, se carga ahí y puede cortarse como el 2026-12-11."""
    malas = {}
    for base, _, archivos in os.walk(os.path.join(RAIZ, 'pipeline')):
        for a in archivos:
            if not a.endswith('.py') or a in _EN_OTRO_PROCESO | _EXCEL_EN_LA_APP:
                continue
            ruta = os.path.join(base, a)
            m = _importaciones_dentro_de_funciones(_arbol(ruta))
            if m:
                malas[os.path.relpath(ruta, RAIZ)] = m
    assert malas == {}


def test_los_excel_solo_usan_modulos_que_el_bloque_deja_cargados():
    def nivel_modulo(ruta):
        arbol = _arbol(ruta)
        return {m for n in ast.walk(arbol) for m in _modulos_pipeline(n)}

    def archivo(mod):
        partes = mod.split('.')
        for cand in (os.path.join(RAIZ, *partes) + '.py',
                     os.path.join(RAIZ, *partes, '__init__.py')):
            if os.path.exists(cand):
                return cand

    cargados, pendientes = set(), {m for n in ast.walk(_bloque_de_app(_arbol(os.path.join(RAIZ, 'app.py'))))
                                   for m in _modulos_pipeline(n)}
    while pendientes:
        mod = pendientes.pop()
        if mod in cargados:
            continue
        cargados.add(mod)
        if archivo(mod):
            pendientes |= nivel_modulo(archivo(mod)) - cargados

    faltan = {}
    for a in _EXCEL_EN_LA_APP:
        usados = nivel_modulo(os.path.join(RAIZ, 'pipeline', a))
        if usados - cargados:
            faltan[a] = sorted(usados - cargados)
    assert faltan == {}
