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

# --- CARGAR DATOS (SECCIÓN CORREGIDA) ---
with st.spinner('Consultando portafolio y precios históricos...'):
    # 1. Cargamos TODO de Google (Trx + Histórico) usando la NUEVA función
    # Ahora recibimos dos variables: las transacciones y la base de datos de precios
    df_raw, df_precios_db = portfolio_manager.cargar_datos_generales()
    
    # 2. Procesamos datos actuales
    df_clean = portfolio_manager.procesar_transacciones(df_raw)
    inventario = portfolio_manager.calcular_kardex(df_clean)
    
    # 3. Precios en Vivo (Para los KPIs de hoy)
    df_final = market_data.obtener_precios(inventario)
    
    # 4. TRM y PnL
    trm = market_data.obtener_trm_actual()
    df_final['valor_cop'] = df_final['valor_usd'] * trm
    df_final['PnL_Unitaria'] = df_final['valor_usd'] - df_final['costo_total_usd']
    
    # Cálculo seguro de costo promedio (evitando división por cero)
    df_final['costo_promedio'] = df_final.apply(
        lambda x: x['costo_total_usd'] / x['cantidad'] if x['cantidad'] > 0 else 0, axis=1
    )

    # 5. PREPARAR GRÁFICA HISTÓRICA (Usando la DB del Robot) 🤖
    # Aquí cruzamos las transacciones con los precios que trajo el robot
    df_history = portfolio_manager.preparar_datos_grafico(df_clean, df_precios_db)

# --- KPIs PRINCIPALES ---
total_actual_usd = df_final['valor_usd'].sum()
total_inversion_usd = df_final['costo_total_usd'].sum()
pnl_dinero = total_actual_usd - total_inversion_usd

if total_inversion_usd > 0:
    pnl_porcentaje = (pnl_dinero / total_inversion_usd) * 100
else:
    pnl_porcentaje = 0

st.markdown("### 📊 Rendimiento del Portafolio")
kpi1, kpi2, kpi3, kpi4 = st.columns(4)

with kpi1:
    # Lógica de colores para PnL
    if pnl_dinero >= 0:
        lbl = f"${pnl_dinero:,.2f}"
    else:
        lbl = f"-${abs(pnl_dinero):,.2f}"
        
    st.metric("Valor Actual (USD)", f"${total_actual_usd:,.2f}", lbl, delta_color="normal")

with kpi2:
    st.metric("Rendimiento Total (%)", f"{pnl_porcentaje:.2f}%", f"{pnl_porcentaje:.2f}%", delta_color="normal")

with kpi3:
    st.metric("Inversión Base", f"${total_inversion_usd:,.2f}")

with kpi4:
    st.metric("TRM Actual", f"${trm:,.0f}")

st.divider()

# --- GRÁFICA DE EVOLUCIÓN (ESTILO HAPI) ---
if not df_history.empty:
    st.subheader("📈 Evolución Patrimonial (2025 - Hoy)")
    
    fig_hist = go.Figure()

    # Área Verde (Valor de Mercado)
    fig_hist.add_trace(go.Scatter(
        x=df_history['fecha'], 
        y=df_history['valor_total'],
        fill='tozeroy',
        mode='lines',
        line=dict(color='#00FFA3', width=2),
        name='Valor Portafolio'
    ))

    # Línea Punteada (Costo de Bolsillo)
    fig_hist.add_trace(go.Scatter(
        x=df_history['fecha'], 
        y=df_history['costo_inversion'],
        mode='lines',
        line=dict(color='white', width=1, dash='dash'),
        name='Inversión Neta'
    ))

    fig_hist.update_layout(
        template="plotly_dark",
        margin=dict(l=0, r=0, t=30, b=0),
        height=380,
        hovermode="x unified",
        legend=dict(orientation="h", y=1.02, x=0),
        yaxis=dict(gridcolor='#333'),
        xaxis=dict(showgrid=False)
    )
    
    st.plotly_chart(fig_hist, use_container_width=True)
else:
    st.info("💡 La gráfica histórica aparecerá pronto. Asegúrate de tener fechas en tus transacciones y que el robot haya corrido.")

st.divider()

# --- DETALLE DE ACTIVOS ---
col_left, col_right = st.columns([2, 1])

with col_left:
    st.subheader("📊 Composición Actual")
    if not df_final.empty:
        fig = px.pie(df_final, values='valor_usd', names='ticker', hole=0.4)
        st.plotly_chart(fig, use_container_width=True)

with col_right:
    st.subheader("📋 Detalle de Activos")
    st.dataframe(
        df_final[[
            'ticker', 'cantidad', 'costo_promedio', 
            'precio_market', 'costo_total_usd', 'valor_usd', 'PnL_Unitaria'
        ]],
        hide_index=True,
        use_container_width=True,
        column_config={
            "ticker": "Activo",
            "cantidad": st.column_config.NumberColumn("Cant", format="%.4f"),
            "costo_promedio": st.column_config.NumberColumn("Costo Prom", format="$%.2f"),
            "precio_market": st.column_config.NumberColumn("Precio Mkt", format="$%.2f"),
            "costo_total_usd": st.column_config.NumberColumn("Inversión", format="$%.2f"),
            "valor_usd": st.column_config.NumberColumn("Valor Hoy", format="$%.2f"),
            "PnL_Unitaria": st.column_config.NumberColumn("Ganancia ($)", format="$%.2f")
        }
    )

if st.button('🔄 Actualizar Precios en Vivo'):
    st.rerun()