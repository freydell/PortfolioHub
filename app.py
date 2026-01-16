import streamlit as st
import pandas as pd
import time
import portfolio_manager
import market_data
import plotly.express as px
import plotly.graph_objects as go
import numpy as np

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
    
    /* Estilo especial para Panel Admin */
    .admin-header {
        color: #00FFA3;
        border-bottom: 1px solid #333;
        padding-bottom: 10px;
        margin-bottom: 20px;
    }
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
        st.markdown("<div style='text-align: center; margin-bottom: 20px;'><h1>🔐 Acceso</h1></div>", unsafe_allow_html=True)
        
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

# ==============================================================================
#  NUEVO: PANEL DE ADMINISTRACIÓN (PYME) CON VISIÓN GLOBAL
# ==============================================================================
def admin_dashboard():
    # Obtener datos de la PYME logueada
    pyme_nombre = st.session_state.user_info.get('nombre', 'Admin')
    pyme_asociada = st.session_state.user_info.get('pyme_asociada', 'General')
    
    st.markdown(f"<h2 class='admin-header'>🛠️ Panel de Gestión: {pyme_asociada}</h2>", unsafe_allow_html=True)
    
    if st.button("🔄 Actualizar Datos Globales"):
        if 'admin_data_loaded' in st.session_state:
            del st.session_state['admin_data_loaded']
        st.rerun()

    # --- LÓGICA DE CACHÉ ---
    if 'admin_data_loaded' not in st.session_state:
        with st.spinner("Consolidando portafolios y descargando precios..."):
            df_all_users = portfolio_manager.cargar_usuarios()
            
            if df_all_users.empty:
                st.error("Error cargando usuarios.")
                return

            ids_mis_clientes = df_all_users[
                (df_all_users['pyme_asociada'] == pyme_asociada) & 
                (df_all_users['rol'] == 'cliente')
            ]['id_cliente'].astype(str).tolist()
            
            df_trx_pyme = pd.DataFrame()
            if ids_mis_clientes:
                df_raw_all, df_precios_db = portfolio_manager.cargar_datos_generales(cliente_id_filtro=None)
                if not df_raw_all.empty:
                    col_id_raw = 'ID_CLI' if 'ID_CLI' in df_raw_all.columns else 'id_cli'
                    if col_id_raw in df_raw_all.columns:
                        df_raw_all[col_id_raw] = df_raw_all[col_id_raw].astype(str).str.strip()
                        df_trx_pyme = df_raw_all[df_raw_all[col_id_raw].isin(ids_mis_clientes)].copy()
            
            if not df_trx_pyme.empty:
                df_clean_global = portfolio_manager.procesar_transacciones(df_trx_pyme)
                inventario_global = portfolio_manager.calcular_kardex(df_clean_global)
                df_final_global = market_data.obtener_precios(inventario_global)
                
                if 'categoria' in df_clean_global.columns:
                    mapa_cat = df_clean_global[['ticker', 'categoria']].drop_duplicates(subset='ticker').set_index('ticker')['categoria']
                    df_final_global['categoria'] = df_final_global['ticker'].map(mapa_cat).fillna('Otros').str.upper()
                else:
                    df_final_global['categoria'] = 'SIN CATEGORIA'

                trm_global = market_data.obtener_trm_actual()
                df_final_global['valor_usd'] = df_final_global['precio_market'] * df_final_global['cantidad']
                df_final_global['costo_promedio'] = df_final_global.apply(lambda x: x['costo_total_usd'] / x['cantidad'] if x['cantidad'] > 0 else 0, axis=1)
                df_final_global['PnL_Unitaria'] = df_final_global['valor_usd'] - df_final_global['costo_total_usd']
                
                df_history_global = portfolio_manager.preparar_datos_grafico(df_clean_global, df_precios_db)
                
                st.session_state.admin_data = {
                    'df_clean_global': df_clean_global,
                    'df_final_global': df_final_global,
                    'df_history_global': df_history_global,
                    'df_all_users': df_all_users,
                    'ids_mis_clientes': ids_mis_clientes
                }
                st.session_state.admin_data_loaded = True
            else:
                st.session_state.admin_data_loaded = False
                st.warning("No hay transacciones para procesar.")
                return

    data = st.session_state.admin_data
    df_clean_global = data['df_clean_global']
    df_final_global = data['df_final_global']
    df_history_global = data['df_history_global']
    df_all_users = data['df_all_users']

    # --- INTERFAZ ---
    tab_global, tab_clientes, tab_crear, tab_carga = st.tabs(["📊 Visión Global", "👥 Mis Clientes", "👤 Crear Nuevo", "📤 Cargar Datos"])
    
    # TAB 1: VISIÓN GLOBAL
    with tab_global:
        st.markdown("### 🌎 Estado Total de Activos Bajo Gestión")

        total_aum = df_final_global['valor_usd'].sum()
        total_inv_base = df_final_global['costo_total_usd'].sum()
        pnl_global = total_aum - total_inv_base
        pnl_pct_global = (pnl_global / total_inv_base * 100) if total_inv_base > 0 else 0
        
        color_pnl = "#00FFA3" if pnl_global >= 0 else "#FF5252"
        signo = "+" if pnl_global >= 0 else "-"

        st.markdown(f"""
        <div class="cyber-card" style="margin-bottom: 20px;">
            <div style="display: flex; justify-content: space-between;">
                <span class='cyber-detail' style="margin:0;">TOTAL ACTIVOS BAJO GESTIÓN (AUM)</span>
                <span>🦅</span>
            </div>
            <p class='cyber-big'>${total_aum:,.2f}</p>
            <p class='cyber-sub' style='color: {color_pnl};'>
                {signo}${abs(pnl_global):,.2f} <span style="font-size:0.8em; opacity:0.8;">({signo}{abs(pnl_pct_global):.2f}%)</span>
            </p>
            <div style="margin-top: 10px; font-size: 0.8rem; color: #888;">
                Total invertido por tus clientes: ${total_inv_base:,.2f}
            </div>
        </div>
        """, unsafe_allow_html=True)

        if not df_history_global.empty:
            if 'rango_admin' not in st.session_state: st.session_state.rango_admin = '1M'
            
            df_g = df_history_global.copy()
            max_d = df_g['fecha'].max()
            dias = {"1W":7, "1M":30, "3M":90, "6M":180, "1Y":365}
            
            if st.session_state.rango_admin in dias:
                df_g = df_g[df_g['fecha'] >= (max_d - pd.Timedelta(days=dias[st.session_state.rango_admin]))]

            fig_global = go.Figure()
            fig_global.add_trace(go.Scatter(x=df_g['fecha'], y=df_g['valor_total'], mode='lines', line=dict(color='#00FFA3', width=2), name='Valor Total (AUM)'))
            fig_global.add_trace(go.Scatter(x=df_g['fecha'], y=df_g['costo_inversion'], mode='lines', line=dict(color='rgba(255,255,255,0.3)', width=1, dash='dot'), name='Costo Inversión'))
            
            fig_global.update_layout(template="plotly_dark", height=320, margin=dict(l=0,r=0,t=10,b=10), hovermode="x unified", legend=dict(orientation="h", y=1.1, x=0.5, xanchor='center', bgcolor="rgba(0,0,0,0)"), yaxis=dict(gridcolor='#1A1A1A'), xaxis=dict(showgrid=False), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig_global, use_container_width=True, config={'displayModeBar': False})
            st.radio("Rango Tiempo", ["1W", "1M", "3M", "6M", "1Y", "TODO"], horizontal=True, label_visibility="collapsed", key="rango_admin")

        st.divider()

        st.subheader("📊 Composición del Portafolio Global")
        tab_g_activos, tab_g_clientes = st.tabs(["Por Activo (Top 10)", "Por Cliente (Top 10)"])
        
        with tab_g_activos:
            df_top_activos = df_final_global.sort_values('valor_usd', ascending=False)
            if len(df_top_activos) > 10:
                top_10 = df_top_activos.head(10)
                otros_val = df_top_activos.iloc[10:]['valor_usd'].sum()
                otros_row = pd.DataFrame([{'ticker': 'OTROS', 'valor_usd': otros_val}])
                df_pie_activos = pd.concat([top_10, otros_row], ignore_index=True)
            else:
                df_pie_activos = df_top_activos
            fig_pie = px.pie(df_pie_activos, values='valor_usd', names='ticker', hole=0.5)
            fig_pie.update_traces(marker=dict(line=dict(color='#030303', width=2)))
            fig_pie.update_layout(margin=dict(t=20, b=20, l=0, r=0), height=400)
            st.plotly_chart(fig_pie, use_container_width=True)
        
        with tab_g_clientes:
            holdings_por_cliente = df_clean_global.groupby(['id_cli', 'ticker'])['cantidad'].sum().reset_index()
            precios_ref = df_final_global[['ticker', 'precio_market']].drop_duplicates()
            holdings_por_cliente = holdings_por_cliente.merge(precios_ref, on='ticker', how='left')
            holdings_por_cliente['valor_usd'] = holdings_por_cliente['cantidad'] * holdings_por_cliente['precio_market']
            
            total_por_cliente = holdings_por_cliente.groupby('id_cli')['valor_usd'].sum().reset_index()
            nombres_clientes = df_all_users[['id_cliente', 'nombre']].copy()
            nombres_clientes['id_cliente'] = nombres_clientes['id_cliente'].astype(str)
            total_por_cliente = total_por_cliente.merge(nombres_clientes, left_on='id_cli', right_on='id_cliente', how='left')
            
            total_por_cliente = total_por_cliente.sort_values('valor_usd', ascending=False)
            if len(total_por_cliente) > 10:
                top_10_cli = total_por_cliente.head(10)
                otros_val_cli = total_por_cliente.iloc[10:]['valor_usd'].sum()
                otros_row_cli = pd.DataFrame([{'nombre': 'OTROS CLIENTES', 'valor_usd': otros_val_cli}])
                df_pie_clientes = pd.concat([top_10_cli, otros_row_cli], ignore_index=True)
            else:
                df_pie_clientes = total_por_cliente

            if not df_pie_clientes.empty:
                fig_cli = px.pie(df_pie_clientes, values='valor_usd', names='nombre', hole=0.5)
                fig_cli.update_traces(marker=dict(line=dict(color='#030303', width=2)))
                fig_cli.update_layout(margin=dict(t=20, b=20, l=0, r=0), height=400)
                st.plotly_chart(fig_cli, use_container_width=True)

# --- RANKING DE CLIENTES (VERSIÓN CYBER TEXT) ---
        st.markdown("---")
        st.subheader("🏆 Leaderboard & Rendimiento")
        
        costo_por_cliente = df_clean_global.groupby('id_cli')['costo_total_usd'].sum().reset_index()
        ranking_final = total_por_cliente.merge(costo_por_cliente, on='id_cli', how='left')
        
        ranking_final['Ganancia ($)'] = ranking_final['valor_usd'] - ranking_final['costo_total_usd']
        
        # Calcular rendimiento evitando división por cero
        ranking_final['Rendimiento (%)'] = ranking_final.apply(
            lambda x: (x['Ganancia ($)'] / x['costo_total_usd'] * 100) if x['costo_total_usd'] > 0 else 0, axis=1
        )
        ranking_final['Rendimiento (%)'] = ranking_final['Rendimiento (%)'].fillna(0)
        
        ranking_final = ranking_final.sort_values('valor_usd', ascending=False)
        
        # --- LÓGICA DE ESTILOS "CYBER" ---
        # Definimos una función para pintar el texto según el valor
        def estilo_rendimiento(val):
            color = '#00FFA3' if val >= 0 else '#FF5252' # Verde o Rojo
            return f'color: {color}; font-weight: bold;'
        
        # Creamos una columna visual con Emojis para que sea más intuitivo
        ranking_final['Trend'] = ranking_final['Rendimiento (%)'].apply(
            lambda x: "🚀 UP" if x > 0 else ("🔻 DOWN" if x < 0 else "➖ FLAT")
        )

        # Seleccionamos y Ordenamos columnas
        ranking_view = ranking_final[['nombre', 'valor_usd', 'costo_total_usd', 'Ganancia ($)', 'Rendimiento (%)']]

        # Renderizamos con Pandas Styler aplicando color AL TEXTO (Infalible)
        st.dataframe(
            ranking_view.style
            .format({
                "valor_usd": "${:,.2f}",
                "costo_total_usd": "${:,.2f}",
                "Ganancia ($)": "${:,.2f}",
                "Rendimiento (%)": "{:,.2f}%"
            })
            .applymap(estilo_rendimiento, subset=['Rendimiento (%)', 'Ganancia ($)']), # Aplica color a estas columnas
            hide_index=True,
            use_container_width=True,
            column_config={
                "nombre": "Cliente",
                "valor_usd": st.column_config.NumberColumn("Valor Actual", format="$%.2f"),
                "costo_total_usd": st.column_config.NumberColumn("Inversión Base", format="$%.2f"),
                "Ganancia ($)": st.column_config.NumberColumn("P/L ($)"),
                "Rendimiento (%)": st.column_config.NumberColumn("Rendimiento (%)")
            }
        )

    # TAB 2: DIRECTORIO
    with tab_clientes:
        st.markdown("### 📂 Mis Clientes")
        mis_clientes = df_all_users[(df_all_users['pyme_asociada'] == pyme_asociada) & (df_all_users['rol'] == 'cliente')]
        if not mis_clientes.empty:
            st.dataframe(mis_clientes[['nombre', 'usuario', 'id_cliente']], hide_index=True, use_container_width=True)

    # TAB 3: CREAR NUEVO
    with tab_crear:
        st.markdown("### 👤 Registrar Nuevo Inversionista")
        with st.form("form_crear_usuario"):
            c1, c2 = st.columns(2)
            nm = c1.text_input("Nombre"); uid = c1.text_input("ID")
            us = c2.text_input("Usuario"); pw = c2.text_input("Pass", type="password")
            if st.form_submit_button("Crear"):
                if nm and uid and us and pw:
                    ok, msg = portfolio_manager.crear_nuevo_usuario([us, pw, uid, nm, "cliente", pyme_asociada])
                    if ok: st.success(msg); time.sleep(1); st.rerun()
                    else: st.error(msg)

    # TAB 4: CARGA
    with tab_carga:
        st.markdown("### 📤 Carga Masiva")
        st.download_button("📥 Descargar Plantilla", data="ID_CLI,FECHA,TICKER,TIPO,CANTIDAD,PRECIO", file_name="plantilla.csv")
        st.file_uploader("Subir archivo", disabled=True)
# ==============================================================================
#  PANEL DE CLIENTE (TU DASHBOARD ACTUAL)
# ==============================================================================
def cliente_dashboard():
    # --- LOGICA ORIGINAL DE TU DASHBOARD ---
    
    # Carga de datos si no existen
    if 'datos_cargados' not in st.session_state:
        cargar_datos_cliente()

    # Recuperar datos de sesión
    df_clean = st.session_state['df_clean']
    df_precios_db = st.session_state['df_precios_db']
    df_final_base = st.session_state['df_final_base']
    trm = st.session_state['trm']
    nombre_cliente = st.session_state.user_info.get('nombre', 'Inversionista')

    # --- SIDEBAR (FILTROS) ---
    st.sidebar.header("FILTROS")
    
    # Filtros
    categorias = sorted(df_final_base['categoria'].unique().tolist()) if not df_final_base.empty else []
    sel_cat = st.sidebar.pills("Categoría", categorias, selection_mode="multi", default=categorias)
    if not sel_cat: sel_cat = categorias
    
    df_tickers = df_final_base[df_final_base['categoria'].isin(sel_cat)] if not df_final_base.empty else pd.DataFrame()
    tickers = sorted(df_tickers['ticker'].unique().tolist()) if not df_tickers.empty else []
    
    ver_todos = st.sidebar.checkbox("Ver todos los activos", value=True)
    if ver_todos: sel_tick = tickers
    else: sel_tick = st.sidebar.multiselect("Activos", tickers, default=tickers)

    # --- LÓGICA DE FILTRADO DASHBOARD ---
    if not sel_tick:
        st.warning("No hay activos para mostrar.")
        return # Salir de la función si no hay datos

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
    
    # --- GRÁFICOS DE TORTA ---
    st.subheader("📊 Composición Actual")

    if not df_final.empty:
        # 1. Obtenemos datos desagregados para el gráfico de Plataforma
        # NOTA: Esto requiere que tu portfolio_manager.py tenga el parámetro 'consolidar'
        try:
            df_plataformas = portfolio_manager.calcular_kardex(df_clean_filtered, consolidar=False)
        except TypeError:
            st.warning("⚠️ Debes actualizar portfolio_manager.py para ver plataformas.")
            df_plataformas = pd.DataFrame()

        # 2. Creamos 3 Pestañas
        tab_activos, tab_tipo, tab_plat = st.tabs(["Por Activo", "Por Categoría", "Por Plataforma"])
        
        with tab_activos:
            fig_activos = px.pie(df_final, values='valor_usd', names='ticker', hole=0.5)
            fig_activos.update_traces(marker=dict(line=dict(color='#030303', width=2)))
            fig_activos.update_layout(margin=dict(t=10, b=10, l=0, r=0))
            st.plotly_chart(fig_activos, use_container_width=True)
            
        with tab_tipo:
            color_map = {'CRYPTO': '#00FFA3', 'CRIPTO': '#00FFA3', 'ACCION': '#4169E1', 'STOCK': '#4169E1'}
            fig_tipo = px.pie(
                df_final, values='valor_usd', names='categoria', hole=0.5,
                color='categoria', color_discrete_map=color_map
            )
            fig_tipo.update_traces(textinfo='percent+label', marker=dict(line=dict(color='#030303', width=2)))
            fig_tipo.update_layout(margin=dict(t=10, b=10, l=0, r=0), showlegend=True)
            st.plotly_chart(fig_tipo, use_container_width=True)

        with tab_plat:
            if not df_plataformas.empty and 'plataforma' in df_plataformas.columns:
                # Agrupamos por plataforma sumando el costo o valor
                data_pie_plat = df_plataformas.groupby('plataforma')['costo_total_usd'].sum().reset_index()
                
                fig_plat = px.pie(
                    data_pie_plat, 
                    values='costo_total_usd', 
                    names='plataforma', 
                    hole=0.5,
                    color_discrete_sequence=px.colors.qualitative.Pastel
                )
                fig_plat.update_traces(marker=dict(line=dict(color='#030303', width=2)))
                fig_plat.update_layout(margin=dict(t=10, b=10, l=0, r=0))
                st.plotly_chart(fig_plat, use_container_width=True)
            else:
                st.info("No hay datos de plataforma disponibles.")
    
    st.divider()

    # --- DETALLE ---
    st.subheader("📋 Detalle de Activos")
    # Definimos la función de color (Verde/Rojo)
    def estilo_pnl(val):
        color = '#00FFA3' if val >= 0 else '#FF5252'
        return f'color: {color}; font-weight: bold;'

    # Aplicamos estilos
    st.dataframe(
        df_final[['ticker', 'categoria', 'cantidad', 'costo_promedio', 'precio_market', 'valor_usd', 'PnL_Unitaria']]
        .style
        .format({
            "cantidad": "{:.4f}",
            "costo_promedio": "${:,.2f}",
            "precio_market": "${:,.2f}",
            "valor_usd": "${:,.2f}",
            "PnL_Unitaria": "${:,.2f}"
        })
        .map(estilo_pnl, subset=['PnL_Unitaria']), # <--- AQUÍ APLICAMOS EL COLOR
        hide_index=True, 
        use_container_width=True,
        column_config={
            "ticker": "Activo",
            "categoria": "Tipo",
            "cantidad": "Cant",
            "costo_promedio": "Avg Price",
            "precio_market": "Precio",
            "valor_usd": "Valor Total",
            "PnL_Unitaria": "P/L ($)"
        }
    )


# ==============================================================================
#  FLUJO PRINCIPAL (CONTROLADOR DE TRÁFICO)
# ==============================================================================
if not st.session_state.authenticated:
    login_screen()
else:
    # 1. Barra Lateral Común (Usuario + Logout)
    with st.sidebar:
        # Mostramos nombre y botón de salida siempre arriba
        st.write(f"👤 **{st.session_state.user_info.get('nombre', 'Usuario')}**")
        if st.button("Cerrar Sesión"):
            st.session_state.clear()
            st.rerun()
        st.divider()

    # 2. Router de Vistas según ROL
    # Si la columna 'rol' no existe o está vacía, asumimos 'cliente' por defecto
    rol_usuario = st.session_state.user_info.get('rol', 'cliente')
    
    if rol_usuario == 'admin':
        admin_dashboard()
    else:
        # Solo cargamos la interfaz de cliente si NO es admin
        cliente_dashboard()