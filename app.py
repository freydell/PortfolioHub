import streamlit as st
import pandas as pd
import portfolio_manager
import market_data
import plotly.express as px

# --- CONFIGURACIÓN DE LA PÁGINA ---
st.set_page_config(
    page_title="Mis Inversiones",
    page_icon="📈",
    layout="wide"
)

# --- TÍTULO Y ESTILO ---
st.title("🚀 Tablero de Inversiones")
st.markdown("---")

# --- CARGAR DATOS (Usamos la lógica que ya creaste) ---
with st.spinner('Consultando mercado y blockchain...'):
    # 1. Traemos los datos crudos
    df_raw = portfolio_manager.conectar_y_cargar()
    df_clean = portfolio_manager.procesar_transacciones(df_raw)
    
    # 2. Calculamos inventario
    inventario = df_clean.groupby('ticker')[['cantidad']].sum().reset_index()
    inventario = inventario[inventario['cantidad'].abs() > 0.000001]
    
    # 3. Precios en Vivo
    df_final = market_data.obtener_precios(inventario)
    
    # 4. TRM
    trm = market_data.obtener_trm_actual()
    df_final['valor_cop'] = df_final['valor_usd'] * trm

# --- MÉTRICAS PRINCIPALES (KPIs) ---
total_usd = df_final['valor_usd'].sum()
total_cop = df_final['valor_cop'].sum()

col1, col2, col3 = st.columns(3)
col1.metric("Patrimonio Total (USD)", f"${total_usd:,.2f}")
col2.metric("Patrimonio Total (COP)", f"${total_cop:,.0f}")
col3.metric("TRM Actual", f"${trm:,.0f}")

st.markdown("---")

# --- GRÁFICOS Y TABLAS ---
col_left, col_right = st.columns([2, 1])

with col_left:
    st.subheader("📊 Composición del Portafolio")
    # Gráfico de Torta (Donut Chart)
    fig = px.pie(df_final, values='valor_usd', names='ticker', hole=0.4)
    st.plotly_chart(fig, use_container_width=True)

with col_right:
    st.subheader("📋 Detalle de Activos")
    # Tabla limpia
    st.dataframe(
        df_final[['ticker', 'cantidad', 'precio_market', 'valor_usd']],
        hide_index=True,
        use_container_width=True
    )

# --- BOTÓN DE RECARGA ---
if st.button('🔄 Actualizar Precios'):
    st.rerun()