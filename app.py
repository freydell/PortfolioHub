import streamlit as st
import pandas as pd
import portfolio_manager
import market_data
import plotly.express as px
import plotly.graph_objects as go

# --- CONFIGURACIÓN DE PÁGINA ---
st.set_page_config(page_title="Mis Inversiones", page_icon="🚀", layout="wide")

# --- ESTILOS CSS (IDENTITY: CYBER FUTURE) 🤖 ---
st.markdown("""
<style>
    /* 1. IMPORTAR FUENTE 'SPACE GROTESK' (Tech & Future vibe) */
    @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300;400;600;700&display=swap');

    /* Aplicar fuente a toda la app */
    html, body, [class*="css"] {
        font-family: 'Space Grotesk', sans-serif;
    }

    /* 2. FONDO GLOBAL (Void Black) */
    .stApp {
        background-color: #030303;
        background-image: radial-gradient(circle at 50% 0%, #1a1a1a 0%, #030303 60%);
    }

    /* 3. CYBER CARD (El contenedor principal) */
    .cyber-card {
        background-color: rgba(10, 10, 10, 0.8);
        border: 1px solid #222;
        border-radius: 12px;
        padding: 25px;
        /* Sutil resplandor verde/azul */
        box-shadow: 0 0 20px rgba(0, 255, 163, 0.05);
        backdrop-filter: blur(10px);
        margin-bottom: 20px;
    }

    /* 4. TIPOGRAFÍA NEON */
    .cyber-big {
        font-size: 3.2rem !important;
        font-weight: 700 !important;
        color: #FFFFFF !important;
        margin-bottom: 0px !important;
        letter-spacing: -1px;
        /* Efecto de texto brillante */
        text-shadow: 0 0 10px rgba(255, 255, 255, 0.1);
    }
    
    .cyber-sub {
        font-size: 1.4rem !important;
        font-weight: 500 !important;
        margin-top: -5px !important;
    }

    .cyber-detail {
        font-size: 0.8rem !important;
        color: #666;
        text-transform: uppercase;
        letter-spacing: 1px;
        margin-top: 15px;
        font-weight: 400;
    }

    /* 5. CONTROLES CENTRADOS Y ESTILIZADOS */
    div[role="radiogroup"] {
        display: flex;
        justify-content: center !important;
        background-color: #0A0A0A;
        border: 1px solid #222;
        border-radius: 8px;
        padding: 4px;
        width: fit-content;
        margin: 10px auto;
    }
    
    /* Ajuste de Tabs para que se vean tecnológicas */
    .stTabs [data-baseweb="tab-list"] {
        gap: 10px;
        border-bottom: 1px solid #222;
    }
    
</style>
""", unsafe_allow_html=True)

# --- FUNCIÓN DE CARGA ---
def cargar_datos_al_estado():
    with st.spinner('Inicializando sistemas...'):
        df_raw, df_precios_db = portfolio_manager.cargar_datos_generales()
        df_clean = portfolio_manager.procesar_transacciones(df_raw)
        inventario = portfolio_manager.calcular_kardex(df_clean)
        df_final = market_data.obtener_precios(inventario)
        
        if 'categoria' in df_clean.columns:
            mapa_cat = df_clean[['ticker', 'categoria']].drop_duplicates(subset='ticker').set_index('ticker')['categoria']
            df_final['categoria'] = df_final['ticker'].map(mapa_cat).fillna('Otros').str.upper()
        else:
            df_final['categoria'] = 'SIN CATEGORIA'

        trm = market_data.obtener_trm_actual()
        df_final['valor_cop'] = df_final['valor_usd'] * trm
        df_final['costo_promedio'] = df_final.apply(lambda x: x['costo_total_usd'] / x['cantidad'] if x['cantidad'] > 0 else 0, axis=1)
        df_final['PnL_Unitaria'] = df_final['valor_usd'] - df_final['costo_total_usd']

        st.session_state['datos_cargados'] = True
        st.session_state['df_clean'] = df_clean
        st.session_state['df_precios_db'] = df_precios_db
        st.session_state['df_final_base'] = df_final
        st.session_state['trm'] = trm

if 'datos_cargados' not in st.session_state:
    cargar_datos_al_estado()

df_clean = st.session_state['df_clean']
df_precios_db = st.session_state['df_precios_db']
df_final_base = st.session_state['df_final_base']
trm = st.session_state['trm']

# --- BARRA LATERAL (FILTROS) ---
st.sidebar.header("SYSTEM FILTERS")

# Categorías
categorias_unicas = sorted(df_final_base['categoria'].unique().tolist())
sel_categorias = st.sidebar.pills(
    "Categoría",
    options=categorias_unicas,
    selection_mode="multi",
    default=categorias_unicas
)
if not sel_categorias: sel_categorias = categorias_unicas

st.sidebar.markdown("---")

# Activos
df_tickers_disponibles = df_final_base[df_final_base['categoria'].isin(sel_categorias)]
tickers_unicos = sorted(df_tickers_disponibles['ticker'].unique().tolist())

ver_todos_activos = st.sidebar.checkbox("Ver todos los activos", value=True)

if ver_todos_activos:
    sel_tickers = tickers_unicos
else:
    sel_tickers = st.sidebar.multiselect("Seleccionar Activos", options=tickers_unicos, default=tickers_unicos)

# --- APLICAR FILTROS ---
if not sel_tickers:
    st.warning("Selecciona al menos un activo.")
    st.stop()

df_final = df_final_base[df_final_base['ticker'].isin(sel_tickers)].copy()
df_clean_filtered = df_clean[df_clean['ticker'].isin(sel_tickers)].copy()

with st.spinner('Procesando datos...'):
    df_history = portfolio_manager.preparar_datos_grafico(df_clean_filtered, df_precios_db)

# ==============================================================================
# SECCIÓN 1: HEADER CYBER (Tarjeta Brillante - CORREGIDO)
# ==============================================================================

total_actual_usd = df_final['valor_usd'].sum()
total_inversion_usd = df_final['costo_total_usd'].sum()
pnl_dinero = total_actual_usd - total_inversion_usd

if total_inversion_usd > 0:
    pnl_porcentaje = (pnl_dinero / total_inversion_usd) * 100
else:
    pnl_porcentaje = 0

if pnl_dinero >= 0:
    color_pnl = "#00FFA3" # Cyber Green
    signo = "+"
else:
    color_pnl = "#FF5252" # Cyber Red
    signo = "-"

# NOTA: El HTML está pegado a la izquierda para evitar que se interprete como código
st.markdown(f"""
<div class="cyber-card">
<div style="display: flex; justify-content: space-between; align-items: center;">
<span class='cyber-detail' style="margin-top:0;">NET WORTH</span>
<span style="font-size: 1.2rem;">🚀</span>
</div>
<p class='cyber-big'>${total_actual_usd:,.2f}</p>
<p class='cyber-sub' style='color: {color_pnl};'>
{signo}${abs(pnl_dinero):,.2f} <span style="font-size: 0.8em; opacity: 0.8;">({signo}{abs(pnl_porcentaje):.2f}%)</span>
</p>
<div style="margin-top: 15px; border-top: 1px dashed #333; padding-top: 10px; display: flex; gap: 20px;">
<div class='cyber-detail'>
BASE INV<br>
<span style="color: #DDD; font-size: 1rem;">${total_inversion_usd:,.2f}</span>
</div>
<div class='cyber-detail'>
TRM<br>
<span style="color: #DDD; font-size: 1rem;">${trm:,.0f}</span>
</div>
</div>
</div>
""", unsafe_allow_html=True)

st.write("")
# ==============================================================================
# SECCIÓN 2: GRÁFICA CYBER (Minimalista)
# ==============================================================================

if not df_history.empty:
    
    # Filtro Estado
    if 'rango_movil' not in st.session_state:
        st.session_state.rango_movil = '1W'
    rango_actual = st.session_state.rango_movil
    
    # Lógica Filtro
    df_grafico = df_history.copy()
    fecha_max = df_grafico['fecha'].max()
    dias_filtro = {"1W": 7, "1M": 30, "3M": 90, "6M": 180, "1Y": 365}
    if rango_actual in dias_filtro:
        df_grafico = df_grafico[df_grafico['fecha'] >= (fecha_max - pd.Timedelta(days=dias_filtro[rango_actual]))]

    # Plot
    fig_hist = go.Figure()
    
    # Línea Valor con Degradado (Truco: Color sólido brillante)
    fig_hist.add_trace(go.Scatter(
        x=df_grafico['fecha'], y=df_grafico['valor_total'],
        mode='lines', 
        line=dict(color='#00FFA3', width=2, shape='spline'), # Spline suaviza las curvas un poco
        name='Valor'
    ))
    
    # Línea Inversión (Muy sutil)
    fig_hist.add_trace(go.Scatter(
        x=df_grafico['fecha'], y=df_grafico['costo_inversion'],
        mode='lines', 
        line=dict(color='rgba(255,255,255,0.3)', width=1, dash='dot'), 
        name='Inversión'
    ))

    fig_hist.update_layout(
        template="plotly_dark",
        height=320,
        margin=dict(l=0, r=0, t=30, b=10),
        hovermode="x unified",
        legend=dict(orientation="h", y=1.1, x=0.5, xanchor='center', bgcolor="rgba(0,0,0,0)", font=dict(size=10, color="#666")),
        yaxis=dict(gridcolor='#1A1A1A', fixedrange=True, zeroline=False), # Grid muy sutil
        xaxis=dict(showgrid=False, fixedrange=True, showticklabels=False),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)'
    )
    
    st.plotly_chart(fig_hist, use_container_width=True, config={'displayModeBar': False})

    # Filtros Centrados
    st.radio(
        "Rango",
        ["1W", "1M", "3M", "6M", "1Y", "TODO"],
        index=0,
        horizontal=True,
        label_visibility="collapsed",
        key="rango_movil"
    )

st.divider()

# ==============================================================================
# SECCIÓN 3: COMPOSICIÓN (Gráficos Limpios)
# ==============================================================================

st.subheader("📊 Asset Allocation")

if not df_final.empty:
    tab_activos, tab_tipo = st.tabs(["Por Activo", "Por Categoría"])
    
    with tab_activos:
        # Pie con borde negro para separar
        fig_activos = px.pie(df_final, values='valor_usd', names='ticker', hole=0.5)
        fig_activos.update_traces(marker=dict(line=dict(color='#030303', width=2)))
        fig_activos.update_layout(margin=dict(t=0, b=0, l=0, r=0))
        st.plotly_chart(fig_activos, use_container_width=True)
        
    with tab_tipo:
        color_map = {'CRYPTO': '#00FFA3', 'CRIPTO': '#00FFA3', 'ACCION': '#4169E1', 'STOCK': '#4169E1'}
        fig_tipo = px.pie(
            df_final, values='valor_usd', names='categoria', hole=0.5,
            color='categoria', color_discrete_map=color_map
        )
        fig_tipo.update_traces(textinfo='percent+label', marker=dict(line=dict(color='#030303', width=2)))
        fig_tipo.update_layout(margin=dict(t=0, b=0, l=0, r=0), showlegend=True)
        st.plotly_chart(fig_tipo, use_container_width=True)

st.subheader("📋 Holdings")
cols_to_show = ['ticker', 'categoria', 'cantidad', 'costo_promedio', 'precio_market', 'valor_usd', 'PnL_Unitaria']

st.dataframe(
    df_final[cols_to_show],
    hide_index=True,
    use_container_width=True,
    column_config={
        "ticker": "Activo",
        "categoria": "Tipo",
        "cantidad": st.column_config.NumberColumn("Cant", format="%.4f"),
        "costo_promedio": st.column_config.NumberColumn("Avg Price", format="$%.2f"),
        "precio_market": st.column_config.NumberColumn("Price", format="$%.2f"),
        "valor_usd": st.column_config.NumberColumn("Value", format="$%.2f"),
        "PnL_Unitaria": st.column_config.NumberColumn("P/L", format="$%.2f")
    }
)

if st.sidebar.button('⚡ REFRESH DATA'):
    st.session_state.clear()
    st.rerun()