"""
recarga_pipeline.py — vuelve a cargar pipeline/ cuando su código cambió.

Por qué existe. Cuando llega un cambio a `main`, Streamlit Cloud trae los
archivos nuevos y vuelve a correr app.py ("Updated app!"), pero los módulos de
pipeline/ que ya estaban en la memoria del servidor siguen siendo los viejos.
Pasó tres veces (INCIDENTES.md, 2026-10-30, 2026-11-01 y 2026-12-10); la última
dejó la app caída unas 5,5 horas con un ImportError.

Qué hace. En cada ejecución de app.py calcula una huella del contenido de los
.py de pipeline/. Si cambió desde la ejecución anterior, descarta de la memoria
todos los módulos `pipeline.*` antes de importarlos, y las importaciones leen
el código nuevo. Un candado evita que dos sesiones descarten e importen al
mismo tiempo.

Este archivo vive fuera de pipeline/ y app.py lo carga desde el archivo en cada
ejecución, sin dejarlo en sys.modules, así que él mismo nunca queda viejo.
Su estado (la última huella y el candado) se guarda en un módulo aparte dentro
de sys.modules, que sobrevive a las ejecuciones de app.py.
"""
import hashlib
import importlib
import sys
import threading
import types
from contextlib import contextmanager
from pathlib import Path

NOMBRE_ESTADO = '_qalat_recarga_pipeline_estado'


def huella(carpeta):
    """Resumen del contenido de todos los .py de la carpeta, en orden fijo.

    Usa el contenido y no la fecha de los archivos: una fecha nueva con el
    mismo contenido no recarga nada.

    Los fines de línea de Windows (CRLF) se cuentan como los de Linux (LF). Un
    clon en Windows con `core.autocrlf` tiene los mismos archivos con CRLF y,
    sin esto, da otra huella que la del servidor: el 2026-12-11 dio
    `c3264b2ef5` en vez de `06e5da4bd3`. El servidor, el monitor y las pruebas
    llaman a esta misma función y dan el mismo número en cualquier equipo.
    """
    carpeta = Path(carpeta)
    h = hashlib.sha256()
    for ruta in sorted(carpeta.rglob('*.py')):
        if '__pycache__' in ruta.parts:
            continue
        h.update(ruta.relative_to(carpeta).as_posix().encode('utf-8'))
        h.update(b'\0')
        h.update(ruta.read_bytes().replace(b'\r\n', b'\n'))
        h.update(b'\0')
    return h.hexdigest()


def _estado(nombre=NOMBRE_ESTADO):
    """Estado compartido por todas las ejecuciones y sesiones del proceso."""
    nuevo = types.ModuleType(nombre)
    nuevo.huella = None
    nuevo.candado = threading.RLock()
    # setdefault es atómico: si dos sesiones llegan juntas, ambas usan el mismo.
    return sys.modules.setdefault(nombre, nuevo)


def modulos_cargados(paquete):
    return [n for n in list(sys.modules)
            if n == paquete or n.startswith(paquete + '.')]


def descartar(paquete):
    """Saca de la memoria el paquete y todos sus submódulos. Devuelve cuántos."""
    nombres = modulos_cargados(paquete)
    for n in nombres:
        sys.modules.pop(n, None)
    importlib.invalidate_caches()
    return len(nombres)


class Resultado:
    def __init__(self, huella, recargado, anterior, descartados):
        self.huella = huella
        self.recargado = recargado
        self.anterior = anterior
        self.descartados = descartados

    @property
    def corta(self):
        return self.huella[:10]


@contextmanager
def pipeline_al_dia(carpeta, paquete='pipeline', nombre_estado=NOMBRE_ESTADO):
    """Deja `paquete` al día con los archivos y retiene el candado mientras
    se importa. Uso en app.py:

        with recarga.pipeline_al_dia(RAIZ / 'pipeline') as r:
            from pipeline.wide_top import procesar_wide
            ...

    La primera vez en el proceso descarta lo que ya estuviera cargado: si este
    archivo llega con un merge sin Reboot, pipeline/ puede estar viejo en
    memoria y no hay huella anterior con qué comparar.
    """
    est = _estado(nombre_estado)
    with est.candado:
        nueva = huella(carpeta)
        anterior = est.huella
        descartados = 0
        if anterior != nueva and (anterior is not None or modulos_cargados(paquete)):
            descartados = descartar(paquete)
        est.huella = nueva
        yield Resultado(nueva, descartados > 0, anterior, descartados)
