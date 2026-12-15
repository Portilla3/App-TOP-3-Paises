"""
app.py — QALAT · Sistema de Monitoreo de Resultados de Tratamiento
v5.4 — login por país · Perú / Ecuador / México / México CIJ / El Salvador / México Monte Fénix / México Mahanaim / Bolivia / Honduras / República Dominicana / UNODC
       + pestaña Corrección de registros (editar / eliminar en Supabase)
"""
import streamlit as st
import pandas as pd
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import tempfile, os, sys
from io import BytesIO
from datetime import datetime

_RAIZ = os.path.dirname(os.path.abspath(__file__))
if _RAIZ not in sys.path:
    sys.path.insert(0, _RAIZ)

# Si pipeline/ cambió desde la ejecución anterior (merge sin Reboot), se
# descartan sus módulos viejos antes de importarlos. Ver recarga_pipeline.py e
# INCIDENTES.md, 2026-12-10. Todas las importaciones de pipeline van dentro del
# candado para que ninguna sesión importe a medias mientras otra descarta, y se
# reintentan si Streamlit saca los módulos a mitad de camino (INCIDENTES.md,
# 2026-12-11). Ninguna va dentro de funciones. recarga_pipeline.py se lee desde
# el archivo en cada ejecución, así que tampoco queda viejo.
import importlib.util
_spec = importlib.util.spec_from_file_location(
    '_qalat_recarga_pipeline', os.path.join(_RAIZ, 'recarga_pipeline.py'))
_recarga = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_recarga)
for _intento in _recarga.intentos_de_importacion(os.path.join(_RAIZ, 'pipeline')):
    with _intento as _pipeline_version:
        from pipeline.wide_top import procesar_wide, primer_mes_top
        from pipeline.runner   import run_script, run_paquetes_centros, es_falta_de_datos
        from pipeline.panel.data import cargar_datos_pais, invalidar_cache_pais
        from pipeline.panel     import metricas    as panel_metricas
        from pipeline.panel     import semaforo    as panel_semaforo
        from pipeline.panel     import mensuales   as panel_mensuales
        from pipeline.panel     import ranking     as panel_ranking
        from pipeline.panel     import continuidad as panel_continuidad
        from pipeline.panel     import semaforo_seguimiento as panel_semaforo_seg
        from pipeline.panel     import piramide       as panel_piramide
        from pipeline.panel     import fuera_linea_base as panel_fuera_lb
        from pipeline.panel     import sustancia      as panel_sustancia
        from pipeline.panel     import dias_consumo   as panel_dias_consumo
        from pipeline.panel     import transgresion   as panel_transgresion
        from pipeline.panel     import avance_centros as panel_avance_centros
        from pipeline.panel     import edad           as panel_edad
        from pipeline.panel     import salud          as panel_salud
        # Estas seis se importaban dentro de funciones, fuera del candado, y
        # podían cruzarse con otra sesión que descartaba (INCIDENTES.md, 2026-12-11).
        from pipeline.sb_paginado import fetch_todo
        from pipeline.panel.kpis_centro import render as _render_kpis
        from pipeline.panel.semaforo_centro import render as _render_semaforo_centro
        from pipeline.panel.reportes_centro import render as _render_reportes_centro
        from pipeline.panel.correccion import render as _render_correccion
        from pipeline.panel.gestion_claves import render as _render_claves
        # Los reportes Excel corren dentro de la app (runner._load_mod) e importan
        # estos módulos al generarse: se dejan cargados aquí, dentro del candado.
        from pipeline import encabezado_informe, cambio_consumo  # noqa: F401
if _pipeline_version.recargado:
    # Lo cacheado se calculó con el código viejo.
    st.cache_data.clear()
    print(f'[recarga_pipeline] pipeline/ recargado: '
          f'{(_pipeline_version.anterior or "sin huella")[:10]} -> {_pipeline_version.corta} '
          f'({_pipeline_version.descartados} modulos descartados)', flush=True)

NAVY='#1F3864'; MID='#2E75B6'; ACCENT='#00B0F0'
ORANGE='#C8590A'; RED='#C00000'; GREEN='#538135'; WHITE='#FFFFFF'

st.set_page_config(
    page_title='QALAT · TOP · Sistema de Monitoreo de Resultados de Tratamiento',
    page_icon='📊', layout='wide', initial_sidebar_state='collapsed'
)

st.markdown(f"""<style>
html,body,[class*="css"]{{font-family:'Calibri',sans-serif;}}
.main{{background:#F8FAFD;}}
/* Reducir padding lateral del contenedor principal para aprovechar el ancho */
.main .block-container{{padding-left:1.6rem;padding-right:1.6rem;padding-top:1rem;max-width:none;}}
/* Container border compacto (para st.container(border=True)) */
div[data-testid="stVerticalBlockBorderWrapper"]{{padding:.5rem .7rem !important;}}
/* ── Altura uniforme de cards por fila de perfil ── */
/* Altura uniforme por fila: fuerza el wrapper a altura fija */
.panel-fila-1 div[data-testid="stVerticalBlockBorderWrapper"] {{
    min-height:300px !important;
    display:flex !important;
    flex-direction:column !important;
}}
.panel-fila-2 div[data-testid="stVerticalBlockBorderWrapper"] {{
    min-height:360px !important;
    display:flex !important;
    flex-direction:column !important;
}}
.panel-fila-3 div[data-testid="stVerticalBlockBorderWrapper"] {{
    min-height:390px !important;
    display:flex !important;
    flex-direction:column !important;
}}
/* ── Separador de sección ── */
.seccion-panel {{
    display:flex;align-items:center;gap:.6rem;
    margin:.4rem 0 .5rem 0;
}}
.seccion-panel-titulo {{
    font-size:1rem;font-weight:700;color:#004AAD;
    white-space:nowrap;letter-spacing:.01em;
}}
.seccion-panel-linea {{
    flex:1;height:1px;background:#004AAD;opacity:.2;
}}
.seccion-panel-sub {{
    font-size:.7rem;color:#9AA5B4;white-space:nowrap;
}}

/* ── Pestañas estilo botones pill ────────────────────────────────────────── */
/* Contenedor de tabs: fondo gris claro, borde redondeado */
.stTabs [data-baseweb="tab-list"] {{
    background:#E4ECF7 !important;
    border-radius:10px !important;
    padding:6px !important;
    gap:4px !important;
    border:2px solid #C5D5EA !important;
    box-shadow:none !important;
}}
.stTabs [data-baseweb="tab-highlight"],
.stTabs [data-baseweb="tab-border"] {{
    display:none !important;
}}
.stTabs [data-baseweb="tab"] {{
    border-radius:8px !important;
    padding:8px 20px !important;
    font-weight:700 !important;
    font-size:14px !important;
    color:#1A3355 !important;
    background:#D6E2F0 !important;
    border:2px solid transparent !important;
    min-height:40px !important;
}}
.stTabs [data-baseweb="tab"]:hover {{
    background:#FFFFFF !important;
    color:#004AAD !important;
    border-color:#B0C8E8 !important;
}}
.stTabs [data-baseweb="tab"][aria-selected="true"] {{
    background:#004AAD !important;
    color:#FFFFFF !important;
    border-color:#004AAD !important;
    box-shadow:0 3px 10px rgba(0,74,173,.4) !important;
}}
.stTabs [data-baseweb="tab"][aria-selected="true"] * {{
    color:#FFFFFF !important;
}}
/* Streamlit migró las pestañas a react-aria y los atributos data-baseweb de
   arriba dejaron de existir. Mismo estilo, con los selectores actuales. */
.stTabs div[role="tablist"] {{
    background:#E4ECF7 !important;
    border-radius:10px !important;
    padding:6px !important;
    gap:4px !important;
    border:2px solid #C5D5EA !important;
    box-shadow:none !important;
}}
.stTabs div[data-testid="stTab"] {{
    border-radius:8px !important;
    padding:8px 20px !important;
    font-weight:700 !important;
    background:#D6E2F0 !important;
    border:2px solid transparent !important;
}}
.stTabs div[data-testid="stTab"],
.stTabs div[data-testid="stTab"] p {{ color:#1A3355 !important; }}
.stTabs div[data-testid="stTab"]:hover {{
    background:#FFFFFF !important;
    border-color:#B0C8E8 !important;
}}
.stTabs div[data-testid="stTab"][aria-selected="true"] {{
    background:#004AAD !important;
    border-color:#004AAD !important;
    box-shadow:0 3px 10px rgba(0,74,173,.4) !important;
}}
.stTabs div[data-testid="stTab"][aria-selected="true"],
.stTabs div[data-testid="stTab"][aria-selected="true"] p,
.stTabs div[data-testid="stTab"][aria-selected="true"] * {{ color:#FFFFFF !important; }}
.stTabs .react-aria-SelectionIndicator {{ background:transparent !important; }}
.qalat-hdr{{background:{NAVY};color:white;padding:1.2rem 2rem;border-radius:8px;margin-bottom:1.5rem;border-left:8px solid {MID};}}
.qalat-hdr h1{{color:white;font-size:1.6rem;margin:0;}}
.qalat-hdr h1 .instrumento{{font-size:2.2rem;font-weight:900;color:#9DC3E6;margin-left:.2rem;}}
.qalat-hdr p{{color:#BDD7EE;font-size:.9rem;margin:.3rem 0 0 0;}}
.kpi{{background:white;border-radius:8px;padding:1rem 1.2rem;border-left:4px solid {MID};
      box-shadow:0 1px 4px rgba(0,0,0,.08);margin-bottom:.5rem;}}
.kpi.red{{border-left-color:{RED};}}.kpi.orange{{border-left-color:{ORANGE};}}.kpi.green{{border-left-color:{GREEN};}}
.kpi-lbl{{font-size:.78rem;color:#666;margin-bottom:.2rem;}}
.kpi-val{{font-size:1.8rem;font-weight:700;color:{NAVY};}}
.kpi-sub{{font-size:.75rem;color:#888;}}
.sec{{background:{MID};color:white;padding:.5rem 1rem;border-radius:6px;
      font-weight:600;font-size:1rem;margin:1.2rem 0 .8rem 0;}}
.filter-box{{background:white;border:1px solid #D0DFF0;border-radius:8px;padding:1rem 1.2rem;margin-bottom:1rem;}}
.filter-box h4{{color:{NAVY};margin:0 0 .6rem 0;font-size:.95rem;}}
.outcard{{background:white;border-radius:8px;padding:1rem;border:1px solid #D0DFF0;margin-bottom:.5rem;}}
.outcard h4{{color:{NAVY};margin:0 0 .3rem 0;font-size:.95rem;}}
.outcard p{{color:#666;font-size:.8rem;margin:0;}}
.badge{{display:inline-block;padding:3px 10px;border-radius:12px;font-size:.78rem;font-weight:600;margin-right:4px;}}
.badge-centro{{background:#E8F0FE;color:{NAVY};}}
.badge-periodo{{background:#E8F5E9;color:#1B5E20;}}
.login-box{{max-width:420px;margin:3rem auto;background:white;border-radius:12px;
            padding:2rem 2.5rem;box-shadow:0 4px 20px rgba(31,56,100,.12);
            border-top:5px solid {MID};}}
div.stButton>button{{background:#1E7E34;color:white;border:none;
    padding:.6rem 2rem;border-radius:6px;font-size:1rem;font-weight:600;width:100%;
    box-shadow:0 2px 6px rgba(30,126,52,.35);letter-spacing:.3px;}}
div.stDownloadButton>button{{background:#1E7E34;color:white;border:none;
    padding:.6rem 2rem;border-radius:6px;font-size:1rem;font-weight:600;width:100%;
    box-shadow:0 2px 6px rgba(30,126,52,.35);letter-spacing:.3px;}}
div.stDownloadButton>button:hover{{background:#145222;box-shadow:0 3px 10px rgba(30,126,52,.5);}}
div.stButton>button:hover{{background:#145222;box-shadow:0 3px 10px rgba(30,126,52,.5);}}
#MainMenu,footer,header{{visibility:hidden;}}
</style>""", unsafe_allow_html=True)


# ══════════════════════════════════════════════════════════════════════════════
# CONFIGURACIÓN DE PAÍSES
# Para agregar México u otro país: solo añadir entrada aquí y PASSWORD_X en Secrets
# ══════════════════════════════════════════════════════════════════════════════
PAISES_CONFIG = {
    'Perú':         {'flag': '🇵🇪', 'color': MID},
    'Ecuador':      {'flag': '🇪🇨', 'color': '#007A5E'},
    'México':       {'flag': '🇲🇽', 'color': '#006847'},
    'México CIJ':         {'flag': '🇲🇽', 'color': '#004A97'},
    'México Monte Fénix': {'flag': '🇲🇽', 'color': '#8B1A1A'},
    'México Mahanaim':    {'flag': '🇲🇽', 'color': '#2E5D4B'},
    'El Salvador':        {'flag': '🇸🇻', 'color': '#0F47AF'},
    'Bolivia':            {'flag': '🇧🇴', 'color': '#007934'},
    'Honduras':           {'flag': '🇭🇳', 'color': '#0073CF'},
    'República Dominicana': {'flag': '🇩🇴', 'color': '#002D62'},
    'UNODC':        {'flag': '🌐', 'color': NAVY},
}
PAISES_ACTIVOS = ['Perú', 'Ecuador', 'México', 'México CIJ', 'El Salvador', 'México Monte Fénix', 'México Mahanaim', 'Bolivia', 'Honduras', 'República Dominicana']   # ← agregar aquí para sumar países

SECRET_KEY_MAP = {
    'Perú':        'PASSWORD_PERU',
    'Ecuador':     'PASSWORD_ECUADOR',
    'México':      'PASSWORD_MEXICO',
    'México CIJ':         'PASSWORD_MEXICOCIJ',
    'México Monte Fénix': 'PASSWORD_MEXICO_MONTEFENIX',
    'México Mahanaim':    'PASSWORD_MEXICO_MAHANAIM',
    'El Salvador':        'PASSWORD_ELSALVADOR',
    'Bolivia':            'PASSWORD_BOLIVIA',
    'Honduras':           'PASSWORD_HONDURAS',
    'República Dominicana': 'PASSWORD_REPUBLICA_DOMINICANA',
    'UNODC':       'PASSWORD_UNODC',
}

LABELS = {
    'caract_excel': ('📋 Tablas caracterización', 'Excel',      '11 tablas al ingreso: sexo, edad, sustancias, transgresión'),
    'seg_excel':    ('📋 Tablas seguimiento',      'Excel',      'Comparativo TOP1 vs TOP2'),
    'pdf_caract':   ('📄 Word caracterización',    'Word',       '4 secciones · gráficos · tablas'),
    'pdf_seg':      ('📄 Word seguimiento',        'Word',       'Comparativo ingreso vs seguimiento'),
    'pptx_caract':  ('📑 PPT caracterización',     'PowerPoint', '6 slides · perfil al ingreso'),
    'pptx_seg':     ('📑 PPT seguimiento',         'PowerPoint', '6 slides · ingreso vs seguimiento'),
}

RENAME_MAP = {
    'codigo_paciente':     'Código de identificación del paciente',
    'fecha_entrevista':    'Fecha entrevista TOP',
    # TOP versión 2: en la Base Wide sale como "Fecha de ingreso_TOP1" y "_TOP2".
    'fecha_ingreso':       'Fecha de ingreso',
    'fecha_nacimiento':    'Fecha de nacimiento',
    'centro':              'Código del centro de tratamiento',
    'etapa':               'Etapa',
    'sexo':                'Sexo',
    'nombre_entrevistador':'Nombre entrevistador',
    'sustancia_principal': '¿Cuál considera que es la sustancia principal que genera más problemas?',
    'alcohol_s4':          'Alcohol Última Semana (0-7)',
    'alcohol_s3':          'Alcohol Semana 3 (0-7)',
    'alcohol_s2':          'Alcohol Semana 2 (0-7)',
    'alcohol_s1':          'Alcohol Semana 1 (0-7)',
    'alcohol_total':       'Alcohol Total (0-28)',
    'alcohol_prom':        'Alcohol Promedio/día',
    'marihuana_s4':        'Marihuana Última Semana (0-7)',
    'marihuana_s3':        'Marihuana Semana 3 (0-7)',
    'marihuana_s2':        'Marihuana Semana 2 (0-7)',
    'marihuana_s1':        'Marihuana Semana 1 (0-7)',
    'marihuana_total':     'Marihuana Total (0-28)',
    'marihuana_prom':      'Marihuana Promedio/día',
    'pastabase_s4':        'Pasta Base Última Semana (0-7)',
    'pastabase_s3':        'Pasta Base Semana 3 (0-7)',
    'pastabase_s2':        'Pasta Base Semana 2 (0-7)',
    'pastabase_s1':        'Pasta Base Semana 1 (0-7)',
    'pastabase_total':     'Pasta Base Total (0-28)',
    'pastabase_prom':      'Pasta Base Promedio/día',
    'cocaina_s4':          'Cocaína Última Semana (0-7)',
    'cocaina_s3':          'Cocaína Semana 3 (0-7)',
    'cocaina_s2':          'Cocaína Semana 2 (0-7)',
    'cocaina_s1':          'Cocaína Semana 1 (0-7)',
    'cocaina_total':       'Cocaína Total (0-28)',
    'cocaina_prom':        'Cocaína Promedio/día',
    'sedantes_s4':         'Sedantes Última Semana (0-7)',
    'sedantes_s3':         'Sedantes Semana 3 (0-7)',
    'sedantes_s2':         'Sedantes Semana 2 (0-7)',
    'sedantes_s1':         'Sedantes Semana 1 (0-7)',
    'sedantes_total':      'Sedantes Total (0-28)',
    'sedantes_prom':        'Sedantes Promedio/día',
    'crack_s4':            'Crack Última Semana (0-7)',
    'crack_s3':            'Crack Semana 3 (0-7)',
    'crack_s2':            'Crack Semana 2 (0-7)',
    'crack_s1':            'Crack Semana 1 (0-7)',
    'crack_total':         'Crack Total (0-28)',
    'crack_prom':          'Crack Promedio/día',
    'metanfetamina_s4':    'Metanfetamina Última Semana (0-7)',
    'metanfetamina_s3':    'Metanfetamina Semana 3 (0-7)',
    'metanfetamina_s2':    'Metanfetamina Semana 2 (0-7)',
    'metanfetamina_s1':    'Metanfetamina Semana 1 (0-7)',
    'metanfetamina_total': 'Metanfetamina Total (0-28)',
    'metanfetamina_prom':  'Metanfetamina Promedio/día',
    'heroina_s4':          'Heroína Última Semana (0-7)',
    'heroina_s3':          'Heroína Semana 3 (0-7)',
    'heroina_s2':          'Heroína Semana 2 (0-7)',
    'heroina_s1':          'Heroína Semana 1 (0-7)',
    'heroina_total':       'Heroína Total (0-28)',
    'heroina_prom':        'Heroína Promedio/día',
    'otra_sust_s4':        'Otra Sustancia Última Semana (0-7)',
    'otra_sust_s3':        'Otra Sustancia Semana 3 (0-7)',
    'otra_sust_s2':        'Otra Sustancia Semana 2 (0-7)',
    'otra_sust_s1':        'Otra Sustancia Semana 1 (0-7)',
    'otra_sust_total':     'Otra Sustancia Total (0-28)',
    'otra_sust_prom':      'Otra Sustancia Promedio/día',
    'otra_sust_nombre':    'Otra Sustancia (nombre)',
    'otra_sust_unidad':    'Otra Sustancia (unidad)',
    'hurto':               'Hurto',
    'robo':                'Robo',
    'venta_droga':         'Venta de droga',
    'rina_pelea':          'Riña/Pelea',
    'vif_s4':              'VIF Última Semana (0-7)',
    'vif_s3':              'VIF Semana 3 (0-7)',
    'vif_s2':              'VIF Semana 2 (0-7)',
    'vif_s1':              'VIF Semana 1 (0-7)',
    'vif_total':           'VIF Total (0-28)',
    'salud_psicologica':   'Salud Psicológica (0-20)',
    'salud_fisica':        'Salud Física (0-20)',
    'calidad_vida':        'Calidad de Vida (0-20)',
    'dias_trabajo_s4':     'Trabajo Última Semana (0-7)',
    'dias_trabajo_s3':     'Trabajo Semana 3 (0-7)',
    'dias_trabajo_s2':     'Trabajo Semana 2 (0-7)',
    'dias_trabajo_s1':     'Trabajo Semana 1 (0-7)',
    'dias_trabajo_total':  'Trabajo Total (0-28)',
    'dias_educacion_s4':   'Educación Última Semana (0-7)',
    'dias_educacion_s3':   'Educación Semana 3 (0-7)',
    'dias_educacion_s2':   'Educación Semana 2 (0-7)',
    'dias_educacion_s1':   'Educación Semana 1 (0-7)',
    'dias_educacion_total':'Educación Total (0-28)',
    'vivienda_estable':    'Vivienda estable',
    'vivienda_basica':     'Vivienda básica',
}


# ══════════════════════════════════════════════════════════════════════════════
# HELPERS SUPABASE
# ══════════════════════════════════════════════════════════════════════════════
def _sb_headers():
    return {
        'apikey':        st.secrets['SUPABASE_KEY'],
        'Authorization': f"Bearer {st.secrets['SUPABASE_KEY']}",
        'Content-Type':  'application/json',
        'Prefer':        'return=representation',
    }

def _sb_url(tabla='top_registros'):
    return f"{st.secrets['SUPABASE_URL']}/rest/v1/{tabla}"

def _cargar_supabase(pais=None):
    import urllib.parse
    url = _sb_url() + '?select=*&order=fecha_entrevista.asc,id.asc'
    if pais and pais != 'Todos':
        url += f"&pais=eq.{urllib.parse.quote(pais)}"
    return fetch_todo(url, _sb_headers())

def _verificar_login_centro(correo, clave):
    """
    Invoca la función RPC validar_login_centro() vía PostgREST.
    Nunca ve ni transporta el password_hash, solo envía el texto plano por
    HTTPS (mismo canal que el resto de la app) y recibe valido/centro/pais.
    """
    import urllib.request, json
    url = f"{st.secrets['SUPABASE_URL']}/rest/v1/rpc/validar_login_centro"
    data = json.dumps({'p_correo': correo, 'p_password': clave}).encode('utf-8')
    req = urllib.request.Request(url, data=data, method='POST', headers=_sb_headers())
    try:
        with urllib.request.urlopen(req) as r:
            resultado = json.loads(r.read().decode('utf-8'))
        if resultado and resultado[0].get('valido'):
            return resultado[0]['centro'], resultado[0]['pais']
        return None, None
    except Exception:
        return None, None


# ══════════════════════════════════════════════════════════════════════════════
# MÓDULO DE RESPALDOS · funciones helper
# ══════════════════════════════════════════════════════════════════════════════

RETENCION_SEMANAS_BACKUP = 12  # Snapshots más viejos que esto se eliminan al rotar

def _leer_todos_registros_full():
    """Descarga todos los registros de top_registros sin filtro de país."""
    url = _sb_url() + '?select=*&order=id.asc'
    return fetch_todo(url, _sb_headers())


def _registrar_backup_log(tipo, num_registros, snapshot_id=None, notas=None):
    """Inserta una fila en backup_log. Silencioso si falla."""
    import urllib.request, urllib.error, json
    try:
        url = _sb_url(tabla='backup_log')
        hdrs = _sb_headers()
        hdrs['Prefer'] = 'return=minimal'
        payload = {
            'tipo': tipo,
            'num_registros': num_registros,
            'snapshot_id': snapshot_id,
            'notas': notas,
        }
        data = json.dumps(payload).encode('utf-8')
        req = urllib.request.Request(url, data=data, method='POST', headers=hdrs)
        with urllib.request.urlopen(req) as r:
            return r.status
    except Exception:
        return None


def _crear_snapshot_supabase():
    """Crea snapshot completo en top_registros_backup y elimina los antiguos."""
    import urllib.request, urllib.error, urllib.parse, json
    from datetime import datetime, timedelta

    registros = _leer_todos_registros_full()
    if not registros:
        raise Exception('No hay registros en top_registros para respaldar.')

    snapshot_id = datetime.now().strftime('%Y-%m-%d_%H%M%S')

    filas_backup = []
    for reg in registros:
        filas_backup.append({
            'snapshot_id': snapshot_id,
            'id_original': reg.get('id'),
            'pais': reg.get('pais'),
            'registro': reg,
        })

    LOTE = 100
    url_ins = _sb_url(tabla='top_registros_backup')
    hdrs = _sb_headers()
    hdrs['Prefer'] = 'return=minimal'
    for i in range(0, len(filas_backup), LOTE):
        lote = filas_backup[i:i+LOTE]
        data = json.dumps(lote).encode('utf-8')
        req = urllib.request.Request(url_ins, data=data, method='POST', headers=hdrs)
        try:
            with urllib.request.urlopen(req) as r:
                pass
        except urllib.error.HTTPError as e:
            detalle = e.read().decode('utf-8')
            raise Exception(f'Error insertando snapshot: HTTP {e.code}: {detalle}')

    fecha_limite = (datetime.now() - timedelta(weeks=RETENCION_SEMANAS_BACKUP)).isoformat()
    url_del = _sb_url(tabla='top_registros_backup') + f'?fecha_backup=lt.{urllib.parse.quote(fecha_limite)}'
    hdrs_del = _sb_headers()
    hdrs_del['Prefer'] = 'return=representation'
    req_del = urllib.request.Request(url_del, method='DELETE', headers=hdrs_del)
    num_borrados = 0
    try:
        with urllib.request.urlopen(req_del) as r:
            borrados = json.loads(r.read().decode('utf-8'))
            num_borrados = len(borrados) if isinstance(borrados, list) else 0
    except Exception:
        pass

    _registrar_backup_log(
        tipo='snapshot_supabase',
        num_registros=len(registros),
        snapshot_id=snapshot_id,
        notas=f'Rotación eliminó {num_borrados} filas viejas' if num_borrados else None
    )

    return {
        'snapshot_id': snapshot_id,
        'num_registros': len(registros),
        'num_borrados': num_borrados,
    }


def _generar_excel_backup(registros):
    """Genera archivo Excel (BytesIO) con todos los registros."""
    import pandas as pd
    from io import BytesIO
    df = pd.DataFrame(registros)
    buf = BytesIO()
    with pd.ExcelWriter(buf, engine='openpyxl') as writer:
        df.to_excel(writer, sheet_name='top_registros', index=False)
    buf.seek(0)
    return buf


def _stats_backup():
    """Consulta metadata para el panel de estado del módulo de respaldos."""
    import urllib.request, json
    stats = {
        'num_registros_vivos': None,
        'ultimo_snapshot': None,
        'num_snapshots_vivos': None,
        'ultimo_excel': None,
    }

    try:
        url = _sb_url() + '?select=id'
        hdrs = _sb_headers()
        hdrs['Prefer'] = 'count=exact'
        hdrs['Range'] = '0-0'
        req = urllib.request.Request(url, headers=hdrs)
        with urllib.request.urlopen(req) as r:
            content_range = r.headers.get('Content-Range', '')
            if '/' in content_range:
                stats['num_registros_vivos'] = int(content_range.split('/')[-1])
    except Exception:
        pass

    try:
        url = _sb_url(tabla='top_registros_backup') + '?select=snapshot_id,fecha_backup&order=fecha_backup.desc&limit=1'
        req = urllib.request.Request(url, headers=_sb_headers())
        with urllib.request.urlopen(req) as r:
            data = json.loads(r.read().decode('utf-8'))
            if data:
                snap_id = data[0]['snapshot_id']
                url_c = _sb_url(tabla='top_registros_backup') + f'?snapshot_id=eq.{snap_id}&select=backup_id'
                hdrs_c = _sb_headers()
                hdrs_c['Prefer'] = 'count=exact'
                hdrs_c['Range'] = '0-0'
                req_c = urllib.request.Request(url_c, headers=hdrs_c)
                with urllib.request.urlopen(req_c) as rc:
                    cr = rc.headers.get('Content-Range', '')
                    num = int(cr.split('/')[-1]) if '/' in cr else None
                stats['ultimo_snapshot'] = {
                    'fecha': data[0]['fecha_backup'],
                    'snapshot_id': snap_id,
                    'num_registros': num,
                }
    except Exception:
        pass

    try:
        url = _sb_url(tabla='top_registros_backup') + '?select=snapshot_id'
        req = urllib.request.Request(url, headers=_sb_headers())
        with urllib.request.urlopen(req) as r:
            data = json.loads(r.read().decode('utf-8'))
            stats['num_snapshots_vivos'] = len(set(d['snapshot_id'] for d in data))
    except Exception:
        pass

    try:
        url = _sb_url(tabla='backup_log') + '?tipo=eq.excel_export&select=fecha,num_registros&order=fecha.desc&limit=1'
        req = urllib.request.Request(url, headers=_sb_headers())
        with urllib.request.urlopen(req) as r:
            data = json.loads(r.read().decode('utf-8'))
            if data:
                stats['ultimo_excel'] = data[0]
    except Exception:
        pass

    return stats


# ══════════════════════════════════════════════════════════════════════════════
# LOGIN
# ══════════════════════════════════════════════════════════════════════════════
def _verificar_login(pais_sel, clave):
    secret_key = SECRET_KEY_MAP.get(pais_sel)
    if not secret_key:
        return False
    try:
        return clave == st.secrets[secret_key]
    except Exception:
        return False

def _mostrar_login():
    st.markdown("""
    <style>
    /* Fondo azul oscuro en toda la página */
    .stApp { background: #0f2540 !important; }
    section[data-testid="stMain"] > div { background: transparent !important; }
    .block-container { background: transparent !important; padding-top: 0 !important; }

    /* Panel izquierdo informativo */
    .login-panel-left {
        background: #1a3a5c;
        border-radius: 12px 0 0 12px;
        padding: 44px 36px;
        display: flex; flex-direction: column; gap: 18px;
    }
    .login-top-badge {
        background: #2563a8; color: #9DC3E6;
        font-size: 2rem; font-weight: 900;
        padding: 8px 18px; border-radius: 6px;
        letter-spacing: 3px; width: fit-content;
    }
    .login-panel-title { color: #ffffff; font-size: 1rem; font-weight: 700; line-height: 1.6; }
    .login-panel-sub   { color: #7fa8cc; font-size: .75rem; line-height: 1.9; }
    .login-panel-author {
        color: #7fa8cc; font-size: .75rem;
        margin-top: 8px; padding-top: 12px;
        border-top: 1px solid rgba(255,255,255,.1);
    }

    /* Panel derecho — formulario */
    .login-panel-right {
        background: #2E5F8A;
        border-radius: 0 12px 12px 0;
        padding: 44px 36px;
        display: flex; flex-direction: column; gap: 10px; justify-content: center;
    }
    .login-panel-right-title {
        color: #BDD7EE; font-size: .78rem;
        font-weight: 700; letter-spacing: 1px;
        margin-bottom: 6px;
    }

    /* Widgets Streamlit dentro del panel derecho — sin blanco */
    div[data-testid="stSelectbox"] > div > div,
    div[data-testid="stTextInput"] > div > div > input {
        background: rgba(255,255,255,0.1) !important;
        border: 1px solid rgba(255,255,255,0.25) !important;
        border-radius: 6px !important;
        color: #ffffff !important;
    }
    div[data-testid="stSelectbox"] label,
    div[data-testid="stTextInput"] label {
        color: #BDD7EE !important;
        font-size: .8rem !important;
    }
    div[data-testid="stSelectbox"] svg { fill: #9DC3E6 !important; }
    div[data-testid="stSelectbox"] > div > div > div {
        color: #ffffff !important;
    }
    /* Dropdown list */
    div[data-baseweb="popover"] { background: #1a3a5c !important; border: 1px solid #2563a8 !important; }
    div[data-baseweb="menu"] li { color: #ffffff !important; background: #1a3a5c !important; }
    div[data-baseweb="menu"] li:hover { background: #2563a8 !important; }

    /* ── Pestañas del login ───────────────────────────────────────────────
       Streamlit migró sus pestañas a react-aria: ya no existen los atributos
       data-baseweb de los que colgaba el CSS de la app. Al no calzar ninguna
       regla, la pestaña se quedaba con el color por defecto (#31333F) sobre
       este fondo azul oscuro, y "Centro" era invisible: había que saber que
       estaba ahí para hacerle clic. Verificado contra el DOM en producción
       el 2026-08-28. Los selectores usan data-testid y roles ARIA.
       ------------------------------------------------------------------- */
    div[role="tablist"] {
        background: rgba(255,255,255,.08) !important;
        border: 1px solid rgba(255,255,255,.22) !important;
        border-radius: 10px !important;
        padding: 5px !important;
        gap: 4px !important;
        box-shadow: none !important;
    }
    div[data-testid="stTab"] {
        background: rgba(255,255,255,.10) !important;
        border: 1px solid rgba(255,255,255,.18) !important;
        border-radius: 8px !important;
        padding: 7px 18px !important;
        font-weight: 700 !important;
    }
    div[data-testid="stTab"],
    div[data-testid="stTab"] p,
    div[data-testid="stTab"] * { color: #E6F0FA !important; }
    div[data-testid="stTab"]:hover { background: rgba(255,255,255,.20) !important; }
    div[data-testid="stTab"][aria-selected="true"] {
        background: #9DC3E6 !important;
        border-color: #9DC3E6 !important;
    }
    div[data-testid="stTab"][aria-selected="true"],
    div[data-testid="stTab"][aria-selected="true"] p,
    div[data-testid="stTab"][aria-selected="true"] * { color: #10233B !important; }
    /* La barrita roja de selección de react-aria no pega con la paleta */
    .react-aria-SelectionIndicator { background: transparent !important; }

    /* ── Texto que se escribe en los campos ───────────────────────────────
       La regla de más arriba apunta a stTextInput > div > div > input, que
       depende de la jerarquía exacta de divs que genera Streamlit. Cuando esa
       jerarquía cambia, el input se queda sin color propio y lo que la persona
       tipea no se ve. Estos selectores no dependen de la estructura.
       ------------------------------------------------------------------- */
    div[data-testid="stTextInput"] input,
    div[data-testid="stTextInput"] input[type="text"],
    div[data-testid="stTextInput"] input[type="password"] {
        background: rgba(255,255,255,.12) !important;
        border: 1px solid rgba(255,255,255,.30) !important;
        border-radius: 6px !important;
        color: #FFFFFF !important;
        -webkit-text-fill-color: #FFFFFF !important;
        caret-color: #FFFFFF !important;
    }
    div[data-testid="stTextInput"] input::placeholder {
        color: rgba(255,255,255,.55) !important;
        -webkit-text-fill-color: rgba(255,255,255,.55) !important;
    }
    div[data-testid="stTextInput"] input:focus {
        border-color: #9DC3E6 !important;
        box-shadow: 0 0 0 2px rgba(157,195,230,.35) !important;
    }
    /* Autocompletado del navegador: Chrome repinta el fondo y el texto queda
       ilegible. box-shadow inset es la única forma de sobrescribir ese fondo. */
    div[data-testid="stTextInput"] input:-webkit-autofill,
    div[data-testid="stTextInput"] input:-webkit-autofill:hover,
    div[data-testid="stTextInput"] input:-webkit-autofill:focus {
        -webkit-text-fill-color: #FFFFFF !important;
        -webkit-box-shadow: 0 0 0 1000px #2B5580 inset !important;
        caret-color: #FFFFFF !important;
    }
    /* Selectbox de país. Ahora es un react-aria ComboBox: el texto lo pinta
       un input[role="combobox"] que quedaba en gris oscuro sobre el panel. */
    div[data-testid="stSelectbox"] div[role="group"] {
        background: rgba(255,255,255,.12) !important;
        border: 1px solid rgba(255,255,255,.30) !important;
        border-radius: 6px !important;
    }
    div[data-testid="stSelectbox"] input[role="combobox"] {
        background: transparent !important;
        color: #FFFFFF !important;
        -webkit-text-fill-color: #FFFFFF !important;
        caret-color: #FFFFFF !important;
    }
    div[data-testid="stSelectbox"] input[role="combobox"]::placeholder {
        color: rgba(255,255,255,.55) !important;
        -webkit-text-fill-color: rgba(255,255,255,.55) !important;
    }
    div[data-testid="stSelectbox"] svg { fill: #9DC3E6 !important; }
    </style>

    <div style="display:grid;grid-template-columns:1fr 1fr;max-width:680px;margin:3rem auto;
                border-radius:12px;overflow:hidden;box-shadow:0 8px 32px rgba(0,0,0,.35);">
      <div class="login-panel-left">
        <div class="login-top-badge">TOP</div>
        <div class="login-panel-title">Sistema de Monitoreo<br>de Resultados<br>de Tratamiento</div>
        <div class="login-panel-sub">QALAT · UNODC<br>Región América Latina</div>
        <div class="login-panel-author">© Rodrigo Portilla</div>
      </div>
      <div class="login-panel-right">
        <div class="login-panel-right-title">ACCESO AL SISTEMA</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    col_l, col_c, col_r = st.columns([1, 1.05, 1])
    with col_c:
        st.markdown('<div style="margin-top:-170px;padding:0 36px;">', unsafe_allow_html=True)

        st.markdown('''<style>
        div[data-testid="stTabs"] [data-baseweb="tab-list"] {
            background: #FFFFFF !important;
            border: 2px solid #C5D5EA !important;
        }
        div[data-testid="stTabs"] [data-baseweb="tab"] {
            color: #1A3355 !important;
            background: #EEF3FA !important;
            font-weight: 700 !important;
        }
        div[data-testid="stTabs"] [data-baseweb="tab"][aria-selected="true"] {
            background: #004AAD !important;
            color: #FFFFFF !important;
        }
        </style>''', unsafe_allow_html=True)
        tab_pais, tab_centro = st.tabs(['País / institución', 'Centro'])

        with tab_pais:
            pais_sel = st.selectbox(
                'País / institución',
                [''] + PAISES_ACTIVOS + ['UNODC'],
                format_func=lambda p: '— País / institución —' if p == '' else f"{PAISES_CONFIG[p]['flag']}  {p}",
                key='login_pais', label_visibility='collapsed'
            )
            clave = st.text_input('Contraseña', type='password', key='login_clave',
                                  placeholder='Ingresa tu contraseña')
            if st.button('Ingresar →', width='stretch', key='btn_login'):
                if pais_sel == '':
                    st.error('❌ Selecciona un país o institución.')
                elif _verificar_login(pais_sel, clave):
                    st.session_state['autenticado'] = True
                    st.session_state['rol_pais']    = pais_sel
                    st.rerun()
                else:
                    st.error('❌ Contraseña incorrecta. Intenta nuevamente.')

        with tab_centro:
            correo_centro = st.text_input('Código de centro', key='login_correo_centro',
                                          placeholder='CET039598')
            clave_centro  = st.text_input('Contraseña', type='password', key='login_clave_centro',
                                          placeholder='Ingresa tu contraseña')
            if st.button('Ingresar →', width='stretch', key='btn_login_centro'):
                if not correo_centro or not clave_centro:
                    st.error('❌ Completa el código de centro y la contraseña.')
                else:
                    centro_val, pais_val = _verificar_login_centro(correo_centro, clave_centro)
                    if centro_val:
                        st.session_state['autenticado']  = True
                        st.session_state['rol_centro']   = centro_val
                        st.session_state['rol_pais']     = pais_val
                        st.rerun()
                    else:
                        st.error('❌ Correo o contraseña incorrectos.')

        st.markdown('</div>', unsafe_allow_html=True)

if not st.session_state.get('autenticado', False):
    _mostrar_login()
    # Versión de pipeline/ que está corriendo. La lee el monitor de GitHub
    # Actions (monitor/revisar_app.py) para saber si la app corre código viejo.
    st.caption(f'Versión {_pipeline_version.corta}')
    st.stop()


# ══════════════════════════════════════════════════════════════════════════════
# USUARIO AUTENTICADO
# ══════════════════════════════════════════════════════════════════════════════

# ── Sesión de CENTRO: vista mínima de solo lectura, nunca llega a Corrección ──
if st.session_state.get('rol_centro'):
    centro_actual = st.session_state['rol_centro']
    pais_actual   = st.session_state['rol_pais']

    with st.sidebar:
        st.markdown(f'**Centro:** {centro_actual}')
        st.markdown(f'**País:** {pais_actual}')
        if st.button('🚪 Cerrar sesión', width='stretch', key='btn_logout_centro'):
            for k in ['autenticado', 'rol_centro', 'rol_pais']:
                st.session_state.pop(k, None)
            st.rerun()

    st.markdown(f"""<div class="qalat-hdr">
      <h1>📊 QALAT · Panel del Centro</h1>
      <p style="margin-top:.4rem;font-size:.8rem;color:#9DC3E6;">Sesión activa: <b>{centro_actual}</b> · {pais_actual}</p>
    </div>""", unsafe_allow_html=True)

    df_centro = _cargar_supabase(pais=pais_actual)
    import pandas as _pd
    df_centro = _pd.DataFrame(df_centro)
    df_pais_raw = df_centro.copy()  # sin filtrar, para el motor de reportes (procesar_wide filtra internamente)
    if not df_centro.empty and 'centro' in df_centro.columns:
        df_centro = df_centro[df_centro['centro'].astype(str).str.strip() == str(centro_actual).strip()]

    tab_inicio, tab_segu, tab_rep_centro = st.tabs(['🏠 Inicio', '🚦 Seguimientos', '📊 Reportes'])
    with tab_inicio:
        _render_kpis(df_centro, centro_actual, pais_actual, df_pais_raw)
    with tab_segu:
        _render_semaforo_centro(df_centro, centro_actual)
    with tab_rep_centro:
        _render_reportes_centro(df_pais_raw, centro_actual, RENAME_MAP)

    st.stop()

rol       = st.session_state['rol_pais']
es_unodc  = (rol == 'UNODC')
pais_fijo = None if es_unodc else rol
flag      = PAISES_CONFIG[rol]['flag']
rol_lbl   = f'{flag} {rol}'

# ── Header ────────────────────────────────────────────────────────────────────
st.markdown(f"""<div class="qalat-hdr">
  <h1>📊 QALAT · Monitoreo de Resultados de Tratamiento — Instrumento <span class="instrumento">TOP</span></h1>
  <p>Procesamiento automático TOP · Sube tu Excel, aplica filtros y descarga todos los reportes</p>
  <p style="margin-top:.4rem;font-size:.8rem;color:#9DC3E6;">Sesión activa: <b>{rol_lbl}</b></p>
  <p style="margin-top:.2rem;font-size:.75rem;color:#7fa8cc;">© Rodrigo Portilla · UNODC</p>
</div>""", unsafe_allow_html=True)

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown('### 📋 Pasos')
    st.markdown('1. Selecciona fuente de datos\n2. Aplica filtros (opcional)\n3. Elige reportes\n4. Clic en **Procesar**\n5. Descarga')
    st.markdown('---')
    st.caption(f'QALAT v5.0 · {datetime.now().strftime("%d/%m/%Y")}')
    st.markdown(f'**Sesión:** {rol_lbl}')
    st.markdown('---')
    if st.button('🚪 Cerrar sesión', width='stretch', key='btn_logout'):
        for k in ['autenticado','rol_pais','supabase_path','supabase_df',
                  'filename','result','outputs','seleccion','wide_path','work_dir','raw_path',
                  'corr_registros','corr_editando','corr_confirm_del']:
            st.session_state.pop(k, None)
        # La clave de administrador de claves de centros no sobrevive a la sesión.
        for k in [k for k in st.session_state if str(k).startswith('admin_')]:
            st.session_state.pop(k, None)
        st.rerun()
    st.markdown('---')
    st.markdown(
        '<div style="font-size:.75rem;color:#999;line-height:1.6;">'
        '© Rodrigo Portilla<br><span style="color:#bbb;">UNODC Chile · Proyecto QALAT</span>'
        '</div>', unsafe_allow_html=True
    )

# ══════════════════════════════════════════════════════════════════════════════
# PESTAÑAS
# ══════════════════════════════════════════════════════════════════════════════
# Monte Fénix y Mahanaim son un solo centro cada una: su perfil de institución ya
# es el del centro, así que no administran claves de centros.
SIN_GESTION_DE_CLAVES = {'México Monte Fénix', 'México Mahanaim'}
PAISES_CON_CLAVES = ['Perú', 'Ecuador', 'El Salvador', 'México', 'México CIJ', 'Bolivia', 'Honduras',
                     'República Dominicana']

if es_unodc:
    tab_panel, tab_reportes, tab_correccion, tab_claves, tab_respaldos = st.tabs(
        ['🏠 Panel de gestión', '📊 Reportes', '✏️ Corrección de registros',
         '🔑 Claves de centros', '💾 Respaldos']
    )
else:
    _nombres_tabs = ['🏠 Panel de gestión', '📊 Reportes', '✏️ Corrección de registros']
    if rol not in SIN_GESTION_DE_CLAVES:
        _nombres_tabs.append('🔑 Claves de centros')
    _tabs = st.tabs(_nombres_tabs)
    tab_panel, tab_reportes, tab_correccion = _tabs[:3]
    tab_claves = _tabs[3] if len(_tabs) > 3 else None
    tab_respaldos = None


# ──────────────────────────────────────────────────────────────────────────────
# TAB 0: PANEL DE GESTIÓN
# ──────────────────────────────────────────────────────────────────────────────
with tab_panel:

    # UNODC: selectbox de país arriba; país: usa pais_fijo directo
    if es_unodc:
        col_sel, col_refresh = st.columns([4, 1])
        with col_sel:
            pais_panel = st.selectbox(
                'País a visualizar',
                PAISES_ACTIVOS,
                format_func=lambda p: f"{PAISES_CONFIG[p]['flag']}  {p}",
                key='panel_pais_sb'
            )
        with col_refresh:
            st.markdown('<div style="height:1.7rem"></div>', unsafe_allow_html=True)
            if st.button('🔄 Actualizar', width='stretch', key='panel_refresh_unodc'):
                invalidar_cache_pais()
                st.rerun()
    else:
        pais_panel = pais_fijo
        col_titulo, col_refresh = st.columns([5, 1])
        with col_titulo:
            st.markdown(
                f'<div style="font-size:1.25rem;font-weight:700;color:#1F1F1F;'
                f'padding:.35rem 0;">🏠 Panel de gestión · '
                f'{PAISES_CONFIG[pais_panel]["flag"]} {pais_panel}</div>',
                unsafe_allow_html=True
            )
        with col_refresh:
            st.markdown('<div style="height:.5rem"></div>', unsafe_allow_html=True)
            if st.button('🔄 Actualizar', width='stretch', key='panel_refresh_pais'):
                invalidar_cache_pais()
                st.rerun()

    # Carga automática con manejo de error blindado
    try:
        df_panel = cargar_datos_pais(pais_panel)
    except KeyError:
        st.error('⚠ Las credenciales de Supabase no están configuradas en Secrets.')
        st.stop()
    except Exception as e:
        st.error(f'❌ No se pudieron cargar los datos: {e}')
        if st.button('🔄 Reintentar', key='panel_retry'):
            invalidar_cache_pais()
            st.rerun()
        st.stop()

    if df_panel.empty:
        st.info(f'ℹ Aún no hay registros para {pais_panel} en la base.')
    else:
        # ── Métricas superiores ───────────────────────────────────────────────
        panel_metricas.render(df_panel, pais_panel, centro_id=None)

        st.markdown('<div style="height:.3rem"></div>', unsafe_allow_html=True)

        # ── Semáforo de actividad reciente por centro ─────────────────────────
        panel_semaforo.render(df_panel, pais_panel, centro_id=None)

        st.markdown('<div style="height:.3rem"></div>', unsafe_allow_html=True)

        # ── Registros mensuales (barras + curva acumulada) ────────────────────
        panel_mensuales.render(df_panel, pais_panel, centro_id=None)

        st.markdown('<div style="height:.3rem"></div>', unsafe_allow_html=True)

        # ── Layout: Ranking (col izq, alto) | Seguimiento + Semáforo (col der) ──
        col_rk, col_der = st.columns(2, gap='small')
        with col_rk:
            panel_ranking.render(df_panel, pais_panel, centro_id=None)
        with col_der:
            panel_continuidad.render(df_panel, pais_panel, centro_id=None)
            st.markdown('<div style="height:.4rem"></div>', unsafe_allow_html=True)
            panel_semaforo_seg.render(df_panel, pais_panel, centro_id=None)

        st.markdown('<div style="height:.5rem"></div>', unsafe_allow_html=True)

        # ── Perfil de pacientes al ingreso ────────────────────────────────────
        st.markdown(
            '<div class="seccion-panel">'
            '  <span class="seccion-panel-titulo">Perfil de pacientes al ingreso</span>'
            '  <span class="seccion-panel-linea"></span>'
            '  <span class="seccion-panel-sub">primera evaluación TOP · no incluye seguimientos</span>'
            '</div>',
            unsafe_allow_html=True
        )
        # Regla de 30 días: ingresos que no entran en el perfil, con su motivo.
        panel_fuera_lb.render(df_panel)

        # ── Fila 1: Dona de sexo + Rango de edad ─────────────────────────────
        st.markdown('<div class="panel-fila-1">', unsafe_allow_html=True)
        col_sexo, col_edad = st.columns(2, gap='small')
        with col_sexo:
            panel_piramide.render(df_panel, pais_panel, centro_id=None)
        with col_edad:
            panel_edad.render(df_panel, pais_panel, centro_id=None)
        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('<div style="height:.5rem"></div>', unsafe_allow_html=True)

        # ── Fila 2: Sustancia principal + Días de consumo ─────────────────────
        st.markdown('<div class="panel-fila-2">', unsafe_allow_html=True)
        col_sust, col_dias = st.columns(2, gap='small')
        with col_sust:
            panel_sustancia.render(df_panel, pais_panel, centro_id=None)
        with col_dias:
            panel_dias_consumo.render(df_panel, pais_panel, centro_id=None)
        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('<div style="height:.5rem"></div>', unsafe_allow_html=True)

        # ── Fila 3: Transgresión + Salud y Calidad de Vida ───────────────────
        st.markdown('<div class="panel-fila-3">', unsafe_allow_html=True)
        col_trans, col_salud = st.columns(2, gap='small')
        with col_trans:
            panel_transgresion.render(df_panel, pais_panel, centro_id=None)
        with col_salud:
            panel_salud.render(df_panel, pais_panel, centro_id=None)
        st.markdown('</div>', unsafe_allow_html=True)

        st.markdown('<div style="height:.5rem"></div>', unsafe_allow_html=True)

        # ── Reporte de avance por centro ──────────────────────────────────────
        with st.container(border=True):
            st.markdown(
                '<div style="font-size:.92rem;font-weight:600;color:#1F1F1F;'
                'padding:.02rem .1rem .18rem .1rem;">📊&nbsp;&nbsp;Reporte de avance por centro</div>'
                '<div style="font-size:.72rem;color:#777;padding:0 .1rem .3rem .1rem;">'
                'Excel consolidado · una fila por centro con ingresos, aplicación del TOP de seguimiento y actividad'
                '</div>',
                unsafe_allow_html=True,
            )
            panel_avance_centros.boton_descarga(df_panel, pais_panel)


# ──────────────────────────────────────────────────────────────────────────────
# TAB 1: REPORTES
# ──────────────────────────────────────────────────────────────────────────────
with tab_reportes:

    # ── CSS especifico del tab Reportes ──────────────────────────────────
    st.markdown("""
    <style>
    .rep-section-title {font-size:1rem;font-weight:700;color:#004AAD;margin:1.2rem 0 .15rem 0;}
    .rep-section-sub   {font-size:.75rem;color:#888;margin-bottom:.7rem;}
    .rep-quick-card    {background:white;border:1px solid #E5E5E5;border-radius:10px;
                        padding:1rem 1.2rem;display:flex;align-items:center;gap:1rem;margin-bottom:.3rem;}
    .rep-quick-icon    {font-size:2rem;flex-shrink:0;}
    .rep-quick-title   {font-size:.95rem;font-weight:700;color:#1F3864;}
    .rep-quick-desc    {font-size:.75rem;color:#666;}
    .rep-card          {background:white;border:1px solid #E5E5E5;border-radius:10px;
                        padding:0 1.1rem 1.1rem 1.1rem;overflow:hidden;position:relative;}
    .rep-card-accent   {height:4px;margin:0 -1.1rem 1rem -1.1rem;}
    .rep-card-icon     {width:36px;height:36px;border-radius:8px;display:flex;
                        align-items:center;justify-content:center;margin-bottom:.6rem;
                        font-size:1.1rem;}
    .rep-card-title    {font-size:.95rem;font-weight:700;color:#1F3864;margin-bottom:.2rem;}
    .rep-card-desc     {font-size:.78rem;color:#666;min-height:2.5rem;}
    .rep-tag           {display:inline-block;font-size:.68rem;font-weight:700;
                        padding:.15rem .5rem;border-radius:20px;margin-left:.4rem;vertical-align:middle;}
    .rep-tag-top1      {background:#E8F0FE;color:#004AAD;}
    .rep-tag-top12     {background:#E6F4EA;color:#1D9E75;}
    .rep-filtros-box   {background:#F8FAFD;border:1px solid #E5E5E5;border-radius:10px;
                        padding:.9rem 1.1rem;margin:.5rem 0 .8rem 0;}
    .rep-filtros-label {font-size:.72rem;font-weight:600;color:#888;
                        text-transform:uppercase;letter-spacing:.05em;margin-bottom:.25rem;}
    </style>
    """, unsafe_allow_html=True)

    # ── Carga automatica desde Supabase ───────────────────────────────────────
    if 'supabase_path' not in st.session_state:
        try:
            _pais_carga = pais_fijo if not es_unodc else None
            _registros  = _cargar_supabase(_pais_carga)
            if _registros:
                _df_sb = pd.DataFrame(_registros)
                _df_sb = _df_sb.rename(columns={k: v for k, v in RENAME_MAP.items() if k in _df_sb.columns})
                _tmp = tempfile.NamedTemporaryFile(suffix='.xlsx', delete=False)
                _df_sb.to_excel(_tmp.name, index=False)
                _tmp.close()
                st.session_state['supabase_path'] = _tmp.name
                st.session_state['supabase_df']   = _df_sb
                st.session_state['filename']       = f'Supabase_{pais_fijo if not es_unodc else "Todos"}'
        except Exception:
            pass

    supabase_data     = st.session_state.get('supabase_df')
    # Un país recién sumado (Bolivia, 2026-11-24) entra sin ningún TOP: se dice
    # en castellano en vez de dejar la pestaña con "0 registros" y sin botones.
    if supabase_data is None:
        st.info(f'ℹ Aún no hay registros para {pais_fijo or "ningún país"} en la base. '
                'Los reportes se activan cuando los centros carguen sus primeros TOP.')
    filtro_centro_val = None
    fecha_desde_val   = None
    fecha_hasta_val   = None

    # ── Encabezado: fuente + boton actualizar ─────────────────────────────
    _n_reg = len(supabase_data) if supabase_data is not None else 0
    _hcol1, _hcol2 = st.columns([3, 1])
    with _hcol1:
        st.markdown(
            f'<div style="display:flex;align-items:center;gap:.8rem;padding:.3rem 0;">'
            f'  <span style="background:#E8F0FE;color:#004AAD;font-size:.78rem;font-weight:600;'
            f'  padding:.3rem .8rem;border-radius:20px;">&#128452; Base actual (Supabase)</span>'
            f'  <span style="color:#888;font-size:.8rem;">carga automatica al entrar &nbsp;&middot;&nbsp;'
            f'  <b style="color:#1F3864">{_n_reg:,}</b> registros cargados</span>'
            f'</div>',
            unsafe_allow_html=True
        )
    with _hcol2:
        if st.button('Actualizar datos', width='stretch', key='rep_refresh'):
            for _k in ['supabase_path','supabase_df','filename','result','outputs','wide_path','work_dir']:
                st.session_state.pop(_k, None)
            st.rerun()

    st.markdown('<div style="height:.4rem"></div>', unsafe_allow_html=True)

    # ── Descargas rapidas ─────────────────────────────────────────────────
    st.markdown(
        '<div class="rep-section-title">Descargas rapidas</div>'
        '<div class="rep-section-sub">archivos maestros con toda la informacion sin filtros</div>',
        unsafe_allow_html=True
    )
    st.markdown(
        '<div class="rep-quick-card">'
        '  <div class="rep-quick-icon">&#128452;</div>'
        '  <div>'
        '    <div class="rep-quick-title">Base Wide completa</div>'
        '    <div class="rep-quick-desc">Excel con 6 hojas &middot; Wide, Resumen, Alertas, Calidad, Por Centro, Pendientes &middot; '
        'descarga antes de generar reportes si los datos cambiaron</div>'
        '  </div>'
        '</div>',
        unsafe_allow_html=True
    )
    if supabase_data is not None:
        if st.button('Generar y descargar Base Wide', key='q_wide', width='stretch'):
            with st.spinner('Generando Base Wide...'):
                try:
                    _rq = procesar_wide(st.session_state['supabase_path'])
                    st.session_state['dl_quick_wide'] = _rq['excel_bytes'].getvalue()
                except Exception as _e:
                    if es_falta_de_datos(_e):
                        st.info(str(_e))
                    else:
                        st.error(f'Error: {_e}')
        if 'dl_quick_wide' in st.session_state:
            st.download_button('Descargar Base Wide (.xlsx)',
                data=st.session_state['dl_quick_wide'],
                file_name=f'TOP_Base_Wide_{datetime.now().strftime("%Y-%m-%d")}.xlsx',
                mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                width='stretch', key='save_wide')

    st.markdown('<div style="height:.8rem"></div>', unsafe_allow_html=True)

    # ── Filtros ───────────────────────────────────────────────────────────
    st.markdown('<div class="rep-filtros-box">', unsafe_allow_html=True)
    st.markdown(
        '<div style="font-size:.8rem;font-weight:600;color:#555;margin-bottom:.5rem;">'
        'Filtros para reportes analiticos</div>',
        unsafe_allow_html=True
    )
    centros_disponibles = []
    if supabase_data is not None:
        for _cc in ['Codigo del centro de tratamiento', 'Código del centro de tratamiento']:
            if _cc in supabase_data.columns:
                centros_disponibles = sorted(supabase_data[_cc].dropna().astype(str).str.strip().unique().tolist())
                break

    MESES     = ['Ene','Feb','Mar','Abr','May','Jun','Jul','Ago','Sep','Oct','Nov','Dic']
    _hoy_rep  = datetime.now()
    _anio_act = _hoy_rep.year
    _mes_idx  = _hoy_rep.month - 1

    _fc1, _fc2 = st.columns([1.2, 2.5])
    with _fc1:
        st.markdown('<div class="rep-filtros-label">Centro</div>', unsafe_allow_html=True)
        _opts = ['Todos los centros'] + centros_disponibles
        _sel  = st.selectbox('Centro', _opts, label_visibility='collapsed', key='rep_centro')
        if _sel != 'Todos los centros':
            filtro_centro_val = _sel

    # Período por defecto: desde el mes del primer TOP del país (o del centro
    # elegido) hasta el mes actual, y los años desde el del primer TOP. Sin
    # datos, el mes actual. Ver DECISIONES.md, "El período de los reportes
    # parte en el primer TOP".
    _anio_ini, _mes_ini = primer_mes_top(supabase_data, filtro_centro_val) or (_anio_act, _hoy_rep.month)
    _anio_ini = min(_anio_ini, _anio_act)
    _anios    = list(range(_anio_ini, _anio_act + 1))
    _idx_a    = len(_anios) - 1
    # Una clave por centro: al cambiar de centro, el período vuelve a su
    # valor por defecto y la lista de años nunca queda con un año que no tiene.
    _clave_per = filtro_centro_val or 'todos'
    with _fc2:
        _fd1, _fd2 = st.columns(2)
        with _fd1:
            st.markdown('<div class="rep-filtros-label">Desde</div>', unsafe_allow_html=True)
            _cc1, _cc2 = st.columns(2)
            with _cc1: mes_d  = st.selectbox('M',  MESES, index=_mes_ini - 1, label_visibility='collapsed', key=f'rep_mes_d_{_clave_per}')
            with _cc2: anio_d = st.selectbox('A',  _anios, index=0,      label_visibility='collapsed', key=f'rep_anio_d_{_clave_per}')
        with _fd2:
            st.markdown('<div class="rep-filtros-label">Hasta</div>', unsafe_allow_html=True)
            _cc3, _cc4 = st.columns(2)
            with _cc3: mes_h  = st.selectbox('M2', MESES,  index=_mes_idx, label_visibility='collapsed', key=f'rep_mes_h_{_clave_per}')
            with _cc4: anio_h = st.selectbox('A2', _anios, index=_idx_a,   label_visibility='collapsed', key=f'rep_anio_h_{_clave_per}')
    _usar_per = st.checkbox('Aplicar filtro de periodo', value=False, key='rep_periodo')
    if _usar_per:
        fecha_desde_val = f'{anio_d}-{MESES.index(mes_d)+1:02d}'
        fecha_hasta_val = f'{anio_h}-{MESES.index(mes_h)+1:02d}'
    st.markdown('</div>', unsafe_allow_html=True)
    st.markdown('<div style="height:.8rem"></div>', unsafe_allow_html=True)

    # ── Helper para cards de reporte ──────────────────────────────────────
    # Mapa de íconos SVG inline por tipo de reporte
    _ICONOS_SVG = {
        'excel': (
            '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#1D7C3F" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
            '<rect x="3" y="3" width="18" height="18" rx="2"/>'
            '<line x1="3" y1="9" x2="21" y2="9"/><line x1="3" y1="15" x2="21" y2="15"/>'
            '<line x1="9" y1="9" x2="9" y2="21"/><line x1="15" y1="9" x2="15" y2="21"/>'
            '</svg>'
        ),
        'word': (
            '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#2B579A" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
            '<path d="M14 2H6a2 2 0 0 0-2 2v16a2 2 0 0 0 2 2h12a2 2 0 0 0 2-2V8z"/>'
            '<polyline points="14 2 14 8 20 8"/>'
            '<line x1="8" y1="13" x2="16" y2="13"/><line x1="8" y1="17" x2="16" y2="17"/>'
            '<line x1="8" y1="9" x2="10" y2="9"/>'
            '</svg>'
        ),
        'pptx': (
            '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="#C43E1C" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
            '<rect x="2" y="3" width="20" height="14" rx="2"/>'
            '<line x1="8" y1="21" x2="16" y2="21"/><line x1="12" y1="17" x2="12" y2="21"/>'
            '<polyline points="7 10 10 7 13 10 17 7"/>'
            '</svg>'
        ),
    }
    _ICON_BG = {'excel': '#E6F4EC', 'word': '#E8EEF8', 'pptx': '#FAEAE6'}

    def _tipo_card(key):
        if 'excel' in key or 'wide' in key: return 'excel'
        if 'word'  in key or 'pdf' in key:  return 'word'
        return 'pptx'

    def _rep_card(col, key, icono, label, desc, btn_color='#1D9E75'):
        _tipo  = _tipo_card(key)
        _svg   = _ICONOS_SVG[_tipo]
        _ibg   = _ICON_BG[_tipo]
        with col:
            st.markdown(
                f'<div class="rep-card">'
                f'  <div class="rep-card-accent" style="background:{btn_color};"></div>'
                f'  <div class="rep-card-icon" style="background:{_ibg};">{_svg}</div>'
                f'  <div class="rep-card-title">{label}</div>'
                f'  <div class="rep-card-desc">{desc}</div>'
                f'</div>',
                unsafe_allow_html=True
            )
            st.markdown('<div style="height:.3rem"></div>', unsafe_allow_html=True)
            if supabase_data is not None:
                st.markdown(
                    f'<style>'
                    f'.btn-wrap-{key} button{{'
                    f'background:{btn_color} !important;color:white !important;'
                    f'border:none !important;font-weight:600 !important;}}'
                    f'.btn-wrap-{key} button:hover{{opacity:.88 !important;'
                    f'background:{btn_color} !important;}}'
                    f'</style>'
                    f'<div class="btn-wrap-{key}">',
                    unsafe_allow_html=True
                )
                if st.button(f'Descargar {label}', key=f'btn_{key}', width='stretch'):
                    with st.spinner(f'Generando {label}...'):
                        try:
                            _wr = procesar_wide(st.session_state['supabase_path'],
                                               filtro_centro=filtro_centro_val,
                                               fecha_desde=fecha_desde_val,
                                               fecha_hasta=fecha_hasta_val)
                            _wd = tempfile.mkdtemp(prefix='qalat_')
                            _wp = os.path.join(_wd, 'TOP_Base_Wide.xlsx')
                            with open(_wp, 'wb') as _f: _f.write(_wr['excel_bytes'].getvalue())
                            _buf, _fn, _mi = run_script(key, _wp, filtro_centro=filtro_centro_val)
                            st.session_state[f'dl_{key}'] = (_buf, _fn, _mi)
                        except Exception as _e:
                            # Que un centro todavía no tenga datos suficientes no
                            # es una falla: se avisa como nota, no como error.
                            if es_falta_de_datos(_e):
                                st.info(str(_e))
                            else:
                                st.error(f'Error: {_e}')
                st.markdown('</div>', unsafe_allow_html=True)
                if f'dl_{key}' in st.session_state:
                    _b, _f2, _m = st.session_state[f'dl_{key}']
                    st.download_button(f'Guardar {label} (.xlsx/.docx/.pptx)',
                        data=_b.getvalue(), file_name=_f2, mime=_m,
                        width='stretch', key=f'save_{key}')
            else:
                st.caption('Sin datos cargados')

    # ── Reportes de ingreso ───────────────────────────────────────────────
    st.markdown(
        '<div class="rep-section-title">Reportes de ingreso '
        '<span class="rep-tag rep-tag-top1">TOP1</span></div>'
        '<div class="rep-section-sub">caracterizacion de los pacientes al momento del ingreso</div>',
        unsafe_allow_html=True
    )
    _ri1, _ri2, _ri3 = st.columns(3, gap='small')
    _rep_card(_ri1, 'caract_excel', '&#128215;', 'Excel',
              '11 hojas con tablas de perfil, sustancias, transgresion, homogresion')
    _rep_card(_ri2, 'pdf_caract',  '&#128216;', 'Word',
              '4 secciones narrativas con graficos y tablas para informe institucional',
              btn_color='#2B579A')
    _rep_card(_ri3, 'pptx_caract', '&#128214;', 'PowerPoint',
              '6 diapositivas ejecutivas para presentar a autoridad institucional',
              btn_color='#D24726')

    st.markdown('<div style="height:.8rem"></div>', unsafe_allow_html=True)

    # ── Reportes de seguimiento ───────────────────────────────────────────
    st.markdown(
        '<div class="rep-section-title">Reportes de seguimiento '
        '<span class="rep-tag rep-tag-top12">TOP1 vs TOP2</span></div>'
        '<div class="rep-section-sub">analisis comparativo entre ingreso y segunda evaluacion</div>',
        unsafe_allow_html=True
    )
    _rs1, _rs2, _rs3 = st.columns(3, gap='small')
    _rep_card(_rs1, 'seg_excel', '&#128215;', 'Excel',
              'Tablas comparativas TOP1 vs TOP2 con cambios porcentuales por dimension')
    _rep_card(_rs2, 'pdf_seg',  '&#128216;', 'Word',
              'Analisis narrativo de evolucion entre ingreso y seguimiento',
              btn_color='#2B579A')
    _rep_card(_rs3, 'pptx_seg', '&#128214;', 'PowerPoint',
              '6 diapositivas con evolucion visual entre TOP1 y TOP2',
              btn_color='#D24726')

    st.markdown('<div style="height:1rem"></div>', unsafe_allow_html=True)

    if 'result' in st.session_state:
        R    = st.session_state['result']
        s    = R['stats']; wide = R['wide']
        fc   = R.get('filtro_centro'); fd = R.get('fecha_desde'); fh = R.get('fecha_hasta')
        filtro_str = (f' · Centro: {fc}' if fc else '') + (f' · {fd} → {fh}' if fd else '')

        st.markdown('---')
        st.markdown(f'<div class="sec">📊 Resultados — {R["periodo"]}{filtro_str}</div>', unsafe_allow_html=True)

        k1,k2,k3,k4,k5,k6 = st.columns(6)
        for col,lbl,val,sub,cls in [
            (k1,'Pacientes únicos',       s['N_total'],   '',                           ''),
            (k2,'Con seguimiento TOP2',   s['N_top2'],    f"{s['pct_top2']}% de {s.get('N_elig',0)} elegibles", ''),
            (k3,'Elegibles sin TOP2',     s['N_solo1'],   'pendientes de seguimiento',  ''),
            (k4,'Valores corregidos',     s['N_alertas'], '', 'red' if s['N_alertas'] else 'green'),
            (k5,'🔴 Urgentes (90+ días)', s['n_rojo'],    '',                           'red'),
            (k6,'🟠 Próximos (60–89d)',   s['n_naranja'], '',                           'orange'),
        ]:
            with col:
                st.markdown(f'<div class="kpi {cls}"><div class="kpi-lbl">{lbl}</div>'
                            f'<div class="kpi-val">{val}</div>'
                            f'{"<div class=kpi-sub>"+sub+"</div>" if sub else ""}</div>',
                            unsafe_allow_html=True)

        if s.get('seg_nota'):
            st.markdown(f'<div style="font-size:.78rem;color:#888;margin:.25rem 0 .1rem;">ℹ {s["seg_nota"]}</div>',
                        unsafe_allow_html=True)

        centros = R.get('centros', [])
        if centros and not fc:
            st.markdown('<div class="sec">🏥 Resumen por Centro / Servicio de Tratamiento</div>', unsafe_allow_html=True)
            df_c = pd.DataFrame(centros)
            df_c.columns = ['Centro','Aplicaciones','Elegibles (90+d)','Con TOP2','Sin TOP2 (pendientes)','Valores corregidos']
            rows_html = ''
            for i, row in df_c.iterrows():
                is_total = str(row.iloc[0]) == 'TOTAL'
                bg = f'background:{NAVY};color:white;font-weight:700;' if is_total else \
                     ('background:#EEF4FB;' if i%2==0 else 'background:white;')
                cells = ''
                for j, val in enumerate(row):
                    align  = 'left' if j==0 else 'center'
                    corr   = (j==5 and not is_total and int(val)>0)
                    color  = 'white' if is_total else (RED if corr else '#333')
                    weight = 'font-weight:700;' if is_total or corr else ''
                    cells += f'<td style="padding:7px 12px;text-align:{align};color:{color};{weight}">{val}</td>'
                rows_html += f'<tr style="{bg}">{cells}</tr>'
            hdrs = ''.join(f'<th style="padding:9px 12px;text-align:{"left" if i==0 else "center"};'
                           f'background:{NAVY};color:white;font-size:.85rem;">{c}</th>'
                           for i,c in enumerate(df_c.columns))
            st.markdown(f'<div style="overflow-x:auto"><table style="width:100%;border-collapse:collapse;'
                        f'font-family:Calibri,sans-serif;font-size:.9rem;">'
                        f'<thead><tr>{hdrs}</tr></thead><tbody>{rows_html}</tbody></table></div>',
                        unsafe_allow_html=True)

        st.markdown('<div class="sec">📈 Análisis visual</div>', unsafe_allow_html=True)
        gc1,gc2,gc3 = st.columns(3)
        sv=[s['n_verde'],s['n_naranja'],s['n_rojo']]
        sl=['Pendientes <60d','Pendientes 60-89d','Urgentes 90+d']; sc=[GREEN,ORANGE,RED]
        sv_f=[v for v in sv if v>0]; sl_f=[l for l,v in zip(sl,sv) if v>0]; sc_f=[c for c,v in zip(sc,sv) if v>0]
        sust=s.get('sust_dist',{})
        sd=pd.DataFrame(list(sust.items()),columns=['S','n']).sort_values('n') if sust else pd.DataFrame()
        colors_s=[MID if i%2==0 else ACCENT for i in range(len(sd))]

        with gc1:
            fig,ax=plt.subplots(figsize=(4.5,3.2))
            bars=ax.bar(['Con TOP2','Sin TOP2'],[s['N_top2'],s['N_solo1']],color=[MID,'#CCC'],width=.5)
            for b,v in zip(bars,[s['N_top2'],s['N_solo1']]):
                ax.text(b.get_x()+b.get_width()/2.,b.get_height()+.5,str(v),
                        ha='center',va='bottom',fontsize=11,fontweight='bold',color=NAVY)
            ax.set_title('Estado de seguimiento',fontsize=11,color=NAVY,fontweight='bold',pad=8)
            ax.set_facecolor('#F8FAFD'); fig.patch.set_facecolor('#F8FAFD')
            ax.spines[['top','right','left']].set_visible(False); ax.yaxis.set_visible(False)
            plt.tight_layout(); st.pyplot(fig); plt.close()

        with gc2:
            fig,ax=plt.subplots(figsize=(4.5,3.2))
            if sv_f:
                w,_,at=ax.pie(sv_f,colors=sc_f,autopct='%1.0f%%',startangle=90,
                    wedgeprops={'edgecolor':'white','linewidth':1.5},textprops={'fontsize':9})
                for a in at: a.set_color('white'); a.set_fontweight('bold')
                ax.legend(w,[f'{l} ({v})' for l,v in zip(sl_f,sv_f)],
                    loc='lower center',bbox_to_anchor=(.5,-.3),fontsize=7.5,ncol=2,frameon=False)
            ax.set_title('Semáforo de seguimiento',fontsize=11,color=NAVY,fontweight='bold',pad=8)
            fig.patch.set_facecolor('#F8FAFD'); plt.tight_layout(); st.pyplot(fig); plt.close()

        with gc3:
            fig,ax=plt.subplots(figsize=(4.5,3.2))
            if not sd.empty:
                ax.barh(sd['S'],sd['n'],color=colors_s,height=.6)
                tot=sd['n'].sum()
                for b,v in zip(ax.patches,sd['n']):
                    ax.text(b.get_width()+.3,b.get_y()+b.get_height()/2,
                            f'{v} ({round(v/tot*100,1) if tot else 0}%)',va='center',fontsize=8,color=NAVY)
                ax.spines[['top','right','bottom']].set_visible(False); ax.xaxis.set_visible(False)
            else:
                ax.text(.5,.5,'Sustancia no detectada',ha='center',va='center',
                        transform=ax.transAxes,fontsize=10,color='#888')
            ax.set_title('Sustancia principal (TOP1)',fontsize=11,color=NAVY,fontweight='bold',pad=8)
            ax.set_facecolor('#F8FAFD'); fig.patch.set_facecolor('#F8FAFD')
            plt.tight_layout(); st.pyplot(fig); plt.close()

        pend = wide[wide['Alerta_TOP2'].isin(['🟠 60-89 dias','🔴 90+ dias'])].copy()
        if len(pend):
            st.markdown('<div class="sec">🚨 Pendientes urgentes</div>', unsafe_allow_html=True)
            pend = pend.loc[:,~pend.columns.duplicated()]
            id_c  = wide.columns[0]; cs=[id_c]
            col_c = next((c for c in pend.columns if 'centro' in c.lower() and '_TOP1' in c), None)
            col_f = next((c for c in pend.columns if 'fecha entrevista' in c.lower() and '_TOP1' in c), None)
            if col_c: cs.append(col_c)
            if col_f: cs.append(col_f)
            cs += ['Dias_desde_TOP1','Alerta_TOP2']
            cs  = list(dict.fromkeys(c for c in cs if c in pend.columns))
            tab = pend[cs].copy()
            tab['_o'] = tab['Alerta_TOP2'].apply(lambda x: 0 if '90' in str(x) else 1)
            tab = tab.sort_values(['_o','Dias_desde_TOP1'],ascending=[True,False]).drop(columns='_o')
            st.dataframe(tab.head(30), width='stretch', height=280)

        with st.expander('📋 Log de procesamiento'):
            for log in R['logs']: st.text(log)

        st.markdown('---')
        st.markdown('<div class="sec">⬇️ Descargar reportes</div>', unsafe_allow_html=True)

        fname_base = os.path.splitext(st.session_state.get('filename','base'))[0]
        if fc:  fname_base += f'_{fc}'
        if fd:  fname_base += f'_{fd}_{fh}'
        today_str = datetime.now().strftime('%Y-%m-%d')
        outputs   = st.session_state.get('outputs',{})
        sel       = st.session_state.get('seleccion',{})

        d1,d2,d3 = st.columns(3)
        with d1:
            st.markdown('<div class="outcard"><h4>📊 Base Wide completa</h4>'
                        '<p>6 hojas: Wide · Resumen · Alertas · Calidad · Por Centro · Pendientes</p></div>',
                        unsafe_allow_html=True)
            st.download_button('⬇️ Base Wide (.xlsx)',
                data=R['excel_bytes'].getvalue(),
                file_name=f'TOP_Base_Wide_{fname_base}_{today_str}.xlsx',
                mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                width='stretch', key='dl_wide')

        for key,col,dlkey in [('caract_excel',d2,'dl_ce'),('seg_excel',d3,'dl_se')]:
            o=outputs.get(key,{}); lbl,fmt,desc=LABELS[key]
            with col:
                st.markdown(f'<div class="outcard"><h4>{lbl}</h4><p>{desc}</p></div>', unsafe_allow_html=True)
                if not sel.get(key,False):    st.caption('No seleccionado')
                elif o.get('ok'):             st.download_button(f'⬇️ {fmt}',data=o['buf'].getvalue(),
                                                  file_name=o['fname'],mime=o['mime'],width='stretch',key=dlkey)
                else:                         st.warning(f"⚠️ {o.get('error','Error')[:100]}")

        st.markdown('---')
        d4,d5 = st.columns(2)
        for key,col,dlkey in [('pdf_caract',d4,'dl_pc'),('pdf_seg',d5,'dl_ps')]:
            o=outputs.get(key,{}); lbl,fmt,desc=LABELS[key]
            with col:
                st.markdown(f'<div class="outcard"><h4>{lbl}</h4><p>{desc}</p></div>', unsafe_allow_html=True)
                if not sel.get(key,False):    st.caption('No seleccionado')
                elif o.get('ok'):             st.download_button(f'⬇️ {fmt}',data=o['buf'].getvalue(),
                                                  file_name=o['fname'],mime=o['mime'],width='stretch',key=dlkey)
                else:                         st.warning(f"⚠️ {o.get('error','Error')[:100]}")

        st.markdown('---')
        d6,d7 = st.columns(2)
        for key,col,dlkey in [('pptx_caract',d6,'dl_ppc'),('pptx_seg',d7,'dl_pps')]:
            o=outputs.get(key,{}); lbl,fmt,desc=LABELS[key]
            with col:
                st.markdown(f'<div class="outcard"><h4>{lbl}</h4><p>{desc}</p></div>', unsafe_allow_html=True)
                if not sel.get(key,False):    st.caption('No seleccionado')
                elif o.get('ok'):             st.download_button(f'⬇️ {fmt}',data=o['buf'].getvalue(),
                                                  file_name=o['fname'],mime=o['mime'],width='stretch',key=dlkey)
                else:                         st.warning(f"⚠️ {o.get('error','Error')[:100]}")

        # ── Distribución por centros ──────────────────────────────────────────
        if 'wide_path' in st.session_state and not filtro_centro_val:
            st.markdown('---')
            st.markdown('<div class="sec">📦 Distribución por centros</div>', unsafe_allow_html=True)
            st.markdown(
                '<div style="background:#EEF4FB;border-left:4px solid #2E75B6;'
                'padding:.8rem 1.2rem;border-radius:6px;margin-bottom:1rem;">'
                '<b>¿Qué genera este botón?</b><br>'
                'Un archivo <b>.zip</b> con una carpeta por cada centro. '
                'Cada carpeta incluye la base Wide filtrada + los reportes seleccionados.'
                '</div>', unsafe_allow_html=True
            )
            st.markdown('**Selecciona qué incluir en cada paquete:**')
            dc1, dc2, dc3 = st.columns(3)
            with dc1:
                d_ce = st.checkbox('📋 Excel caracterización', value=True,  key='d_ce')
                d_se = st.checkbox('📋 Excel seguimiento',     value=True,  key='d_se')
            with dc2:
                d_pc = st.checkbox('📄 Word caracterización',  value=True,  key='d_pc')
                d_ps = st.checkbox('📄 Word seguimiento',      value=True,  key='d_ps')
            with dc3:
                d_ppc = st.checkbox('📑 PPT caracterización',  value=False, key='d_ppc')
                d_pps = st.checkbox('📑 PPT seguimiento',      value=False, key='d_pps')

            keys_dist = [k for k,v in {
                'caract_excel':d_ce,'seg_excel':d_se,
                'pdf_caract':d_pc,'pdf_seg':d_ps,
                'pptx_caract':d_ppc,'pptx_seg':d_pps,
            }.items() if v]

            n_centros = len(centros_disponibles)
            st.caption(f'Se generarán **{n_centros} carpetas** — una por cada centro detectado')

            if st.button('📦 Generar paquetes por centro', width='stretch', key='btn_dist'):
                wide_path_dist = st.session_state['wide_path']
                status_box = st.empty()
                prog_dist  = st.progress(0, text='Iniciando...')
                def _cb(i, total, centro):
                    pct = i/total if total else 1
                    txt = f'Procesando centro {i+1}/{total}: {centro}' if centro != 'listo' else '✅ ZIP generado'
                    prog_dist.progress(pct, text=txt); status_box.info(txt)
                try:
                    with st.spinner('Generando paquetes — esto puede tomar varios minutos...'):
                        zip_buf = run_paquetes_centros(
                            wide_path_dist, keys_sel=keys_dist,
                            progress_cb=_cb, raw_input_path=st.session_state.get('raw_path')
                        )
                    today_str = datetime.now().strftime('%Y-%m-%d')
                    prog_dist.progress(1.0, text='✅ Listo')
                    status_box.success(f'✅ ZIP generado con {n_centros} carpetas · {len(keys_dist)} reportes por centro')
                    st.download_button(
                        label=f'⬇️ Descargar ZIP ({n_centros} centros)',
                        data=zip_buf.getvalue(),
                        file_name=f'QALAT_Paquetes_Centros_{today_str}.zip',
                        mime='application/zip',
                        width='stretch', key='dl_dist'
                    )
                except Exception as e:
                    st.error(f'❌ Error generando paquetes: {e}')




# ──────────────────────────────────────────────────────────────────────────────
# TAB 2: CORRECCIÓN DE REGISTROS — dentro de la app, con bitácora
# ──────────────────────────────────────────────────────────────────────────────
# Desde el 2026-11-01 la corrección se hace aquí y no en los formularios públicos:
# la base ya no acepta modificaciones con la llave pública. Cada gobierno corrige
# solo registros de su país, con motivo, y cada cambio queda en top_correcciones.
# Ver DECISIONES.md, "Los registros se corrigen dentro de la app, con bitácora".
PAISES_CORRECCION = ['Perú', 'Ecuador', 'El Salvador', 'México', 'México CIJ',
                     'México Monte Fénix', 'México Mahanaim', 'Bolivia', 'Honduras',
                     'República Dominicana']


def _tras_corregir():
    """Después de una corrección, el panel y los reportes vuelven a leer la base."""
    invalidar_cache_pais()
    # Las mismas que limpia el botón "Actualizar datos" de Reportes, más la descarga rápida.
    for _k in ('supabase_path', 'supabase_df', 'filename', 'result', 'outputs', 'wide_path',
               'work_dir', 'dl_quick_wide'):
        st.session_state.pop(_k, None)

with tab_correccion:
    if es_unodc:
        _pais_corr = st.selectbox('Corregir registros de:', PAISES_CORRECCION, key='corr_pais_sel')
    else:
        _pais_corr = rol
    if _pais_corr in PAISES_CORRECCION:
        _render_correccion(_pais_corr, etiquetas=RENAME_MAP,
                           realizado_por='UNODC' if es_unodc else f'gobierno:{rol}',
                           al_guardar=_tras_corregir)
    else:
        st.info('La corrección de registros no está disponible para este perfil.')


# ══════════════════════════════════════════════════════════════════════════════
# CLAVES DE CENTROS: cada gobierno administra las de sus centros
# ══════════════════════════════════════════════════════════════════════════════
if tab_claves is not None:
    with tab_claves:
        if es_unodc:
            _pais_claves = st.selectbox('Administrar claves de:', PAISES_CON_CLAVES,
                                        key='claves_pais_sel')
        else:
            _pais_claves = rol
        _render_claves(_pais_claves)


# ══════════════════════════════════════════════════════════════════════════════
# TAB 3: RESPALDOS (solo UNODC)
# ══════════════════════════════════════════════════════════════════════════════
if es_unodc and tab_respaldos is not None:
    with tab_respaldos:
        st.markdown(
            '<div style="background:#E3F2FD;border-left:4px solid #1F3864;'
            'padding:.8rem 1.2rem;border-radius:6px;margin-bottom:1.2rem;font-size:.88rem;">'
            '<b>💾 Módulo exclusivo UNODC.</b> Permite generar respaldos completos '
            'de la base de datos QALAT. El respaldo Excel se descarga a tu computador '
            'y se guarda donde tú decidas. El snapshot en Supabase queda en la base '
            'como copia de seguridad interna (retención automática de 12 semanas).'
            '</div>',
            unsafe_allow_html=True
        )

        st.markdown('<div class="sec">📊 Estado actual</div>', unsafe_allow_html=True)
        try:
            stats = _stats_backup()
        except Exception as e:
            st.error(f'No se pudo cargar el panel de estado: {e}')
            stats = {}

        col1, col2, col3, col4 = st.columns(4)

        with col1:
            n_vivos = stats.get('num_registros_vivos')
            st.markdown(
                f'<div class="kpi"><div class="kpi-lbl">Registros vivos</div>'
                f'<div class="kpi-val">{n_vivos if n_vivos is not None else "—"}</div>'
                f'<div class="kpi-sub">en top_registros</div></div>',
                unsafe_allow_html=True
            )

        with col2:
            us = stats.get('ultimo_snapshot')
            if us:
                fecha_str = us['fecha'][:16].replace('T', ' ')
                subtxt = f'{us["num_registros"]} registros'
            else:
                fecha_str = 'Nunca'
                subtxt = 'Sin snapshots aún'
            st.markdown(
                f'<div class="kpi green"><div class="kpi-lbl">Último snapshot Supabase</div>'
                f'<div class="kpi-val" style="font-size:1.1rem;">{fecha_str}</div>'
                f'<div class="kpi-sub">{subtxt}</div></div>',
                unsafe_allow_html=True
            )

        with col3:
            n_snap = stats.get('num_snapshots_vivos')
            st.markdown(
                f'<div class="kpi"><div class="kpi-lbl">Snapshots almacenados</div>'
                f'<div class="kpi-val">{n_snap if n_snap is not None else "—"}</div>'
                f'<div class="kpi-sub">retención: 12 semanas</div></div>',
                unsafe_allow_html=True
            )

        with col4:
            ue = stats.get('ultimo_excel')
            if ue:
                fecha_str = ue['fecha'][:16].replace('T', ' ')
            else:
                fecha_str = 'Nunca'
            st.markdown(
                f'<div class="kpi orange"><div class="kpi-lbl">Última descarga Excel</div>'
                f'<div class="kpi-val" style="font-size:1.1rem;">{fecha_str}</div>'
                f'<div class="kpi-sub">último registrado</div></div>',
                unsafe_allow_html=True
            )

        st.markdown('<br>', unsafe_allow_html=True)

        st.markdown('<div class="sec">1️⃣ Descargar respaldo Excel</div>', unsafe_allow_html=True)
        st.markdown(
            '<div style="font-size:.85rem;color:#555;margin-bottom:.8rem;">'
            'Descarga un archivo <code>.xlsx</code> con todos los registros de <code>top_registros</code>. '
            'Se abre directamente en Excel. Este archivo es tu respaldo de largo plazo: guárdalo '
            'en Google Drive, disco duro externo o donde tu institución lo respalde. '
            'No queda copia en Supabase.'
            '</div>',
            unsafe_allow_html=True
        )

        if st.button('📥 Generar archivo Excel', key='btn_gen_excel', type='primary'):
            with st.spinner('Descargando registros y armando Excel...'):
                try:
                    registros = _leer_todos_registros_full()
                    if not registros:
                        st.warning('No hay registros en la base para respaldar.')
                    else:
                        buf = _generar_excel_backup(registros)
                        from datetime import datetime as _dt
                        nombre = f'respaldo_top_registros_{_dt.now().strftime("%Y-%m-%d_%H%M%S")}.xlsx'
                        st.session_state['backup_excel_buf'] = buf.getvalue()
                        st.session_state['backup_excel_nombre'] = nombre
                        _registrar_backup_log(
                            tipo='excel_export',
                            num_registros=len(registros),
                            notas=f'Archivo generado: {nombre}'
                        )
                        st.success(f'✓ Archivo listo: {len(registros)} registros. Click abajo para descargar.')
                except Exception as e:
                    st.error(f'Error generando Excel: {e}')

        if 'backup_excel_buf' in st.session_state:
            st.download_button(
                label='⬇ Descargar ' + st.session_state.get('backup_excel_nombre', 'respaldo.xlsx'),
                data=st.session_state['backup_excel_buf'],
                file_name=st.session_state.get('backup_excel_nombre', 'respaldo.xlsx'),
                mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
                key='dl_excel_backup'
            )

        st.markdown('<br>', unsafe_allow_html=True)

        st.markdown('<div class="sec">2️⃣ Crear snapshot en Supabase</div>', unsafe_allow_html=True)
        st.markdown(
            '<div style="font-size:.85rem;color:#555;margin-bottom:.8rem;">'
            'Crea una copia interna de <code>top_registros</code> en la tabla <code>top_registros_backup</code>. '
            'Sirve como recuperación rápida (se accede desde SQL Editor de Supabase) sin '
            'depender de archivos locales. Cada snapshot se rota automáticamente: los que tengan '
            f'más de <b>{RETENCION_SEMANAS_BACKUP} semanas</b> se eliminan al crear uno nuevo. '
            'Uso recomendado: una vez por semana.'
            '</div>',
            unsafe_allow_html=True
        )

        if st.button('📦 Crear snapshot ahora', key='btn_crear_snapshot', type='primary'):
            with st.spinner('Creando snapshot y rotando los antiguos...'):
                try:
                    resultado = _crear_snapshot_supabase()
                    msg = (
                        f'✓ Snapshot creado: **{resultado["snapshot_id"]}** · '
                        f'{resultado["num_registros"]} registros respaldados.'
                    )
                    if resultado['num_borrados'] > 0:
                        msg += f' Se eliminaron {resultado["num_borrados"]} filas de snapshots antiguos.'
                    st.success(msg)
                    st.info('Recarga la pestaña para ver el panel de estado actualizado.')
                except Exception as e:
                    st.error(f'Error creando snapshot: {e}')

        st.markdown('<br>', unsafe_allow_html=True)
        st.markdown(
            '<div style="background:#F5F5F5;border-left:4px solid #999;'
            'padding:.7rem 1rem;border-radius:6px;font-size:.8rem;color:#555;">'
            '<b>Notas operativas:</b><br>'
            '• El respaldo Excel es tu red de seguridad principal (vive fuera de Supabase).<br>'
            '• Los snapshots en Supabase son recuperación rápida (12 semanas de historial).<br>'
            '• Para restaurar un snapshot: contactar al equipo técnico. La restauración se '
            'hace manual desde SQL Editor para evitar errores accidentales.<br>'
            '• Este módulo solo está disponible con rol UNODC.'
            '</div>',
            unsafe_allow_html=True
        )


