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

# --- TÍTULO ---
st.title("🚀 Tablero de Inversiones")
st.markdown("---")

# --- CARGAR DATOS ---
# --- CARGAR DATOS ---
with st.spinner('Consultando mercado y blockchain...'):
    # 1. Traemos los datos crudos
    df_raw = portfolio_manager.conectar_y_cargar()
    df_clean = portfolio_manager.procesar_transacciones(df_raw)
    
    # 2. Calculamos inventario (CORRECCIÓN CLAVE AQUÍ 🔑)
    # BORRAMOS: inventario = df_clean.groupby(...).sum()
    # USAMOS: La nueva función lógica que resta ventas y promedia costos
    inventario = portfolio_manager.calcular_kardex(df_clean)
    
    # 3. Precios en Vivo
    df_final = market_data.obtener_precios(inventario)
    
    # 4. TRM y Valoración
    trm = market_data.obtener_trm_actual()
    df_final['valor_cop'] = df_final['valor_usd'] * trm
    
    # 5. Calculamos Ganancia Unitaria
    df_final['PnL_Unitaria'] = df_final['valor_usd'] - df_final['costo_total_usd']

# --- CÁLCULOS DE RENDIMIENTO GENERAL (KPIs) ---
total_actual_usd = df_final['valor_usd'].sum()
total_inversion_usd = df_final['costo_total_usd'].sum()
total_cop = df_final['valor_cop'].sum()

# Ganancia/Pérdida Total en Dinero
pnl_dinero = total_actual_usd - total_inversion_usd

# Ganancia/Pérdida Total en Porcentaje
if total_inversion_usd > 0:
    pnl_porcentaje = (pnl_dinero / total_inversion_usd) * 100
else:
    pnl_porcentaje = 0

# --- VISUALIZACIÓN DE SEMÁFORO (Métricas Principales) ---
st.markdown("### 📊 Rendimiento del Portafolio")

# Creamos 4 columnas para tener todo el panorama en una fila
kpi1, kpi2, kpi3, kpi4 = st.columns(4)

with kpi1:
    # Truco para el color: El signo menos debe ir ANTES del símbolo $
    # Ejemplo: "-$100" (Rojo) vs "$-100" (Verde por error)
    if pnl_dinero >= 0:
        delta_texto = f"${pnl_dinero:,.2f}"
    else:
        delta_texto = f"-${abs(pnl_dinero):,.2f}" 

    st.metric(
        label="Valor Actual (USD)", 
        value=f"${total_actual_usd:,.2f}",
        delta=delta_texto, # Usamos el texto corregido
        delta_color="normal"
    )

with kpi2:
    st.metric(
        label="Rendimiento Total (%)",
        value=f"{pnl_porcentaje:.2f}%",
        delta=f"{pnl_porcentaje:.2f}%", # Verde si sube, Rojo si baja
        delta_color="normal"
    )

with kpi3:
    st.metric(
        label="Inversión Inicial (Costo)", 
        value=f"${total_inversion_usd:,.2f}",
        delta=None 
    )

with kpi4:
    st.metric(
        label="TRM Actual (COP)", 
        value=f"${trm:,.0f}",
        delta=None 
    )

st.divider() # Línea divisoria elegante

# --- GRÁFICOS Y TABLAS ---
col_left, col_right = st.columns([2, 1])

st.subheader("📊 Composición (USD)")
# Gráfico de Torta (Donut Chart)
# Usamos try/except por si el dataframe está vacío al inicio
if not df_final.empty:
    fig = px.pie(df_final, values='valor_usd', names='ticker', hole=0.4)
    st.plotly_chart(fig, use_container_width=True)
else:
    st.info("No tienes activos actualmente.")

st.subheader("📋 Detalle de Activos")

# 1. CÁLCULO NUEVO: Costo Promedio
# Evitamos errores dividiendo solo donde hay cantidad (aunque el filtro previo ya lo asegura)
df_final['costo_promedio'] = df_final['costo_total_usd'] / df_final['cantidad']

# 2. CONFIGURACIÓN DE LA TABLA
# Agregamos 'costo_promedio' a la lista de columnas y al config
st.dataframe(
    df_final[[
        'ticker', 
        'cantidad', 
        'costo_promedio',  # <--- NUEVA COLUMNA AQUÍ
        'precio_market', 
        'costo_total_usd', 
        'valor_usd', 
        'PnL_Unitaria'
    ]],
    hide_index=True,
    use_container_width=True,
    column_config={
        "ticker": "Activo",
        "cantidad": st.column_config.NumberColumn("Cant", format="%.4f"),
        "costo_promedio": st.column_config.NumberColumn(
            "Costo Promedio", 
            format="$%.2f",
            help="Tu precio de compra promedio (Break Even)"
        ),
        "precio_market": st.column_config.NumberColumn("Precio Mercado", format="$%.2f"),
        "costo_total_usd": st.column_config.NumberColumn("Costo Total", format="$%.2f"),
        "valor_usd": st.column_config.NumberColumn("Valor Actual", format="$%.2f"),
        "PnL_Unitaria": st.column_config.NumberColumn("Ganancia ($)", format="$%.2f")
    }
)