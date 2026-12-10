"""
pipeline.panel.fuera_linea_base — Aviso de ingresos que no sirven como línea base.

Regla de 30 días (TOP versión 2, DECISIONES.md, "Ingreso es el primer TOP de
este tratamiento, y la regla de 30 días decide la línea base"). Los TOP de
ingreso con más de 30 días entre la fecha de ingreso y la entrevista, o con
fecha de ingreso inválida, quedan fuera del perfil al ingreso. El aviso dice
cuántos son y, al abrirlo, cuáles y por qué.

La lista sale de `validacion_top.ingresos_fuera_de_linea_base()`, la misma que
arma la hoja "Ingresos fuera de línea base" de la Base Wide.

Función expuesta: render(df, centro_id=None)
"""
import streamlit as st

from pipeline.validacion_top import ingresos_fuera_de_linea_base


# Por qué la tarjeta y los gráficos dan números distintos (DECISIONES.md,
# 2026-12-10).
NOTA_DIFERENCIA = (
    'Estos TOP quedaron registrados y se cuentan en las tarjetas "Pacientes '
    'ingresados" e "Ingresos del mes", que miden lo que el centro cargó. No entran '
    'en los gráficos del perfil al ingreso, que usan solo la línea base: un TOP de '
    'ingreso aplicado hasta 30 días después del ingreso. Por eso la tarjeta puede '
    'mostrar más pacientes que los gráficos. Tampoco entran en los gráficos los TOP '
    'siguientes de ese mismo tratamiento. Si la fecha de ingreso está mal escrita, '
    'corríjala y el TOP entrará en el próximo cálculo.'
)


def texto_aviso(n):
    """El título del aviso, o None si no hay casos."""
    if not n:
        return None
    if n == 1:
        return ('1 TOP de ingreso no entra en el perfil al ingreso: pasaron más de '
                '30 días desde el ingreso o la fecha de ingreso no es válida')
    return (f'{n} TOP de ingreso no entran en el perfil al ingreso: pasaron más de '
            '30 días desde el ingreso o la fecha de ingreso no es válida')


def render(df, centro_id=None):
    if df is None or df.empty:
        return
    d = df
    if centro_id and 'centro' in df.columns:
        d = df[df['centro'].astype(str).str.strip() == str(centro_id).strip()]
    tabla = ingresos_fuera_de_linea_base(d)
    titulo = texto_aviso(len(tabla))
    if titulo is None:
        return
    with st.expander(f'ℹ️ {titulo}'):
        st.caption(NOTA_DIFERENCIA)
        st.dataframe(tabla, hide_index=True, width='stretch')
