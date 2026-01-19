import streamlit as st
import pandas as pd
import time
import portfolio_manager
import market_data
import plotly.express as px
import plotly.graph_objects as go
import hashlib
import random
from datetime import datetime

# --- CONFIGURACIÓN DE PÁGINA ---
st.set_page_config(
    page_title="PortfolioHub",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# --- CSS PERSONALIZADO ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@300;400;600;700&display=swap');
    html, body, [class*="css"] { font-family: 'Space Grotesk', sans-serif; }
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    
    /* Estilos Landing */
    .role-card {
        background-color: white;
        padding: 2rem;
        border-radius: 1rem;
        border: 2px solid #e5e7eb;
        height: 100%;
        transition: all 0.3s;
        cursor: pointer;
        color: #1f2937;
    }
    .role-card:hover {
        border-color: #3b82f6;
        box-shadow: 0 10px 25px rgba(0,0,0,0.1);
        transform: translateY(-2px);
    }
    .gradient-text {
        background: linear-gradient(to right, #3b82f6, #8b5cf6);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: bold;
    }

    /* Estilos Dashboard (Cyberpunk) */
    .cyber-card {
        background-color: rgba(10, 10, 10, 0.8);
        border: 1px solid #333;
        border-radius: 12px;
        padding: 20px;
        margin-bottom: 10px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.3);
    }
    .cyber-detail { font-size: 0.8rem; color: #888; letter-spacing: 1px; text-transform: uppercase; }
    .cyber-big { font-size: 2.2rem; font-weight: 700; color: #FFF; margin: 5px 0; }
    .cyber-sub { font-size: 1.1rem; margin-top: -5px; }
    .admin-header { color: #00FFA3; border-bottom: 1px solid #333; padding-bottom: 10px; margin-bottom: 20px; }
    
    @media (prefers-color-scheme: dark) {
        .role-card { background-color: #1f2937; border-color: #374151; color: white; }
    }
</style>
""", unsafe_allow_html=True)

# --- GESTIÓN DE ESTADO ---
if 'authenticated' not in st.session_state: st.session_state.authenticated = False
if 'user_info' not in st.session_state: st.session_state.user_info = None
if 'view_mode' not in st.session_state: st.session_state.view_mode = 'landing'
if 'onboarding_step' not in st.session_state: st.session_state.onboarding_step = 1

# ==============================================================================
#  HELPER FUNCTIONS
# ==============================================================================

def generar_id_unico():
    return str(int(time.time()))[-8:] + str(random.randint(10,99))

def registrar_usuario_backend(email, password, nombre, tipo, pyme_asoc='General'):
    new_id = generar_id_unico()
    rol = 'cliente' if tipo == 'INDIVIDUAL' else 'admin'
    datos = [email, password, new_id, nombre, rol, pyme_asoc]
    
    try:
        ok, msg = portfolio_manager.crear_nuevo_usuario(datos)
        if ok:
            st.session_state.user_info = {
                'usuario': email, 'password': password, 'id_cliente': new_id,
                'nombre': nombre, 'rol': rol, 'pyme_asociada': pyme_asoc
            }
            st.session_state.authenticated = True
            return True, msg
        else:
            return False, msg
    except Exception as e:
        return False, str(e)

def check_login(username, password):
    df_users = portfolio_manager.cargar_usuarios()
    if df_users.empty: return False
    user_row = df_users[df_users['usuario'] == username]
    if not user_row.empty:
        stored_pass = str(user_row.iloc[0]['password']).strip()
        if stored_pass == password:
            st.session_state.user_info = user_row.iloc[0].to_dict()
            return True
    return False

# ==============================================================================
#  VISTAS: LANDING & ONBOARDING
# ==============================================================================

def show_landing():
    col_nav1, col_nav2 = st.columns([6, 1])
    with col_nav2:
        if st.button("🔐 Iniciar Sesión", use_container_width=True):
            st.session_state.view_mode = 'login'
            st.rerun()

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("<div style='text-align: center; margin-top: 2rem;'>", unsafe_allow_html=True)
        st.markdown("<div style='display: inline-block; background: #dbeafe; color: #1e40af; padding: 0.5rem 1rem; border-radius: 2rem; font-size: 0.875rem; font-weight: 600; margin-bottom: 1.5rem;'>⚡ Todas tus inversiones en un solo lugar</div>", unsafe_allow_html=True)
        st.markdown("<h1 style='font-size: 3.5rem; font-weight: bold; line-height: 1.2; margin-bottom: 1rem;'>Tu portafolio completo,<br/><span class='gradient-text'>sin cambiar de app</span></h1>", unsafe_allow_html=True)
        st.markdown("<p style='font-size: 1.25rem; color: #6b7280; margin-bottom: 2rem;'>Consolida Hapi, Interactive Brokers, E*TRADE y Cripto.<br/>Ve tu rendimiento real (FIFO) en tiempo real.</p>", unsafe_allow_html=True)
        col_a, col_b, col_c = st.columns(3)
        with col_a: st.markdown("✅ Gratis para siempre")
        with col_b: st.markdown("✅ Setup en 2 minutos")
        with col_c: st.markdown("✅ 100% seguro")
        st.markdown("</div><br/><br/>", unsafe_allow_html=True)
        
        st.markdown("<h2 style='text-align: center; font-size: 2rem; font-weight: bold; margin-bottom: 2rem;'>¿Cómo quieres usar la plataforma?</h2>", unsafe_allow_html=True)
        col_left, col_right = st.columns(2, gap="large")
        
        with col_left:
            st.markdown("""
            <div class='role-card'>
                <div style='font-size: 3rem; margin-bottom: 1rem;'>📈</div>
                <h3 style='font-size: 1.5rem; font-weight: bold; margin-bottom: 0.5rem;'>Para Mi Portafolio</h3>
                <p style='color: #6b7280; margin-bottom: 1.5rem;'>Soy inversionista y quiero ver todas mis inversiones unificadas.</p>
            </div>
            """, unsafe_allow_html=True)
            if st.button("🚀 Crear Cuenta Personal", key="ind_btn", use_container_width=True, type="primary"):
                st.session_state.view_mode = 'onboarding_ind'
                st.session_state.onboarding_step = 1
                st.rerun()
        
        with col_right:
            st.markdown("""
            <div class='role-card' style='border-color: #8b5cf6;'>
                <div style='font-size: 3rem; margin-bottom: 1rem;'>👥</div>
                <h3 style='font-size: 1.5rem; font-weight: bold; margin-bottom: 0.5rem; color: #8b5cf6;'>Para Mis Clientes</h3>
                <p style='color: #6b7280; margin-bottom: 1.5rem;'>Soy asesor financiero y quiero gestionar múltiples portafolios.</p>
            </div>
            """, unsafe_allow_html=True)
            if st.button("💼 Configurar Panel Asesor", key="pyme_btn", use_container_width=True):
                st.session_state.view_mode = 'onboarding_pyme'
                st.rerun()

def login_screen():
    col1, col2, col3 = st.columns([1,1,1])
    with col2:
        st.markdown("<br><br>", unsafe_allow_html=True)
        st.markdown("## 🔐 Iniciar Sesión")
        username = st.text_input("Email / Usuario")
        password = st.text_input("Contraseña", type="password")
        if st.button("Entrar", type="primary", use_container_width=True):
            if check_login(username, password):
                st.session_state.authenticated = True
                st.success("¡Bienvenido!")
                time.sleep(0.5)
                st.rerun()
            else:
                st.error("Credenciales incorrectas")
        if st.button("⬅️ Volver", use_container_width=True):
            st.session_state.view_mode = 'landing'
            st.rerun()

def onboarding_individual():
    progress = st.session_state.onboarding_step / 3
    st.progress(progress)
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        if st.session_state.onboarding_step == 1:
            st.markdown("## 👋 ¡Bienvenido!")
            with st.form("reg_ind_form"):
                nombre = st.text_input("¿Cómo te llamas?")
                email = st.text_input("Email")
                password = st.text_input("Contraseña", type="password")
                if st.form_submit_button("Continuar ➡️", use_container_width=True, type="primary"):
                    if nombre and email and password:
                        ok, msg = registrar_usuario_backend(email, password, nombre, 'INDIVIDUAL')
                        if ok:
                            st.session_state.onboarding_step = 2
                            st.rerun()
                        else:
                            st.error(msg)
        elif st.session_state.onboarding_step == 2:
            st.markdown("## ⚡ ¿Cómo quieres empezar?")
            if st.button("Inicio Rápido (Manual)", use_container_width=True):
                st.session_state.ingestion_method = 'quick'
                st.session_state.onboarding_step = 3
                st.rerun()
            if st.button("Importar Historial (CSV)", use_container_width=True):
                st.session_state.ingestion_method = 'csv'
                st.session_state.onboarding_step = 3
                st.rerun()
        elif st.session_state.onboarding_step == 3:
            st.success("¡Cuenta creada!")
            if st.button("Ir a mi Dashboard →", type="primary", use_container_width=True):
                st.session_state.view_mode = 'dashboard_active'
                st.rerun()

def onboarding_pyme():
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("## 👥 Registro de Asesor")
        with st.form("reg_pyme_form"):
            empresa = st.text_input("Nombre de tu Firma/Empresa")
            email = st.text_input("Email Administrativo")
            password = st.text_input("Contraseña", type="password")
            if st.form_submit_button("Crear Panel Admin", type="primary", use_container_width=True):
                if empresa and email and password:
                    ok, msg = registrar_usuario_backend(email, password, 'Admin', 'PYME', pyme_asoc=empresa)
                    if ok:
                        st.success("¡Panel creado!")
                        time.sleep(1)
                        st.rerun()
                    else:
                        st.error(msg)
        if st.button("Cancelar"):
            st.session_state.view_mode = 'landing'
            st.rerun()

# ==============================================================================
#  PANEL DE ADMINISTRACIÓN (PYME)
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
            
            # Inicializamos variables vacías por defecto
            df_clean_global = pd.DataFrame()
            df_final_global = pd.DataFrame()
            df_history_global = pd.DataFrame()
            ids_mis_clientes = []
            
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
                
                if not inventario_global.empty:
                    df_final_global = market_data.obtener_precios(inventario_global)
                    
                    if 'categoria' in df_clean_global.columns:
                        mapa_cat = df_clean_global[['ticker', 'categoria']].drop_duplicates(subset='ticker').set_index('ticker')['categoria']
                        df_final_global['categoria'] = df_final_global['ticker'].map(mapa_cat).fillna('Otros').str.upper()
                    else:
                        df_final_global['categoria'] = 'SIN CATEGORIA'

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

    data = st.session_state.admin_data
    df_clean_global = data['df_clean_global']
    df_final_global = data['df_final_global']
    df_history_global = data['df_history_global']
    df_all_users = data['df_all_users']
    ids_mis_clientes = data['ids_mis_clientes']

    # --- INTERFAZ ---
    tab_global, tab_clientes, tab_crear, tab_carga = st.tabs(["📊 Visión Global", "👥 Mis Clientes", "👤 Crear Nuevo", "📤 Cargar Datos"])
    
    # TAB 1: VISIÓN GLOBAL
    with tab_global:
        st.markdown("### 🌎 Estado Total de Activos Bajo Gestión")

        if df_final_global.empty:
            st.info("👋 ¡Bienvenido al panel de administrador!")
            st.markdown("Aún no hay datos financieros. Comienza registrando un cliente.")
            total_aum = 0; total_inv_base = 0; pnl_global = 0; pnl_pct_global = 0
        else:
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
            if not df_final_global.empty:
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
                st.plotly_chart(fig_pie, use_container_width=True)
        
        with tab_g_clientes:
            if not df_clean_global.empty and not df_final_global.empty:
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
                    st.plotly_chart(fig_cli, use_container_width=True)

        st.markdown("---")
        st.subheader("🏆 Leaderboard & Rendimiento")
        if not df_clean_global.empty and 'total_por_cliente' in locals() and not total_por_cliente.empty:
            costo_por_cliente = df_clean_global.groupby('id_cli')['costo_total_usd'].sum().reset_index()
            ranking_final = total_por_cliente.merge(costo_por_cliente, on='id_cli', how='left')
            ranking_final['Ganancia ($)'] = ranking_final['valor_usd'] - ranking_final['costo_total_usd']
            ranking_final['Rendimiento (%)'] = ranking_final.apply(
                lambda x: (x['Ganancia ($)'] / x['costo_total_usd'] * 100) if x['costo_total_usd'] > 0 else 0, axis=1
            )
            ranking_final = ranking_final.sort_values('valor_usd', ascending=False)
            def estilo_rendimiento(val):
                color = '#00FFA3' if val >= 0 else '#FF5252' 
                return f'color: {color}; font-weight: bold;'
            ranking_view = ranking_final[['nombre', 'valor_usd', 'costo_total_usd', 'Ganancia ($)', 'Rendimiento (%)']]
            st.dataframe(
                ranking_view.style.format({
                    "valor_usd": "${:,.2f}", "costo_total_usd": "${:,.2f}", "Ganancia ($)": "${:,.2f}", "Rendimiento (%)": "{:,.2f}%"
                }).map(estilo_rendimiento, subset=['Rendimiento (%)', 'Ganancia ($)']), 
                hide_index=True, use_container_width=True
            )
        else:
            st.info("No hay datos suficientes para generar el ranking.")

    with tab_clientes:
        st.markdown("### 📂 Mis Clientes")
        mis_clientes = df_all_users[(df_all_users['pyme_asociada'] == pyme_asociada) & (df_all_users['rol'] == 'cliente')]
        if not mis_clientes.empty:
            st.dataframe(mis_clientes[['nombre', 'usuario', 'id_cliente']], hide_index=True, use_container_width=True)

    with tab_crear:
        st.markdown("### 👤 Registrar Nuevo Inversionista")
        with st.form("form_crear_usuario", clear_on_submit=True):
            c1, c2 = st.columns(2)
            nm = c1.text_input("Nombre Cliente")
            uid = c1.text_input("ID Cliente (Opcional)")
            us = c2.text_input("Usuario / Email")
            pw = c2.text_input("Contraseña Temporal", type="password")
            if st.form_submit_button("Crear Cliente", type="primary"):
                if nm and us and pw:
                    final_uid = uid if uid else generar_id_unico()
                    ok, msg = portfolio_manager.crear_nuevo_usuario([us, pw, final_uid, nm, "cliente", pyme_asociada])
                    if ok:
                        st.success(f"✅ ¡Cliente {nm} creado exitosamente!")
                        st.balloons()
                        if 'admin_data_loaded' in st.session_state: del st.session_state['admin_data_loaded']
                        time.sleep(2)
                        st.rerun()
                    else: st.error(f"❌ Error: {msg}")
                else: st.warning("Completa todos los campos obligatorios.")

    with tab_carga:
        st.markdown("### 📤 Carga Masiva")
        st.download_button("📥 Descargar Plantilla", data="ID_CLI,FECHA,TICKER,TIPO,CANTIDAD,PRECIO", file_name="plantilla.csv")
        st.file_uploader("Subir archivo", disabled=True)

# ==============================================================================
#  FUNCIONES CLIENTE (DASHBOARD ORIGINAL RESTAURADO)
# ==============================================================================
def cargar_datos_cliente():
    client_id = st.session_state.user_info['id_cliente']
    with st.spinner(f'Sincronizando...'):
        df_raw, df_precios_db = portfolio_manager.cargar_datos_generales(cliente_id_filtro=client_id)
        # Procesamos datos
        df_clean = portfolio_manager.procesar_transacciones(df_raw) if not df_raw.empty else pd.DataFrame()
        inventario = portfolio_manager.calcular_kardex(df_clean) if not df_clean.empty else pd.DataFrame()
        
        # Valorizamos
        if not inventario.empty:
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
        else:
            df_final = pd.DataFrame()
            trm = 4000

        # Guardamos en sesión
        st.session_state['datos_cargados'] = True
        st.session_state['df_clean'] = df_clean
        st.session_state['df_precios_db'] = df_precios_db
        st.session_state['df_final_base'] = df_final
        st.session_state['trm'] = trm

def cliente_dashboard():
    # --- LOGICA ORIGINAL DE TU DASHBOARD ---
    
    # Carga de datos si no existen
    if 'datos_cargados' not in st.session_state:
        cargar_datos_cliente()

    # Recuperar datos de sesión
    df_clean = st.session_state.get('df_clean', pd.DataFrame())
    df_precios_db = st.session_state.get('df_precios_db', pd.DataFrame())
    df_final_base = st.session_state.get('df_final_base', pd.DataFrame())
    trm = st.session_state.get('trm', 4000)
    nombre_cliente = st.session_state.user_info.get('nombre', 'Inversionista')

    # --- SIDEBAR (FILTROS) ---
    st.sidebar.header("FILTROS")
    
    # Filtros
    categorias = sorted(df_final_base['categoria'].unique().tolist()) if not df_final_base.empty else []
    sel_cat = st.sidebar.multiselect("Categoría", categorias, default=categorias) # Changed back to multiselect as 'pills' might not be in older streamlit versions
    if not sel_cat: sel_cat = categorias
    
    if not df_final_base.empty:
        df_tickers = df_final_base[df_final_base['categoria'].isin(sel_cat)]
        tickers = sorted(df_tickers['ticker'].unique().tolist())
    else:
        df_tickers = pd.DataFrame()
        tickers = []
    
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
#  MAIN ROUTER
# ==============================================================================
def main():
    if not st.session_state.authenticated:
        mode = st.session_state.view_mode
        if mode == 'landing': show_landing()
        elif mode == 'login': login_screen()
        elif mode == 'onboarding_ind': onboarding_individual()
        elif mode == 'onboarding_pyme': onboarding_pyme()
    else:
        with st.sidebar:
            st.write(f"👤 **{st.session_state.user_info.get('nombre', 'Usuario')}**")
            if st.button("Cerrar Sesión"):
                st.session_state.clear()
                st.rerun()
            st.divider()
        
        rol = st.session_state.user_info.get('rol', 'cliente')
        if rol == 'admin' or rol == 'PYME':
            admin_dashboard()
        else:
            cliente_dashboard()

if __name__ == "__main__":
    main()