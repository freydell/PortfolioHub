import streamlit as st
import pandas as pd
import time
import portfolio_manager
import market_data
import plotly.express as px
import plotly.graph_objects as go

# --- CONFIGURACIÓN DE PÁGINA ---
st.set_page_config(page_title="Inversiones", page_icon="🚀", layout="wide")

# --- ESTILOS CSS (Login + Cyber + Gráficos) ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300;400;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'Space Grotesk', sans-serif; }
    .stApp { background-color: #030303; background-image: radial-gradient(circle at 50% 0%, #1a1a1a 0%, #030303 60%); }
    
    /* Login Box Styles */
    .login-box {
        background-color: rgba(20, 20, 20, 0.9);
        padding: 40px;
        border-radius: 12px;
        border: 1px solid #333;
        box-shadow: 0 0 30px rgba(0, 255, 163, 0.1);
        text-align: center;
    }
    
    /* Cyber Card */
    .cyber-card {
        background-color: rgba(10, 10, 10, 0.8);
        border: 1px solid #222;
        border-radius: 12px;
        padding: 25px;
        box-shadow: 0 0 20px rgba(0, 255, 163, 0.05);
    }
    .cyber-big { font-size: 3.2rem !important; font-weight: 700 !important; color: #FFF !important; margin: 0; }
    .cyber-sub { font-size: 1.4rem !important; margin-top: -5px; }
    .cyber-detail { font-size: 0.8rem; color: #666; text-transform: uppercase; margin-top: 15px; }
    
    /* Centrado de filtros */
    div[role="radiogroup"] { display: flex; justify-content: center !important; background: #0A0A0A; border: 1px solid #222; border-radius: 8px; padding: 4px; margin: 10px auto; width: fit-content; }
    
    /* Ajuste Tabs */
    .stTabs [data-baseweb="tab-list"] { gap: 10px; border-bottom: 1px solid #222; }
</style>
""", unsafe_allow_html=True)

# --- GESTIÓN DE SESIÓN (LOGIN) ---
if 'authenticated' not in st.session_state:
    st.session_state.authenticated = False
if 'user_info' not in st.session_state:
    st.session_state.user_info = None

def check_login(username, password):
    """Verifica credenciales contra la hoja de usuarios."""
    df_users = portfolio_manager.cargar_usuarios()
    if df_users.empty:
        st.error("Error conectando con base de usuarios.")
        return False
    
    # Buscar usuario
    user_row = df_users[df_users['usuario'] == username]
    
    if not user_row.empty:
        # Validar password (simple string match para MVP)
        stored_pass = str(user_row.iloc[0]['password']).strip()
        if stored_pass == password:
            st.session_state.user_info = user_row.iloc[0].to_dict()
            return True
    return False

def login_screen():
    col1, col2, col3 = st.columns([1, 1, 1])
    with col2:
        st.markdown("<div style='text-align: center; margin-bottom: 20px;'><h1>🔐 Acceso Clientes</h1></div>", unsafe_allow_html=True)
        
        with st.form("login_form"):
            username = st.text_input("Usuario")
            password = st.text_input("Contraseña", type="password")
            submit = st.form_submit_button("Ingresar 🚀", use_container_width=True)
            
            if submit:
                if check_login(username, password):
                    st.session_state.authenticated = True
                    st.success("¡Bienvenido!")
                    time.sleep(0.5)
                    st.rerun()
                else:
                    st.error("Usuario o contraseña incorrectos.")

def cargar_datos_cliente():
    """Carga datos FILTRADOS por el cliente logueado."""
    client_id = st.session_state.user_info['id_cliente']
    load_data(client_id)

def load_data(client_id):
    with st.spinner(f'Cargando portafolio seguro para cliente {client_id}...'):
        # 1. Cargar Transacciones FILTRADAS
        df_raw, df_precios_db = portfolio_manager.cargar_datos_generales(cliente_id_filtro=client_id)
        
        # 2. Procesar
        df_clean = portfolio_manager.procesar_transacciones(df_raw)
        inventario = portfolio_manager.calcular_kardex(df_clean)
        
        # 3. Precios
        df_final = market_data.obtener_precios(inventario)
        
        # Categorías
        if 'categoria' in df_clean.columns:
            mapa_cat = df_clean[['ticker', 'categoria']].drop_duplicates(subset='ticker').set_index('ticker')['categoria']
            df_final['categoria'] = df_final['ticker'].map(mapa_cat).fillna('Otros').str.upper()
        else:
            df_final['categoria'] = 'SIN CATEGORIA'

        # Cálculos
        trm = market_data.obtener_trm_actual()
        df_final['valor_cop'] = df_final['valor_usd'] * trm
        df_final['costo_promedio'] = df_final.apply(lambda x: x['costo_total_usd'] / x['cantidad'] if x['cantidad'] > 0 else 0, axis=1)
        df_final['PnL_Unitaria'] = df_final['valor_usd'] - df_final['costo_total_usd']

        st.session_state['datos_cargados'] = True
        st.session_state['df_clean'] = df_clean
        st.session_state['df_precios_db'] = df_precios_db
        st.session_state['df_final_base'] = df_final
        st.session_state['trm'] = trm

# --- FLUJO PRINCIPAL ---
if not st.session_state.authenticated:
    login_screen()
else:
    # --- APP PRINCIPAL (DASHBOARD) ---
    
    # Carga de datos si no existen
    if 'datos_cargados' not in st.session_state:
        cargar_datos_cliente()

    # Recuperar datos de sesión
    df_clean = st.session_state['df_clean']
    df_precios_db = st.session_state['df_precios_db']
    df_final_base = st.session_state['df_final_base']
    trm = st.session_state['trm']
    nombre_cliente = st.session_state.user_info.get('nombre', 'Inversionista')

    # --- SIDEBAR ---
    with st.sidebar:
        st.write(f"👤 **{nombre_cliente}**")
        if st.button("Cerrar Sesión"):
            st.session_state.clear()
            st.rerun()
        st.divider()
        st.header("FILTROS")
        
        # Filtros
        categorias = sorted(df_final_base['categoria'].unique().tolist()) if not df_final_base.empty else []
        sel_cat = st.pills("Categoría", categorias, selection_mode="multi", default=categorias)
        if not sel_cat: sel_cat = categorias
        
        df_tickers = df_final_base[df_final_base['categoria'].isin(sel_cat)] if not df_final_base.empty else pd.DataFrame()
        tickers = sorted(df_tickers['ticker'].unique().tolist()) if not df_tickers.empty else []
        
        ver_todos = st.checkbox("Ver todos los activos", value=True)
        if ver_todos: sel_tick = tickers
        else: sel_tick = st.multiselect("Activos", tickers, default=tickers)

    # --- LÓGICA DE FILTRADO DASHBOARD ---
    if not sel_tick:
        st.warning("No hay activos para mostrar.")
        st.stop()

    df_final = df_final_base[df_final_base['ticker'].isin(sel_tick)].copy()
    df_clean_filtered = df_clean[df_clean['ticker'].isin(sel_tick)].copy()

    with st.spinner('Actualizando gráficos...'):
        df_history = portfolio_manager.preparar_datos_grafico(df_clean_filtered, df_precios_db)

    # --- HEADER (KPIs) ---
    total_actual = df_final['valor_usd'].sum()
    total_inv = df_final['costo_total_usd'].sum()
    pnl = total_actual - total_inv
    pnl_pct = (pnl / total_inv * 100) if total_inv > 0 else 0
    color_pnl = "#00FFA3" if pnl >= 0 else "#FF5252"
    signo = "+" if pnl >= 0 else "-"

    st.markdown(f"""
    <div class="cyber-card">
        <div style="display: flex; justify-content: space-between;">
            <span class='cyber-detail' style="margin:0;">PORTAFOLIO DE {nombre_cliente.upper()}</span>
            <span>🚀</span>
        </div>
        <p class='cyber-big'>${total_actual:,.2f}</p>
        <p class='cyber-sub' style='color: {color_pnl};'>
            {signo}${abs(pnl):,.2f} <span style="font-size:0.8em; opacity:0.8;">({signo}{abs(pnl_pct):.2f}%)</span>
        </p>
        <div style="margin-top: 15px; border-top: 1px dashed #333; padding-top: 10px; display: flex; gap: 20px;">
            <div class='cyber-detail'>INV BASE<br><span style="color:#DDD; font-size:1rem;">${total_inv:,.2f}</span></div>
            <div class='cyber-detail'>TRM<br><span style="color:#DDD; font-size:1rem;">${trm:,.0f}</span></div>
        </div>
    </div>
    """, unsafe_allow_html=True)
    
    st.write("")

    # --- GRÁFICA EVOLUCIÓN ---
    if not df_history.empty:
        if 'rango_movil' not in st.session_state: st.session_state.rango_movil = '1W'
        rango = st.session_state.rango_movil
        
        df_g = df_history.copy()
        max_d = df_g['fecha'].max()
        dias = {"1W":7, "1M":30, "3M":90, "6M":180, "1Y":365}
        if rango in dias:
            df_g = df_g[df_g['fecha'] >= (max_d - pd.Timedelta(days=dias[rango]))]

        fig = go.Figure()
        fig.add_trace(go.Scatter(x=df_g['fecha'], y=df_g['valor_total'], mode='lines', line=dict(color='#00FFA3', width=2), name='Valor'))
        fig.add_trace(go.Scatter(x=df_g['fecha'], y=df_g['costo_inversion'], mode='lines', line=dict(color='rgba(255,255,255,0.3)', width=1, dash='dot'), name='Costo'))
        
        fig.update_layout(template="plotly_dark", height=320, margin=dict(l=0,r=0,t=30,b=10), hovermode="x unified",
                          legend=dict(orientation="h", y=1.1, x=0.5, xanchor='center', bgcolor="rgba(0,0,0,0)"),
                          yaxis=dict(gridcolor='#1A1A1A'), xaxis=dict(showgrid=False), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
        
        st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
        
        st.radio("Zoom", ["1W", "1M", "3M", "6M", "1Y", "TODO"], horizontal=True, label_visibility="collapsed", key="rango_movil")

    st.divider()
    
    # --- [RESTAURADO] SECCIÓN DE GRÁFICOS DE TORTA ---
    st.subheader("📊 Composición Actual")

    if not df_final.empty:
        tab_activos, tab_tipo = st.tabs(["Por Activo", "Por Categoría"])
        
        with tab_activos:
            # Pie Chart con borde oscuro para estilo Cyber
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
    
    st.divider()

    # --- DETALLE ---
    st.subheader("📋 Detalle de Activos")
    st.dataframe(
        df_final[['ticker', 'categoria', 'cantidad', 'costo_promedio', 'precio_market', 'valor_usd', 'PnL_Unitaria']],
        hide_index=True, use_container_width=True,
        column_config={
            "ticker": "Activo", "cantidad": st.column_config.NumberColumn("Cant", format="%.4f"),
            "valor_usd": st.column_config.NumberColumn("Valor", format="$%.2f"),
            "PnL_Unitaria": st.column_config.NumberColumn("P/L", format="$%.2f")
        }
    )