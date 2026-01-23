import streamlit as st
import pandas as pd
import time
import portfolio_manager
import market_data
import plotly.express as px
import plotly.graph_objects as go
import random
from datetime import datetime, date
import yfinance as yf
import re
import uuid
import re
from difflib import get_close_matches

TICKER_DATABASE = {
    # Acciones US
    'AAPL': {'name': 'Apple Inc.', 'type': 'stock', 'exchange': 'NASDAQ'},
    'MSFT': {'name': 'Microsoft Corporation', 'type': 'stock', 'exchange': 'NASDAQ'},
    'GOOGL': {'name': 'Alphabet Inc.', 'type': 'stock', 'exchange': 'NASDAQ'},
    'AMZN': {'name': 'Amazon.com Inc.', 'type': 'stock', 'exchange': 'NASDAQ'},
    'NVDA': {'name': 'NVIDIA Corporation', 'type': 'stock', 'exchange': 'NASDAQ'},
    'TSLA': {'name': 'Tesla Inc.', 'type': 'stock', 'exchange': 'NASDAQ'},
    'META': {'name': 'Meta Platforms Inc.', 'type': 'stock', 'exchange': 'NASDAQ'},
    'NFLX': {'name': 'Netflix Inc.', 'type': 'stock', 'exchange': 'NASDAQ'},
    'AMD': {'name': 'Advanced Micro Devices', 'type': 'stock', 'exchange': 'NASDAQ'},
    'INTC': {'name': 'Intel Corporation', 'type': 'stock', 'exchange': 'NASDAQ'},
    'ORCL': {'name': 'Oracle Corporation', 'type': 'stock', 'exchange': 'NYSE'},
    'CSCO': {'name': 'Cisco Systems Inc.', 'type': 'stock', 'exchange': 'NASDAQ'},
    'ADBE': {'name': 'Adobe Inc.', 'type': 'stock', 'exchange': 'NASDAQ'},
    'CRM': {'name': 'Salesforce Inc.', 'type': 'stock', 'exchange': 'NYSE'},
    'PYPL': {'name': 'PayPal Holdings Inc.', 'type': 'stock', 'exchange': 'NASDAQ'},
    'DIS': {'name': 'The Walt Disney Company', 'type': 'stock', 'exchange': 'NYSE'},
    'NKE': {'name': 'Nike Inc.', 'type': 'stock', 'exchange': 'NYSE'},
    'V': {'name': 'Visa Inc.', 'type': 'stock', 'exchange': 'NYSE'},
    'MA': {'name': 'Mastercard Inc.', 'type': 'stock', 'exchange': 'NYSE'},
    'BA': {'name': 'Boeing Company', 'type': 'stock', 'exchange': 'NYSE'},
    'JPM': {'name': 'JPMorgan Chase & Co.', 'type': 'stock', 'exchange': 'NYSE'},
    'JNJ': {'name': 'Johnson & Johnson', 'type': 'stock', 'exchange': 'NYSE'},
    'PG': {'name': 'Procter & Gamble', 'type': 'stock', 'exchange': 'NYSE'},
    'KO': {'name': 'Coca-Cola Company', 'type': 'stock', 'exchange': 'NYSE'},
    'PEP': {'name': 'PepsiCo Inc.', 'type': 'stock', 'exchange': 'NASDAQ'},
    'WMT': {'name': 'Walmart Inc.', 'type': 'stock', 'exchange': 'NYSE'},
    'HD': {'name': 'Home Depot Inc.', 'type': 'stock', 'exchange': 'NYSE'},
    'MCD': {'name': 'McDonald\'s Corporation', 'type': 'stock', 'exchange': 'NYSE'},
    'SBUX': {'name': 'Starbucks Corporation', 'type': 'stock', 'exchange': 'NASDAQ'},
    'PLTR': {'name': 'Palantir Technologies', 'type': 'stock', 'exchange': 'NYSE'},
    'HOOD': {'name': 'Robinhood Markets Inc.', 'type': 'stock', 'exchange': 'NASDAQ'},
    'HIMS': {'name': 'Hims & Hers Health', 'type': 'stock', 'exchange': 'NYSE'},
    'QSI': {'name': 'Quantum-Si Inc.', 'type': 'stock', 'exchange': 'NASDAQ'},
    'STKE': {'name': 'Stake Technologies', 'type': 'stock', 'exchange': 'OTC'},
    
    # ETFs
    'SPY': {'name': 'SPDR S&P 500 ETF', 'type': 'etf', 'exchange': 'NYSE'},
    'QQQ': {'name': 'Invesco QQQ Trust', 'type': 'etf', 'exchange': 'NASDAQ'},
    'VOO': {'name': 'Vanguard S&P 500 ETF', 'type': 'etf', 'exchange': 'NYSE'},
    'VTI': {'name': 'Vanguard Total Stock Market', 'type': 'etf', 'exchange': 'NYSE'},
    'IWM': {'name': 'iShares Russell 2000 ETF', 'type': 'etf', 'exchange': 'NYSE'},
    'DIA': {'name': 'SPDR Dow Jones Industrial', 'type': 'etf', 'exchange': 'NYSE'},
    'SCHD': {'name': 'Schwab US Dividend Equity', 'type': 'etf', 'exchange': 'NYSE'},
    'ARKK': {'name': 'ARK Innovation ETF', 'type': 'etf', 'exchange': 'NYSE'},
    'JEPI': {'name': 'JPMorgan Equity Premium', 'type': 'etf', 'exchange': 'NYSE'},
    
    # Criptos
    'BTC-USD': {'name': 'Bitcoin', 'type': 'crypto', 'exchange': 'Crypto'},
    'ETH-USD': {'name': 'Ethereum', 'type': 'crypto', 'exchange': 'Crypto'},
    'SOL-USD': {'name': 'Solana', 'type': 'crypto', 'exchange': 'Crypto'},
    'BNB-USD': {'name': 'Binance Coin', 'type': 'crypto', 'exchange': 'Crypto'},
    'XRP-USD': {'name': 'Ripple', 'type': 'crypto', 'exchange': 'Crypto'},
    'ADA-USD': {'name': 'Cardano', 'type': 'crypto', 'exchange': 'Crypto'},
    'DOGE-USD': {'name': 'Dogecoin', 'type': 'crypto', 'exchange': 'Crypto'},
    'MATIC-USD': {'name': 'Polygon', 'type': 'crypto', 'exchange': 'Crypto'},
    'DOT-USD': {'name': 'Polkadot', 'type': 'crypto', 'exchange': 'Crypto'},
    'AVAX-USD': {'name': 'Avalanche', 'type': 'crypto', 'exchange': 'Crypto'},
    'JUP-USD': {'name': 'Jupiter', 'type': 'crypto', 'exchange': 'Solana'},
    'JTO-USD': {'name': 'Jito', 'type': 'crypto', 'exchange': 'Solana'},
    'NOS-USD': {'name': 'Nosana', 'type': 'crypto', 'exchange': 'Solana'},
    'SHDW-USD': {'name': 'Shadow', 'type': 'crypto', 'exchange': 'Solana'},
}

# --- CONFIGURACIÓN DE PÁGINA ---
st.set_page_config(page_title="PortfolioHub", page_icon="📊", layout="wide", initial_sidebar_state="collapsed")

# --- CSS ---
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700;800;900&display=swap');
    
    /* RESET Y BASE */
    html, body, [class*="css"] { 
        font-family: 'Inter', sans-serif;
        background-color: #0A0A0A;
        color: #FFFFFF;
    }
    
    /* OCULTAR BRANDING STREAMLIT */
    #MainMenu {visibility: hidden;} 
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    /* VARIABLES CSS */
    :root {
        --primary: #00FFA3;
        --primary-dark: #00CC82;
        --secondary: #3B82F6;
        --accent: #8B5CF6;
        --bg-dark: #0A0A0A;
        --bg-card: #1A1A1A;
        --bg-card-hover: #252525;
        --text-primary: #FFFFFF;
        --text-secondary: #A0A0A0;
        --text-muted: #666666;
    }
    
    /* CONTENEDOR PRINCIPAL */
    .main {
        background-color: var(--bg-dark);
    }
    
    /* GRADIENT TEXT (Marca registrada) */
    .gradient-text { 
        background: linear-gradient(135deg, var(--primary) 0%, var(--secondary) 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 900;
    }
    
    /* CARDS */
    .role-card { 
        background: var(--bg-card);
        padding: 2.5rem;
        border-radius: 1rem;
        border: 2px solid #333;
        height: 100%;
        cursor: pointer;
        color: var(--text-primary);
        transition: all 0.3s ease;
        position: relative;
        overflow: hidden;
    }
    
    .role-card:hover { 
        border-color: var(--primary);
        transform: translateY(-4px);
        box-shadow: 0 10px 40px rgba(0, 255, 163, 0.2);
    }
    
    .role-card::before {
        content: '';
        position: absolute;
        top: 0;
        left: 0;
        width: 100%;
        height: 3px;
        background: linear-gradient(90deg, var(--primary), var(--secondary));
        opacity: 0;
        transition: opacity 0.3s;
    }
    
    .role-card:hover::before {
        opacity: 1;
    }
    
    /* CYBER CARDS (Dashboard) */
    .cyber-card { 
        background: linear-gradient(135deg, var(--bg-card) 0%, #1F1F1F 100%);
        border: 1px solid #333;
        border-radius: 12px;
        padding: 20px;
        margin-bottom: 10px;
        box-shadow: 0 4px 20px rgba(0, 255, 163, 0.1);
        position: relative;
        overflow: hidden;
    }
    
    .cyber-card::after {
        content: '';
        position: absolute;
        top: 0;
        right: 0;
        width: 100px;
        height: 100px;
        background: radial-gradient(circle, var(--primary) 0%, transparent 70%);
        opacity: 0.05;
        pointer-events: none;
    }
    
    .cyber-detail { 
        font-size: 0.75rem;
        color: var(--text-muted);
        letter-spacing: 2px;
        text-transform: uppercase;
        font-weight: 600;
    }
    
    .cyber-big { 
        font-size: 2.5rem;
        font-weight: 900;
        color: var(--text-primary);
        margin: 5px 0;
        letter-spacing: -1px;
    }
    
    .cyber-sub { 
        font-size: 1.2rem;
        margin-top: -5px;
        font-weight: 600;
    }
    
    .admin-header { 
        color: var(--primary);
        border-bottom: 2px solid #333;
        padding-bottom: 10px;
        margin-bottom: 20px;
        font-weight: 800;
    }
    
    /* BOTONES STREAMLIT OVERRIDE */
    .stButton > button {
        background: linear-gradient(135deg, var(--primary) 0%, var(--primary-dark) 100%);
        color: #000000;
        font-weight: 700;
        border: none;
        border-radius: 0.5rem;
        padding: 0.75rem 2rem;
        font-size: 1rem;
        transition: all 0.3s ease;
        box-shadow: 0 4px 20px rgba(0, 255, 163, 0.3);
    }
    
    .stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 30px rgba(0, 255, 163, 0.5);
    }
    
    /* INPUTS */
    .stTextInput > div > div > input,
    .stSelectbox > div > div > div,
    .stNumberInput > div > div > input {
        background-color: var(--bg-card);
        color: var(--text-primary);
        border: 1px solid #333;
        border-radius: 0.5rem;
    }
    
    .stTextInput > div > div > input:focus,
    .stSelectbox > div > div > div:focus,
    .stNumberInput > div > div > input:focus {
        border-color: var(--primary);
        box-shadow: 0 0 0 1px var(--primary);
    }
    
    /* SIDEBAR */
    section[data-testid="stSidebar"] {
        background-color: var(--bg-card);
        border-right: 1px solid #333;
    }
    
    section[data-testid="stSidebar"] * {
        color: var(--text-primary) !important;
    }
    
    /* SCROLLBAR */
    ::-webkit-scrollbar {
        width: 10px;
        height: 10px;
    }
    
    ::-webkit-scrollbar-track {
        background: var(--bg-dark);
    }
    
    ::-webkit-scrollbar-thumb {
        background: #333;
        border-radius: 5px;
    }
    
    ::-webkit-scrollbar-thumb:hover {
        background: var(--primary);
    }
</style>
""", unsafe_allow_html=True)

# --- ESTADO ---
if 'authenticated' not in st.session_state: st.session_state.authenticated = False
if 'user_info' not in st.session_state: st.session_state.user_info = None
if 'view_mode' not in st.session_state: st.session_state.view_mode = 'landing'
if 'onboarding_step' not in st.session_state: st.session_state.onboarding_step = 1
if 'manual_trx_submitted' not in st.session_state: st.session_state.manual_trx_submitted = False

# --- HELPERS ---
def buscar_tickers(query):
    """
    Búsqueda inteligente de tickers con fuzzy matching
    Retorna lista de resultados ordenados por relevancia
    """
    if not query or len(query) < 1:
        # Retornar tickers populares por defecto
        popular = ['AAPL', 'MSFT', 'GOOGL', 'TSLA', 'BTC-USD', 'ETH-USD', 'SOL-USD', 'SPY']
        return [
            {
                'ticker': t,
                'name': TICKER_DATABASE[t]['name'],
                'type': TICKER_DATABASE[t]['type'],
                'match_score': 1.0
            } for t in popular
        ]
    
    query_upper = query.upper().strip()
    results = []
    
    for ticker, info in TICKER_DATABASE.items():
        score = 0
        
        # Match exacto de ticker
        if ticker == query_upper:
            score = 100
        # Ticker empieza con query
        elif ticker.startswith(query_upper):
            score = 90
        # Query está contenido en ticker
        elif query_upper in ticker:
            score = 70
        # Query está en el nombre de la empresa
        elif query_upper in info['name'].upper():
            score = 50
        # Fuzzy match en ticker
        elif query_upper in ticker or any(c in ticker for c in query_upper):
            score = 30
        
        if score > 0:
            results.append({
                'ticker': ticker,
                'name': info['name'],
                'type': info['type'],
                'exchange': info.get('exchange', ''),
                'match_score': score
            })
    
    # Ordenar por score descendente
    results.sort(key=lambda x: x['match_score'], reverse=True)
    
    # Retornar top 10
    return results[:10]

@st.cache_data(ttl=60, show_spinner=False)
def obtener_precio_ticker_cached(ticker):
    """Versión cacheada de validación de ticker (60 seg)"""
    return validate_ticker(ticker)

def generar_id_unico():
    """Genera ID garantizado único usando UUID4"""
    return str(uuid.uuid4())[:12].upper()

def registrar_usuario_backend(email, password, nombre, tipo, pyme_asoc='General'):
    new_id = generar_id_unico()
    rol = 'cliente' if tipo == 'INDIVIDUAL' else 'admin'
    hashed_password = portfolio_manager.hash_password(password)
    datos = [email, hashed_password, new_id, nombre, rol, pyme_asoc]
    try:
        ok, msg = portfolio_manager.crear_nuevo_usuario(datos)
        if ok:
            st.session_state.user_info = {
                'usuario': email, 
                'password': hashed_password,
                'id_cliente': new_id, 
                'nombre': nombre, 
                'rol': rol, 
                'pyme_asociada': pyme_asoc
            }
            st.session_state.authenticated = True
            return True, msg
        else: return False, msg
    except Exception as e: return False, str(e)

def check_login(username, password):
    df = portfolio_manager.cargar_usuarios()
    if df.empty: return False
    user = df[df['usuario'] == username]
    if not user.empty:
        stored_hash = str(user.iloc[0]['password']).strip()
        # Verificar si es hash (64 caracteres hex) o texto plano (migración)
        if len(stored_hash) == 64 and all(c in '0123456789abcdef' for c in stored_hash.lower()):
            if portfolio_manager.verify_password(password, stored_hash):
                st.session_state.user_info = user.iloc[0].to_dict()
                return True
        else:
            # Compatibilidad con passwords antiguos (texto plano)
            if stored_hash == password:
                st.session_state.user_info = user.iloc[0].to_dict()
                st.warning("⚠️ Tu contraseña necesita actualización. Contacta al administrador.")
                return True
    return False

def validate_ticker(ticker):
    """
    Valida ticker con múltiples estrategias y manejo robusto de errores
    """
    
    # 1. Validar formato básico
    if not ticker or not re.match(r'^[A-Z0-9\-]{1,10}$', ticker.upper()):
        return {'valid': False, 'error': 'Formato inválido', 'price': 0}
    
    ticker_clean = ticker.upper().strip()
    
    # 2. Cache de tickers conocidos (fallback si APIs fallan)
    KNOWN_TICKERS = {
        'AAPL': 175.50, 'MSFT': 380.00, 'GOOGL': 140.00, 'AMZN': 150.00,
        'NVDA': 480.00, 'TSLA': 240.00, 'META': 350.00,
        'BTC-USD': 43000, 'ETH-USD': 2300, 'SOL-USD': 100,
        'SPY': 470.00, 'QQQ': 400.00, 'VOO': 420.00
    }
    
    # 3. Intentar yfinance (con manejo de errores mejorado)
    try:
        t = yf.Ticker(ticker_clean)
        hist = t.history(period="1d")
        if not hist.empty:
            price = round(hist['Close'].iloc[-1], 2)
            return {
                'valid': True, 
                'price': price,
                'source': 'yfinance'
            }
    except Exception as e:
        error_msg = str(e).lower()
        if "429" in error_msg or "many requests" in error_msg:
            # Rate limit alcanzado, usar caché
            if ticker_clean in KNOWN_TICKERS:
                return {
                    'valid': True,
                    'price': KNOWN_TICKERS[ticker_clean],
                    'source': 'cache',
                    'warning': 'Precio aproximado (API temporalmente no disponible)'
                }
    
    # 4. Buscar en caché de tickers conocidos
    if ticker_clean in KNOWN_TICKERS:
        return {
            'valid': True, 
            'price': KNOWN_TICKERS[ticker_clean],
            'source': 'cache',
            'warning': 'Precio de referencia (actualizar manualmente si es necesario)'
        }
    
    # 5. Si todo falla, permitir pero sin precio
    return {
        'valid': True,
        'price': 0.0,
        'source': 'manual',
        'warning': 'No se pudo verificar el precio. Ingrésalo manualmente.'
    }

# --- FUNCIÓN CORREGIDA: Recibe key_suffix para evitar conflictos ---
def render_modal_operacion_premium(target_id_cli, key_suffix, nombre_cliente="Cliente"):
    """
    Modal premium estilo Robinhood para registrar operaciones
    Con autocompletado, preview en tiempo real y celebración
    """
    
    # ============ VALIDACIÓN DE PERMISOS ============
    current_user = st.session_state.user_info
    
    if current_user['rol'] == 'admin':
        df_users = portfolio_manager.cargar_usuarios()
        allowed_clients = df_users[
            df_users['pyme_asociada'] == current_user['pyme_asociada']
        ]['id_cliente'].astype(str).tolist()
        
        if str(target_id_cli) not in allowed_clients:
            st.error("⛔ No tienes permiso para editar este cliente")
            return
            
    elif current_user['rol'] == 'cliente':
        if str(target_id_cli) != str(current_user['id_cliente']):
            st.error("⛔ Solo puedes editar tu propio portafolio")
            return
    
    # ============ ESTADO DEL MODAL ============
    if f'modal_step_{key_suffix}' not in st.session_state:
        st.session_state[f'modal_step_{key_suffix}'] = 1
    
    if f'ticker_seleccionado_{key_suffix}' not in st.session_state:
        st.session_state[f'ticker_seleccionado_{key_suffix}'] = None
    
    if f'precio_auto_{key_suffix}' not in st.session_state:
        st.session_state[f'precio_auto_{key_suffix}'] = 0.0
    
    step = st.session_state[f'modal_step_{key_suffix}']
    
    # ============ HEADER DEL MODAL ============
    st.markdown(f"""
    <div style='background: var(--bg-card);
                padding: 1.5rem;
                border-radius: 1rem 1rem 0 0;
                border-bottom: 2px solid var(--primary);
                margin: -1rem -1rem 1rem -1rem;'>
        <h3 style='margin: 0;
                   color: var(--text-primary);
                   font-weight: 800;
                   font-size: 1.5rem;'>
            ➕ Nueva Operación
        </h3>
        <p style='margin: 0.5rem 0 0 0;
                  color: var(--text-secondary);
                  font-size: 0.9rem;'>
            Para: <strong style='color: var(--primary);'>{nombre_cliente}</strong>
        </p>
    </div>
    """, unsafe_allow_html=True)
    
    # ============ STEP 1: BÚSQUEDA DE TICKER ============
    if step == 1:
        st.markdown("""
        <div style='text-align: center; margin: 2rem 0;'>
            <div style='font-size: 3rem; margin-bottom: 1rem;'>🔍</div>
            <h4 style='color: var(--text-primary); font-weight: 700; margin-bottom: 0.5rem;'>
                ¿Qué activo operaste?
            </h4>
            <p style='color: var(--text-secondary); font-size: 0.95rem;'>
                Busca por ticker o nombre de empresa
            </p>
        </div>
        """, unsafe_allow_html=True)
        
        # Callback para mantener el tab activo cuando el usuario busca
        def on_search_change():
            if key_suffix == "client":
                st.session_state['keep_operacion_tab'] = True

        # Input de búsqueda
        search_query = st.text_input(
            "Buscar ticker",
            placeholder="Ej: AAPL, Bitcoin, Tesla...",
            key=f"search_{key_suffix}",
            label_visibility="collapsed",
            on_change=on_search_change
        )
        
        # Resultados de búsqueda
        if search_query:
            resultados = buscar_tickers(search_query)
            
            if resultados:
                st.markdown("""
                <p style='color: var(--text-muted);
                          font-size: 0.85rem;
                          margin: 1rem 0 0.5rem 0;
                          font-weight: 600;'>
                    RESULTADOS:
                </p>
                """, unsafe_allow_html=True)
                
                for resultado in resultados:
                    # Determinar icono por tipo
                    if resultado['type'] == 'crypto':
                        icono = '🪙'
                        tipo_label = 'Cripto'
                        color = 'var(--primary)'
                    elif resultado['type'] == 'etf':
                        icono = '📊'
                        tipo_label = 'ETF'
                        color = 'var(--secondary)'
                    else:
                        icono = '📈'
                        tipo_label = 'Acción'
                        color = 'var(--accent)'
                    
                    # Card de resultado
                    col_res1, col_res2 = st.columns([5, 1])
                    
                    with col_res1:
                        st.markdown(f"""
                        <div style='background: var(--bg-card);
                                    padding: 1rem;
                                    border-radius: 0.5rem;
                                    border: 1px solid #333;
                                    margin-bottom: 0.5rem;
                                    cursor: pointer;
                                    transition: all 0.2s;'>
                            <div style='display: flex; align-items: center; gap: 1rem;'>
                                <span style='font-size: 2rem;'>{icono}</span>
                                <div style='flex: 1;'>
                                    <div style='display: flex; align-items: center; gap: 0.75rem;'>
                                        <strong style='color: var(--text-primary);
                                                       font-size: 1.1rem;
                                                       font-weight: 700;'>
                                            {resultado['ticker']}
                                        </strong>
                                        <span style='background: {color};
                                                     color: #000;
                                                     padding: 0.15rem 0.5rem;
                                                     border-radius: 0.25rem;
                                                     font-size: 0.7rem;
                                                     font-weight: 700;'>
                                            {tipo_label}
                                        </span>
                                    </div>
                                    <p style='margin: 0.25rem 0 0 0;
                                              color: var(--text-secondary);
                                              font-size: 0.9rem;'>
                                        {resultado['name']}
                                    </p>
                                </div>
                            </div>
                        </div>
                        """, unsafe_allow_html=True)
                    
                    with col_res2:
                        if st.button("Seleccionar", 
                                     key=f"select_{resultado['ticker']}_{key_suffix}",
                                     use_container_width=True):
                            # Obtener precio actual
                            with st.spinner(f"Obteniendo precio de {resultado['ticker']}..."):
                                precio_data = obtener_precio_ticker_cached(resultado['ticker'])
                            
                            # Guardar en estado
                            st.session_state[f'ticker_seleccionado_{key_suffix}'] = resultado
                            st.session_state[f'precio_auto_{key_suffix}'] = precio_data.get('price', 0.0)
                            st.session_state[f'modal_step_{key_suffix}'] = 2
                            if key_suffix == "client":
                                st.session_state['keep_operacion_tab'] = True
                            st.rerun()
            else:
                st.info("💡 No encontramos ese ticker. Intenta con el símbolo exacto (Ej: AAPL)")
        
        else:
            # Obtener tickers del portafolio del usuario (si tiene)
            tickers_usuario = []
            try:
                _, df_portafolio, _, _ = portfolio_manager.procesar_portafolio_completo(
                    cliente_id_filtro=target_id_cli,
                    incluir_historia=False
                )
                if not df_portafolio.empty and 'ticker' in df_portafolio.columns:
                    # Ordenar por valor (los más valiosos primero)
                    if 'valor_usd' in df_portafolio.columns:
                        df_portafolio = df_portafolio.sort_values('valor_usd', ascending=False)
                    tickers_usuario = df_portafolio['ticker'].tolist()
            except:
                pass

            # Si tiene activos, mostrarlos primero
            if tickers_usuario:
                st.markdown("""
                <p style='color: var(--text-muted);
                          font-size: 0.85rem;
                          margin: 1rem 0 0.5rem 0;
                          font-weight: 600;'>
                    📂 TUS ACTIVOS:
                </p>
                """, unsafe_allow_html=True)

                cols = st.columns(2)
                for idx, ticker in enumerate(tickers_usuario[:6]):
                    with cols[idx % 2]:
                        # Determinar tipo de activo
                        ticker_upper = ticker.upper()
                        if '-USD' in ticker_upper or ticker_upper in ['BTC', 'ETH', 'SOL', 'USDT']:
                            icono = '🪙'
                            tipo = 'crypto'
                        else:
                            icono = '📈'
                            tipo = 'stock'

                        if st.button(f"{icono} {ticker}",
                                     key=f"usr_{ticker}_{key_suffix}",
                                     use_container_width=True):
                            with st.spinner(f"Obteniendo precio de {ticker}..."):
                                precio_data = obtener_precio_ticker_cached(ticker)

                            st.session_state[f'ticker_seleccionado_{key_suffix}'] = {
                                'ticker': ticker,
                                'name': ticker,
                                'type': tipo
                            }
                            st.session_state[f'precio_auto_{key_suffix}'] = precio_data.get('price', 0.0)
                            st.session_state[f'modal_step_{key_suffix}'] = 2
                            if key_suffix == "client":
                                st.session_state['keep_operacion_tab'] = True
                            st.rerun()

            # Mostrar populares (complementar si tiene pocos activos)
            mostrar_populares = len(tickers_usuario) < 4
            if mostrar_populares:
                st.markdown(f"""
                <p style='color: var(--text-muted);
                          font-size: 0.85rem;
                          margin: 1rem 0 0.5rem 0;
                          font-weight: 600;'>
                    {'🔥 POPULARES:' if not tickers_usuario else '🔥 OTROS POPULARES:'}
                </p>
                """, unsafe_allow_html=True)

                resultados_default = buscar_tickers("")
                # Filtrar los que ya tiene el usuario
                resultados_filtrados = [r for r in resultados_default if r['ticker'] not in tickers_usuario]
                cantidad_mostrar = 6 if not tickers_usuario else (6 - len(tickers_usuario))

                cols = st.columns(2)
                for idx, resultado in enumerate(resultados_filtrados[:cantidad_mostrar]):
                    with cols[idx % 2]:
                        if resultado['type'] == 'crypto':
                            icono = '🪙'
                        elif resultado['type'] == 'etf':
                            icono = '📊'
                        else:
                            icono = '📈'

                        if st.button(f"{icono} {resultado['ticker']}",
                                     key=f"pop_{resultado['ticker']}_{key_suffix}",
                                     use_container_width=True):
                            with st.spinner(f"Obteniendo precio de {resultado['ticker']}..."):
                                precio_data = obtener_precio_ticker_cached(resultado['ticker'])

                            st.session_state[f'ticker_seleccionado_{key_suffix}'] = resultado
                            st.session_state[f'precio_auto_{key_suffix}'] = precio_data.get('price', 0.0)
                            st.session_state[f'modal_step_{key_suffix}'] = 2
                            if key_suffix == "client":
                                st.session_state['keep_operacion_tab'] = True
                            st.rerun()

    # ============ STEP 2: DETALLES DE LA OPERACIÓN ============
    elif step == 2:
        ticker_info = st.session_state[f'ticker_seleccionado_{key_suffix}']
        precio_sugerido = st.session_state[f'precio_auto_{key_suffix}']
        
        # Header con ticker seleccionado
        if ticker_info['type'] == 'crypto':
            icono = '🪙'
        elif ticker_info['type'] == 'etf':
            icono = '📊'
        else:
            icono = '📈'
        
        col_back, col_ticker_info = st.columns([1, 5])
        
        with col_back:
            if st.button("← Cambiar", key=f"back_{key_suffix}"):
                st.session_state[f'modal_step_{key_suffix}'] = 1
                if key_suffix == "client":
                    st.session_state['keep_operacion_tab'] = True
                st.rerun()
        
        with col_ticker_info:
            st.markdown(f"""
            <div style='background: var(--bg-card);
                        padding: 1rem;
                        border-radius: 0.5rem;
                        border: 1px solid var(--primary);
                        margin-bottom: 1.5rem;'>
                <div style='display: flex; align-items: center; gap: 0.75rem;'>
                    <span style='font-size: 2rem;'>{icono}</span>
                    <div>
                        <strong style='color: var(--primary);
                                       font-size: 1.2rem;
                                       font-weight: 700;'>
                            {ticker_info['ticker']}
                        </strong>
                        <p style='margin: 0;
                                  color: var(--text-secondary);
                                  font-size: 0.85rem;'>
                            {ticker_info['name']}
                        </p>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)

        # ============ FECHA DE LA OPERACIÓN ============
        st.markdown("<p style='color: var(--text-secondary); font-size: 0.9rem; margin: 1rem 0 0.5rem 0;'>Fecha de la Operación:</p>", unsafe_allow_html=True)

        # Inicializar fecha en session_state si no existe
        if f'fecha_seleccionada_{key_suffix}' not in st.session_state:
            st.session_state[f'fecha_seleccionada_{key_suffix}'] = date.today()

        # Selector de fecha único
        fecha_seleccionada = st.date_input(
            "Selecciona la fecha",
            value=st.session_state[f'fecha_seleccionada_{key_suffix}'],
            max_value=date.today(),
            key=f"fecha_manual_{key_suffix}",
            label_visibility="collapsed"
        )
        st.session_state[f'fecha_seleccionada_{key_suffix}'] = fecha_seleccionada

        st.markdown("<br/>", unsafe_allow_html=True)
        # Formulario mejorado
        with st.form(f"form_operacion_{key_suffix}", clear_on_submit=False):
            # Fila 1: Tipo y Plataforma
            col1, col2 = st.columns(2)
            
            with col1:
                tipo = st.selectbox(
                    "Tipo de Operación",
                    ["COMPRA", "VENTA"],
                    key=f"tipo_{key_suffix}",
                    help="¿Compraste o vendiste?"
                )
            
            with col2:
                plataforma = st.selectbox(
                    "Plataforma",
                    ["HAPI", "IBKR", "TRII", "BINANCE", "WENIA", "PHANTOM", "OTRO"],
                    key=f"plat_{key_suffix}",
                    help="¿Dónde realizaste la operación?"
                )
            
            # Fila 2: Cantidad y Precio
            col3, col4 = st.columns(2)
            
            with col3:
                cantidad = st.number_input(
                    "Cantidad",
                    min_value=0.0001,
                    value=1.0,
                    step=0.01 if ticker_info['type'] == 'crypto' else 1.0,
                    format="%.4f" if ticker_info['type'] == 'crypto' else "%.2f",
                    key=f"cant_{key_suffix}",
                    help="¿Cuántas unidades?"
                )
            
            with col4:
                precio = st.number_input(
                    "Precio Unitario (USD)",
                    min_value=0.01,
                    step=0.01,
                    value=float(precio_sugerido) if precio_sugerido > 0 else 0.01,
                    format="%.2f",
                    key=f"precio_{key_suffix}",
                    help=f"Precio sugerido: ${precio_sugerido:,.2f}" if precio_sugerido > 0 else "Precio por unidad"
                )
            
            # Obtener fecha seleccionada
            fecha = st.session_state[f'fecha_seleccionada_{key_suffix}']

            # Fila 3: Comisión y Notas
            col5, col6 = st.columns([1, 2])
            
            with col5:
                comision = st.number_input(
                    "Comisión (USD)",
                    min_value=0.0,
                    step=0.01,
                    value=0.0,
                    format="%.2f",
                    key=f"com_{key_suffix}",
                    help="Opcional"
                )
            
            with col6:
                notas = st.text_input(
                    "Notas (Opcional)",
                    placeholder="Ej: Diversificación, Stop loss...",
                    key=f"notas_{key_suffix}"
                )
            
            # PREVIEW CARD
            if cantidad > 0 and precio > 0:
                total = cantidad * precio
                total_con_comision = total + comision
                
                # Componente de vista previa
                st.markdown("<div style='margin: 1.5rem 0;'></div>", unsafe_allow_html=True)
                
                st.markdown("""
                <p style='color: var(--text-muted);
                        font-size: 0.75rem;
                        margin: 0 0 0.5rem 0;
                        font-weight: 700;
                        letter-spacing: 1px;'>
                    RESUMEN DE LA OPERACIÓN:
                </p>
                """, unsafe_allow_html=True)
                
                # Card de resumen
                st.markdown(f"""
                <div style='background: linear-gradient(135deg, rgba(0, 255, 163, 0.05) 0%, rgba(59, 130, 246, 0.05) 100%);
                            padding: 1.5rem;
                            border-radius: 0.75rem;
                            border: 1px solid var(--primary);'>
                    <p style='color: var(--text-primary);
                            font-size: 1.1rem;
                            margin: 0 0 0.5rem 0;
                            font-weight: 600;'>
                        {tipo} de <strong style='color: var(--primary);'>{cantidad:,.4f} {ticker_info['ticker']}</strong>
                    </p>
                    <p style='color: var(--text-secondary);
                            font-size: 0.95rem;
                            margin: 0;'>
                        @ ${precio:,.2f} c/u = <strong style='color: var(--text-primary);'>${total:,.2f}</strong>
                    </p>
                """, unsafe_allow_html=True)
                
                # Mostrar comisión si existe
                if comision > 0:
                    st.markdown(f"""
                    <p style='color: var(--text-muted); 
                            font-size: 0.85rem; 
                            margin: 0.5rem 0 0 0;'>
                        + Comisión: ${comision:,.2f}
                    </p>
                    """, unsafe_allow_html=True)
                
                # Total final
                st.markdown(f"""
                    <div style='border-top: 1px dashed #333;
                                margin: 0.75rem 0 0 0;
                                padding-top: 0.75rem;'>
                        <p style='color: var(--text-primary);
                                font-size: 1.3rem;
                                margin: 0;
                                font-weight: 700;'>
                            Total: <span style='color: var(--primary);'>${total_con_comision:,.2f}</span>
                        </p>
                    </div>
                </div>
                """, unsafe_allow_html=True)
            
            # Botón de envío
            submitted = st.form_submit_button(
                "✅ Confirmar Operación",
                type="primary",
                use_container_width=True
            )
            
            if submitted:
                if cantidad <= 0:
                    st.error("⚠️ La cantidad debe ser mayor a 0")
                elif precio <= 0:
                    st.error("⚠️ El precio debe ser mayor a 0")
                else:
                    # Guardar transacción
                    fecha_str = fecha.strftime("%d/%m/%Y")
                    
                    with st.spinner("Guardando operación..."):
                        ok, msg = portfolio_manager.guardar_transaccion(
                            target_id_cli,
                            fecha_str,
                            ticker_info['ticker'],
                            tipo,
                            cantidad,
                            precio,
                            plataforma,
                            comision,
                            notas
                        )
                    
                    if ok:
                        # CELEBRACIÓN
                        st.session_state[f'modal_step_{key_suffix}'] = 3
                        st.session_state[f'ultima_operacion_{key_suffix}'] = {
                            'ticker': ticker_info['ticker'],
                            'tipo': tipo,
                            'cantidad': cantidad,
                            'total': cantidad * precio + comision
                        }
                        
                        # Limpiar caché de session_state
                        if 'datos_cargados' in st.session_state:
                            del st.session_state['datos_cargados']
                        if 'admin_data_loaded' in st.session_state:
                            del st.session_state['admin_data_loaded']

                        # Limpiar caché de Streamlit para forzar recarga de datos
                        _cargar_datos_cliente_cached.clear()
                        portfolio_manager.compute_global_portfolio_cached.clear()

                        if key_suffix == "client":
                            st.session_state['keep_operacion_tab'] = True
                        st.rerun()
                    else:
                        st.error(f"❌ Error: {msg}")
    
    # ============ STEP 3: CELEBRACIÓN ============
    elif step == 3:
        ultima_op = st.session_state[f'ultima_operacion_{key_suffix}']
        
        st.balloons()
        
        st.markdown(f"""
        <div style='text-align: center; padding: 3rem 0;'>
            <div style='font-size: 5rem; margin-bottom: 1rem;
                        animation: bounce 1s infinite;'>
                🎉
            </div>
            <h2 style='color: var(--primary);
                       font-weight: 900;
                       font-size: 2.5rem;
                       margin-bottom: 1rem;'>
                ¡Operación Guardada!
            </h2>
            <p style='color: var(--text-secondary);
                      font-size: 1.2rem;
                      margin-bottom: 2rem;'>
                {ultima_op['tipo']} de <strong style='color: var(--text-primary);'>{ultima_op['cantidad']:,.4f} {ultima_op['ticker']}</strong><br/>
                por <strong style='color: var(--primary);'>${ultima_op['total']:,.2f}</strong>
            </p>
        </div>
        
        <style>
        @keyframes bounce {{
            0%, 100% {{ transform: translateY(0); }}
            50% {{ transform: translateY(-20px); }}
        }}
        </style>
        """, unsafe_allow_html=True)
        
        col_btn1, col_btn2 = st.columns(2)
        
        with col_btn1:
            if st.button("➕ Agregar Otra Operación",
                         use_container_width=True,
                         type="primary",
                         key=f"otra_{key_suffix}"):
                # Reset pero mantener modal visible
                st.session_state[f'modal_step_{key_suffix}'] = 1
                st.session_state[f'ticker_seleccionado_{key_suffix}'] = None
                st.session_state[f'precio_auto_{key_suffix}'] = 0.0
                st.session_state[f'mostrar_modal_{key_suffix}'] = True
                if key_suffix == "client":
                    st.session_state['keep_operacion_tab'] = True
                st.rerun()
        
        with col_btn2:
            # Texto diferente según tipo de usuario
            btn_text = "📊 Ver Dashboard" if key_suffix != "client" else "✓ Listo"
            if st.button(btn_text,
                         use_container_width=True,
                         key=f"dashboard_{key_suffix}"):
                # Resetear completamente
                st.session_state[f'modal_step_{key_suffix}'] = 1
                st.session_state[f'ticker_seleccionado_{key_suffix}'] = None
                st.session_state[f'precio_auto_{key_suffix}'] = 0.0
                # Limpiar estado
                if f'sel_ticker_{key_suffix}' in st.session_state:
                    del st.session_state[f'sel_ticker_{key_suffix}']
                st.session_state['cerrar_expander'] = True
                st.session_state[f'mostrar_modal_{key_suffix}'] = False
                # Navegar a tab "Visión Global" (solo para admin)
                if key_suffix != "client":
                    st.session_state['navigate_to_dashboard'] = True
                # Para clientes: ir al tab de Mi Portafolio
                if key_suffix == "client":
                    st.session_state['keep_operacion_tab'] = False
                st.rerun()

        # Mensaje adicional para clientes individuales
        if key_suffix == "client":
            st.markdown("""
            <p style='text-align: center; color: var(--text-muted); font-size: 0.85rem; margin-top: 1rem;'>
                💡 Ve a <strong>"📊 Mi Portafolio"</strong> para ver tu dashboard actualizado
            </p>
            """, unsafe_allow_html=True)

# --- VISTAS: LANDING, LOGIN, ONBOARDING ---
def show_landing():
    # Header minimalista
    col_nav1, col_nav2 = st.columns([6, 1])
    with col_nav1:
        st.markdown("""
        <div style='padding: 1rem 0;'>
            <span style='font-size: 1.5rem; font-weight: 900; color: var(--primary);'>
                PortfolioHub
            </span>
        </div>
        """, unsafe_allow_html=True)
    with col_nav2:
        if st.button("Login", use_container_width=True, key="nav_login"):
            st.session_state.view_mode = 'login'
            st.rerun()

    st.markdown("<div style='height: 60px;'></div>", unsafe_allow_html=True)

    # Hero Section
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        # Badge
        st.markdown("""
        <div style='text-align: center;'>
            <div style='display: inline-block;
                        background: linear-gradient(135deg, rgba(0, 255, 163, 0.1) 0%, rgba(59, 130, 246, 0.1) 100%);
                        border: 1px solid rgba(0, 255, 163, 0.3);
                        color: var(--primary);
                        padding: 0.5rem 1.5rem;
                        border-radius: 2rem;
                        font-size: 0.85rem;
                        font-weight: 700;
                        letter-spacing: 0.5px;
                        margin-bottom: 2rem;'>
                🚀 MÁS DE 200 INVERSORES ACTIVOS
            </div>
        </div>
        """, unsafe_allow_html=True)
        
        # Headline
        st.markdown("""
        <h1 style='text-align: center;
                   font-size: 4rem;
                   font-weight: 900;
                   line-height: 1.1;
                   margin-bottom: 1.5rem;
                   letter-spacing: -2px;'>
            <span style='color: var(--text-primary);'>Deja de perder tiempo</span><br/>
            <span class='gradient-text'>entre 5 apps diferentes</span>
        </h1>
        """, unsafe_allow_html=True)
        
        # Subheadline
        st.markdown("""
        <p style='text-align: center;
                  font-size: 1.25rem;
                  color: var(--text-secondary);
                  margin-bottom: 2rem;
                  font-weight: 400;
                  line-height: 1.8;'>
            Consolida Hapi, Interactive Brokers, Binance, Wenia y más.<br/>
            <strong style='color: var(--primary);'>Cada compra se calcula por separado</strong> 
            → impuestos sin errores.
        </p>
        """, unsafe_allow_html=True)
        
        # CTA
        if st.button("🚀 Empezar Gratis en 2 Minutos", 
                     type="primary", 
                     use_container_width=True, 
                     key="cta_main"):
            st.session_state.view_mode = 'onboarding_ind'
            st.session_state.onboarding_step = 1
            st.rerun()
        
        # Trust badges
        st.markdown("""
        <div style='text-align: center;
                    margin-top: 1.5rem;
                    font-size: 0.9rem;
                    color: var(--text-muted);
                    display: flex;
                    justify-content: center;
                    gap: 2rem;'>
            <span>✓ Registro instantáneo</span>
            <span>✓ Datos encriptados</span>
            <span>✓ Gratis siempre</span>
        </div>
        """, unsafe_allow_html=True)
        
        st.markdown("<div style='height: 60px;'></div>", unsafe_allow_html=True)
        
        # Plataformas - INTEGRADO AL FONDO OSCURO
        st.markdown("""
        <div style='padding: 2rem;
                    background: var(--bg-card);
                    border-radius: 1rem;
                    border: 1px solid #333;'>
            <p style='text-align: center;
                      font-size: 0.75rem;
                      color: var(--text-muted);
                      margin-bottom: 1.5rem;
                      font-weight: 700;
                      letter-spacing: 2px;'>
                PLATAFORMAS SOPORTADAS
            </p>
            <div style='display: flex;
                        justify-content: center;
                        align-items: center;
                        gap: 3rem;
                        flex-wrap: wrap;'>
                <div style='text-align: center;'>
                    <div style='font-size: 2rem; margin-bottom: 0.25rem;'>📱</div>
                    <span style='font-size: 0.85rem; color: var(--text-secondary); font-weight: 600;'>Hapi</span>
                </div>
                <div style='text-align: center;'>
                    <div style='font-size: 2rem; margin-bottom: 0.25rem;'>🏦</div>
                    <span style='font-size: 0.85rem; color: var(--text-secondary); font-weight: 600;'>IBKR</span>
                </div>
                <div style='text-align: center;'>
                    <div style='font-size: 2rem; margin-bottom: 0.25rem;'>🪙</div>
                    <span style='font-size: 0.85rem; color: var(--text-secondary); font-weight: 600;'>Binance</span>
                </div>
                <div style='text-align: center;'>
                    <div style='font-size: 2rem; margin-bottom: 0.25rem;'>💳</div>
                    <span style='font-size: 0.85rem; color: var(--text-secondary); font-weight: 600;'>Wenia</span>
                </div>
                <div style='text-align: center;'>
                    <div style='font-size: 2rem; margin-bottom: 0.25rem;'>👻</div>
                    <span style='font-size: 0.85rem; color: var(--text-secondary); font-weight: 600;'>Phantom</span>
                </div>
                <div style='text-align: center;'>
                    <div style='font-size: 2rem; margin-bottom: 0.25rem;'>🔷</div>
                    <span style='font-size: 0.85rem; color: var(--text-secondary); font-weight: 600;'>Trii</span>
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<div style='height: 80px;'></div>", unsafe_allow_html=True)

    # Features - 3 columnas
    st.markdown("""
    <h2 style='text-align: center;
               font-size: 2.5rem;
               font-weight: 900;
               margin-bottom: 3rem;
               color: var(--text-primary);'>
        ¿Por qué PortfolioHub?
    </h2>
    """, unsafe_allow_html=True)
    
    col_f1, col_f2, col_f3 = st.columns(3)
    
    with col_f1:
        st.markdown("""
        <div style='background: var(--bg-card);
                    padding: 2.5rem;
                    border-radius: 1rem;
                    border: 1px solid #333;
                    height: 100%;
                    text-align: center;
                    transition: all 0.3s;'>
            <div style='font-size: 3.5rem; margin-bottom: 1.5rem;'>🎯</div>
            <h3 style='font-size: 1.25rem;
                       font-weight: 700;
                       margin-bottom: 1rem;
                       color: var(--primary);'>
                Cálculo Preciso
            </h3>
            <p style='color: var(--text-secondary);
                      font-size: 0.95rem;
                      line-height: 1.7;'>
                Cada compra se calcula por separado en cada plataforma. 
                Perfecto para declarar impuestos.
            </p>
        </div>
        """, unsafe_allow_html=True)
    
    with col_f2:
        st.markdown("""
        <div style='background: var(--bg-card);
                    padding: 2.5rem;
                    border-radius: 1rem;
                    border: 1px solid #333;
                    height: 100%;
                    text-align: center;'>
            <div style='font-size: 3.5rem; margin-bottom: 1.5rem;'>⚡</div>
            <h3 style='font-size: 1.25rem;
                       font-weight: 700;
                       margin-bottom: 1rem;
                       color: var(--primary);'>
                Setup en 2 Minutos
            </h3>
            <p style='color: var(--text-secondary);
                      font-size: 0.95rem;
                      line-height: 1.7;'>
                Carga manual o importa CSV. 
                Empieza a ver tu dashboard hoy.
            </p>
        </div>
        """, unsafe_allow_html=True)
    
    with col_f3:
        st.markdown("""
        <div style='background: var(--bg-card);
                    padding: 2.5rem;
                    border-radius: 1rem;
                    border: 1px solid #333;
                    height: 100%;
                    text-align: center;'>
            <div style='font-size: 3.5rem; margin-bottom: 1.5rem;'>🔒</div>
            <h3 style='font-size: 1.25rem;
                       font-weight: 700;
                       margin-bottom: 1rem;
                       color: var(--primary);'>
                100% Seguro
            </h3>
            <p style='color: var(--text-secondary);
                      font-size: 0.95rem;
                      line-height: 1.7;'>
                Contraseñas encriptadas. 
                Datos aislados y protegidos.
            </p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<div style='height: 80px;'></div>", unsafe_allow_html=True)

    # Testimonios
    st.markdown("""
    <h2 style='text-align: center;
               font-size: 2.5rem;
               font-weight: 900;
               margin-bottom: 3rem;
               color: var(--text-primary);'>
        💬 Lo que dicen nuestros usuarios
    </h2>
    """, unsafe_allow_html=True)
    
    col_t1, col_t2 = st.columns(2)
    
    with col_t1:
        st.markdown("""
        <div style='background: var(--bg-card);
                    padding: 2rem;
                    border-radius: 1rem;
                    border-left: 3px solid var(--primary);
                    border: 1px solid #333;'>
            <p style='font-size: 1.1rem;
                      font-style: italic;
                      color: var(--text-secondary);
                      margin-bottom: 1.5rem;
                      line-height: 1.8;'>
            "Antes tenía 5 apps abiertas. Ahora solo PortfolioHub. Me ahorro 30 min al día."
            </p>
            <p style='font-weight: 700; color: var(--primary);'>
                — Juan P., Inversionista Tech
            </p>
        </div>
        """, unsafe_allow_html=True)
    
    with col_t2:
        st.markdown("""
        <div style='background: var(--bg-card);
                    padding: 2rem;
                    border-radius: 1rem;
                    border-left: 3px solid var(--accent);
                    border: 1px solid #333;'>
            <p style='font-size: 1.1rem;
                      font-style: italic;
                      color: var(--text-secondary);
                      margin-bottom: 1.5rem;
                      line-height: 1.8;'>
            "Como asesora, veo todos mis clientes en un panel. Cambió mi workflow."
            </p>
            <p style='font-weight: 700; color: var(--accent);'>
                — María G., Asesora Financiera
            </p>
        </div>
        """, unsafe_allow_html=True)

    st.markdown("<div style='height: 80px;'></div>", unsafe_allow_html=True)

    # CTA Cards
    st.markdown("""
    <h2 style='text-align: center;
               font-size: 2rem;
               font-weight: 800;
               margin-bottom: 3rem;
               color: var(--text-primary);'>
        ¿Cómo quieres usar la plataforma?
    </h2>
    """, unsafe_allow_html=True)
    
    col_c1, col_c2 = st.columns(2, gap="large")
    
    with col_c1:
        st.markdown("""
        <div class='role-card'>
            <div style='font-size: 3rem; margin-bottom: 1rem;'>📱</div>
            <h3 style='font-size: 1.5rem;
                       font-weight: 700;
                       margin-bottom: 1rem;
                       color: var(--text-primary);'>
                Inversores Individuales
            </h3>
            <p style='color: var(--text-secondary);
                      margin-bottom: 1.5rem;
                      line-height: 1.7;'>
                Dashboard personal con todas tus inversiones unificadas.
            </p>
            <ul style='list-style: none;
                       padding: 0;
                       color: var(--text-secondary);
                       line-height: 2;'>
                <li><strong style='color: var(--primary);'>✓</strong> Gratis para siempre</li>
                <li><strong style='color: var(--primary);'>✓</strong> Carga manual o CSV</li>
                <li><strong style='color: var(--primary);'>✓</strong> Gráficos en tiempo real</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
        
        if st.button("🚀 Crear Cuenta Personal", 
                     key="ind_cta", 
                     use_container_width=True, 
                     type="primary"):
            st.session_state.view_mode = 'onboarding_ind'
            st.session_state.onboarding_step = 1
            st.rerun()
    
    with col_c2:
        st.markdown("""
        <div class='role-card' style='border-color: var(--accent);'>
            <div style='position: absolute;
                        top: -12px;
                        right: 20px;
                        background: linear-gradient(135deg, var(--accent) 0%, #6d28d9 100%);
                        color: white;
                        padding: 0.4rem 1rem;
                        border-radius: 2rem;
                        font-size: 0.75rem;
                        font-weight: 700;
                        box-shadow: 0 4px 20px rgba(139, 92, 246, 0.4);'>
                ✨ PRO
            </div>
            <div style='font-size: 3rem; margin-bottom: 1rem;'>💼</div>
            <h3 style='font-size: 1.5rem;
                       font-weight: 700;
                       margin-bottom: 1rem;
                       color: var(--text-primary);'>
                Asesores Financieros
            </h3>
            <p style='color: var(--text-secondary);
                      margin-bottom: 1.5rem;
                      line-height: 1.7;'>
                Panel multi-cliente para gestionar todos tus portafolios.
            </p>
            <ul style='list-style: none;
                       padding: 0;
                       color: var(--text-secondary);
                       line-height: 2;'>
                <li><strong style='color: var(--accent);'>✨</strong> Dashboard global AUM</li>
                <li><strong style='color: var(--accent);'>✨</strong> Clientes ilimitados</li>
                <li><strong style='color: var(--accent);'>✨</strong> Reportes automatizados</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)
        
        if st.button("💼 Configurar Panel Asesor", 
                     key="pyme_cta", 
                     use_container_width=True):
            st.session_state.view_mode = 'onboarding_pyme'
            st.rerun()

    st.markdown("<div style='height: 100px;'></div>", unsafe_allow_html=True)

def login_screen():
    col1, col2, col3 = st.columns([1,1,1])
    with col2:
        st.markdown("<br><br>", unsafe_allow_html=True)
        st.markdown("## 🔓 Iniciar Sesión")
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

# --- ADMIN DASHBOARD ---
def admin_dashboard():
    pyme_nombre = st.session_state.user_info.get('nombre', 'Admin')
    pyme_asociada = st.session_state.user_info.get('pyme_asociada', 'General')
    
    st.markdown(f"<h2 class='admin-header'>🛠️ Panel de Gestión: {pyme_asociada}</h2>", unsafe_allow_html=True)
    
    # Botón de refresh invalida caché
    force_refresh = st.button("🔄 Actualizar Datos Globales")
    
    if force_refresh:
        portfolio_manager.compute_global_portfolio_cached.clear()
        if 'admin_data_loaded' in st.session_state:
            del st.session_state['admin_data_loaded']

    # Usar versión cacheada
    with st.spinner("Consolidando portafolios..."):
        data = portfolio_manager.compute_global_portfolio_cached(pyme_asociada, force_refresh)
    
    df_clean_global = data['df_clean_global']
    df_final_global = data['df_final_global']
    df_history_global = data['df_history_global']
    df_all_users = data['df_all_users']
    ids_mis_clientes = data['ids_mis_clientes']

    # ============ TABS DE NAVEGACIÓN ============
    tab_global, tab_clientes, tab_crear, tab_carga = st.tabs([
        "📊 Visión Global",
        "👥 Mis Clientes",
        "👤 Crear Nuevo",
        "📤 Gestión de Datos"
    ])

    # JavaScript para navegar al tab "Visión Global" si se solicitó
    if st.session_state.get('navigate_to_dashboard', False):
        st.session_state['navigate_to_dashboard'] = False
        st.components.v1.html("""
            <script>
                // Esperar a que los tabs se rendericen
                setTimeout(function() {
                    const tabs = window.parent.document.querySelectorAll('[data-baseweb="tab"]');
                    if (tabs.length > 0) {
                        tabs[0].click();  // Click en el primer tab (Visión Global)
                    }
                }, 100);
            </script>
        """, height=0)

    # ============ TAB: VISIÓN GLOBAL ============
    with tab_global:
        if df_final_global.empty:
            st.info("👋 ¡Bienvenido! Comienza registrando un cliente y cargando datos.")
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
                fig_global = go.Figure()
                fig_global.add_trace(go.Scatter(
                    x=df_history_global['fecha'], 
                    y=df_history_global['valor_total'], 
                    mode='lines', 
                    line=dict(color='#00FFA3', width=2), 
                    name='Valor AUM'
                ))
                fig_global.update_layout(
                    template="plotly_dark", 
                    height=320, 
                    margin=dict(l=0,r=0,t=10,b=10), 
                    paper_bgcolor='rgba(0,0,0,0)', 
                    plot_bgcolor='rgba(0,0,0,0)'
                )
                st.plotly_chart(fig_global, use_container_width=True)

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
                    fig_pie.update_layout(margin=dict(t=20, b=20, l=0, r=0), height=400)
                    st.plotly_chart(fig_pie, use_container_width=True)
            
            with tab_g_clientes:
                if not df_clean_global.empty:
                    holdings_por_cliente = df_clean_global.groupby(['id_cliente', 'ticker'])['cantidad'].sum().reset_index()
                    precios_ref = df_final_global[['ticker', 'precio_market']].drop_duplicates()
                    holdings_por_cliente = holdings_por_cliente.merge(precios_ref, on='ticker', how='left')
                    holdings_por_cliente['valor_usd'] = holdings_por_cliente['cantidad'] * holdings_por_cliente['precio_market']
                    
                    total_por_cliente = holdings_por_cliente.groupby('id_cliente')['valor_usd'].sum().reset_index()
                    nombres_clientes = df_all_users[['id_cliente', 'nombre']].copy()
                    nombres_clientes['id_cliente'] = nombres_clientes['id_cliente'].astype(str)
                    total_por_cliente = total_por_cliente.merge(nombres_clientes, left_on='id_cliente', right_on='id_cliente', how='left')
                    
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

            st.markdown("---")
            st.subheader("🏆 Leaderboard & Rendimiento")
            
            if not df_clean_global.empty and 'total_por_cliente' in locals() and not total_por_cliente.empty:
                costo_por_cliente = df_clean_global.groupby('id_cliente')['costo_total_usd'].sum().reset_index()
                ranking_final = total_por_cliente.merge(costo_por_cliente, on='id_cliente', how='left')
                ranking_final['Ganancia ($)'] = ranking_final['valor_usd'] - ranking_final['costo_total_usd']
                ranking_final['Rendimiento (%)'] = ranking_final.apply(
                    lambda x: (x['Ganancia ($)'] / x['costo_total_usd'] * 100) if x['costo_total_usd'] > 0 else 0, 
                    axis=1
                )
                ranking_final = ranking_final.sort_values('valor_usd', ascending=False)
                
                # PAGINACIÓN DEL RANKING
                col_r1, col_r2 = st.columns([3, 1])
                with col_r1:
                    items_per_page_rank = st.selectbox("Clientes por página", [10, 20, 50], index=0, key="items_rank")
                
                total_clients = len(ranking_final)
                total_pages_rank = max(1, (total_clients + items_per_page_rank - 1) // items_per_page_rank)
                
                with col_r2:
                    page_rank = st.number_input("Página", min_value=1, max_value=total_pages_rank, value=1, key="page_rank")
                
                start_rank = (page_rank - 1) * items_per_page_rank
                end_rank = min(start_rank + items_per_page_rank, total_clients)
                
                ranking_paginado = ranking_final.iloc[start_rank:end_rank]
                
                def estilo_rendimiento(val):
                    color = '#00FFA3' if val >= 0 else '#FF5252' 
                    return f'color: {color}; font-weight: bold;'
                
                ranking_view = ranking_paginado[['nombre', 'valor_usd', 'costo_total_usd', 'Ganancia ($)', 'Rendimiento (%)']]
                st.dataframe(
                    ranking_view.style.format({
                        "valor_usd": "${:,.2f}", 
                        "costo_total_usd": "${:,.2f}", 
                        "Ganancia ($)": "${:,.2f}", 
                        "Rendimiento (%)": "{:,.2f}%"
                    }).map(estilo_rendimiento, subset=['Rendimiento (%)', 'Ganancia ($)']), 
                    hide_index=True, 
                    use_container_width=True
                )
                
                st.caption(f"Mostrando {start_rank + 1}-{end_rank} de {total_clients} clientes")

    # ============ TAB: MIS CLIENTES ============
    with tab_clientes:
        mis_clientes = df_all_users[(df_all_users['pyme_asociada'] == pyme_asociada) & (df_all_users['rol'] == 'cliente')]
        if not mis_clientes.empty:
            st.dataframe(mis_clientes[['nombre', 'usuario', 'id_cliente']], hide_index=True, use_container_width=True)
        else:
            st.info("No tienes clientes registrados aún.")

    # ============ TAB: CREAR NUEVO ============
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
                    hashed_pw = portfolio_manager.hash_password(pw)
                    ok, msg = portfolio_manager.crear_nuevo_usuario([us, hashed_pw, final_uid, nm, "cliente", pyme_asociada])
                    if ok:
                        st.success(f"✅ ¡Cliente {nm} creado exitosamente!")
                        st.balloons()
                        portfolio_manager.compute_global_portfolio_cached.clear()
                        time.sleep(2)
                        st.rerun()
                    else: 
                        st.error(f"❌ Error: {msg}")
                else: 
                    st.warning("Completa todos los campos obligatorios.")

    # ============ TAB: GESTIÓN DE DATOS ============
    with tab_carga:
        st.markdown("### 📤 Carga de Operaciones")
        
        # Selector de cliente
        mis_clientes = df_all_users[
            (df_all_users['pyme_asociada'] == pyme_asociada) & 
            (df_all_users['rol'] == 'cliente')
        ]
        
        if not mis_clientes.empty:
            # Selector mejorado con búsqueda
            cliente_selec = st.selectbox(
                "Seleccionar Cliente",
                mis_clientes['nombre'].tolist(),
                format_func=lambda x: f"👤 {x}",
                key="selector_cliente_admin"
            )
            
            id_cliente_dest = mis_clientes[mis_clientes['nombre'] == cliente_selec]['id_cliente'].iloc[0]

            st.markdown("<br/>", unsafe_allow_html=True)

            # Inicializar estado del modal si no existe
            if 'mostrar_modal_admin' not in st.session_state:
                st.session_state['mostrar_modal_admin'] = True

            # Botón para mostrar/ocultar el formulario
            if not st.session_state.get('mostrar_modal_admin', True):
                if st.button("➕ Nueva Operación", type="primary", use_container_width=True):
                    st.session_state['mostrar_modal_admin'] = True
                    st.session_state['modal_step_admin'] = 1
                    st.rerun()
                st.success("✅ Operación guardada correctamente. Haz clic en 'Nueva Operación' para agregar otra.")
            else:
                # MODAL PREMIUM
                render_modal_operacion_premium(
                    target_id_cli=id_cliente_dest,
                    key_suffix="admin",
                    nombre_cliente=cliente_selec
                )
            
        else:
            st.warning("⚠️ Primero debes crear clientes en la pestaña 'Crear Nuevo'.")

# --- CLIENTE DASHBOARD (RESTAURADO) ---
@st.cache_data(ttl=300, show_spinner=False)
def _cargar_datos_cliente_cached(client_id):
    """Versión cacheada que usa client_id como parte de la key"""
    df_clean, df_final, df_history, df_precios_db = portfolio_manager.procesar_portafolio_completo(
        cliente_id_filtro=client_id, 
        incluir_historia=True
    )
    
    if not df_final.empty:
        trm = market_data.obtener_trm_actual()
        df_final['valor_cop'] = df_final['valor_usd'] * trm
    else:
        trm = 4100

    return df_clean, df_final, df_history, df_precios_db, trm

def cargar_datos_cliente():
    """Wrapper que llama a la versión cacheada"""
    client_id = st.session_state.user_info['id_cliente']
    
    with st.spinner(f'Sincronizando...'):
        df_clean, df_final, df_history, df_precios_db, trm = _cargar_datos_cliente_cached(client_id)

    st.session_state['datos_cargados'] = True
    st.session_state['df_clean'] = df_clean
    st.session_state['df_precios_db'] = df_precios_db
    st.session_state['df_final_base'] = df_final
    st.session_state['df_history'] = df_history
    st.session_state['trm'] = trm

def cliente_dashboard():
    # Mostrar qué hay en session_state
    if 'df_clean' in st.session_state and not st.session_state['df_clean'].empty:
        df_debug = st.session_state['df_clean']
        if 'id_cliente' in df_debug.columns:
            ids_en_datos = df_debug['id_cliente'].astype(str).unique()
            st.sidebar.write(f"**IDs en datos cargados:** {ids_en_datos}")
            
            # Ver qué tickers tiene
            tickers_en_datos = df_debug['ticker'].unique()
            st.sidebar.write(f"**Tickers en datos:** {tickers_en_datos}")
            
            # CRÍTICO: Ver de dónde vienen los datos
            with st.sidebar.expander("🔬 Ver Transacciones Raw"):
                st.dataframe(df_debug[['id_cliente', 'fecha', 'ticker', 'tipo_trx', 'cantidad']])
    
    st.sidebar.markdown("---")
    # ========== FIN DEBUG ==========
    
    # VALIDAR QUE LOS DATOS SEAN DEL USUARIO CORRECTO
    current_client_id = str(st.session_state.user_info['id_cliente'])
    
    if 'datos_cargados' in st.session_state:
        # Verificar si los datos cargados son del usuario actual
        if 'df_clean' in st.session_state and not st.session_state['df_clean'].empty:
            # Revisar si el id_cliente en los datos coincide
            stored_ids = st.session_state['df_clean']['id_cliente'].unique() if 'id_cliente' in st.session_state['df_clean'].columns else []
            if len(stored_ids) > 0 and str(current_client_id) not in [str(x) for x in stored_ids]:
                # Los datos son de otro usuario → LIMPIAR
                del st.session_state['datos_cargados']
                del st.session_state['df_clean']
                del st.session_state['df_precios_db']
                del st.session_state['df_final_base']
                del st.session_state['df_history']
                del st.session_state['trm']
    
    if 'datos_cargados' not in st.session_state:
        cargar_datos_cliente()

    df_clean = st.session_state.get('df_clean', pd.DataFrame())
    df_precios_db = st.session_state.get('df_precios_db', pd.DataFrame())
    df_final_base = st.session_state.get('df_final_base', pd.DataFrame())
    df_history = st.session_state.get('df_history', pd.DataFrame())
    trm = st.session_state.get('trm', 4100)
    nombre_cliente = st.session_state.user_info.get('nombre', 'Inversionista')
    pyme_asoc = st.session_state.user_info.get('pyme_asociada', 'General')
    es_individual = (
        st.session_state.user_info.get('rol') == 'cliente' and 
        st.session_state.user_info.get('pyme_asociada') == 'General'
    )

    # SIDEBAR
    st.sidebar.header("FILTROS")
    categorias = sorted(df_final_base['categoria'].unique().tolist()) if not df_final_base.empty else []
    sel_cat = st.sidebar.multiselect("Categoría", categorias, default=categorias)
    if not sel_cat: sel_cat = categorias
    
    df_tickers = df_final_base[df_final_base['categoria'].isin(sel_cat)] if not df_final_base.empty else pd.DataFrame()
    tickers = sorted(df_tickers['ticker'].unique().tolist()) if not df_tickers.empty else []
    
    ver_todos = st.sidebar.checkbox("Ver todos los activos", value=True)
    if ver_todos: sel_tick = tickers
    else: sel_tick = st.sidebar.multiselect("Activos", tickers, default=tickers)

    if not sel_tick:
        st.warning("Selecciona activos.")
        if not es_individual:
            return 

    df_final = df_final_base[df_final_base['ticker'].isin(sel_tick)].copy() if not df_final_base.empty else pd.DataFrame()
    df_clean_filtered = df_clean[df_clean['ticker'].isin(sel_tick)].copy() if not df_clean.empty else pd.DataFrame()

    # ============ TABS PARA CLIENTES INDIVIDUALES ============
    if es_individual:
        tab_portfolio, tab_operacion = st.tabs(["📊 Mi Portafolio", "📥 Registrar Operación"])

        # JavaScript para mantener el tab de operaciones activo si es necesario
        if st.session_state.get('keep_operacion_tab', False):
            st.components.v1.html("""
                <script>
                    setTimeout(function() {
                        const tabs = window.parent.document.querySelectorAll('[data-baseweb="tab"]');
                        if (tabs.length >= 2) {
                            tabs[1].click();
                        }
                    }, 50);
                </script>
            """, height=0)
            # Limpiar el flag después de usarlo (no queremos que siga clickeando)
            # Nota: Esto se hace en el siguiente rerun porque el JavaScript ya fue enviado
            st.session_state['keep_operacion_tab'] = False

        with tab_portfolio:
            _render_portfolio_content(df_final, df_history, df_clean_filtered, nombre_cliente, total_inv=None, trm=trm)

        with tab_operacion:
            st.markdown(f"### 📥 Nueva Operación para {nombre_cliente}")
            st.markdown("<p style='color: var(--text-secondary);'>Agrega compras, ventas o movimientos a tu portafolio.</p>", unsafe_allow_html=True)
            render_modal_operacion_premium(
                st.session_state.user_info['id_cliente'],
                key_suffix="client",
                nombre_cliente=nombre_cliente
            )

    else:
        # Clientes de admin: solo vista de portafolio (sin opción de editar)
        _render_portfolio_content(df_final, df_history, df_clean_filtered, nombre_cliente, total_inv=None, trm=trm)


def _render_portfolio_content(df_final, df_history, df_clean_filtered, nombre_cliente, total_inv, trm):
    """Renderiza el contenido del portafolio (KPIs, gráfico, tabla)"""
    # HEADER (KPIs)
    total_actual = df_final['valor_usd'].sum() if not df_final.empty else 0
    total_inv = df_final['costo_total_usd'].sum() if not df_final.empty else 0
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

    # GRAFICA EVOLUCION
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
        fig.update_layout(template="plotly_dark", height=320, margin=dict(l=0,r=0,t=30,b=10), hovermode="x unified", legend=dict(orientation="h", y=1.1, x=0.5, xanchor='center', bgcolor="rgba(0,0,0,0)"), yaxis=dict(gridcolor='#1A1A1A'), xaxis=dict(showgrid=False), paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
        st.plotly_chart(fig, use_container_width=True, config={'displayModeBar': False})
        st.radio("Zoom", ["1W", "1M", "3M", "6M", "1Y", "TODO"], horizontal=True, label_visibility="collapsed", key="rango_movil")

    st.divider()
    
    # GRAFICOS DE TORTA
    st.subheader("📊 Composición Actual")
    if not df_final.empty:
        try:
            df_plataformas = portfolio_manager.calcular_kardex(df_clean_filtered, consolidar=False)
        except TypeError:
            df_plataformas = pd.DataFrame()

        tab_activos, tab_tipo, tab_plat = st.tabs(["Por Activo", "Por Categoría", "Por Plataforma"])
        
        with tab_activos:
            fig_activos = px.pie(df_final, values='valor_usd', names='ticker', hole=0.5)
            fig_activos.update_traces(marker=dict(line=dict(color='#030303', width=2)))
            fig_activos.update_layout(margin=dict(t=10, b=10, l=0, r=0))
            st.plotly_chart(fig_activos, use_container_width=True)
            
        with tab_tipo:
            color_map = {'CRYPTO': '#00FFA3', 'ACCION': '#4169E1'}
            fig_tipo = px.pie(df_final, values='valor_usd', names='categoria', hole=0.5, color='categoria', color_discrete_map=color_map)
            fig_tipo.update_traces(textinfo='percent+label', marker=dict(line=dict(color='#030303', width=2)))
            fig_tipo.update_layout(margin=dict(t=10, b=10, l=0, r=0), showlegend=True)
            st.plotly_chart(fig_tipo, use_container_width=True)

        with tab_plat:
            if not df_plataformas.empty and 'plataforma' in df_plataformas.columns:
                data_pie_plat = df_plataformas.groupby('plataforma')['costo_total_usd'].sum().reset_index()
                fig_plat = px.pie(data_pie_plat, values='costo_total_usd', names='plataforma', hole=0.5, color_discrete_sequence=px.colors.qualitative.Pastel)
                fig_plat.update_traces(marker=dict(line=dict(color='#030303', width=2)))
                fig_plat.update_layout(margin=dict(t=10, b=10, l=0, r=0))
                st.plotly_chart(fig_plat, use_container_width=True)
    
    st.divider()

    # DETALLE CON PAGINACIÓN
    st.subheader("📋 Detalle de Activos")
    
    if not df_final.empty:
        # Controles de paginación
        col_pag1, col_pag2, col_pag3 = st.columns([2, 1, 1])

        with col_pag1:
            items_per_page = st.selectbox(
                "Filas por página", 
                [10, 20, 50, 100],
                index=1,  # Default: 20
                key="items_per_page_client"
            )

        total_items = len(df_final)
        total_pages = max(1, (total_items + items_per_page - 1) // items_per_page)

        with col_pag2:
            page_number = st.number_input(
                "Página", 
                min_value=1, 
                max_value=total_pages,
                value=1,
                key="page_number_client"
            )

        with col_pag3:
            st.metric("Total Activos", total_items)

        # Calcular índices de paginación
        start_idx = (page_number - 1) * items_per_page
        end_idx = min(start_idx + items_per_page, total_items)

        # Mostrar datos paginados
        df_paginated = df_final.iloc[start_idx:end_idx]

        def estilo_pnl(val):
            color = '#00FFA3' if val >= 0 else '#FF5252'
            return f'color: {color}; font-weight: bold;'

        st.dataframe(
            df_paginated[['ticker', 'categoria', 'cantidad', 'costo_promedio', 'precio_market', 'valor_usd', 'PnL_Unitaria']]
            .style.format({
                "cantidad": "{:.4f}",
                "costo_promedio": "${:,.2f}",
                "precio_market": "${:,.2f}",
                "valor_usd": "${:,.2f}",
                "PnL_Unitaria": "${:,.2f}"
            }).map(estilo_pnl, subset=['PnL_Unitaria']),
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

        st.caption(f"Mostrando {start_idx + 1}-{end_idx} de {total_items} activos")


# --- ROUTER ---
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
                # LIMPIAR TODO EL SESSION STATE
                for key in list(st.session_state.keys()):
                    del st.session_state[key]
                st.rerun()
            st.divider()
        
        rol = st.session_state.user_info.get('rol', 'cliente')
        if rol in ['admin', 'PYME']:
            admin_dashboard()
        else:
            cliente_dashboard()

if __name__ == "__main__":
    main()