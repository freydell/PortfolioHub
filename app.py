import streamlit as st
import pandas as pd
import portfolio_manager
import market_data
import plotly.express as px
import plotly.graph_objects as go

# --- CONFIGURACIÓN ---
st.set_page_config(page_title="Mis Inversiones", page_icon="📈", layout="wide")

st.title("🚀 Tablero de Inversiones")
st.markdown("---")

# --- FUNCIÓN DE CARGA DE DATOS (SOLO UNA VEZ) ---
def cargar_datos_al_estado():
    """Carga los datos crudos y los guarda en memoria."""
    with st.spinner('Conectando con el mercado y procesando transacciones...'):
        # 1. Carga de Google Sheets
        df_raw, df_precios_db = portfolio_manager.cargar_datos_generales()
        
        # 2. Procesamiento inicial
        df_clean = portfolio_manager.procesar_transacciones(df_raw)
        inventario = portfolio_manager.calcular_kardex(df_clean)
        
        # 3. Precios en Vivo (API)
        df_final = market_data.obtener_precios(inventario)
        
        # 4. Enriquecer con Categorías
        if 'categoria' in df_clean.columns:
            mapa_cat = df_clean[['ticker', 'categoria']].drop_duplicates(subset='ticker').set_index('ticker')['categoria']
            df_final['categoria'] = df_final['ticker'].map(mapa_cat).fillna('Otros').str.upper()
        else:
            df_final['categoria'] = 'SIN CATEGORIA'

        # 5. Cálculos Financieros Base
        trm = market_data.obtener_trm_actual()
        df_final['valor_cop'] = df_final['valor_usd'] * trm
        df_final['costo_promedio'] = df_final.apply(
            lambda x: x['costo_total_usd'] / x['cantidad'] if x['cantidad'] > 0 else 0, axis=1
        )
        df_final['PnL_Unitaria'] = df_final['valor_usd'] - df_final['costo_total_usd']

        # GUARDAMOS EN MEMORIA 💾
        # Nota: Guardamos 'df_clean' y 'df_precios_db' para poder recalcular el historial según los filtros
        st.session_state['datos_cargados'] = True
        st.session_state['df_clean'] = df_clean
        st.session_state['df_precios_db'] = df_precios_db
        st.session_state['df_final_base'] = df_final # Base completa sin filtrar
        st.session_state['trm'] = trm

# --- INICIALIZACIÓN ---
if 'datos_cargados' not in st.session_state:
    cargar_datos_al_estado()

# Recuperamos datos base
df_clean = st.session_state['df_clean']
df_precios_db = st.session_state['df_precios_db']
df_final_base = st.session_state['df_final_base']
trm = st.session_state['trm']

# --- BARRA LATERAL DE FILTROS 🔍 ---
st.sidebar.header("Filtros del Portafolio")

# 1. FILTRO CATEGORÍA (MODERNO: PILLS) 💊
# Usamos st.pills en lugar de multiselect para las categorías principales.
# Se ve mucho más limpio y moderno (tipo App bancaria).
categorias_unicas = sorted(df_final_base['categoria'].unique().tolist())

# "Selection_mode='multi'" permite seleccionar varias a la vez
sel_categorias = st.sidebar.pills(
    "Categoría",
    options=categorias_unicas,
    selection_mode="multi",
    default=categorias_unicas
)

# Fallback: Si el usuario desmarca todo, asumimos que quiere ver TODO (evitamos pantalla vacía)
if not sel_categorias:
    sel_categorias = categorias_unicas

st.sidebar.markdown("---")

# 2. FILTRO ACTIVOS (INTELIGENTE) 🧠
# Filtramos la lista de activos basada en las categorías seleccionadas arriba
df_tickers_disponibles = df_final_base[df_final_base['categoria'].isin(sel_categorias)]
tickers_unicos = sorted(df_tickers_disponibles['ticker'].unique().tolist())

# Checkbox para "Ver Todo" en esta categoría (Ahorra clicks y limpia visualmente)
ver_todos_activos = st.sidebar.checkbox("Ver todos los activos de la categoría", value=True)

if ver_todos_activos:
    sel_tickers = tickers_unicos
    # Mostramos una lista deshabilitada o gris solo informativa (opcional)
    # st.sidebar.caption(f"Mostrando {len(tickers_unicos)} activos...")
else:
    # Si desmarca "Ver todos", mostramos el selector específico
    sel_tickers = st.sidebar.multiselect(
        "Seleccionar Activos Específicos",
        options=tickers_unicos,
        default=tickers_unicos
    )

# --- APLICACIÓN DE FILTROS ---
if not sel_tickers:
    st.warning("⚠️ Selecciona al menos un activo.")
    st.stop()

# Filtramos el DataFrame Actual (Snapshot)
df_final = df_final_base[df_final_base['ticker'].isin(sel_tickers)].copy()

# Filtramos las Transacciones Históricas (Para recalcular la gráfica)
df_clean_filtered = df_clean[df_clean['ticker'].isin(sel_tickers)].copy()

# Recalculamos el Historial "Al Vuelo" solo con lo seleccionado
with st.spinner('Recalculando historia...'):
    df_history = portfolio_manager.preparar_datos_grafico(df_clean_filtered, df_precios_db)

# --- KPIs PRINCIPALES (DINÁMICOS) ---
total_actual_usd = df_final['valor_usd'].sum()
total_inversion_usd = df_final['costo_total_usd'].sum()
pnl_dinero = total_actual_usd - total_inversion_usd

if total_inversion_usd > 0:
    pnl_porcentaje = (pnl_dinero / total_inversion_usd) * 100
else:
    pnl_porcentaje = 0

st.markdown("### 📊 Rendimiento (Selección)")
kpi1, kpi2, kpi3, kpi4 = st.columns(4)

with kpi1:
    lbl = f"${pnl_dinero:,.2f}" if pnl_dinero >= 0 else f"-${abs(pnl_dinero):,.2f}"
    st.metric("Valor Actual", f"${total_actual_usd:,.2f}", lbl)

with kpi2:
    st.metric("Rendimiento", f"{pnl_porcentaje:.2f}%", f"{pnl_porcentaje:.2f}%")

with kpi3:
    st.metric("Inversión Base", f"${total_inversion_usd:,.2f}")

with kpi4:
    st.metric("TRM Actual", f"${trm:,.0f}")

st.divider()

# --- GRÁFICA DE EVOLUCIÓN (FILTRADA) ---
if not df_history.empty:
    st.subheader("📈 Evolución Patrimonial")
    
    # Controles de Tiempo (Sin 1D, como pediste)
    col_vacio, col_filtros = st.columns([2, 2])
    with col_filtros:
        rango_tiempo = st.radio(
            "Zoom:", 
            ["1W", "1M", "3M", "6M", "1Y", "TODO"],
            index=0,
            horizontal=True,
            label_visibility="collapsed"
        )

    # Filtro de Fechas para la Gráfica
    df_grafico = df_history.copy()
    fecha_max = df_grafico['fecha'].max()
    
    if rango_tiempo == "1W":
        df_grafico = df_grafico[df_grafico['fecha'] >= (fecha_max - pd.Timedelta(days=7))]
    elif rango_tiempo == "1M":
        df_grafico = df_grafico[df_grafico['fecha'] >= (fecha_max - pd.Timedelta(days=30))]
    elif rango_tiempo == "3M":
        df_grafico = df_grafico[df_grafico['fecha'] >= (fecha_max - pd.Timedelta(days=90))]
    elif rango_tiempo == "6M":
        df_grafico = df_grafico[df_grafico['fecha'] >= (fecha_max - pd.Timedelta(days=180))]
    elif rango_tiempo == "1Y":
        df_grafico = df_grafico[df_grafico['fecha'] >= (fecha_max - pd.Timedelta(days=365))]
    
    # Plotly
    fig_hist = go.Figure()
    
    fig_hist.add_trace(go.Scatter(
        x=df_grafico['fecha'], 
        y=df_grafico['valor_total'],
        mode='lines',
        line=dict(color='#00FFA3', width=2),
        name='Valor'
    ))
    
    fig_hist.add_trace(go.Scatter(
        x=df_grafico['fecha'], 
        y=df_grafico['costo_inversion'],
        mode='lines',
        line=dict(color='white', width=1, dash='dash'),
        name='Inversión'
    ))

    fig_hist.update_layout(
        template="plotly_dark",
        height=400,
        margin=dict(l=0, r=0, t=10, b=50),
        hovermode="x unified",
        legend=dict(orientation="h", y=-0.15, x=0.5, bgcolor="rgba(0,0,0,0)"),
        yaxis=dict(gridcolor='#333', fixedrange=True),
        xaxis=dict(showgrid=False, fixedrange=True),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)'
    )
    
    st.plotly_chart(fig_hist, use_container_width=True, config={'displayModeBar': False})

else:
    st.info("No hay datos históricos para la selección actual.")

st.divider()

# --- DETALLE DE ACTIVOS (FILTRADO) ---
st.subheader("📊 Composición")

if not df_final.empty:
    tab_activos, tab_tipo = st.tabs(["Por Activo", "Por Categoría"])
    
    with tab_activos:
        # Pie Chart filtrado
        fig_activos = px.pie(df_final, values='valor_usd', names='ticker', hole=0.4)
        fig_activos.update_layout(margin=dict(t=0, b=0, l=0, r=0))
        st.plotly_chart(fig_activos, use_container_width=True)
        
    with tab_tipo:
        color_map = {'CRYPTO': '#00FFA3', 'CRIPTO': '#00FFA3', 'ACCION': '#4169E1', 'STOCK': '#4169E1'}
        fig_tipo = px.pie(df_final, values='valor_usd', names='categoria', hole=0.4, color='categoria', color_discrete_map=color_map)
        fig_tipo.update_traces(textinfo='percent+label')
        fig_tipo.update_layout(margin=dict(t=0, b=0, l=0, r=0), showlegend=True)
        st.plotly_chart(fig_tipo, use_container_width=True)

st.subheader("📋 Listado Detallado")
cols_to_show = ['ticker', 'categoria', 'cantidad', 'costo_promedio', 'precio_market', 'valor_usd', 'PnL_Unitaria']

st.dataframe(
    df_final[cols_to_show],
    hide_index=True,
    use_container_width=True,
    column_config={
        "ticker": "Activo",
        "categoria": "Categoría",
        "cantidad": st.column_config.NumberColumn("Cant", format="%.4f"),
        "costo_promedio": st.column_config.NumberColumn("Costo Prom", format="$%.2f"),
        "precio_market": st.column_config.NumberColumn("Precio Mkt", format="$%.2f"),
        "valor_usd": st.column_config.NumberColumn("Valor Hoy", format="$%.2f"),
        "PnL_Unitaria": st.column_config.NumberColumn("Ganancia ($)", format="$%.2f")
    }
)

# Botón de recarga completa
if st.sidebar.button('🔄 Recargar Datos Externos'):
    st.session_state.clear()
    st.rerun()