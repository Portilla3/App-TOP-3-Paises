"""
pipeline/wide_top.py
Motor de procesamiento TOP — adaptado de SCRIPT_TOP_Universal_Wide_v3_6.py
Expone una función principal: procesar_wide(input_path) → dict con resultados
"""
import pandas as pd
import numpy as np
import re, unicodedata, warnings
from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side

from pipeline.panel.seguimiento_core import calcular_seguimiento

warnings.filterwarnings('ignore')

# ── Colores Excel ─────────────────────────────────────────────────────────────
C_DARK  = '1F3864'; C_MID = '2E75B6'; C_TOP2 = '00B0F0'
C_LIGHT = 'BDD7EE'; C_ALT = 'EEF4FB'; C_WHITE = 'FFFFFF'; C_BDR = 'B8CCE4'

MESES_ES = {1:'Enero',2:'Febrero',3:'Marzo',4:'Abril',5:'Mayo',6:'Junio',
            7:'Julio',8:'Agosto',9:'Septiembre',10:'Octubre',11:'Noviembre',12:'Diciembre'}

_MES_ES = {'ene':'Jan','feb':'Feb','mar':'Mar','abr':'Apr','may':'May','jun':'Jun',
           'jul':'Jul','ago':'Aug','sept':'Sep','sep':'Sep','oct':'Oct',
           'nov':'Nov','dic':'Dec'}
_EXCEL_ORIGEN = pd.Timestamp('1899-12-30')

from pipeline.validacion_top import (columna_fecha_ingreso, ingresos_fuera_de_linea_base,
                                     motivos_fuera_linea_base, es_etapa_ingreso,
                                     etiqueta_etapa)
from pipeline.validacion_top import construir_episodios, quedarse_con_ultima_version, fecha_nacimiento_valida, dias_validos_semana, dias_validos_mes

_SUST_KEYS_NORM = [_norm_str(x) for x in [
    'sustancia principal', 'cual considera', 'cuál considera',
    'genera mas problemas', 'genera más problemas'
]] if False else []  # se inicializa abajo

def _norm_str(s):
    return unicodedata.normalize('NFD', str(s).lower()).encode('ascii','ignore').decode()

_SUST_KEYS_NORM = [_norm_str(x) for x in [
    'sustancia principal', 'cual considera', 'cuál considera',
    'genera mas problemas', 'genera más problemas'
]]

def _parse_fecha(serie):
    if pd.api.types.is_datetime64_any_dtype(serie): return serie
    if pd.api.types.is_numeric_dtype(serie):
        return _EXCEL_ORIGEN + pd.to_timedelta(serie.fillna(0).astype(int), unit='D')
    def _conv(val):
        s = str(val).strip().lower()
        for es, en in _MES_ES.items():
            s = re.sub(rf'\b{es}\b', en, s)
        try:
            ts = pd.to_datetime(s, errors='coerce')
            # Descartar fechas fuera del rango válido de pandas (1677-2262)
            if pd.isna(ts): return pd.NaT
            if ts.year < 1677 or ts.year > 2262: return pd.NaT
            return ts
        except Exception:
            return pd.NaT
    # Convertir con errors='coerce' para evitar OutOfBoundsDatetime
    def _safe_parse(val):
        try:
            ts = pd.to_datetime(val, errors='coerce')
            if pd.isna(ts): return pd.NaT
            if ts.year < 1677 or ts.year > 2262: return pd.NaT
            return ts
        except Exception:
            return pd.NaT
    result = serie.apply(_safe_parse)
    mask_nat = result.isna() & serie.notna()
    if mask_nat.any():
        conv_results = serie[mask_nat].apply(_conv)
        result = result.copy()
        result[mask_nat] = conv_results
    return result

def norm_sust_v3(s):
    if pd.isna(s): return None
    raw = str(s).strip()
    if raw in ('0', ''): return None
    raw = re.split(r'[\r\n]', raw)[0].strip()
    raw = re.sub(r'\(.*?\)', '', raw).strip()
    raw = re.sub(r'^(las dos|ambas|los dos|ambos)[,\s]+', '', raw, flags=re.IGNORECASE).strip()
    primera = re.split(r'\s+y\s+|[/,+]', raw, maxsplit=1)[0].strip()
    n = _norm_str(primera)
    if any(x in n for x in ['ninguno','ninguna','niega','no aplica','no consume','nada']): return None
    if any(x in n for x in ['ludopatia','juego','apuesta','gaming','azar']): return None
    if any(x in n for x in ['alcohol','alchol','cerveza','licor','aguard','beer','wine','ron']): return 'Alcohol'
    if any(x in n for x in ['marihu','marhuana','cannabis','cannbis','marij','weed','crispy']): return 'Marihuana'
    if any(x in n for x in ['tusi','tussi','tusy','tuci','2cb']): return 'Tusi'
    if any(x in n for x in ['pasta base','pasta basica','papelillo','pbc','basuco','bazuco']): return 'Pasta Base/Basuco'
    if any(x in n for x in ['metanfet','anfetam','cristal','crystal']): return 'Metanfetamina'
    if any(x in n for x in ['crack','piedra','paco']): return 'Crack'
    if any(x in n for x in ['cocain','cocai','perico','coke']): return 'Cocaína'
    if any(x in n for x in ['tabaco','cigarr','nicot']): return 'Tabaco'
    if any(x in n for x in ['inhalant','thiner','activo','pegamento','solvente']): return 'Inhalantes'
    if any(x in n for x in ['sedant','benzod','tranqui','clonaz','diazep','rivotril']): return 'Sedantes'
    if any(x in n for x in ['opiod','heroina','morfin','fentanil','tramad']): return 'Opiáceos'
    if any(x in n for x in ['extasis','mdma','xtc']): return 'Éxtasis'
    if any(x in n for x in ['ketam']): return 'Ketamina'
    return None

def auto_col(cols, keywords, nombre_col):
    for c in cols:
        if any(_norm_str(k) in _norm_str(c) for k in keywords):
            return c
    raise ValueError(f"Columna '{nombre_col}' no encontrada. Palabras clave: {keywords}\n"
                     f"Columnas disponibles: {list(cols)[:20]}")

def _col_fecha_entrevista(cols):
    """Columna de la fecha de entrevista: la que usa el filtro de período."""
    return auto_col(cols,
        keywords=['fecha entrevista','fecha_entrevista','fecha de entrevista','fechaentrevista','fecha interv'],
        nombre_col='Fecha de Entrevista')


def _col_centro(cols):
    """Columna del código del centro, o None si no está."""
    for c in cols:
        nc = _norm_str(c)
        if any(k in nc for k in ['codigo del centro','centro de tratamiento','servicio de tratamiento','centro/ servicio']) \
                or (nc == 'centro'):
            if 'trabajo' not in nc and 'estudio' not in nc:
                return c
    return None


def primer_mes_top(df, filtro_centro=None):
    """(año, mes) del primer TOP, según la fecha de entrevista, que es la misma
    columna con la que procesar_wide() filtra el período. Con filtro_centro,
    solo los TOP de ese centro. None si no hay ninguna fecha válida.

    Sirve para que el período por defecto de "Filtros para reportes analíticos"
    empiece donde empiezan los datos del país o del centro, en vez de una fecha
    fija. Ver DECISIONES.md, "El período de los reportes parte en el primer TOP".
    """
    if df is None or len(df) == 0:
        return None
    try:
        col_fecha = _col_fecha_entrevista(df.columns)
    except ValueError:
        return None
    d = df
    if filtro_centro:
        col_centro = _col_centro(df.columns)
        if col_centro is None:
            return None
        d = df[df[col_centro].astype(str).str.strip() == str(filtro_centro).strip()]
    fechas = _parse_fecha(d[col_fecha]).dropna()
    if fechas.empty:
        return None
    primera = fechas.min()
    return int(primera.year), int(primera.month)


# ══════════════════════════════════════════════════════════════════════════════
# FUNCIÓN PRINCIPAL
# ══════════════════════════════════════════════════════════════════════════════
def _filas_sin_ingreso(fuera, col_codigo, col_centro, col_fecha, col_etapa):
    """
    Los TOP que quedan fuera de la Base Wide porque no hay un TOP de ingreso
    antes, del mismo paciente en el mismo centro. Una fila por TOP, ordenadas por
    centro y fecha, para la hoja "TOP sin ingreso". Ver DECISIONES.md, "Los TOP
    sin ingreso se listan aparte".
    """
    col_id = next((c for c in fuera.columns if _norm_str(c) == 'id'), None)
    filas = []
    for _, r in fuera.iterrows():
        fecha = pd.to_datetime(r[col_fecha], errors='coerce')
        # Texto de la versión 2 del TOP; el valor guardado no cambia.
        etapa = etiqueta_etapa(r[col_etapa])
        ident = r[col_id] if col_id else None
        filas.append({
            'Centro': str(r[col_centro]).strip(),
            'Código del paciente': r[col_codigo],
            'Fecha del TOP': fecha.strftime('%d-%m-%Y') if pd.notna(fecha) else 'sin fecha',
            'Etapa registrada': etapa,
            'N.º de registro': int(ident) if ident is not None and pd.notna(ident) else None,
            '_orden': fecha if pd.notna(fecha) else pd.Timestamp.max,
        })
    filas.sort(key=lambda f: (f['Centro'], f['_orden'], str(f['Código del paciente'])))
    for f in filas:
        del f['_orden']
    return filas


COL_DIAS_INGRESO = 'Días desde el ingreso'


def agregar_dias_desde_ingreso(wide, columnas_largas, col_fecha):
    """
    Agrega `Días desde el ingreso_TOP1` y `_TOP2` a la Base Wide, cada una al
    lado de su fecha de ingreso. Ambas se miden desde la fecha de ingreso del
    TOP1, que es la del episodio. Vacías si esa fecha falta o no se entiende.
    """
    col_fing = columna_fecha_ingreso(columnas_largas)
    if col_fing is None or f'{col_fing}_TOP1' not in wide.columns:
        return wide
    w = wide.copy()
    f_ing = pd.to_datetime(w[f'{col_fing}_TOP1'], errors='coerce').dt.normalize()
    for sfx in ('_TOP1', '_TOP2'):
        col_f = f'{col_fecha}{sfx}'
        if col_f not in w.columns:
            continue
        f_ent = pd.to_datetime(w[col_f], errors='coerce').dt.normalize()
        dias = (f_ent - f_ing).dt.days.astype(float)
        nueva = f'{COL_DIAS_INGRESO}{sfx}'
        ancla = f'{col_fing}{sfx}' if f'{col_fing}{sfx}' in w.columns else col_f
        w.insert(w.columns.get_loc(ancla) + 1, nueva, dias)
    return w


def procesar_wide(input_path: str,
                  filtro_centro: str = None,
                  fecha_desde: str = None,
                  fecha_hasta: str = None) -> dict:
    """
    Procesa una base bruta TOP y retorna un diccionario con resultados.

    Args:
        input_path:    ruta al Excel bruto
        filtro_centro: código exacto del centro (None = todos)
        fecha_desde:   'YYYY-MM' inicio del período (None = sin límite)
        fecha_hasta:   'YYYY-MM' fin del período    (None = sin límite)
    """
    logs = []

    # ── Carga ────────────────────────────────────────────────────────────────
    df = pd.read_excel(input_path, sheet_name=0, header=0)
    logs.append(f"✓ Archivo cargado: {len(df)} filas × {len(df.columns)} columnas")

    COL_CODIGO = auto_col(df.columns,
        keywords=['identificacion','identificación','2 primeras letras','primer nombre','cod_pac','id_pac','codigo_paciente','codigo paciente'],
        nombre_col='Código de identificación del paciente')
    COL_FECHA = _col_fecha_entrevista(df.columns)
    logs.append(f"✓ Columna código: {COL_CODIGO[:50]}")
    logs.append(f"✓ Columna fecha: {COL_FECHA}")

    # ── Validación ────────────────────────────────────────────────────────────
    hoy = pd.Timestamp.now()
    df[COL_FECHA] = _parse_fecha(df[COL_FECHA])
    alertas = []

    COL_ETAPA = next((c for c in df.columns if _norm_str(c) == 'etapa'), None)

    COL_CENTRO = _col_centro(df.columns)

    # ── Filtro por CENTRO ─────────────────────────────────────────────────────
    n_antes = len(df)
    if filtro_centro and COL_CENTRO:
        df = df[df[COL_CENTRO].astype(str).str.strip() == filtro_centro.strip()].copy()
        df = df.reset_index(drop=True)
        logs.append(f"✓ Filtro centro '{filtro_centro}': {n_antes} → {len(df)} filas")
        if len(df) == 0:
            raise ValueError(f"El centro '{filtro_centro}' no tiene registros. "
                             f"Verifica el código exacto.")

    # ── Filtro por PERÍODO ────────────────────────────────────────────────────
    if fecha_desde or fecha_hasta:
        mask_periodo = pd.Series([True] * len(df), index=df.index)
        if fecha_desde:
            desde_ts = pd.Timestamp(fecha_desde + '-01')
            mask_periodo &= df[COL_FECHA] >= desde_ts
        if fecha_hasta:
            hasta_ts = pd.Timestamp(fecha_hasta + '-01') + pd.offsets.MonthEnd(0)
            mask_periodo &= df[COL_FECHA] <= hasta_ts
        n_antes2 = len(df)
        df = df[mask_periodo].copy().reset_index(drop=True)
        periodo_label = f"{fecha_desde or '?'} → {fecha_hasta or '?'}"
        logs.append(f"✓ Filtro período {periodo_label}: {n_antes2} → {len(df)} filas")
        if len(df) == 0:
            raise ValueError(f"No hay registros en el período seleccionado ({periodo_label}).")

    centro_lookup = {}
    if COL_CENTRO:
        centro_lookup = df.groupby(COL_CODIGO)[COL_CENTRO].first().to_dict()

    def get_centro(cod):
        return str(centro_lookup.get(cod, '—'))[:60]

    # Fecha nacimiento
    COL_FN = None
    for c in df.columns:
        if c == COL_CODIGO: continue
        nc = _norm_str(c)
        if any(k in nc for k in ['fecha de nacimiento','fecha_nacimiento','fecha nac','fechanac']):
            COL_FN = c; break

    if COL_FN:
        df[COL_FN] = _parse_fecha(df[COL_FN])
        fn_original = df[COL_FN].copy()
        df[COL_FN] = fecha_nacimiento_valida(df[COL_FN])
        for idx in df.index:
            fn_antes = fn_original.at[idx]
            fn_despues = df.at[idx, COL_FN]
            if pd.notna(fn_antes) and pd.isna(fn_despues):
                cod = df.at[idx, COL_CODIGO]
                edad_calc = (hoy - fn_antes).days / 365.25
                alertas.append({'Código': cod, 'Centro': get_centro(cod), 'Columna': COL_FN,
                                 'Valor': str(fn_antes.date()), 'Regla': f'Fecha de nacimiento inválida (edad calculada = {edad_calc:.1f} años)'})

    cols_sem = [c for c in df.columns if '(0-7)' in c and 'Promedio' not in c]
    n_sem = 0
    for c in cols_sem:
        original = pd.to_numeric(df[c], errors='coerce')
        validado = dias_validos_semana(df[c])
        mask = original.notna() & validado.isna()
        for idx in df[mask].index:
            alertas.append({'Código':df.at[idx,COL_CODIGO],'Centro':get_centro(df.at[idx,COL_CODIGO]),
                             'Columna':c,'Valor':df.at[idx,c],'Regla':f'Días semanales > 7'})
            n_sem += 1
        df[c] = validado

    cols_mes = [c for c in df.columns if 'Total (0-28)' in c and 'Promedio' not in c]
    n_mes = 0
    for c in cols_mes:
        original = pd.to_numeric(df[c], errors='coerce')
        validado = dias_validos_mes(df[c])
        mask = original.notna() & validado.isna()
        for idx in df[mask].index:
            val = df.at[idx, c]
            alertas.append({'Código':df.at[idx,COL_CODIGO],'Centro':get_centro(df.at[idx,COL_CODIGO]),
                             'Columna':c,'Valor':val,'Regla':'Días mensuales fuera de 0–28'})
            n_mes += 1
        df[c] = validado

    logs.append(f"✓ Validación: {len(alertas)} valores corregidos "
                f"({n_sem} semanales, {n_mes} mensuales)")

    # ── Período ────────────────────────────────────────────────────────────────
    anio_actual = hoy.year
    fechas_validas = df[COL_FECHA].dropna()
    fechas_validas = fechas_validas[(fechas_validas.dt.year >= anio_actual-10) &
                                    (fechas_validas.dt.year <= anio_actual+1)]
    if len(fechas_validas):
        f_min, f_max = fechas_validas.min(), fechas_validas.max()
        if f_min.year == f_max.year and f_min.month == f_max.month:
            periodo = f'{MESES_ES[f_min.month]} {f_min.year}'
        elif f_min.year == f_max.year:
            periodo = f'{MESES_ES[f_min.month]}–{MESES_ES[f_max.month]} {f_min.year}'
        else:
            periodo = f'{MESES_ES[f_min.month]} {f_min.year} – {MESES_ES[f_max.month]} {f_max.year}'
    else:
        periodo = 'Período no determinado'
    logs.append(f"✓ Período detectado: {periodo}")

    # ── Construir Wide ─────────────────────────────────────────────────────────
    df = df.sort_values([COL_CODIGO, COL_FECHA]).reset_index(drop=True)

    # Homologación: se deduplican los registros del mismo paciente cargados dos
    # veces. La clave incluye el centro y la etapa además de la fecha, porque un
    # mismo día puede haber un TOP de ingreso y uno de seguimiento, y porque hay
    # registros sin fecha: deduplicar solo por código y fecha se llevaba por
    # delante el TOP de ingreso de un paciente cuyos tres registros venían con la
    # fecha en nulo, y ese episodio desaparecía de los reportes pero no del panel.
    # El df original se conserva intacto para el reporte de duplicados más abajo.
    #
    # Desde el 2026-10-25 se conserva la copia cargada más recientemente, no la
    # primera: los duplicados reales son casi siempre TOP vueltos a cargar para
    # corregirlos, y quedarse con la primera descartaba la corrección.
    _clave_dedup = [c for c in [COL_CODIGO, COL_CENTRO, COL_FECHA, COL_ETAPA] if c]
    df_wide = quedarse_con_ultima_version(df, _clave_dedup).reset_index(drop=True)

    # La unidad es el episodio de tratamiento: cada TOP con etapa de ingreso abre
    # uno, y los TOP siguientes del mismo paciente en el mismo centro le
    # pertenecen. Los registros anteriores a cualquier ingreso quedan fuera: son
    # de pacientes que ya estaban en tratamiento cuando el centro adoptó el
    # instrumento, y no describen cómo llegó esa persona. Ver DECISIONES.md.
    sin_ingreso = []
    fuera_lb = []
    if COL_ETAPA and COL_CENTRO:
        df_wide = construir_episodios(df_wide, COL_CODIGO, COL_CENTRO,
                                      COL_FECHA, COL_ETAPA)
        _n_fuera = int(df_wide['_episodio'].isna().sum())
        # Los que quedan fuera se listan en su propia hoja, para que el país
        # vea qué registros suyos no entran y pueda corregir la etapa.
        sin_ingreso = _filas_sin_ingreso(df_wide[df_wide['_episodio'].isna()],
                                         COL_CODIGO, COL_CENTRO, COL_FECHA, COL_ETAPA)
        df_wide = df_wide[df_wide['_episodio'].notna()].reset_index(drop=True)
        if _n_fuera:
            logs.append(f'✓ {_n_fuera} registros sin TOP de ingreso quedan fuera '
                        f'de la caracterización')
        # Regla de 30 días (TOP versión 2). El ingreso tardío o con fecha
        # inválida no es línea base, y su episodio entero sale de la Base Wide:
        # el TOP siguiente no pasa a ser línea base, y sin línea base no hay
        # comparación. Se lista en la hoja "Ingresos fuera de línea base".
        _es_ing = df_wide[COL_ETAPA].apply(es_etapa_ingreso)
        _motivos = motivos_fuera_linea_base(df_wide[_es_ing], COL_FECHA)
        _ep_fuera = set(df_wide.loc[_motivos[_motivos.notna()].index, '_episodio'])
        if _ep_fuera:
            _en_fuera = df_wide['_episodio'].isin(_ep_fuera)
            fuera_lb = ingresos_fuera_de_linea_base(
                df_wide[_en_fuera], COL_CODIGO, COL_CENTRO, COL_FECHA, COL_ETAPA
            ).to_dict('records')
            df_wide = df_wide[~_en_fuera].reset_index(drop=True)
            logs.append(f'✓ {len(fuera_lb)} TOP de ingreso fuera de la línea base '
                        f'(regla de 30 días o fecha de ingreso inválida)')
        CLAVE = '_episodio'
    else:
        # Sin columna de etapa o de centro no se pueden armar episodios; se cae
        # al criterio anterior para no dejar el pipeline sin salida.
        df_wide = df_wide.copy()
        df_wide['_episodio'] = df_wide[COL_CODIGO]
        CLAVE = '_episodio'
        logs.append('⚠ Sin columna de etapa o centro: no se arman episodios')

    conteo  = df_wide[CLAVE].value_counts()
    N_total = int(conteo.shape[0])
    N_top2  = int((conteo >= 2).sum())
    N_solo1 = N_total - N_top2

    top1_rows, top2_rows = [], []
    for _ep, grp in df_wide.groupby(CLAVE, sort=False):
        grp = grp.reset_index(drop=True)
        top1_rows.append(grp.loc[0])
        if len(grp) >= 2: top2_rows.append(grp.loc[1])

    # Un centro puede no tener ningún TOP de ingreso, y entonces no hay episodios
    # que armar. Sin esta guarda, pd.DataFrame([]) sale sin columnas y el pipeline
    # revienta con KeyError al buscar la clave. Al 2026-09-02 son tres centros.
    if not top1_rows:
        logs.append('⚠ Sin ningún TOP de ingreso: no hay episodios que reportar')
        df_top1 = pd.DataFrame(columns=list(df_wide.columns))
    else:
        df_top1 = pd.DataFrame(top1_rows).reset_index(drop=True)
    if top2_rows:
        df_top2 = pd.DataFrame(top2_rows).reset_index(drop=True)
        df_top2_alin = (df_top2.set_index(CLAVE)
                        .reindex(df_top1[CLAVE]).reset_index())
    else:
        # Sin ningún TOP2: crear DataFrame vacío con las mismas columnas que df_top1
        df_top2 = pd.DataFrame(columns=df_top1.columns)
        df_top2_alin = pd.DataFrame(
            {CLAVE: df_top1[CLAVE],
             **{c: np.nan for c in df_top1.columns if c != CLAVE}}
        )

    otras_cols = [c for c in df_top1.columns if c != CLAVE]
    t1 = df_top1.rename(columns={c: f'{c}_TOP1' for c in otras_cols})
    t2 = df_top2_alin.rename(columns={c: f'{c}_TOP2' for c in otras_cols})
    wide = t1.merge(t2, on=CLAVE, how='left')
    # La clave del merge pasó a ser el episodio, así que el código del paciente
    # quedó con sufijo. Se restituye sin sufijo porque el resto del pipeline y
    # los módulos de reporte lo buscan con su nombre original.
    if f'{COL_CODIGO}_TOP1' in wide.columns and COL_CODIGO not in wide.columns:
        wide.insert(1, COL_CODIGO, wide[f'{COL_CODIGO}_TOP1'])
    wide.insert(1, 'Tiene_TOP2',
        wide[[c for c in wide.columns if c.endswith('_TOP2')]]
        .notna().any(axis=1).map({True: 'Sí', False: 'No'}))
    logs.append(f"✓ Base wide: {len(wide)} filas × {len(wide.columns)} columnas")

    # ── Días desde el ingreso (TOP versión 2) ─────────────────────────────────
    # Fecha de entrevista menos fecha de ingreso, para cada TOP del episodio. La
    # fecha de ingreso se pide solo en el TOP de ingreso, así que la del episodio
    # es la del TOP1, y el TOP2 se mide desde esa misma fecha. Si el TOP1 no
    # tiene fecha de ingreso (cargados antes del 2026-11-18) la columna queda
    # vacía: no se reemplaza por la fecha de entrevista ni por ningún otro dato.
    # Ver DECISIONES.md, "TOP versión 2".
    wide = agregar_dias_desde_ingreso(wide, df.columns, COL_FECHA)

    # ── Alertas seguimiento ────────────────────────────────────────────────────
    _HOY = pd.Timestamp.now().normalize()
    _col_fecha_top1 = next((c for c in wide.columns
                            if 'fecha entrevista' in c.lower() and c.endswith('_TOP1')), None)
    _n_rojo = _n_naranja = _n_verde = 0
    if _col_fecha_top1:
        _f1   = pd.to_datetime(wide[_col_fecha_top1], errors='coerce')
        _dias = (_HOY - _f1).dt.days
        def _alerta(d):
            if pd.isna(d): return ''
            if d < 60: return '<60 dias'
            if d < 90: return '60-89 dias'
            return '90+ dias'
        wide['Dias_desde_TOP1'] = _dias.where(wide['Tiene_TOP2'] == 'No', other=None)
        wide['Alerta_TOP2']     = _dias.where(wide['Tiene_TOP2'] == 'No').apply(
                                      lambda d: _alerta(d) if not pd.isna(d) else '')
        wide.loc[wide['Tiene_TOP2'] == 'Sí', 'Alerta_TOP2'] = 'Completado'
        _n_rojo    = int((wide['Alerta_TOP2'] == '90+ dias').sum())
        _n_naranja = int((wide['Alerta_TOP2'] == '60-89 dias').sum())
        _n_verde   = int((wide['Alerta_TOP2'] == '<60 dias').sum())
    else:
        wide['Dias_desde_TOP1'] = None
        wide['Alerta_TOP2'] = ''

    # ── Normalizar sustancia ───────────────────────────────────────────────────
    for _sfx in ('_TOP1', '_TOP2'):
        _col_orig = None
        for c in wide.columns:
            if not c.endswith(_sfx): continue
            if any(k in _norm_str(c) for k in _SUST_KEYS_NORM):
                _col_orig = c; break
        if _col_orig is None: continue
        _col_raw = _col_orig.replace(_sfx, f'_RAW{_sfx}')
        wide = wide.rename(columns={_col_orig: _col_raw})
        wide[_col_orig] = wide[_col_raw].apply(norm_sust_v3)
        _idx = wide.columns.get_loc(_col_raw)
        _order = (list(wide.columns[:_idx+1]) + [_col_orig] +
                  [c for c in wide.columns[_idx+1:] if c != _col_orig])
        wide = wide[_order]
        logs.append(f"✓ Sustancia normalizada {_sfx}")

    # ── Duplicados ────────────────────────────────────────────────────────────
    dupes_data = []
    if _col_fecha_top1:
        raw_fecha = next((c for c in df.columns if _norm_str(c) in
                          [_norm_str(COL_FECHA)]), COL_FECHA)
        dup_mask = df.duplicated(subset=[COL_CODIGO, COL_FECHA], keep=False)
        dupes_df = df[dup_mask][[COL_CODIGO, COL_FECHA]].drop_duplicates()
        for _, row in dupes_df.iterrows():
            dupes_data.append({'Código': row[COL_CODIGO],
                                'Fecha': str(row[COL_FECHA])[:10]})

    N_dupes = len(dupes_data)
    logs.append(f"✓ Duplicados: {N_dupes} pacientes con fecha duplicada")

    # ── Cobertura de seguimiento: DEFINICIÓN HOMOLOGADA (fuente única) ──────────
    # Sustituye el N_top2/pct por conteo simple. Ahora: 2º TOP por paciente (sin
    # duplicados) y denominador = pacientes con 90+ días desde su primer TOP.
    # Ver pipeline/panel/seguimiento_core.py
    _seg     = calcular_seguimiento(df, hoy=_HOY, col_cod=COL_CODIGO,
                                    col_fecha=COL_FECHA, col_centro=COL_CENTRO)
    N_top2   = _seg['n_con_top2']     # elegibles (90+ días) con 2º TOP
    N_solo1  = _seg['n_sin_top2']     # elegibles pendientes de TOP2
    N_elig   = _seg['n_elegibles']    # denominador homologado
    pct_top2 = _seg['pct_cobertura']
    seg_nota = _seg['nota']

    # ── Generar Excel ─────────────────────────────────────────────────────────
    excel_bytes = _generar_excel(
        wide=wide, alertas=alertas, dupes=dupes_data,
        COL_CODIGO=COL_CODIGO, COL_CENTRO=COL_CENTRO,
        _col_fecha_top1=_col_fecha_top1,
        N_total=N_total, N_top2=N_top2, N_solo1=N_solo1,
        N_alertas=len(alertas), N_dupes=N_dupes,
        _n_rojo=_n_rojo, _n_naranja=_n_naranja, _n_verde=_n_verde,
        periodo=periodo, sin_ingreso=sin_ingreso, fuera_lb=fuera_lb)
    logs.append("✓ Excel generado con 8 hojas")

    # ── Estadísticas sustancia ─────────────────────────────────────────────────
    col_sust_top1 = next((c for c in wide.columns
                          if any(k in _norm_str(c) for k in _SUST_KEYS_NORM)
                          and c.endswith('_TOP1') and 'RAW' not in c), None)
    sust_dist = {}
    if col_sust_top1:
        sust_dist = (wide[col_sust_top1].dropna()
                     .value_counts().head(8).to_dict())

    # ── Centros — tabla resumen completa ──────────────────────────────────────
    centros = []
    if COL_CENTRO:
        col_centro_wide = f'{COL_CENTRO}_TOP1'
        if col_centro_wide in wide.columns:
            # Aplicaciones = registros (deduplicados) por centro
            apps_por_centro = (df_wide.groupby(COL_CENTRO)
                                 .size().reset_index(name='Aplicaciones')
                                 .rename(columns={COL_CENTRO: 'Centro'}))

            # Cobertura por centro: DEFINICIÓN HOMOLOGADA (elegibles 90+ días).
            # Con_TOP2 y Sin_TOP2 se cuentan SOLO sobre pacientes elegibles, para
            # que sumen igual que el titular. Ver seguimiento_core.py
            pc = (_seg['por_centro']
                  .rename(columns={'centro': 'Centro', 'elegibles': 'Elegibles',
                                   'con_top2': 'Con_TOP2', 'sin_top2': 'Sin_TOP2'})
                  [['Centro', 'Elegibles', 'Con_TOP2', 'Sin_TOP2']])

            # Base: todos los centros con datos, aunque no tengan elegibles aún
            resumen = apps_por_centro.merge(pc, on='Centro', how='left')
            for _c in ['Elegibles', 'Con_TOP2', 'Sin_TOP2']:
                resumen[_c] = resumen[_c].fillna(0).astype(int)

            # Valores corregidos por centro
            if alertas:
                import pandas as _pd2
                df_al = _pd2.DataFrame(alertas)
                corr_centro = (df_al.groupby('Centro').size()
                                    .reset_index(name='Vals_corregidos'))
                resumen = resumen.merge(corr_centro, on='Centro', how='left')
            else:
                resumen['Vals_corregidos'] = 0
            resumen['Vals_corregidos'] = resumen['Vals_corregidos'].fillna(0).astype(int)

            # Ordenar por Aplicaciones desc
            resumen = resumen.sort_values('Aplicaciones', ascending=False)

            # Totales (Con_TOP2 y Sin_TOP2 suman igual que el titular homologado)
            totales = {
                'Centro': 'TOTAL',
                'Aplicaciones': int(resumen['Aplicaciones'].sum()),
                'Elegibles': int(resumen['Elegibles'].sum()),
                'Con_TOP2': int(resumen['Con_TOP2'].sum()),
                'Sin_TOP2': int(resumen['Sin_TOP2'].sum()),
                'Vals_corregidos': int(resumen['Vals_corregidos'].sum()),
            }
            centros = resumen[['Centro','Aplicaciones','Elegibles',
                                'Con_TOP2','Sin_TOP2','Vals_corregidos']
                              ].to_dict('records')
            centros.append(totales)

    return {
        'wide':           wide,
        'filtro_centro':  filtro_centro,
        'fecha_desde':    fecha_desde,
        'fecha_hasta':    fecha_hasta,
        'stats': {
            'N_total':   N_total,
            'N_top2':    N_top2,
            'N_solo1':   N_solo1,
            'N_elig':    N_elig,
            'pct_top2':  pct_top2,
            'seg_nota':  seg_nota,
            'N_alertas': len(alertas),
            'N_dupes':   N_dupes,
            'N_sin_ingreso': len(sin_ingreso),
            'N_fuera_linea_base': len(fuera_lb),
            'n_rojo':    _n_rojo,
            'n_naranja': _n_naranja,
            'n_verde':   _n_verde,
            'cols_wide': len(wide.columns),
            'sust_dist': sust_dist,
        },
        'centros':      centros,
        'alertas':      alertas,
        'dupes':        dupes_data,
        'sin_ingreso':  sin_ingreso,
        'fuera_linea_base': fuera_lb,
        'periodo':      periodo,
        'excel_bytes':  excel_bytes,
        'logs':         logs,
    }


def _generar_excel(wide, alertas, dupes, COL_CODIGO, COL_CENTRO,
                   _col_fecha_top1, N_total, N_top2, N_solo1, N_alertas,
                   N_dupes, _n_rojo, _n_naranja, _n_verde, periodo, sin_ingreso=None,
                   fuera_lb=None):
    """Genera el Excel con 8 hojas y retorna BytesIO."""
    from openpyxl import Workbook
    from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
    import pandas as pd

    _HOY = pd.Timestamp.now()
    thin = Side(style='thin', color=C_BDR)
    def bd(): return Border(left=thin, right=thin, top=thin, bottom=thin)

    wb = Workbook()

    # ── Hoja 1: Base Wide ─────────────────────────────────────────────────────
    ws = wb.active; ws.title = 'Base Wide'
    ws.freeze_panes = 'B3'
    ws.sheet_view.showGridLines = False

    # Fila 1: header
    ws.row_dimensions[1].height = 28
    ws.merge_cells(f'A1:{_col_letter(len(wide.columns))}1')
    c = ws['A1']
    c.value = f'BASE WIDE TOP  ·  {N_total} pacientes  ·  {N_top2} con seguimiento  ·  {periodo}'
    c.font  = Font(bold=True, size=12, color=C_WHITE, name='Arial')
    c.fill  = PatternFill('solid', start_color=C_DARK)
    c.alignment = Alignment(horizontal='center', vertical='center')

    # Fila 2: headers de columnas
    ws.row_dimensions[2].height = 22
    for ci, col in enumerate(wide.columns, 1):
        c = ws.cell(2, ci)
        c.value = col
        top2 = col.endswith('_TOP2') or col.endswith('_TOP1')
        c.font  = Font(bold=True, size=8, color=C_WHITE, name='Arial')
        c.fill  = PatternFill('solid', start_color=C_MID if '_TOP1' in col
                              else C_TOP2 if '_TOP2' in col else C_DARK)
        c.alignment = Alignment(horizontal='center', vertical='center', wrap_text=True)
        c.border = bd()
        ws.column_dimensions[c.column_letter].width = 14

    # Datos (sin merge — directo a celdas individuales)
    for ri, (_, row) in enumerate(wide.iterrows(), 3):
        ws.row_dimensions[ri].height = 15
        for ci, val in enumerate(row, 1):
            try:
                c = ws.cell(ri, ci)
                if isinstance(val, float) and not pd.isna(val) and val == int(val):
                    c.value = int(val)
                elif not isinstance(val, str) and pd.isna(val):
                    c.value = None
                else:
                    c.value = val
                c.font      = Font(size=8, name='Arial')
                c.fill      = PatternFill('solid', start_color=C_ALT if ri%2==0 else C_WHITE)
                c.alignment = Alignment(vertical='center')
                c.border    = bd()
            except AttributeError:
                pass  # MergedCell — skip

    # ── Hoja 2: Resumen ───────────────────────────────────────────────────────
    wr = wb.create_sheet('Resumen'); wr.sheet_view.showGridLines = False
    wr.column_dimensions['A'].width = 3
    wr.column_dimensions['B'].width = 30
    wr.column_dimensions['C'].width = 18

    def _kpi(ws, row, label, value, color=C_DARK):
        ws.row_dimensions[row].height = 32
        ws.merge_cells(f'B{row}:C{row}')
        cl = ws[f'B{row}']; cl.value = label
        cl.font = Font(size=11, name='Arial', color='555555')
        cl.alignment = Alignment(horizontal='left', vertical='center', indent=1)
        cv = ws[f'C{row}']; cv.value = value
        cv.font = Font(bold=True, size=16, name='Arial', color=color)
        cv.alignment = Alignment(horizontal='center', vertical='center')

    wr.merge_cells('B2:C2')
    c = wr['B2']
    c.value = f'RESUMEN  ·  {periodo}'
    c.font  = Font(bold=True, size=14, color=C_WHITE, name='Arial')
    c.fill  = PatternFill('solid', start_color=C_DARK)
    c.alignment = Alignment(horizontal='center', vertical='center')
    wr.row_dimensions[2].height = 32

    datos = [
        ('Pacientes únicos (ingreso)', N_total, C_DARK),
        ('Con seguimiento TOP2', f'{N_top2} ({round(N_top2/N_total*100,1) if N_total else 0}%)', C_MID),
        ('Solo TOP1 (pendientes)', N_solo1, '888888'),
        ('Período detectado', periodo, C_DARK),
        ('Valores corregidos (alertas)', N_alertas, 'C00000' if N_alertas else '538135'),
        ('Pacientes con fecha duplicada', N_dupes, 'C00000' if N_dupes else '538135'),
        ('🔴 Urgentes (90+ días sin TOP2)', _n_rojo, 'C00000'),
        ('🟠 Próximos (60–89 días)', _n_naranja, 'E67E22'),
        ('🟢 En plazo (<60 días)', _n_verde, '538135'),
    ]
    for i, (lbl, val, col) in enumerate(datos, 4):
        wr.row_dimensions[i].height = 24
        cl = wr[f'B{i}']; cl.value = lbl
        cl.font = Font(size=10, name='Arial', color='333333')
        cl.fill = PatternFill('solid', start_color=C_ALT if i%2==0 else C_WHITE)
        cl.alignment = Alignment(horizontal='left', vertical='center', indent=1)
        cv = wr[f'C{i}']; cv.value = val
        cv.font = Font(bold=True, size=11, name='Arial', color=col)
        cv.fill = PatternFill('solid', start_color=C_ALT if i%2==0 else C_WHITE)
        cv.alignment = Alignment(horizontal='center', vertical='center')

    # ── Hoja 3: Alertas ───────────────────────────────────────────────────────
    wa = wb.create_sheet('Alertas'); wa.sheet_view.showGridLines = False
    wa.merge_cells('A1:E1')
    c = wa['A1']
    c.value = f'ALERTAS DE CALIDAD  ·  {N_alertas} valores corregidos a NaN'
    c.font = Font(bold=True, size=11, color=C_WHITE, name='Arial')
    c.fill = PatternFill('solid', start_color='C00000' if N_alertas else '538135')
    c.alignment = Alignment(horizontal='center', vertical='center')
    wa.row_dimensions[1].height = 24
    if alertas:
        df_al = pd.DataFrame(alertas)
        for ci, col in enumerate(['Código','Centro','Columna','Valor','Regla'], 1):
            c = wa.cell(2, ci); c.value = col
            c.font = Font(bold=True, size=9, color=C_WHITE, name='Arial')
            c.fill = PatternFill('solid', start_color=C_DARK)
            c.alignment = Alignment(horizontal='center', vertical='center')
        for ri, row in df_al.iterrows():
            for ci, col in enumerate(['Código','Centro','Columna','Valor','Regla'], 1):
                c = wa.cell(ri+3, ci); c.value = str(row.get(col,''))
                c.font = Font(size=8, name='Arial')
                c.fill = PatternFill('solid', start_color=C_ALT if ri%2==0 else C_WHITE)
        for col_letter, w in zip('ABCDE', [20,30,40,15,45]):
            wa.column_dimensions[col_letter].width = w
    else:
        wa['A3'].value = '✅ Sin alertas de calidad detectadas'

    # ── Hoja 4: Calidad de Datos ──────────────────────────────────────────────
    wq = wb.create_sheet('Calidad de Datos'); wq.sheet_view.showGridLines = False
    wq.merge_cells('A1:C1')
    c = wq['A1']
    c.value = f'CALIDAD DE DATOS  ·  {N_dupes} pacientes con fecha duplicada'
    c.font = Font(bold=True, size=11, color=C_WHITE, name='Arial')
    c.fill = PatternFill('solid', start_color='C00000' if N_dupes else '538135')
    c.alignment = Alignment(horizontal='center', vertical='center')
    wq.row_dimensions[1].height = 24
    if dupes:
        df_d = pd.DataFrame(dupes)
        for ci, col in enumerate(df_d.columns, 1):
            c = wq.cell(2, ci); c.value = col
            c.font = Font(bold=True, size=9, color=C_WHITE, name='Arial')
            c.fill = PatternFill('solid', start_color=C_DARK)
        for ri, row in df_d.iterrows():
            for ci, val in enumerate(row, 1):
                c = wq.cell(ri+3, ci); c.value = str(val)
                c.font = Font(size=8, name='Arial')
    else:
        wq['A3'].value = '✅ Sin fechas duplicadas detectadas'

    # ── Hoja 5: Por Centro ────────────────────────────────────────────────────
    wc = wb.create_sheet('Por Centro'); wc.sheet_view.showGridLines = False
    wc.merge_cells('A1:D1')
    c = wc['A1']
    c.value = 'RESUMEN POR CENTRO'
    c.font = Font(bold=True, size=11, color=C_WHITE, name='Arial')
    c.fill = PatternFill('solid', start_color=C_DARK)
    c.alignment = Alignment(horizontal='center', vertical='center')
    wc.row_dimensions[1].height = 24
    col_centro_wide = f'{COL_CENTRO}_TOP1' if COL_CENTRO else None
    if col_centro_wide and col_centro_wide in wide.columns:
        df_pc = wide.groupby(col_centro_wide).agg(
            Pacientes=(COL_CODIGO, 'count'),
            Con_TOP2=('Tiene_TOP2', lambda x: (x=='Sí').sum()),
        ).reset_index()
        # Con una base vacía —un centro sin ningún TOP de ingreso— la agregación
        # devuelve columnas de texto vacías, y con pandas 3 la resta entre una
        # columna entera y una de texto aborta el procesamiento antes de generar
        # el Excel. Se fuerzan a entero, que es lo que estas dos columnas son.
        df_pc['Pacientes'] = pd.to_numeric(df_pc['Pacientes'], errors='coerce').fillna(0).astype(int)
        df_pc['Con_TOP2']  = pd.to_numeric(df_pc['Con_TOP2'],  errors='coerce').fillna(0).astype(int)
        df_pc['Sin_TOP2'] = df_pc['Pacientes'] - df_pc['Con_TOP2']
        df_pc.columns = ['Centro','Pacientes','Con TOP2','Sin TOP2']
        for ci, col in enumerate(df_pc.columns, 1):
            c = wc.cell(2, ci); c.value = col
            c.font = Font(bold=True, size=9, color=C_WHITE, name='Arial')
            c.fill = PatternFill('solid', start_color=C_MID)
        for ri, row in df_pc.iterrows():
            for ci, val in enumerate(row, 1):
                c = wc.cell(ri+3, ci); c.value = val
                c.font = Font(size=9, name='Arial')
                c.fill = PatternFill('solid', start_color=C_ALT if ri%2==0 else C_WHITE)
        for col_letter, w in zip('ABCD', [36,14,12,12]):
            wc.column_dimensions[col_letter].width = w
    else:
        wc['A3'].value = 'No se detectó columna de centro'

    # ── Hoja 6: Pendientes TOP2 ───────────────────────────────────────────────
    _pendientes = wide[wide['Alerta_TOP2'].isin(['60-89 dias','90+ dias'])].copy()
    wp2 = wb.create_sheet('Pendientes TOP2')
    wp2.sheet_view.showGridLines = False
    wp2.merge_cells('A1:E1')
    c = wp2['A1']
    c.value = f'PENDIENTES TOP2  ·  {len(_pendientes)} pacientes  ·  🔴 {_n_rojo}  🟠 {_n_naranja}'
    c.font = Font(bold=True, size=11, color=C_WHITE, name='Arial')
    c.fill = PatternFill('solid', start_color='C00000')
    c.alignment = Alignment(horizontal='center', vertical='center')
    wp2.row_dimensions[1].height = 24
    if len(_pendientes):
        _cols_pend = [COL_CODIGO]
        if _col_fecha_top1: _cols_pend.append(_col_fecha_top1)
        _cols_pend += ['Dias_desde_TOP1','Alerta_TOP2']
        if col_centro_wide and col_centro_wide in _pendientes.columns:
            _cols_pend.insert(0, col_centro_wide)
        _tab = _pendientes[[c for c in _cols_pend if c in _pendientes.columns]].copy()
        _tab['_ord'] = _tab['Alerta_TOP2'].apply(lambda x: 0 if '90' in str(x) else 1)
        _tab = _tab.sort_values(['_ord','Dias_desde_TOP1'], ascending=[True,False]).drop(columns='_ord')
        for ci, col in enumerate(_tab.columns, 1):
            c = wp2.cell(2, ci); c.value = col
            c.font = Font(bold=True, size=9, color=C_WHITE, name='Arial')
            c.fill = PatternFill('solid', start_color='2F3640')
        for row_num, (_, row) in enumerate(_tab.iterrows(), 3):
            for ci, val in enumerate(row, 1):
                try:
                    c = wp2.cell(row_num, ci)
                    c.value = int(val) if isinstance(val, float) and not pd.isna(val) and val==int(val) else \
                              (None if not isinstance(val,str) and pd.isna(val) else val)
                    alerta_v = row.get('Alerta_TOP2','')
                    es_rojo = '90' in str(alerta_v)
                    c.font = Font(size=8, name='Arial',
                                  bold=(ci==len(_tab.columns)),
                                  color=('C00000' if es_rojo else 'E67E22') if 'Alerta' in str(_tab.columns[ci-1]) else '222222')
                    c.fill = PatternFill('solid', start_color='FDECEA' if es_rojo else 'FEF3E2')
                except (AttributeError, ValueError):
                    pass
        for col_letter, w in zip('ABCDE', [36,20,14,16,16]):
            wp2.column_dimensions[col_letter].width = w
    else:
        wp2['A3'].value = '✅ Sin pendientes urgentes'

    # ── Hoja 7: TOP sin ingreso ───────────────────────────────────────────────
    # Los TOP que no entran en la Base Wide ni en los reportes porque no hay un
    # TOP de ingreso antes, del mismo paciente en el mismo centro. Sin esta hoja
    # el país no tenía dónde verlos. No cambia ninguna cifra de las otras hojas.
    sin_ingreso = sin_ingreso or []
    wsi = wb.create_sheet('TOP sin ingreso')
    wsi.sheet_view.showGridLines = False
    wsi.merge_cells('A1:E1')
    c = wsi['A1']
    _n_si = len(sin_ingreso)
    c.value = f'TOP SIN INGRESO  ·  {_n_si} registro{"" if _n_si == 1 else "s"} fuera de la Base Wide'
    c.font = Font(bold=True, size=11, color=C_WHITE, name='Arial')
    c.fill = PatternFill('solid', start_color='C00000' if sin_ingreso else '538135')
    c.alignment = Alignment(horizontal='center', vertical='center')
    wsi.row_dimensions[1].height = 24
    wsi.merge_cells('A2:E2')
    c = wsi['A2']
    c.value = ('Estos TOP no entran en la Base Wide ni en los reportes porque no hay un TOP '
               'de ingreso antes, del mismo paciente en el mismo centro. Si la etapa está mal '
               'registrada, corríjala y el TOP entrará en la próxima descarga.')
    c.font = Font(size=9, italic=True, color='444444', name='Arial')
    c.alignment = Alignment(wrap_text=True, vertical='center')
    wsi.row_dimensions[2].height = 42
    if sin_ingreso:
        _cols_si = ['Centro', 'Código del paciente', 'Fecha del TOP',
                    'Etapa registrada', 'N.º de registro']
        for ci, col in enumerate(_cols_si, 1):
            c = wsi.cell(3, ci); c.value = col
            c.font = Font(bold=True, size=9, color=C_WHITE, name='Arial')
            c.fill = PatternFill('solid', start_color=C_DARK)
            c.border = bd()
        for ri, fila in enumerate(sin_ingreso, 4):
            for ci, col in enumerate(_cols_si, 1):
                c = wsi.cell(ri, ci); c.value = fila.get(col)
                c.font = Font(size=9, name='Arial')
                c.border = bd()
                if ri % 2 == 0:
                    c.fill = PatternFill('solid', start_color=C_ALT)
        wsi.freeze_panes = 'A4'
        wsi.auto_filter.ref = f'A3:E{3 + len(sin_ingreso)}'
    else:
        wsi['A4'].value = '✅ Todos los TOP tienen un TOP de ingreso antes'
    for col_letter, w in zip('ABCDE', [22, 26, 16, 20, 16]):
        wsi.column_dimensions[col_letter].width = w

    # ── Hoja 8: Ingresos fuera de línea base ──────────────────────────────────
    # TOP de ingreso que sí existen, pero no sirven como línea base: más de 30
    # días entre la fecha de ingreso y la entrevista, o fecha de ingreso
    # inválida. Es un caso distinto de "TOP sin ingreso", donde no hay ingreso.
    # Su episodio entero queda fuera de las otras hojas. Ver DECISIONES.md,
    # "Ingreso es el primer TOP de este tratamiento, y la regla de 30 días
    # decide la línea base".
    fuera_lb = fuera_lb or []
    _cols_lb = ['Centro', 'Código del paciente', 'Fecha de entrevista',
                'Fecha de ingreso', 'Días desde el ingreso', 'Motivo',
                'Otros TOP del episodio', 'N.º de registro']
    _ult = _col_letter(len(_cols_lb))
    wlb = wb.create_sheet('Ingresos fuera de línea base')
    wlb.sheet_view.showGridLines = False
    wlb.merge_cells(f'A1:{_ult}1')
    c = wlb['A1']
    _n_lb = len(fuera_lb)
    c.value = (f'INGRESOS FUERA DE LÍNEA BASE  ·  {_n_lb} TOP de ingreso '
               f'{"no entra" if _n_lb == 1 else "no entran"} en la Base Wide')
    c.font = Font(bold=True, size=11, color=C_WHITE, name='Arial')
    c.fill = PatternFill('solid', start_color='C00000' if fuera_lb else '538135')
    c.alignment = Alignment(horizontal='center', vertical='center')
    wlb.row_dimensions[1].height = 24
    wlb.merge_cells(f'A2:{_ult}2')
    c = wlb['A2']
    c.value = ('Estos TOP de ingreso quedaron registrados, pero no sirven como línea base: '
               'pasaron más de 30 días entre la fecha de ingreso y la entrevista, o la fecha '
               'de ingreso no es válida. Tampoco entran los TOP siguientes del mismo episodio. '
               'Si la fecha de ingreso está mal escrita, corríjala y el TOP entrará en la '
               'próxima descarga.')
    c.font = Font(size=9, italic=True, color='444444', name='Arial')
    c.alignment = Alignment(wrap_text=True, vertical='center')
    wlb.row_dimensions[2].height = 48
    if fuera_lb:
        for ci, col in enumerate(_cols_lb, 1):
            c = wlb.cell(3, ci); c.value = col
            c.font = Font(bold=True, size=9, color=C_WHITE, name='Arial')
            c.fill = PatternFill('solid', start_color=C_DARK)
            c.alignment = Alignment(wrap_text=True, vertical='center')
            c.border = bd()
        for ri, fila in enumerate(fuera_lb, 4):
            for ci, col in enumerate(_cols_lb, 1):
                c = wlb.cell(ri, ci); c.value = fila.get(col)
                c.font = Font(size=9, name='Arial')
                c.border = bd()
                if ri % 2 == 0:
                    c.fill = PatternFill('solid', start_color=C_ALT)
        wlb.freeze_panes = 'A4'
        wlb.auto_filter.ref = f'A3:{_ult}{3 + len(fuera_lb)}'
    else:
        wlb['A4'].value = '✅ Todos los TOP de ingreso sirven como línea base'
    for col_letter, w in zip('ABCDEFGH', [18, 24, 16, 16, 12, 52, 12, 14]):
        wlb.column_dimensions[col_letter].width = w

    # ── Guardar a BytesIO ─────────────────────────────────────────────────────
    buf = BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


def _col_letter(n):
    """Convierte número de columna a letra (1→A, 27→AA)"""
    result = ''
    while n:
        n, rem = divmod(n-1, 26)
        result = chr(65+rem) + result
    return result
