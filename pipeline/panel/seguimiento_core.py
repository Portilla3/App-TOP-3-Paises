"""
seguimiento_core.py — FUENTE ÚNICA de la definición de seguimiento (TOP2).

Toda pantalla o reporte que muestre cobertura de seguimiento DEBE llamar a
`calcular_seguimiento()`. No recalcular en otro lado: si la definición se
duplica, se vuelve a desincronizar (que es el bug que estamos corrigiendo).

DEFINICIÓN HOMOLOGADA (acordada con Rodrigo, agosto 2026)
─────────────────────────────────────────────────────────
1. Deduplicación: si un paciente tiene dos registros con la MISMA fecha de
   entrevista, se cuenta uno solo (elimina duplicados de carga).
2. TOP1 / TOP2 por conteo, NO por etiqueta de etapa:
   - Se ordenan los TOP del paciente por fecha.
   - El primero es el TOP1.
   - Si existe un segundo TOP con fecha DISTINTA, ese es el TOP2.
   - La columna 'etapa' no interviene en este cálculo.
3. Elegibilidad: un paciente "corresponde seguimiento" si su TOP1 tiene
   `dias_umbral` o más días de antigüedad respecto a hoy. Default = 60 días,
   porque hay centros que aplican la segunda medición a los 60 días.
4. Cobertura = (pacientes elegibles con TOP2) / (pacientes elegibles) * 100.
5. Nota fija obligatoria en toda visualización: ver NOTA_SEGUIMIENTO.

El paciente se asigna al centro de su TOP1.
"""

import pandas as pd

DIAS_UMBRAL_DEFAULT = 90
NOTA_SEGUIMIENTO = "Calculado sobre pacientes con 90 o más días desde su primer TOP."


def top2_por_paciente(df, hoy=None, col_cod='codigo_paciente',
                      col_fecha='fecha_entrevista', col_centro='centro'):
    """
    Una fila por paciente con su TOP1 y, si lo tiene, su TOP2.

    Es la base de todo lo que se calcula sobre el segundo TOP: la cobertura de
    `calcular_seguimiento()`, el % de aplicación del TOP de seguimiento, el
    semáforo y el tiempo entre TOP1 y TOP2. Ninguno de ellos vuelve a buscar el
    TOP2 por su cuenta.

    Columnas: codigo, centro (el del TOP1), primer, segundo (NaT si no hay),
    n_top, tiene_top2, dias_top1.
    """
    cols = ['codigo', 'centro', 'primer', 'segundo', 'n_top', 'tiene_top2', 'dias_top1']
    if df is None or len(df) == 0 or col_cod not in df.columns or col_fecha not in df.columns:
        return pd.DataFrame(columns=cols)

    hoy = pd.Timestamp(hoy).normalize() if hoy is not None else pd.Timestamp.now().normalize()

    d = df.copy()
    d[col_cod] = d[col_cod].astype(str).str.strip()
    d = d[d[col_cod] != '']
    d[col_fecha] = pd.to_datetime(d[col_fecha], errors='coerce')
    d = d.dropna(subset=[col_fecha])
    # Ignorar fechas futuras (errores de captura)
    d = d[d[col_fecha] <= hoy]
    if d.empty:
        return pd.DataFrame(columns=cols)

    # 1) dedup exacto: mismo paciente + misma fecha = un solo TOP
    d = d.drop_duplicates(subset=[col_cod, col_fecha])

    # 2) por paciente: primer TOP, segundo TOP, nº de TOP distintos, centro del TOP1
    d = d.sort_values([col_cod, col_fecha])
    d['_orden'] = d.groupby(col_cod).cumcount()
    per = d.groupby(col_cod).agg(n_top=(col_fecha, 'nunique'),
                                 primer=(col_fecha, 'min')).reset_index()
    segundo = d[d['_orden'] == 1][[col_cod, col_fecha]].rename(columns={col_fecha: 'segundo'})
    per = per.merge(segundo, on=col_cod, how='left')
    if col_centro in d.columns:
        centro_top1 = d[d['_orden'] == 0][[col_cod, col_centro]]
        per = per.merge(centro_top1, on=col_cod, how='left')
    else:
        per[col_centro] = 'N/D'

    per = per.rename(columns={col_cod: 'codigo', col_centro: 'centro'})
    per['tiene_top2'] = per['n_top'] >= 2
    per['dias_top1'] = (hoy - per['primer']).dt.days
    return per[cols]


def calcular_seguimiento(df, hoy=None, dias_umbral=DIAS_UMBRAL_DEFAULT,
                         col_cod='codigo_paciente', col_fecha='fecha_entrevista',
                         col_centro='centro'):
    """
    Retorna un dict con los números canónicos de seguimiento.

    Con `dias_umbral=0` el denominador son todos los pacientes: es el % de
    aplicación del TOP de seguimiento (ver DECISIONES.md, 2026-09-10).

    Claves:
      dias_umbral       int   umbral usado
      total_pacientes   int   pacientes únicos (tras dedup)
      n_elegibles       int   pacientes con TOP1 de dias_umbral+ días
      n_con_top2        int   elegibles que ya tienen un 2º TOP
      n_sin_top2        int   elegibles pendientes (= n_elegibles - n_con_top2)
      pct_cobertura     float % = n_con_top2 / n_elegibles * 100
      nota              str   texto fijo para mostrar
      por_centro        DataFrame [centro, elegibles, con_top2, sin_top2, pct]
    """
    vacio = {
        'dias_umbral': dias_umbral, 'total_pacientes': 0, 'n_elegibles': 0,
        'n_con_top2': 0, 'n_sin_top2': 0, 'pct_cobertura': 0.0,
        'nota': _nota(dias_umbral),
        'por_centro': pd.DataFrame(columns=['centro', 'elegibles', 'con_top2', 'sin_top2', 'pct']),
    }
    per = top2_por_paciente(df, hoy, col_cod, col_fecha, col_centro)
    if per.empty:
        return vacio

    per['elegible'] = per['dias_top1'] >= dias_umbral

    elig = per[per['elegible']]
    n_elig = int(len(elig))
    n_top2 = int(elig['tiene_top2'].sum())
    pct = round(100 * n_top2 / n_elig, 1) if n_elig else 0.0

    if n_elig:
        pc = elig.groupby('centro').agg(
            elegibles=('tiene_top2', 'size'),
            con_top2=('tiene_top2', 'sum'),
        ).reset_index()
        pc['con_top2'] = pc['con_top2'].astype(int)
        pc['sin_top2'] = pc['elegibles'] - pc['con_top2']
        pc['pct'] = (100 * pc['con_top2'] / pc['elegibles']).round(1)
        pc = pc.sort_values('centro').reset_index(drop=True)
    else:
        pc = vacio['por_centro']

    return {
        'dias_umbral': dias_umbral,
        'total_pacientes': int(len(per)),
        'n_elegibles': n_elig,
        'n_con_top2': n_top2,
        'n_sin_top2': n_elig - n_top2,
        'pct_cobertura': pct,
        'nota': _nota(dias_umbral),
        'por_centro': pc,
    }


def cobertura_desde_wide(wide, hoy=None, dias_umbral=DIAS_UMBRAL_DEFAULT):
    """
    Igual definición que calcular_seguimiento, pero partiendo de la base WIDE
    (una fila por paciente, con 'Tiene_TOP2' y la columna de fecha del TOP1).
    La usan los reportes descargables (Excel/Word/PPT) para mostrar el MISMO
    porcentaje que las pantallas, sin volver a duplicar la lógica.

    Retorna: {n_elegibles, n_con_top2, pct_cobertura, nota}
    """
    base = {'n_elegibles': 0, 'n_con_top2': 0, 'pct_cobertura': 0.0, 'nota': _nota(dias_umbral)}
    if wide is None or len(wide) == 0 or 'Tiene_TOP2' not in wide.columns:
        return base

    hoy = pd.Timestamp(hoy).normalize() if hoy is not None else pd.Timestamp.now().normalize()
    col_f1 = next((c for c in wide.columns
                   if 'fecha entrevista' in c.lower() and c.endswith('_TOP1')), None)
    if col_f1 is None:
        return base

    dias = (hoy - pd.to_datetime(wide[col_f1], errors='coerce')).dt.days
    elegible = dias >= dias_umbral
    tiene = wide['Tiene_TOP2'].astype(str).str.strip().isin(['Sí', 'Si'])
    n_elig = int(elegible.sum())
    n_con = int((elegible & tiene).sum())
    return {
        'n_elegibles': n_elig,
        'n_con_top2': n_con,
        'pct_cobertura': round(100 * n_con / n_elig, 1) if n_elig else 0.0,
        'nota': _nota(dias_umbral),
    }


# Bajo este número de pacientes con TOP 2, los informes de seguimiento avisan
# que las diferencias pequeñas pueden deberse al azar (DECISIONES.md).
N_MIN_COMPARACION = 30


def textos_cobertura(n_comparados, n_con_top2, n_elegibles, pct, dias_umbral=DIAS_UMBRAL_DEFAULT):
    """Textos de la cobertura para los tres informes de seguimiento, para que
    el Excel, el Word y el PowerPoint digan lo mismo.

    Los informes comparan a todos los pacientes con TOP 2 (`n_comparados`), pero
    la cobertura cuenta solo a los que llevan `dias_umbral` días o más desde su
    primer TOP. Un paciente con TOP 2 antes de ese plazo está en la comparación
    y no en la cobertura. Sin aclararlo, el informe decía "8 pacientes con ambas
    evaluaciones" y "26,9% de 26 elegibles" (que son 7), y no se entendía la
    diferencia (2026-12-11).

    Retorna {'seguimiento': 'Seguimiento: 26,9% (7 de 26 pacientes con 90 días
    o más desde su primer TOP).', 'aclaracion': 'La comparación usa los 8 con
    TOP 2; 1 tiene TOP 2 antes de los 90 días.' o '' si no hay diferencia}.
    """
    pct_txt = f'{pct}'.replace('.', ',')
    seguimiento = (f'Seguimiento: {pct_txt}% ({n_con_top2} de {n_elegibles} pacientes con '
                   f'{dias_umbral} días o más desde su primer TOP).')
    fuera = n_comparados - n_con_top2
    if fuera <= 0:
        aclaracion = ''
    else:
        verbo = 'tiene' if fuera == 1 else 'tienen'
        aclaracion = (f'La comparación usa los {n_comparados} con TOP 2; {fuera} {verbo} '
                      f'TOP 2 antes de los {dias_umbral} días.')
    return {'seguimiento': seguimiento, 'aclaracion': aclaracion}


def aviso_pocos_pacientes(n_comparados, n_min=N_MIN_COMPARACION):
    """Aviso bajo el encabezado de los informes de seguimiento cuando la
    comparación tiene menos de `n_min` pacientes con TOP 2. Vacío si no."""
    if n_comparados < n_min:
        return 'Con pocos pacientes, las diferencias pequeñas pueden deberse al azar.'
    return ''


def _nota(dias_umbral):
    return f"Calculado sobre pacientes con {dias_umbral} o más días desde su primer TOP."
