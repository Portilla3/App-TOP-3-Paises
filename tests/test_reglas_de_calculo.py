"""QALAT_REGLAS_DE_CALCULO.md tiene que ir al día con DECISIONES.md.

Regla de CLAUDE.md ("Dónde se escribe cada cosa", 2026-12-13): toda decisión de
cálculo nueva en DECISIONES.md se refleja en QALAT_REGLAS_DE_CALCULO.md en el
mismo cambio. La prueba no puede comparar el contenido; compara fechas. Si
DECISIONES.md tiene, en Instrumento, Análisis o Datos, una fecha posterior a la
"Última revisión" de las reglas, alguien agregó una decisión sin pasarla.
"""
import re
from datetime import date
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
SECCIONES_DE_CALCULO = ('Instrumento', 'Análisis', 'Datos')

# Fecha al pie de cada entrada ("*2026-12-12*") y fecha de un agregado
# posterior dentro de la entrada ("**Alcance (2026-12-12).**").
_FECHA_ENTRADA = re.compile(r'^\*(\d{4}-\d{2}-\d{2})\*\s*$', re.M)
_FECHA_AGREGADO = re.compile(r'\((\d{4}-\d{2}-\d{2})\)\.\*\*')


def _secciones(texto):
    partes = re.split(r'^## +(.+?)\s*$', texto, flags=re.M)
    return {partes[i].strip(): partes[i + 1] for i in range(1, len(partes) - 1, 2)}


def fechas_de_calculo(texto_decisiones):
    secciones = _secciones(texto_decisiones)
    fechas = []
    for nombre in SECCIONES_DE_CALCULO:
        cuerpo = secciones[nombre]
        fechas += _FECHA_ENTRADA.findall(cuerpo) + _FECHA_AGREGADO.findall(cuerpo)
    return sorted(date.fromisoformat(f) for f in fechas)


def ultima_revision(texto_reglas):
    m = re.search(r'Última revisión:\s*(\d{4}-\d{2}-\d{2})', texto_reglas)
    assert m, 'QALAT_REGLAS_DE_CALCULO.md debe decir "Última revisión: AAAA-MM-DD."'
    return date.fromisoformat(m.group(1))


def _leer(nombre):
    return (RAIZ / nombre).read_text(encoding='utf-8')


def test_las_secciones_de_calculo_existen_y_tienen_fechas():
    fechas = fechas_de_calculo(_leer('DECISIONES.md'))
    assert len(fechas) >= 15


def test_las_reglas_de_calculo_no_quedan_atras_de_decisiones():
    revision = ultima_revision(_leer('QALAT_REGLAS_DE_CALCULO.md'))
    ultima = fechas_de_calculo(_leer('DECISIONES.md'))[-1]
    assert ultima <= revision, (
        f'DECISIONES.md tiene una decisión de cálculo del {ultima} y '
        f'QALAT_REGLAS_DE_CALCULO.md se revisó por última vez el {revision}. '
        'Pasa la decisión a las reglas y actualiza "Última revisión".')


def test_la_prueba_detecta_una_decision_nueva_sin_pasar():
    decisiones = ('## Análisis\n\n### Regla nueva\n**Regla.** X.\n\n*2027-01-05*\n\n'
                  '## Instrumento\n\n*2026-01-01*\n\n## Datos\n\n'
                  '### Otra\n**Alcance (2027-02-01).** Y.\n')
    assert fechas_de_calculo(decisiones)[-1] == date(2027, 2, 1)
    assert ultima_revision('Última revisión:\n2026-12-13.') < date(2027, 2, 1)
