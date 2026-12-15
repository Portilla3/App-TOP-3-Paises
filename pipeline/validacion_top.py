"""
pipeline.validacion_top — Criterios de validación compartidos para datos TOP.

Fuente de verdad única para los umbrales que definen un valor "imposible" en
el instrumento TOP. Usado tanto por el pipeline de reportes (wide_top.py,
caract_excel.py) como por el dashboard interactivo (pipeline/panel/*.py),
para que ambos apliquen exactamente el mismo criterio y no diverjan cuando
entre un dato sucio nuevo.

Decisión de arquitectura (2026-07-20): antes de este módulo, cada consumidor
reimplementaba su propio filtro (dias_consumo.py duplicaba el filtro 0-28;
edad.py y salud.py no filtraban nada). Este módulo centraliza esos criterios.

Criterios:
  - Días de consumo semanal:  0-7   (una semana tiene 7 días)
  - Días de consumo mensual:  0-28  (4 semanas)
  - Fecha de nacimiento:      la edad calculada (contra fecha_entrevista, o
                               contra hoy si no hay fecha_entrevista) debe
                               estar entre 10 y 100 años. Criterio dinámico
                               (no un año fijo), igual al que ya usaba
                               wide_top.py antes de este módulo.
  - Escalas de salud/calidad de vida (TOP): 0-20

No confundir con el rango de pandas (años 1677-2262), que es un límite
técnico de la librería, no un criterio clínico; se mantiene como resguardo
adicional dentro de edad_valida() pero no reemplaza el criterio clínico.
"""
import functools
import os
import re
import unicodedata

import pandas as pd

# ── Umbrales centralizados ──────────────────────────────────────────────────
DIAS_SEMANA_MIN, DIAS_SEMANA_MAX = 0, 7
DIAS_MES_MIN, DIAS_MES_MAX = 0, 28

EDAD_MINIMA_ANIOS = 10
EDAD_MAXIMA_ANIOS = 100

ESCALA_SALUD_MIN, ESCALA_SALUD_MAX = 0, 20

_PANDAS_ANIO_MIN, _PANDAS_ANIO_MAX = 1677, 2262


def _norm_str(s):
    """Minúsculas, sin tildes y sin espacios de borde. Base de toda comparación
    de texto libre del sistema."""
    return (unicodedata.normalize('NFD', str(s).lower())
            .encode('ascii', 'ignore').decode().strip())


def dias_validos_semana(serie):
    """
    Recibe una Serie numérica (días de consumo en una semana, columnas *_s1..*_s4)
    y devuelve una Serie del mismo largo donde los valores fuera de 0-7 quedan
    en NaN. No modifica el resto.
    """
    num = pd.to_numeric(serie, errors='coerce')
    return num.where((num >= DIAS_SEMANA_MIN) & (num <= DIAS_SEMANA_MAX))


def dias_validos_mes(serie):
    """
    Recibe una Serie numérica (columnas *_total, escala 0-28) y devuelve una
    Serie donde los valores fuera de 0-28 quedan en NaN.
    """
    num = pd.to_numeric(serie, errors='coerce')
    return num.where((num >= DIAS_MES_MIN) & (num <= DIAS_MES_MAX))


def fecha_nacimiento_valida(serie_fecha_nacimiento, serie_fecha_referencia=None):
    """
    Recibe una Serie de fecha_nacimiento (y opcionalmente una Serie de
    fecha_entrevista para calcular la edad contra esa fecha en vez de hoy) y
    devuelve una Serie de fechas donde los valores imposibles quedan en NaT.

    Imposible = la edad calculada es menor a EDAD_MINIMA_ANIOS o mayor a
    EDAD_MAXIMA_ANIOS, o la fecha cae fuera del rango técnico que pandas
    puede representar (1677-2262).
    """
    fn = pd.to_datetime(serie_fecha_nacimiento, errors='coerce')

    if serie_fecha_referencia is not None:
        ref = pd.to_datetime(serie_fecha_referencia, errors='coerce')
        ref = ref.fillna(pd.Timestamp.now())
    else:
        ref = pd.Timestamp.now()

    edad_anios = (ref - fn).dt.days / 365.25

    invalida = (
        fn.isna()
        | (edad_anios < EDAD_MINIMA_ANIOS)
        | (edad_anios > EDAD_MAXIMA_ANIOS)
        | (fn.dt.year < _PANDAS_ANIO_MIN)
        | (fn.dt.year > _PANDAS_ANIO_MAX)
    )
    return fn.where(~invalida)


def edad_valida(serie_fecha_nacimiento, serie_fecha_referencia=None):
    """
    Igual que fecha_nacimiento_valida(), pero devuelve directamente la edad en
    años (float), con NaN donde la fecha de nacimiento es inválida. Pensado
    para pipeline/panel/edad.py, que necesita la edad, no la fecha.
    """
    fn_valida = fecha_nacimiento_valida(serie_fecha_nacimiento, serie_fecha_referencia)

    if serie_fecha_referencia is not None:
        ref = pd.to_datetime(serie_fecha_referencia, errors='coerce')
        ref = ref.fillna(pd.Timestamp.now())
    else:
        ref = pd.Timestamp.now()

    return (ref - fn_valida).dt.days / 365.25


def escala_salud_valida(serie):
    """
    Recibe una Serie numérica (salud_psicologica, salud_fisica, calidad_vida,
    escala 0-20 en el instrumento TOP) y devuelve una Serie donde los valores
    fuera de 0-20 quedan en NaN.
    """
    num = pd.to_numeric(serie, errors='coerce')
    return num.where((num >= ESCALA_SALUD_MIN) & (num <= ESCALA_SALUD_MAX))


# ── Sexo ────────────────────────────────────────────────────────────────────
# Convención regional única desde 2026-08-28: H = Hombre, M = Mujer, O = Otro.
#
# Antes de esta fecha convivían dos convenciones en la misma columna. Perú
# escribía M=Masculino y F=Femenino desde sus formularios, mientras Ecuador,
# El Salvador y México escribían H=Hombre y M=Mujer. Los módulos de reportes
# leían H/M y los del panel leían M/F, de modo que ningún país quedaba bien
# contado en ambos lados: el panel mostraba cero mujeres en Ecuador, El
# Salvador y México, y los informes de Perú reportaban 85% de mujeres.
#
# La base de Perú fue homologada a H/M/O y todos los formularios escriben esa
# convención. Esta función es la única fuente de verdad para leer el campo, y
# sigue aceptando 'F' y las variantes en texto por si entra un dato histórico.

_SEXO_HOMBRE = ('hombre', 'masculino', 'masc', 'male', 'varon', 'varón')
_SEXO_MUJER  = ('mujer', 'femenino', 'fem', 'female')
_SEXO_OTRO   = ('otro', 'otra', 'no binario', 'no binarie', 'nb', 'intersex')


def normalizar_sexo_valor(v):
    """
    Normaliza un valor del campo sexo a 'H', 'M', 'O' o None.

    None se reserva para el dato ausente, para que los módulos puedan
    excluirlo del N válido. Un texto libre que no corresponda a ninguna
    categoría conocida (por ejemplo 'ASEXUAL') se clasifica como 'O'.
    """
    if v is None:
        return None
    try:
        if pd.isna(v):
            return None
    except (TypeError, ValueError):
        pass

    s = str(v).strip().lower()
    if not s:
        return None

    if s == 'h' or s.startswith(_SEXO_HOMBRE):
        return 'H'
    if s in ('m', 'f') or s.startswith(_SEXO_MUJER):
        return 'M'
    if s == 'o' or s.startswith(_SEXO_OTRO):
        return 'O'
    return 'O'


def normalizar_sexo(serie):
    """
    Versión vectorizada de normalizar_sexo_valor() para una Serie de pandas.
    Devuelve una Serie con valores 'H', 'M', 'O' o None.
    """
    return pd.Series(serie).apply(normalizar_sexo_valor)


# ── Flags booleanos ─────────────────────────────────────────────────────────
# Los formularios escriben las casillas "no aplica" (trabajo_na, educacion_na)
# como booleanos de JavaScript, pero llegan al Base Wide en formatos distintos
# según la etapa: en el TOP de ingreso como True/False y en el de seguimiento
# como 1.0/0.0. Un criterio que reconozca solo uno de los dos deja pasar
# registros que debía excluir, sin avisar.
_FLAG_ACTIVO = {'true', 't', 'si', 'sí', 'yes', 'y', 'x', '1', '1.0'}


def es_flag_activo(serie):
    """
    Recibe una Serie con un flag booleano tal como llega del Base Wide y
    devuelve una Serie de booleanos donde True significa que el flag está
    marcado. Reconoce True/False, 1.0/0.0, 1/0 y las variantes de texto.
    Los vacíos cuentan como no marcado.
    """
    return (pd.Series(serie).astype(str).str.strip().str.lower()
            .isin(_FLAG_ACTIVO))


# ── Sustancia principal ─────────────────────────────────────────────────────
# Cada país tiene su propia lista cerrada de sustancia principal en el
# formulario, y esa lista coincide con las columnas de días que ese país mide.
# La regla, decidida el 2026-09-02: una sustancia declarada que no está en la
# lista de su país va a 'Otra sustancia', que tiene su propia columna de días
# (otra_sust_total) y su propio campo de texto (otra_sust_nombre).
#
# Antes de esto el clasificador estaba copiado en diez módulos, con tres
# vocabularios distintos ('Marihuana' contra 'Cannabis/Marihuana', 'Crack'
# contra 'Crack/Cristal'), y el mapeo del panel esperaba nombres que el
# clasificador nunca devolvía. Eso dejaba fuera al 12 % de los pacientes.

OTRA_SUSTANCIA = 'Otra sustancia'

# Categoría canónica → columna de días en Supabase
SUSTANCIA_A_COLUMNA = {
    'Alcohol':          'alcohol_total',
    'Marihuana':        'marihuana_total',
    'Pasta Base':       'pastabase_total',
    'Cocaína':          'cocaina_total',
    'Crack':            'crack_total',
    'Metanfetamina':    'metanfetamina_total',
    'Heroína':          'heroina_total',
    'Sedantes':         'sedantes_total',
    OTRA_SUSTANCIA:     'otra_sust_total',
}

# Categorías que ofrece el formulario de cada país, en orden de presentación.
# Es la taxonomía madre: define qué barras aparecen en los gráficos de ese país.
CATEGORIAS_POR_PAIS = {
    'Perú':                 ['Alcohol', 'Marihuana', 'Pasta Base', 'Cocaína', 'Sedantes', OTRA_SUSTANCIA],
    'Ecuador':              ['Alcohol', 'Marihuana', 'Pasta Base', 'Cocaína', 'Sedantes', 'Heroína', OTRA_SUSTANCIA],
    'El Salvador':          ['Alcohol', 'Marihuana', 'Crack', 'Cocaína', 'Sedantes', OTRA_SUSTANCIA],
    'México':               ['Alcohol', 'Marihuana', 'Metanfetamina', 'Cocaína', 'Sedantes', OTRA_SUSTANCIA],
    'México CIJ':           ['Alcohol', 'Marihuana', 'Metanfetamina', 'Cocaína', 'Sedantes', OTRA_SUSTANCIA],
    'México Monte Fénix':   ['Alcohol', 'Marihuana', 'Metanfetamina', 'Cocaína', 'Sedantes', OTRA_SUSTANCIA],
    'México Mahanaim':      ['Alcohol', 'Marihuana', 'Metanfetamina', 'Cocaína', 'Sedantes', OTRA_SUSTANCIA],
    # Bolivia usa el formulario de Perú con otros rótulos: mismas sustancias.
    'Bolivia':              ['Alcohol', 'Marihuana', 'Pasta Base', 'Cocaína', 'Sedantes', OTRA_SUSTANCIA],
    # Honduras (TOP v2, nov-2026): crack y metanfetamina; los sedantes van en
    # "Otra sustancia problema".
    'Honduras':             ['Alcohol', 'Marihuana', 'Crack', 'Cocaína', 'Metanfetamina', OTRA_SUSTANCIA],
    # República Dominicana (TOP v2, nov-2026): el mismo formulario de Honduras.
    'República Dominicana': ['Alcohol', 'Marihuana', 'Crack', 'Cocaína', 'Metanfetamina', OTRA_SUSTANCIA],
}

# Etiqueta visible por país. México presenta cocaína y crack como una sola
# opción en su formulario, así que sus días van todos a cocaina_total.
ETIQUETAS_POR_PAIS = {
    'México':               {'Cocaína': 'Cocaína/crack', 'Metanfetamina': 'Metanfetamina (cristal)'},
    'México CIJ':           {'Cocaína': 'Cocaína/crack', 'Metanfetamina': 'Metanfetamina (cristal)'},
    'México Monte Fénix':   {'Cocaína': 'Cocaína/crack', 'Metanfetamina': 'Metanfetamina (cristal)'},
    'México Mahanaim':      {'Cocaína': 'Cocaína/crack', 'Metanfetamina': 'Metanfetamina (cristal)'},
    'Ecuador':              {'Pasta Base': 'Pasta Base/basuco'},
    'Honduras':             {'Metanfetamina': 'Metanfetamina (cristal)'},
    'República Dominicana': {'Metanfetamina': 'Metanfetamina (cristal)'},
}

# Sinónimos y erratas del histórico, de cuando el campo era texto libre.
# El orden importa: 'pasta base' antes que 'base', 'crack' antes que 'cocaina'.
_SINONIMOS = [
    (['pasta base', 'pasta basica', 'pastabase', 'papelillo', 'pbc', 'basuco', 'bazuco'], 'Pasta Base'),
    (['metanfet', 'anfetam', 'cristal', 'crystal'],                                       'Metanfetamina'),
    (['crack', 'piedra', 'paco'],                                                         'Crack'),
    (['heroina', 'heroína', 'heroin'],                                                    'Heroína'),
    (['alcohol', 'alchol', 'cerveza', 'licor', 'aguard', 'beer', 'wine', 'ron'],           'Alcohol'),
    (['marihu', 'marhuana', 'cannabis', 'cannbis', 'marij', 'weed', 'crispy'],             'Marihuana'),
    (['cocain', 'cocai', 'perico', 'coke'],                                               'Cocaína'),
    (['sedant', 'benzod', 'tranqui', 'clonaz', 'diazep', 'rivotril'],                      'Sedantes'),
]

# Respuestas que no nombran una sustancia: se descartan, no van a 'Otra'.
# 'minguna' es la errata habitual de 'ninguna' en los registros del pilotaje.
_SIN_SUSTANCIA = ['ninguno', 'ninguna', 'minguna', 'niega', 'no aplica',
                  'no consume', 'nada', 'ludopatia', 'juego', 'apuesta',
                  'gaming', 'azar']

# Respuestas de una o dos letras que significan "no", y marcadores de vacío.
# Van por coincidencia exacta: como subcadena, 'n' o 'no' aparecerían dentro de
# casi cualquier nombre de sustancia.
_VACIO_EXACTO = {'n', 's', 'no', 'na', 'nan', 'ninguna.', '-', '--', '0', 'x', 'sd'}


def _limpiar_declaracion(texto):
    """Deja la primera sustancia declarada, sin paréntesis ni conectores."""
    raw = str(texto).strip()
    if raw in ('0', ''):
        return None
    raw = re.split(r'[\r\n]', raw)[0].strip()
    raw = re.sub(r'\(.*?\)', '', raw).strip()
    raw = re.sub(r'^(las dos|ambas|los dos|ambos)[,\s]+', '', raw, flags=re.IGNORECASE).strip()
    return re.split(r'\s+y\s+|[/,+]', raw, maxsplit=1)[0].strip()


def clasificar_sustancia(texto, pais=None):
    """
    Devuelve la categoría canónica de una sustancia principal declarada.

    Si `pais` viene dado, cualquier sustancia que no esté en la lista de ese
    país cae en 'Otra sustancia'. Sin `pais`, devuelve la categoría canónica
    sin filtrar, para usos que no dependen del formulario.

    Devuelve None cuando no hay declaración o cuando lo declarado no es una
    sustancia (ninguna, ludopatía). Esos casos son ausencia de dato y quedan
    fuera del denominador.
    """
    if texto is None or (isinstance(texto, float) and pd.isna(texto)):
        return None
    primera = _limpiar_declaracion(texto)
    if not primera:
        return None
    n = _norm_str(primera)
    if n in _VACIO_EXACTO or any(x in n for x in _SIN_SUSTANCIA):
        return None

    cat = next((c for claves, c in _SINONIMOS if any(k in n for k in claves)), OTRA_SUSTANCIA)

    if pais is not None:
        permitidas = CATEGORIAS_POR_PAIS.get(pais)
        if permitidas is not None and cat not in permitidas:
            return OTRA_SUSTANCIA
    return cat


def categorias_pais(pais):
    """Categorías que se dibujan para ese país, siempre todas y en orden fijo."""
    return list(CATEGORIAS_POR_PAIS.get(pais, list(SUSTANCIA_A_COLUMNA.keys())))


def etiqueta_sustancia(categoria, pais=None):
    """Nombre visible de la categoría en los gráficos de ese país."""
    return ETIQUETAS_POR_PAIS.get(pais, {}).get(categoria, categoria)


# Sustancias que delatan el país, solo cuando la combinación es exclusiva de un
# formulario. Se evalúan en orden; si ninguna calza, el país queda desconocido
# (None), que es lo seguro: se muestran todas las categorías en vez de recortar.
#
# La pasta base sola ya no delata a nadie (2026-11-24): Perú y Bolivia tienen el
# mismo formulario de sustancias. Desde Honduras (2026-12-08) tampoco el crack
# solo (El Salvador y Honduras) ni la metanfetamina sola (México y Honduras).
# Desde República Dominicana (2026-12-15) tampoco crack con metanfetamina: su
# formulario es el de Honduras. Ahí el país sale de los códigos de centro.
# Ver DECISIONES.md, "La pasta base sola no dice el país".
_HUELLA_PAIS = [
    (('heroina',),               'Ecuador'),
]
_SUSTANCIAS_HUELLA = ('heroina',)

# Formulario TOP de cada país. Sus listas de códigos de centro dicen de qué país
# es un registro cuando falta la columna de país. La prueba
# tests/test_bolivia.py exige que coincida con pipeline/panel/correccion.py.
FORMULARIO_POR_PAIS = {
    'Perú':               'index.html',
    'Ecuador':            'index_ecuador.html',
    'El Salvador':        'index_elsalvador.html',
    'México':             'index_mexico.html',
    'México CIJ':         'index_mexicocij.html',
    'México Monte Fénix': 'index_montefenix.html',
    'México Mahanaim':    'index_mahanaim.html',
    'Bolivia':            'index_bolivia.html',
    'Honduras':           'index_honduras.html',
    'República Dominicana': 'index_republicadominicana.html',
}
_RAIZ_REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# Nombres que lleva la columna del código de centro: `centro` en Supabase,
# 'Código del centro de tratamiento' después del RENAME_MAP de la app, y con
# sufijo _TOP1, _TOP2... en el Base Wide.
_COLUMNAS_CENTRO = {'centro', 'codigo del centro de tratamiento', 'codigo del centro',
                    'codigo centro'}


@functools.lru_cache(maxsize=None)
def centros_por_pais(raiz=_RAIZ_REPO):
    """{país: conjunto de códigos de centro} leído de la lista de cada formulario."""
    resultado = {}
    for pais, archivo in FORMULARIO_POR_PAIS.items():
        try:
            with open(os.path.join(raiz, archivo), encoding='utf-8') as fh:
                html = fh.read()
        except OSError:
            continue
        bloque = re.search(r'<select[^>]*\bid="centro"[^>]*>(.*?)</select>', html, re.S)
        if not bloque:
            continue
        codigos = set()
        for valor, texto in re.findall(r'<option(?:\s+value="([^"]*)")?[^>]*>(.*?)</option>',
                                        bloque.group(1), re.S):
            c = (valor if valor is not None and valor != '' else texto).strip().upper()
            if c and not c.startswith('—'):
                codigos.add(c)
        resultado[pais] = frozenset(codigos)
    return resultado


def _pais_por_centro(df):
    """País al que pertenece la mayoría de los códigos de centro, o None."""
    cols = [c for c in df.columns
            if re.sub(r'_top\d+$', '', _norm_str(c)) in _COLUMNAS_CENTRO]
    if not cols:
        return None
    codigos = pd.concat([df[c] for c in cols]).dropna().astype(str).str.strip().str.upper()
    codigos = codigos[codigos != '']
    if codigos.empty:
        return None
    conteo = {p: int(codigos.isin(cs).sum()) for p, cs in centros_por_pais().items()}
    conteo = {p: n for p, n in conteo.items() if n > 0}
    if not conteo:
        return None
    maximo = max(conteo.values())
    ganadores = [p for p, n in conteo.items() if n == maximo]
    return ganadores[0] if len(ganadores) == 1 else None


def detectar_pais(df):
    """
    Devuelve el país de un conjunto de registros.

    Primero busca una columna de país, que existe tanto en la tabla de Supabase
    (`pais`) como en el Base Wide (`pais_TOP1`). Si no la encuentra, mira los
    códigos de centro contra la lista de cada formulario. Solo al final recurre
    a deducirlo por las columnas de días que traen datos, porque el Wide genera
    columnas para todas las sustancias del sistema estén llenas o no, y la sola
    presencia de `heroina_total` no dice nada. La pasta base sola no basta: es
    de Perú y de Bolivia. Tampoco el crack solo (El Salvador y Honduras) ni la
    metanfetamina sola (México y Honduras), ni las dos juntas (Honduras y
    República Dominicana).

    Devuelve None si no logra determinarlo, y en ese caso quien llame debe
    permitir todas las categorías en vez de filtrar de más.
    """
    for col in df.columns:
        if _norm_str(col).split('_')[0] in ('pais', 'country'):
            vals = df[col].dropna().astype(str).str.strip()
            if not vals.empty:
                return vals.mode().iloc[0]

    por_centro = _pais_por_centro(df)
    if por_centro:
        return por_centro

    presentes = set()
    for col in df.columns:
        n = _norm_str(col)
        for huella in _SUSTANCIAS_HUELLA:
            if huella in n and df[col].notna().any():
                presentes.add(huella)
    return next((p for requeridas, p in _HUELLA_PAIS
                 if all(r in presentes for r in requeridas)), None)


# ── Episodios de tratamiento ────────────────────────────────────────────────
# La unidad de análisis es el episodio, no la persona: quien ingresa dos veces
# al mismo centro, o a dos centros distintos, cuenta dos veces. Decidido el
# 2026-09-02, con el criterio del NDTMS británico de donde viene el instrumento.
#
# Un TOP con etapa de ingreso abre un episodio. Los TOP siguientes del mismo
# paciente en el mismo centro pertenecen a ese episodio hasta que aparezca otro
# ingreso. Los TOP anteriores a cualquier ingreso no pertenecen a ninguno: son
# de pacientes que ya estaban en tratamiento cuando el centro adoptó el TOP, y
# no describen cómo llegó esa persona.

ETAPA_INGRESO = 'ingreso'


# Texto que se muestra para cada etapa, según la versión 2 del TOP en papel
# (DECISIONES.md, "TOP versión 2"). Solo cambia el rótulo: el valor guardado en
# la base es el mismo de antes.
ETIQUETA_ETAPA = {
    'ingreso':        'Ingreso (inicio del tratamiento)',
    'en_tratamiento': 'Revisión durante el tratamiento',
    'egreso':         'Egreso (alta o término)',
    'seguimiento':    'Después del egreso',
}


def etiqueta_etapa(valor):
    """El texto de la versión 2 para un valor de etapa; si no lo conoce, el valor legible."""
    if valor is None or (not isinstance(valor, str) and pd.isna(valor)) or not str(valor).strip():
        return '(sin etapa)'
    clave = _norm_str(valor).strip().replace(' ', '_')
    if clave in ETIQUETA_ETAPA:
        return ETIQUETA_ETAPA[clave]
    return str(valor).strip().replace('_', ' ').capitalize()


def es_etapa_ingreso(valor):
    """Reconoce la etapa de ingreso tolerando mayúsculas, tildes y espacios."""
    return _norm_str(valor) == ETAPA_INGRESO


def construir_episodios(df, col_codigo='codigo_paciente', col_centro='centro',
                        col_fecha='fecha_entrevista', col_etapa='etapa'):
    """
    Agrega la columna `_episodio` al DataFrame.

    El identificador de un episodio es `código|centro|fecha del TOP de ingreso`.
    Los registros que no pertenecen a ningún episodio quedan en None y deben
    excluirse de la caracterización y del análisis de cambio.

    No modifica el DataFrame recibido.
    """
    d = df.copy()
    d['_fecha_ord'] = pd.to_datetime(d[col_fecha], errors='coerce')
    d = d.sort_values([col_codigo, col_centro, '_fecha_ord'], na_position='last')

    episodios = []
    actual = None
    clave_previa = None
    for _, fila in d.iterrows():
        clave = (fila[col_codigo], fila[col_centro])
        if clave != clave_previa:
            actual = None
            clave_previa = clave
        if es_etapa_ingreso(fila[col_etapa]):
            fecha = fila['_fecha_ord']
            marca = fecha.strftime('%Y-%m-%d') if pd.notna(fecha) else 'sin-fecha'
            actual = f'{fila[col_codigo]}|{fila[col_centro]}|{marca}'
        episodios.append(actual)

    d['_episodio'] = episodios
    return d.drop(columns='_fecha_ord').reindex(df.index)


def lineas_base(df, col_codigo='codigo_paciente', col_centro='centro',
                col_fecha='fecha_entrevista', col_etapa='etapa', regla_30_dias=True):
    """
    Devuelve una fila por episodio: el TOP de ingreso que lo abre.

    Con `regla_30_dias=False` devuelve todos los ingresos registrados, también
    los tardíos y los de fecha de ingreso inválida. Es lo que cuentan las
    tarjetas de actividad de carga ("Pacientes ingresados", "Ingresos del mes"),
    que miden lo que el centro cargó y no la línea base. Los gráficos del perfil
    al ingreso usan siempre la regla. Ver DECISIONES.md, 2026-12-10.

    Es la población de la caracterización. Reemplaza al filtro
    `etapa == 'ingreso'`, que contaba dos veces los ingresos duplicados y no
    distinguía episodios del mismo paciente en centros distintos.
    """
    faltan = {col_codigo, col_centro, col_etapa} - set(df.columns)
    if faltan:
        return df.iloc[0:0]
    d = construir_episodios(df, col_codigo, col_centro, col_fecha, col_etapa)
    d = d[d['_episodio'].notna() & d[col_etapa].apply(es_etapa_ingreso)]
    # Si el TOP de ingreso se cargó dos veces, vale la última carga: suele ser
    # la corrección que hizo el centro.
    d = quedarse_con_ultima_version(d, ['_episodio'])
    if not regla_30_dias:
        return d
    # Regla de 30 días (TOP versión 2): el ingreso tardío no es línea base.
    motivos = motivos_fuera_linea_base(d, col_fecha)
    return d[motivos.isna()]


# ── Regla de 30 días (TOP versión 2) ────────────────────────────────────────
# DECISIONES.md, "Ingreso es el primer TOP de este tratamiento, y la regla de
# 30 días decide la línea base". Un TOP de ingreso con más de 30 días entre la
# fecha de ingreso y la entrevista no sirve como línea base; con exactamente 30
# sí. Sin fecha de ingreso (TOP anteriores al 2026-11-18) la regla no se puede
# aplicar y el TOP entra como antes. Una fecha ilegible o posterior a la
# entrevista queda fuera con su propio motivo. El TOP sigue abriendo su
# episodio, así que el TOP siguiente no pasa a ser línea base.

DIAS_MAX_LINEA_BASE = 30
MOTIVO_FECHA_INVALIDA = 'Fecha de ingreso inválida'


def columna_fecha_ingreso(columnas):
    """La columna de fecha de ingreso, con su nombre de Supabase o el de RENAME_MAP."""
    return next((c for c in columnas
                 if _norm_str(c).strip() in ('fecha_ingreso', 'fecha de ingreso')), None)


def _vacio(v):
    return v is None or (not isinstance(v, str) and pd.isna(v)) or not str(v).strip()


def dias_desde_ingreso(fecha_ingreso, fecha_entrevista):
    """Días entre ingreso y entrevista, o None si alguna falta o no se entiende."""
    if _vacio(fecha_ingreso) or _vacio(fecha_entrevista):
        return None
    fi = pd.to_datetime(fecha_ingreso, errors='coerce')
    fe = pd.to_datetime(fecha_entrevista, errors='coerce')
    if pd.isna(fi) or pd.isna(fe):
        return None
    return int((fe.normalize() - fi.normalize()).days)


def motivo_fuera_linea_base(fecha_ingreso, fecha_entrevista):
    """
    Por qué un TOP de ingreso no sirve como línea base, o None si sirve.

    Sin fecha de ingreso, o sin fecha de entrevista contra la cual medir, la
    regla no se aplica y el TOP sirve.
    """
    if _vacio(fecha_ingreso) or _vacio(fecha_entrevista):
        return None
    if pd.isna(pd.to_datetime(fecha_entrevista, errors='coerce')):
        return None
    dias = dias_desde_ingreso(fecha_ingreso, fecha_entrevista)
    if dias is None or dias < 0:
        return MOTIVO_FECHA_INVALIDA
    if dias > DIAS_MAX_LINEA_BASE:
        return (f'Más de {DIAS_MAX_LINEA_BASE} días entre el ingreso y la '
                f'entrevista ({dias} días)')
    return None


def motivos_fuera_linea_base(df, col_fecha='fecha_entrevista'):
    """Serie con el motivo de exclusión de cada fila (None si sirve)."""
    col_fing = columna_fecha_ingreso(df.columns)
    if col_fing is None or col_fecha not in df.columns or df.empty:
        return pd.Series([None] * len(df), index=df.index, dtype=object)
    return pd.Series([motivo_fuera_linea_base(fi, fe)
                      for fi, fe in zip(df[col_fing], df[col_fecha])],
                     index=df.index, dtype=object)


def _fecha_legible(v):
    """dd-mm-aaaa si se entiende; si no, el texto tal como se cargó."""
    f = pd.to_datetime(v, errors='coerce') if not _vacio(v) else pd.NaT
    return f.strftime('%d-%m-%Y') if pd.notna(f) else ('' if _vacio(v) else str(v).strip())


def ingresos_fuera_de_linea_base(df, col_codigo='codigo_paciente', col_centro='centro',
                                 col_fecha='fecha_entrevista', col_etapa='etapa'):
    """
    Los TOP de ingreso que no sirven como línea base, con su motivo. Una fila
    por episodio, ordenadas por centro y fecha. La usan el panel y la hoja
    "Ingresos fuera de línea base" de la Base Wide.
    """
    columnas = ['Centro', 'Código del paciente', 'Fecha de entrevista',
                'Fecha de ingreso', 'Días desde el ingreso', 'Motivo',
                'Otros TOP del episodio', 'N.º de registro']
    faltan = {col_codigo, col_centro, col_etapa, col_fecha} - set(df.columns)
    col_fing = columna_fecha_ingreso(df.columns)
    if faltan or col_fing is None or df.empty:
        return pd.DataFrame(columns=columnas)
    todos = construir_episodios(df, col_codigo, col_centro, col_fecha, col_etapa)
    es_ing = todos[col_etapa].apply(es_etapa_ingreso)
    otros = todos[todos['_episodio'].notna() & ~es_ing].groupby('_episodio').size()
    d = todos[todos['_episodio'].notna() & es_ing]
    d = quedarse_con_ultima_version(d, ['_episodio'])
    d = d.assign(_motivo=motivos_fuera_linea_base(d, col_fecha))
    d = d[d['_motivo'].notna()]
    col_id = next((c for c in d.columns if _norm_str(c) == 'id'), None)
    filas = []
    for _, r in d.iterrows():
        fe = pd.to_datetime(r[col_fecha], errors='coerce')
        filas.append({
            'Centro': str(r[col_centro]).strip(),
            'Código del paciente': r[col_codigo],
            'Fecha de entrevista': fe.strftime('%d-%m-%Y') if pd.notna(fe) else 'sin fecha',
            'Fecha de ingreso': _fecha_legible(r[col_fing]),
            'Días desde el ingreso': dias_desde_ingreso(r[col_fing], r[col_fecha]),
            'Motivo': r['_motivo'],
            # Los TOP que siguen al ingreso tampoco entran: sin línea base no
            # hay con qué compararlos.
            'Otros TOP del episodio': int(otros.get(r['_episodio'], 0)),
            'N.º de registro': (int(r[col_id]) if col_id and pd.notna(r[col_id]) else None),
            '_orden': fe if pd.notna(fe) else pd.Timestamp.max,
        })
    filas.sort(key=lambda f: (f['Centro'], f['_orden'], str(f['Código del paciente'])))
    for f in filas:
        del f['_orden']
    return pd.DataFrame(filas, columns=columnas)


# Palabras que identifican la columna de días de cada categoría, sirvan los
# nombres cortos de Supabase (`alcohol_total`) o los largos del Base Wide
# (`Alcohol Total (0-28)_TOP1`).
_PALABRA_DE_SUSTANCIA = {
    'Alcohol':       'alcohol',
    'Marihuana':     'marihuana',
    'Pasta Base':    'pasta',
    'Cocaína':       'cocaina',
    'Crack':         'crack',
    'Metanfetamina': 'metanfetamina',
    'Heroína':       'heroina',
    'Sedantes':      'sedantes',
    OTRA_SUSTANCIA:  'otra_sust',
}


def columna_de_sustancia(categoria, columnas, sufijo='_TOP1'):
    """
    Encuentra la columna de días totales de una categoría entre las columnas
    dadas. Devuelve None si esa sustancia no se mide en ese formulario, que es
    lo que ocurre con crack en Perú o heroína en México.
    """
    palabra = _PALABRA_DE_SUSTANCIA.get(categoria)
    if palabra is None:
        return None
    candidatas = [c for c in columnas if palabra in _norm_str(c)]
    if not candidatas:
        return None
    totales = [c for c in candidatas if 'total' in _norm_str(c)]
    if not totales:
        return None
    conservan_sufijo = [c for c in totales if _norm_str(c).endswith(_norm_str(sufijo))]
    return (conservan_sufijo or totales)[0]


# ── Rangos etarios ──────────────────────────────────────────────────────────
# El panel clasificaba con `int(edad) < 18` y los cuatro módulos de reporte con
# `pd.cut(bins=[0,17,30,...])`. Como la edad es un float, alguien de 17 años y
# medio caía en "Menos de 18" en el panel y en "18 a 30" en los informes, y el
# mismo país mostraba un conteo distinto en cada salida.

RANGOS_ETARIOS = ['Menos de 18', '18 a 30', '31 a 40', '41 a 50', '51 a 60', '61 o más']

_CORTES_ETARIOS = [(18, 'Menos de 18'), (31, '18 a 30'), (41, '31 a 40'),
                   (51, '41 a 50'), (61, '51 a 60')]


def rango_etario(edad, sufijo=''):
    """
    Devuelve el rango etario de una edad, o None si no es válida.

    Los años se cuentan cumplidos: quien tiene 17 años y medio está en "Menos de
    18", no en "18 a 30". `sufijo` permite ' años' para las tablas que lo usan.
    """
    if edad is None or pd.isna(edad):
        return None
    try:
        anios = int(float(edad))
    except (TypeError, ValueError):
        return None
    etiqueta = next((r for tope, r in _CORTES_ETARIOS if anios < tope), '61 o más')
    return etiqueta + sufijo


def rangos_etarios(serie, sufijo=''):
    """Versión vectorizada de rango_etario() para una Serie."""
    return pd.Series(serie).apply(lambda v: rango_etario(v, sufijo))


# ── Duplicados: se conserva la versión más reciente ─────────────────────────
# Al 2026-10-25 había 45 grupos de registros con el mismo centro, paciente,
# etapa y fecha. Casi ninguno era un doble clic: eran TOP vueltos a cargar
# semanas después, para corregirlos o porque ya habían entrado por la migración
# del piloto. Hasta esa fecha el sistema conservaba la primera copia, así que la
# corrección del centro se descartaba y los informes mostraban la versión vieja.

def quedarse_con_ultima_version(df, clave):
    """
    Elimina los duplicados según `clave` conservando la copia cargada más
    recientemente: la de `created_at` mayor y, como desempate, la de `id` mayor.

    Si el DataFrame no trae ni `created_at` ni `id` no hay forma de saber cuál
    es la más reciente, y se conserva la primera, como antes.

    Devuelve las filas en el mismo orden en que venían.
    """
    if df.empty:
        return df.copy()
    tiene_carga = 'created_at' in df.columns or 'id' in df.columns
    if not tiene_carga:
        return df.drop_duplicates(subset=clave, keep='first')

    d = df.copy()
    d['_pos_original'] = range(len(d))
    if 'created_at' in d.columns:
        d['_carga_ts'] = pd.to_datetime(d['created_at'], errors='coerce', utc=True)
    else:
        d['_carga_ts'] = pd.NaT
    d['_carga_id'] = pd.to_numeric(d['id'], errors='coerce') if 'id' in d.columns else float('nan')

    d = d.sort_values(['_carga_ts', '_carga_id', '_pos_original'],
                      na_position='first', kind='mergesort')
    d = d.drop_duplicates(subset=clave, keep='last')
    d = d.sort_values('_pos_original', kind='mergesort')
    return d.drop(columns=['_pos_original', '_carga_ts', '_carga_id'])
