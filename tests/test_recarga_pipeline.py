"""La app vuelve a cargar pipeline/ cuando su código cambió (recarga_pipeline.py).

INCIDENTES.md, 2026-12-10: después de un merge sin Reboot, Streamlit siguió con
`pipeline.validacion_top` viejo en memoria y el módulo nuevo que importaba una
función nueva de él dio ImportError. La app quedó caída unas 5,5 horas.

Estas pruebas usan un paquete de mentira en una carpeta temporal, con nombre
propio, para no tocar el `pipeline` real ni el estado de la app.
"""
import importlib
import os
import sys
import threading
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


def test_app_importa_pipeline_dentro_del_candado():
    """Las importaciones de pipeline al inicio de app.py van dentro de
    pipeline_al_dia, y la versión se muestra en la pantalla de acceso."""
    with open(os.path.join(RAIZ, 'app.py'), encoding='utf-8') as f:
        lineas = f.read().splitlines()
    inicio = next(i for i, l in enumerate(lineas) if 'pipeline_al_dia(' in l and l.startswith('with '))
    # Ninguna importación de pipeline a nivel de módulo antes del candado.
    assert not any(l.startswith(('from pipeline', 'import pipeline')) for l in lineas[:inicio])
    # Ni después del bloque: todas las de nivel de módulo van indentadas dentro.
    assert not any(l.startswith(('from pipeline', 'import pipeline')) for l in lineas[inicio:])
    assert any("st.caption(f'Versión {_pipeline_version.corta}')" in l for l in lineas)
