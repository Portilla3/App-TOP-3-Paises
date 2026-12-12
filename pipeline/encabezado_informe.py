"""
pipeline.encabezado_informe — Nombre y período que muestran los informes.

Los seis informes (Word, PPT y Excel de caracterización y de seguimiento)
sacaban el país buscando su nombre en el texto de la hoja "Resumen" y en el
nombre del archivo. Ninguno de los dos lo trae, así que a nivel país siempre
decían "Servicio de Tratamiento". El período lo tomaban de la primera celda de
"Resumen" con un guion, que es el título "RESUMEN · Febrero–Diciembre 2026", y
cuando no encontraban nada ponían "2025", un año inventado.

Ahora los dos salen de los datos de la Base Wide que usa el informe:

- Nombre: el país o institución de la columna `pais` (como se llama en la
  plataforma: "Perú", "México CIJ"...). Si el informe es de un centro, se agrega
  el centro.
- Período: desde la fecha de entrevista más antigua hasta la más reciente, de
  TOP1 y TOP2, solo con meses y años. Si no hay fechas, queda vacío: no se
  inventa.

El período se escribe como texto corrido, en minúscula: "febrero a diciembre
de 2026". Así se lee bien dentro del párrafo ("durante el período de febrero a
diciembre de 2026"). Donde va solo, como en la portada, se usa con mayúscula
inicial (periodo_titulo). Las tres instituciones de México se nombran por la
institución y no por el perfil: "Monte Fénix (México)" en vez de "México Monte
Fénix" (NOMBRE_EN_INFORME).

Funciones expuestas: encabezado_informe(df, filtro_centro=None),
texto_periodo(fechas), periodo_titulo(periodo), MESES_ES, NOMBRE_EN_INFORME.
"""
import unicodedata

import pandas as pd

MESES_ES = {1: 'enero', 2: 'febrero', 3: 'marzo', 4: 'abril', 5: 'mayo', 6: 'junio',
            7: 'julio', 8: 'agosto', 9: 'septiembre', 10: 'octubre',
            11: 'noviembre', 12: 'diciembre'}

# Cómo se nombra en el informe cada perfil que no es un país. La clave es el
# valor de la columna `pais` en Supabase; los países se nombran tal cual.
NOMBRE_EN_INFORME = {
    'México CIJ':         'CIJ (México)',
    'México Monte Fénix': 'Monte Fénix (México)',
    'México Mahanaim':    'Mahanaim (México)',
}

# Cuando la base trae más de un país (la vista UNODC), no hay un nombre único.
VARIOS_PAISES = 'los países participantes'
# Si la base no trae la columna de país. No debería pasar con datos de Supabase.
SIN_PAIS = 'los centros participantes'


def _norm(s):
    return unicodedata.normalize('NFD', str(s).lower()).encode('ascii', 'ignore').decode()


def texto_periodo(fechas, hoy=None):
    """
    'febrero a diciembre de 2026', 'marzo de 2026' o
    'noviembre de 2025 a febrero de 2026'.
    Descarta fechas fuera de los últimos diez años o más allá del año próximo,
    igual que la Base Wide. Devuelve '' si no queda ninguna.
    """
    hoy = pd.Timestamp(hoy) if hoy is not None else pd.Timestamp.now()
    f = pd.to_datetime(pd.Series(list(fechas)), errors='coerce').dropna()
    f = f[(f.dt.year >= hoy.year - 10) & (f.dt.year <= hoy.year + 1)]
    if f.empty:
        return ''
    a, b = f.min(), f.max()
    if (a.year, a.month) == (b.year, b.month):
        return f'{MESES_ES[a.month]} de {a.year}'
    if a.year == b.year:
        return f'{MESES_ES[a.month]} a {MESES_ES[b.month]} de {a.year}'
    return f'{MESES_ES[a.month]} de {a.year} a {MESES_ES[b.month]} de {b.year}'


def periodo_titulo(periodo):
    """El período con mayúscula inicial, para cuando va solo (portada)."""
    return periodo[:1].upper() + periodo[1:] if periodo else ''


def _nombre_pais(df):
    cols = [c for c in df.columns
            if _norm(c) == 'pais' or _norm(c).startswith('pais_top')]
    if not cols:
        return SIN_PAIS
    vals = pd.concat([df[c] for c in cols]).dropna().astype(str).str.strip()
    vals = sorted(set(v for v in vals if v and v.lower() != 'nan'))
    if len(vals) == 1:
        return NOMBRE_EN_INFORME.get(vals[0], vals[0])
    return VARIOS_PAISES if vals else SIN_PAIS


def encabezado_informe(df, filtro_centro=None, hoy=None):
    """
    (nombre, período) para el informe. `df` es la Base Wide ya filtrada por
    centro si corresponde.
    """
    nombre = _nombre_pais(df)
    if filtro_centro:
        nombre = (f'Centro {filtro_centro}' if nombre in (SIN_PAIS, VARIOS_PAISES)
                  else f'{nombre} · Centro {filtro_centro}')
    cols_fecha = [c for c in df.columns if 'fecha entrevista' in _norm(c)
                  or 'fecha_entrevista' in _norm(c)]
    fechas = pd.concat([df[c] for c in cols_fecha]) if cols_fecha else []
    return nombre, texto_periodo(fechas, hoy)
