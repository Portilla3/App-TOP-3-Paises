"""
Selector de centros con nombre en los formularios TOP.

DECISIONES.md, "El selector de centros guarda solo el código". Desde el
2026-12-08, Ecuador, México CIJ, México IMSS-Bienestar y El Salvador muestran
"CÓDIGO · Nombre" y dejan buscar por código o por nombre. A la base sigue
llegando solo el código, en el mismo campo `centro`, y solo se puede elegir un
centro de la lista.

Estas pruebas leen el HTML: no hay un navegador en las pruebas automáticas. El
comportamiento en pantalla se revisa a mano (ver CHANGELOG.md, 2026-12-08).
"""
import html as H
import os, re, sys
import pytest

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from pipeline.validacion_top import FORMULARIO_POR_PAIS, centros_por_pais  # noqa: E402

SEP = ' · '
CON_NOMBRE = ['index_ecuador.html', 'index_mexicocij.html', 'index_mexico.html',
              'index_elsalvador.html', 'index_honduras.html', 'index_bolivia.html',
              'index_republicadominicana.html', 'index.html']
TODOS = list(FORMULARIO_POR_PAIS.values())

# DFIMB002826 (Valle Madero) estaba marcado "No" en la planilla, pero IMSS
# confirmó el 2026-12-08 que sigue participando. Quedan 12 y se retiran 21.
IMSS_QUEDAN = ['MCIMB011571', 'DFIMB002843', 'DFIMB002826', 'DFIMB002831', 'DFIMB003012', 'DFIMB002966',
               'DFIMB002995', 'DFIMB002802', 'SPIMB000976', 'VZIMB008963', 'SLIMB000615',
               'CMIMB000470']
IMSS_RETIRADOS = ['DFIMB002855', 'DFIMB002085', 'DFIMB002756', 'DFIMB002942',
                  'DFIMB002860', 'DFIM003000', 'DFIMB002732', 'DFIMB001851', 'DFIMB002785',
                  'DFIMB002930', 'DFIMB002872', 'DFIMB002896', 'DFIBM002971', 'DFIMB003024',
                  'DFIMB002901', 'DFIMB002913', 'DFIMB002814', 'TSIMB002532', 'VZIMB002354',
                  'MCIMB002570', 'SRIMB000931']
SALVADOR = ['CJR', 'CMM', 'SCE', 'SJA', 'SVG', 'YMA', 'CSP', 'NWH', 'ALA', 'FRI', 'NER']


def _leer(nombre):
    with open(os.path.join(RAIZ, nombre), encoding='utf-8') as f:
        return f.read()


def _opciones(nombre):
    """[(value o None, texto)] de la lista de centros, sin el "Seleccione"."""
    m = re.search(r'<select[^>]*\bid="centro"[^>]*>(.*?)</select>', _leer(nombre), re.S)
    assert m, f'{nombre} no tiene la lista de centros'
    salida = []
    for attr, valor, texto in re.findall(r'<option(\s+value="([^"]*)")?[^>]*>(.*?)</option>',
                                         m.group(1), re.S):
        texto = H.unescape(texto).strip()
        if attr and valor == '':
            continue
        salida.append((valor if attr else None, texto))
    return salida


def _codigo_y_nombre(valor, texto):
    codigo = valor if valor is not None else texto.split(SEP)[0].strip()
    nombre = texto[len(codigo) + len(SEP):] if texto.startswith(codigo + SEP) else ''
    return codigo, nombre


# ── Lo guardado es el código ────────────────────────────────────────────────

@pytest.mark.parametrize('nombre', CON_NOMBRE)
def test_cada_opcion_lleva_el_codigo_en_value_y_el_nombre_solo_en_el_texto(nombre):
    for valor, texto in _opciones(nombre):
        assert valor, f'{nombre}: "{texto}" no tiene value; enviaría el texto completo'
        assert re.fullmatch(r'[A-Z0-9]+', valor), f'{nombre}: value raro {valor!r}'
        assert texto == valor or texto.startswith(valor + SEP), \
            f'{nombre}: el texto "{texto}" no es "CÓDIGO" ni "CÓDIGO · Nombre"'


@pytest.mark.parametrize('nombre', CON_NOMBRE)
def test_a_la_base_va_el_value_del_select_y_no_el_buscador(nombre):
    html = _leer(nombre)
    assert re.search(r"\bcentro:\s*s\('centro'\)", html), f'{nombre}: centro no sale del select'
    assert re.search(r"const s\s*=\s*id\s*=>\s*document\.getElementById\(id\)\?\.value", html)
    assert 'centro_buscar' not in html.split('const payload')[1].split('};')[0], \
        f'{nombre}: el payload lee el buscador, donde está el nombre'
    # El selector reescribe cada value con el código, por si una opción no lo trae.
    assert 'o.value = codigo;' in html


@pytest.mark.parametrize('nombre', CON_NOMBRE)
def test_la_app_lee_solo_codigos_del_formulario(nombre):
    """Detección de país, gestión de claves y corrección ven códigos, nunca nombres."""
    from pipeline.panel import correccion, gestion_claves
    pais = {v: k for k, v in FORMULARIO_POR_PAIS.items()}[nombre]
    esperados = [_codigo_y_nombre(v, t)[0] for v, t in _opciones(nombre)]
    assert gestion_claves.codigos_del_formulario(pais) == esperados
    assert correccion.opciones_del_formulario(pais, 'centro') == esperados
    assert centros_por_pais()[pais] == frozenset(esperados)


# ── Solo centros de la lista ────────────────────────────────────────────────

@pytest.mark.parametrize('nombre', CON_NOMBRE)
def test_no_se_puede_enviar_un_centro_fuera_de_la_lista(nombre):
    html = _leer(nombre)
    # La lista sigue siendo un <select>: no admite valores que no estén en sus opciones.
    assert re.search(r'<select id="centro" required>', html)
    # Escribir en el buscador borra la elección: el texto libre no es un centro.
    assert re.search(r"addEventListener\('input', function \(\) \{\s*sel\.value = '';", html)
    # Al enviar, se exige un centro de la lista antes de mandar nada.
    envio = html[html.index('async function enviarFormulario'):]
    i_valida = envio.index('validarCentroLista()')
    i_fetch = envio.index('rest/v1/top_registros')
    assert i_valida < i_fetch
    assert re.search(r"if \(typeof validarCentroLista === 'function' && !validarCentroLista\(\)\) \{\s*ok = false;",
                     envio), f'{nombre}: un centro fuera de la lista no bloquea el envío'
    assert "window.validarCentroLista" in html


def test_el_selector_es_el_mismo_en_todos_los_formularios_con_nombre():
    """Para llevarlo a otro país basta copiar el bloque y escribir los nombres."""
    def bloque(nombre, inicio, fin):
        h = _leer(nombre)
        i = h.index(inicio)
        return h[i:h.index(fin, i)]
    js = {bloque(n, '// ── Selector de centros con búsqueda', '</script>') for n in CON_NOMBRE}
    css = {bloque(n, '/* ── Selector de centros con búsqueda', '</style>') for n in CON_NOMBRE}
    assert len(js) == 1 and len(css) == 1
    # El rango de tildes se escribe con códigos visibles, no con caracteres invisibles.
    assert r"replace(/[\u0300-\u036f]/g, '')" in js.pop()


# ── Cada código tiene a lo sumo un nombre ───────────────────────────────────

def test_cada_codigo_tiene_a_lo_sumo_un_nombre():
    nombres = {}
    for archivo in TODOS:
        for valor, texto in _opciones(archivo):
            codigo, nombre = _codigo_y_nombre(valor, texto)
            nombres.setdefault(codigo, []).append((archivo, nombre))
    for codigo, usos in nombres.items():
        assert len(usos) == 1, f'{codigo} aparece {len(usos)} veces: {usos}'


@pytest.mark.parametrize('nombre', TODOS)
def test_nombres_de_hasta_40_caracteres_y_sin_separador(nombre):
    for valor, texto in _opciones(nombre):
        _, n = _codigo_y_nombre(valor, texto)
        assert len(n) <= 40, f'{nombre}: "{n}" tiene {len(n)} caracteres'
        assert '·' not in n and n == n.strip() and '  ' not in n, f'{nombre}: "{n}"'


@pytest.mark.parametrize('nombre', CON_NOMBRE)
def test_todos_los_centros_de_estos_formularios_tienen_nombre(nombre):
    sin = [v for v, t in _opciones(nombre) if not _codigo_y_nombre(v, t)[1]]
    if nombre == 'index.html':
        # Perú es el único con códigos sin nombre: los que no vinieron en su
        # planilla. Se ven solo con el código, y son exactamente estos.
        assert sin == [c for c, n in PERU if not n]
        return
    assert not sin, f'{nombre}: sin nombre {sin}'


# ── Listas de este cambio ───────────────────────────────────────────────────

def test_imss_bienestar_deja_12_centros_y_retira_21():
    codigos = [v for v, _ in _opciones('index_mexico.html')]
    assert len(IMSS_QUEDAN) == 12 and len(IMSS_RETIRADOS) == 21
    assert codigos == IMSS_QUEDAN
    assert not set(codigos) & set(IMSS_RETIRADOS)


def test_el_salvador_con_sus_11_centros_y_los_tres_nuevos_solo_ahi():
    assert [v for v, _ in _opciones('index_elsalvador.html')] == SALVADOR
    c = centros_por_pais()
    for nuevo in ('ALA', 'FRI', 'NER'):
        assert [p for p, cs in c.items() if nuevo in cs] == ['El Salvador']


def test_ecuador_con_la_correccion_de_belen_estrella():
    textos = dict(_opciones('index_ecuador.html'))
    assert textos['SAI001788'] == 'SAI001788 · HOSPITAL ALBERTO CORREA CORNEJO'
    assert len(textos) == 46
    assert len(_opciones('index_mexicocij.html')) == 21


# Nombres cortos confirmados por Bolivia (correo de Renzo Vargas, 9-dic-2026).
BOLIVIA = [
    ('TJ1PP126', 'INTRAID Tarija'),
    ('CH1PP126', 'INP Gregorio Pacheco'),
    ('LP1PP126', 'San Juan de Dios La Paz'),
    ('LP2PP126', 'Hospital de Clínicas La Paz'),
    ('LP3PP126', 'CBS VIDA La Paz'),
    ('LP4PP126', 'UDISAM SEDES La Paz'),
    ('SC1PP126', 'Centro Municipal Rehab. Santa Cruz'),
    ('SC2PP126', 'Centro de Rehabilitación Canaán'),
    ('CBA1PP126', 'San Juan de Dios Cochabamba'),
    ('CBA2PP126', 'Hospital Clínico Viedma'),
]


def test_bolivia_con_los_nombres_que_confirmo():
    assert [_codigo_y_nombre(v, t) for v, t in _opciones('index_bolivia.html')] == BOLIVIA


# Nombres cortos de la planilla de responsables de Perú (diciembre 2026), con
# las tildes que faltaban y "CSMCCHICLAYO" corregido. Los códigos que no
# vienen en la planilla quedan solo con el código; Majes (EESS16MA) y
# Moquegua (EESS20MO) también, hasta que Rodrigo confirme sus códigos.
PERU = [
    ('EESS01PE', 'CT Portal Hacia el Éxito'), ('EESS02SB', 'CSMC Simón Bolívar'),
    ('EESS03CA', 'CT Casa Amarse'), ('EESS04AV', 'CT Fuente de Agua Viva'),
    ('EESS05MQ', 'CSMC Mosoq Qallariy Chivay'), ('EESS06SA', 'CSMC San Agustín'),
    ('EESS07SM', 'CSMC San Martín de Porres'), ('EESS08C', 'CSMC Cocachacra'),
    ('EESS09H', 'CSMC Hunter'), ('EESS10M', ''), ('EESS11Y', 'CSMC Allin Kay Yura'),
    ('EESS12S', 'CSMC Socabaya'), ('EESS13C', 'CSMC Cayma'), ('EESS14A', 'CSMC Ayelen'),
    ('EESS15UV', 'CSMC Ubaldo Vargas Casilla - La Joya'), ('EESS16MA', ''),
    ('EESS17LR', 'CSMC La Real'), ('EESS18CAM', 'CSMC Camaná'), ('EESS19OM', 'CSMC Omate'),
    ('EESS20MO', ''), ('EESS21ML', 'CSMC Mariano Lino Urquieta'),
    ('EESS22CG', 'CSMC Dr. César Gallardo'), ('EESS23LIO', 'CSMC Ilo'),
    ('EESS24CH', 'CSMC Chiclayo'), ('EESS25NA', 'CSMC Naylamp'), ('EESS26FB', ''),
    ('EESS27JPM', 'CSMC Juan Pardo y Miguel - Patapo'), ('EESS28CI', 'CSMC Conexión Integral'),
    ('EESS29EL', 'CSMC Elohim'), ('EESS30JCV', ''), ('EESS31TO', ''),
    ('EESS32CCH', 'CSMC Cruz de Chalpón'), ('EESS33UBA', ''), ('EESS34AS', ''),
    ('EESS35SG', ''), ('EESS36IH', ''), ('EESS37BA', ''), ('EESS38BV', ''),
]


def test_peru_con_los_nombres_de_su_planilla():
    assert [_codigo_y_nombre(v, t) for v, t in _opciones('index.html')] == PERU
    assert sum(1 for _, n in PERU if n) == 26
