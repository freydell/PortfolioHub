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

# --- CARGAR DATOS ---
with st.spinner('Consultando portafolio y precios históricos...'):
    # 1. Cargamos TODO de Google (Trx + Histórico)
    df_raw, df_precios_db = portfolio_manager.cargar_datos_generales()
    
    # 2. Procesamos datos actuales
    df_clean = portfolio_manager.procesar_transacciones(df_raw)
    inventario = portfolio_manager.calcular_kardex(df_clean)
    
    # 3. Precios en Vivo
    df_final = market_data.obtener_precios(inventario)
    
    # --- NUEVO: CRUCE DE CATEGORÍAS (EL BUSCARV) ---
    # Buscamos la categoría en df_clean y la pegamos en df_final
    if 'categoria' in df_clean.columns:
        # Creamos un mapa: Ticker -> Categoria (tomamos el primero que encuentre para cada ticker)
        mapa_cat = df_clean[['ticker', 'categoria']].drop_duplicates(subset='ticker').set_index('ticker')['categoria']
        # Mapeamos a la tabla final y rellenamos nulos con "Otros"
        df_final['categoria'] = df_final['ticker'].map(mapa_cat).fillna('Otros').str.upper()
    else:
        df_final['categoria'] = 'SIN CATEGORIA'

    # 4. TRM y PnL
    trm = market_data.obtener_trm_actual()
    df_final['valor_cop'] = df_final['valor_usd'] * trm
    df_final['PnL_Unitaria'] = df_final['valor_usd'] - df_final['costo_total_usd']
    
    df_final['costo_promedio'] = df_final.apply(
        lambda x: x['costo_total_usd'] / x['cantidad'] if x['cantidad'] > 0 else 0, axis=1
    )

    # 5. PREPARAR GRÁFICA HISTÓRICA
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

# --- GRÁFICA DE EVOLUCIÓN ---
if not df_history.empty:
    st.subheader("📈 Evolución Patrimonial (2025 - Hoy)")
    
    fig_hist = go.Figure()
    fig_hist.add_trace(go.Scatter(
        x=df_history['fecha'], y=df_history['valor_total'],
        fill='tozeroy', mode='lines', line=dict(color='#00FFA3', width=2),
        name='Valor Portafolio'
    ))
    fig_hist.add_trace(go.Scatter(
        x=df_history['fecha'], y=df_history['costo_inversion'],
        mode='lines', line=dict(color='white', width=1, dash='dash'),
        name='Inversión Neta'
    ))
    fig_hist.update_layout(
        template="plotly_dark", margin=dict(l=0, r=0, t=30, b=0), height=380,
        hovermode="x unified", legend=dict(orientation="h", y=1.02, x=0),
        yaxis=dict(gridcolor='#333'), xaxis=dict(showgrid=False)
    )
    st.plotly_chart(fig_hist, use_container_width=True)
else:
    st.info("💡 La gráfica histórica aparecerá pronto.")

st.divider()

# --- DETALLE DE ACTIVOS (PIES CON SWITCH) ---
col_left, col_right = st.columns([2, 1])


st.subheader("📊 Composición Actual")

if not df_final.empty:
    # Pestañas para elegir vista
    tab_activos, tab_tipo = st.tabs(["Por Activo", "Por Categoría"])
    
    with tab_activos:
        fig_activos = px.pie(df_final, values='valor_usd', names='ticker', hole=0.4)
        fig_activos.update_layout(margin=dict(t=0, b=0, l=0, r=0))
        st.plotly_chart(fig_activos, use_container_width=True)
        
    with tab_tipo:
        # Gráfico usando TU columna CATEGORIA real
        # Agrupamos colores sugeridos, si hay otros nombres saldrán con colores automáticos
        color_map = {
            'CRYPTO': '#00FFA3',  # Verde Crypto
            'CRIPTO': '#00FFA3',
            'ACCION': '#4169E1',  # Azul Stock
            'ACCIONES': '#4169E1',
            'STOCK': '#4169E1'
        }
        
        fig_tipo = px.pie(
            df_final, 
            values='valor_usd', 
            names='categoria', 
            hole=0.4,
            color='categoria',
            color_discrete_map=color_map # Intentará usar estos colores si coinciden los nombres
        )
        fig_tipo.update_traces(textinfo='percent+label')
        fig_tipo.update_layout(margin=dict(t=0, b=0, l=0, r=0), showlegend=True)
        st.plotly_chart(fig_tipo, use_container_width=True)

st.subheader("📋 Detalle de Activos")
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

if st.button('🔄 Actualizar Precios en Vivo'):
    st.rerun()