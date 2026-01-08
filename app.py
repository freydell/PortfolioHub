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
    
    # Nuevas Pestañas: Dashboard Global va primero
    tab_global, tab_clientes, tab_crear, tab_carga = st.tabs(["📊 Visión Global", "👥 Mis Clientes", "👤 Crear Nuevo", "📤 Cargar Datos"])
    
    # --------------------------------------------------------------------------
    # TAB 1: VISIÓN GLOBAL DEL PORTAFOLIO (SUPER PODER 🦅)
    # --------------------------------------------------------------------------
    with tab_global:
        st.markdown("### 🌎 Estado Total de Activos Bajo Gestión")
        
        # 1. Identificar a los clientes de esta PYME
        df_all_users = portfolio_manager.cargar_usuarios()
        
        if df_all_users.empty:
            st.warning("No se pudo cargar la base de usuarios.")
            return

        # Lista de IDs que pertenecen a esta PYME
        ids_mis_clientes = df_all_users[
            (df_all_users['pyme_asociada'] == pyme_asociada) & 
            (df_all_users['rol'] == 'cliente')
        ]['id_cliente'].astype(str).tolist()
        
        if not ids_mis_clientes:
            st.info("Aún no tienes clientes registrados para calcular el portafolio global.")
        else:
            with st.spinner("Consolidando portafolios de todos los clientes..."):
                # A. Cargar TODAS las transacciones
                df_raw_all, df_precios_db = portfolio_manager.cargar_datos_generales(cliente_id_filtro=None)
                
                # B. Filtrar solo las transacciones de MIS clientes
                if not df_raw_all.empty:
                    # Normalizamos nombre de columna ID por si acaso
                    col_id_raw = 'ID_CLI' if 'ID_CLI' in df_raw_all.columns else 'id_cli'
                    
                    if col_id_raw in df_raw_all.columns:
                        df_raw_all[col_id_raw] = df_raw_all[col_id_raw].astype(str).str.strip()
                        df_trx_pyme = df_raw_all[df_raw_all[col_id_raw].isin(ids_mis_clientes)].copy()
                    else:
                        st.error(f"No se encontró la columna de ID Cliente ({col_id_raw}) en el archivo de transacciones.")
                        df_trx_pyme = pd.DataFrame()
                else:
                    df_trx_pyme = pd.DataFrame()

            if df_trx_pyme.empty:
                st.warning("Tus clientes aún no tienen transacciones registradas.")
            else:
                # --- PROCESAMIENTO GLOBAL ---
                df_clean_global = portfolio_manager.procesar_transacciones(df_trx_pyme)
                inventario_global = portfolio_manager.calcular_kardex(df_clean_global)
                df_final_global = market_data.obtener_precios(inventario_global)
                
                # Enriquecer datos globales
                if 'categoria' in df_clean_global.columns:
                    mapa_cat = df_clean_global[['ticker', 'categoria']].drop_duplicates(subset='ticker').set_index('ticker')['categoria']
                    df_final_global['categoria'] = df_final_global['ticker'].map(mapa_cat).fillna('Otros').str.upper()
                else:
                    df_final_global['categoria'] = 'SIN CATEGORIA'

                trm_global = market_data.obtener_trm_actual()
                df_final_global['valor_usd'] = df_final_global['precio_market'] * df_final_global['cantidad']
                df_final_global['costo_promedio'] = df_final_global.apply(lambda x: x['costo_total_usd'] / x['cantidad'] if x['cantidad'] > 0 else 0, axis=1)
                df_final_global['PnL_Unitaria'] = df_final_global['valor_usd'] - df_final_global['costo_total_usd']

                # --- KPI CARD GLOBAL ---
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

                # --- GRÁFICA HISTÓRICA GLOBAL ---
                with st.spinner("Generando histórico global..."):
                    df_history_global = portfolio_manager.preparar_datos_grafico(df_clean_global, df_precios_db)
                
                if not df_history_global.empty:
                    fig_global = go.Figure()
                    fig_global.add_trace(go.Scatter(x=df_history_global['fecha'], y=df_history_global['valor_total'], 
                                                  mode='lines', line=dict(color='#00FFA3', width=2), name='AUM Total'))
                    fig_global.update_layout(template="plotly_dark", height=300, margin=dict(l=0,r=0,t=10,b=10), 
                                           paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
                    st.plotly_chart(fig_global, use_container_width=True, config={'displayModeBar': False})

                st.divider()

                # --- DESGLOSE ESTRATÉGICO (AHORA CON PESTAÑAS) ---
                st.subheader("📊 Composición del Portafolio Global")
                
                # Pestañas para cambiar la vista de la torta
                tab_g_activos, tab_g_clientes = st.tabs(["Por Activo", "Por Cliente"])
                
                # 1. Gráfico Por Activos
                with tab_g_activos:
                    fig_pie = px.pie(df_final_global, values='valor_usd', names='ticker', hole=0.5)
                    fig_pie.update_traces(marker=dict(line=dict(color='#030303', width=2)))
                    # Ajuste de altura para que se vea grande y bonito
                    fig_pie.update_layout(margin=dict(t=20, b=20, l=0, r=0), height=400)
                    st.plotly_chart(fig_pie, use_container_width=True)
                
                # 2. Gráfico Por Clientes
                with tab_g_clientes:
                    # Calcular valor por cliente
                    holdings_por_cliente = df_clean_global.groupby(['id_cli', 'ticker'])['cantidad'].sum().reset_index()
                    precios_ref = df_final_global[['ticker', 'precio_market']].drop_duplicates()
                    holdings_por_cliente = holdings_por_cliente.merge(precios_ref, on='ticker', how='left')
                    holdings_por_cliente['valor_usd'] = holdings_por_cliente['cantidad'] * holdings_por_cliente['precio_market']
                    
                    total_por_cliente = holdings_por_cliente.groupby('id_cli')['valor_usd'].sum().reset_index()
                    
                    nombres_clientes = df_all_users[['id_cliente', 'nombre']].copy()
                    nombres_clientes['id_cliente'] = nombres_clientes['id_cliente'].astype(str)
                    
                    total_por_cliente = total_por_cliente.merge(nombres_clientes, left_on='id_cli', right_on='id_cliente', how='left')
                    
                    if not total_por_cliente.empty:
                        fig_cli = px.pie(total_por_cliente, values='valor_usd', names='nombre', hole=0.5)
                        fig_cli.update_traces(marker=dict(line=dict(color='#030303', width=2)))
                        fig_cli.update_layout(margin=dict(t=20, b=20, l=0, r=0), height=400)
                        st.plotly_chart(fig_cli, use_container_width=True)
                    else:
                        st.info("No hay datos suficientes para el desglose por clientes.")

                # Tabla Resumen (Leaderboard) siempre visible abajo
                st.markdown("---")
                st.subheader("🏆 Ranking de Clientes")
                if 'total_por_cliente' in locals() and not total_por_cliente.empty:
                    st.dataframe(
                        total_por_cliente[['nombre', 'valor_usd']].sort_values('valor_usd', ascending=False),
                        hide_index=True,
                        use_container_width=True,
                        column_config={
                            "nombre": "Cliente",
                            "valor_usd": st.column_config.NumberColumn("Valor Portafolio", format="$%.2f")
                        }
                    )


    # --------------------------------------------------------------------------
    # TAB 2: DIRECTORIO DE CLIENTES (Gestión Básica)
    # --------------------------------------------------------------------------
    with tab_clientes:
        st.markdown("### 📂 Mis Clientes")
        
        if not df_all_users.empty and 'pyme_asociada' in df_all_users.columns:
            mis_clientes = df_all_users[
                (df_all_users['pyme_asociada'] == pyme_asociada) & 
                (df_all_users['rol'] == 'cliente')
            ]
            
            if not mis_clientes.empty:
                st.dataframe(
                    mis_clientes[['nombre', 'usuario', 'id_cliente']],
                    hide_index=True,
                    use_container_width=True,
                    column_config={
                        "nombre": "Nombre Inversionista",
                        "usuario": "Usuario Acceso",
                        "id_cliente": "ID Enlace Datos"
                    }
                )
                st.caption(f"Total Clientes: {len(mis_clientes)}")
            else:
                st.info("Aún no tienes clientes registrados bajo tu empresa.")
        else:
            st.error("No se pudo cargar la lista de usuarios.")

    # --------------------------------------------------------------------------
    # TAB 3: CREAR NUEVO
    # --------------------------------------------------------------------------
    with tab_crear:
        st.markdown("### 👤 Registrar Nuevo Inversionista")
        st.info("Crea una credencial de acceso para que tu cliente pueda ver su portafolio.")
        
        with st.form("form_crear_usuario"):
            col_a, col_b = st.columns(2)
            with col_a:
                nuevo_nombre = st.text_input("Nombre Completo")
                nuevo_id = st.text_input("Documento ID (Cédula/NIT)")
            with col_b:
                nuevo_user = st.text_input("Usuario")
                nuevo_pass = st.text_input("Contraseña", type="password")
            
            submitted = st.form_submit_button("Crear Cliente", use_container_width=True)
            
            if submitted:
                if nuevo_nombre and nuevo_id and nuevo_user and nuevo_pass:
                    datos_new = [nuevo_user, nuevo_pass, nuevo_id, nuevo_nombre, "cliente", pyme_asociada]
                    with st.spinner("Registrando..."):
                        exito, mensaje = portfolio_manager.crear_nuevo_usuario(datos_new)
                    if exito:
                        st.success(f"✅ {mensaje}")
                        time.sleep(1)
                        st.rerun()
                    else:
                        st.error(f"❌ {mensaje}")
                else:
                    st.warning("Completa todos los campos.")

    # --------------------------------------------------------------------------
    # TAB 4: CARGA DE DATOS
    # --------------------------------------------------------------------------
    with tab_carga:
        st.markdown("### 📤 Carga Masiva")
        st.info("Arrastra aquí los archivos de IBKR o Excel de tus clientes.")
        st.file_uploader("Subir transacciones", disabled=True)
        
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
        tab_activos, tab_tipo = st.tabs(["Por Activo", "Por Categoría"])
        
        with tab_activos:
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