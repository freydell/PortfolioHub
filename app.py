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
st.set_page_config(page_title="PortfolioHub", page_icon="📊", layout="wide", initial_sidebar_state="expanded")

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

    /* ============================================ */
    /* HEADER FIJO */
    /* ============================================ */
    .app-header {
        position: fixed;
        top: 0;
        left: 0;
        right: 0;
        height: 56px;
        background: var(--bg-card);
        border-bottom: 1px solid #333;
        display: flex;
        align-items: center;
        justify-content: space-between;
        padding: 0 16px;
        z-index: 1000;
    }

    .header-left {
        display: flex;
        align-items: center;
        gap: 12px;
    }

    .hamburger-btn {
        width: 40px;
        height: 40px;
        border-radius: 8px;
        background: transparent;
        border: none;
        cursor: pointer;
        display: flex;
        flex-direction: column;
        justify-content: center;
        align-items: center;
        gap: 5px;
        transition: background 0.2s;
    }

    .hamburger-btn:hover {
        background: var(--bg-card-hover);
    }

    .hamburger-btn span {
        width: 20px;
        height: 2px;
        background: var(--text-primary);
        border-radius: 2px;
        transition: all 0.3s;
    }

    .app-logo {
        font-size: 1.25rem;
        font-weight: 800;
        background: linear-gradient(135deg, var(--primary), var(--secondary));
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
    }

    /* Estilo para el botón hamburguesa de Streamlit */
    [data-testid="stButton"] button[kind="secondary"]:has(p:only-child) {
        font-size: 1.5rem !important;
        padding: 0.25rem 0.75rem !important;
        min-height: 40px !important;
    }

    /* Header row styling */
    .stColumns:first-of-type {
        align-items: center;
    }

    /* ============================================ */
    /* BOTTOM NAVIGATION */
    /* ============================================ */
    .bottom-nav {
        position: fixed;
        bottom: 0;
        left: 0;
        right: 0;
        height: 70px;
        background: var(--bg-card);
        border-top: 1px solid #333;
        display: flex;
        justify-content: space-around;
        align-items: center;
        padding: 8px 16px;
        padding-bottom: max(8px, env(safe-area-inset-bottom));
        z-index: 1000;
    }

    .nav-item {
        display: flex;
        flex-direction: column;
        align-items: center;
        justify-content: center;
        gap: 4px;
        padding: 8px 16px;
        border-radius: 12px;
        cursor: pointer;
        transition: all 0.2s;
        text-decoration: none;
        min-width: 70px;
    }

    .nav-item:hover {
        background: var(--bg-card-hover);
    }

    .nav-item.active {
        background: rgba(0, 255, 163, 0.1);
    }

    .nav-item.active .nav-icon {
        color: var(--primary);
    }

    .nav-item.active .nav-label {
        color: var(--primary);
        font-weight: 600;
    }

    .nav-icon {
        font-size: 1.5rem;
        color: var(--text-secondary);
        transition: color 0.2s;
    }

    .nav-label {
        font-size: 0.7rem;
        color: var(--text-secondary);
        font-weight: 500;
        transition: color 0.2s;
    }

    /* ============================================ */
    /* SIDEBAR MENU (Hamburger) */
    /* ============================================ */
    .sidebar-overlay {
        position: fixed;
        top: 0;
        left: 0;
        right: 0;
        bottom: 0;
        background: rgba(0, 0, 0, 0.6);
        z-index: 1001;
        opacity: 0;
        visibility: hidden;
        transition: all 0.3s;
    }

    .sidebar-overlay.open {
        opacity: 1;
        visibility: visible;
    }

    .sidebar-menu {
        position: fixed;
        top: 0;
        left: -280px;
        width: 280px;
        height: 100%;
        background: var(--bg-card);
        z-index: 1002;
        transition: left 0.3s ease;
        display: flex;
        flex-direction: column;
        border-right: 1px solid #333;
    }

    .sidebar-menu.open {
        left: 0;
    }

    .sidebar-header {
        padding: 24px 20px;
        border-bottom: 1px solid #333;
    }

    .sidebar-user {
        display: flex;
        align-items: center;
        gap: 14px;
        margin-bottom: 16px;
    }

    .sidebar-avatar {
        width: 50px;
        height: 50px;
        border-radius: 50%;
        background: linear-gradient(135deg, var(--primary), var(--secondary));
        display: flex;
        align-items: center;
        justify-content: center;
        font-weight: bold;
        font-size: 20px;
        color: #000;
    }

    .sidebar-user-info h3 {
        margin: 0;
        font-size: 1rem;
        font-weight: 600;
        color: var(--text-primary);
    }

    .sidebar-user-info p {
        margin: 4px 0 0;
        font-size: 0.8rem;
        color: var(--text-secondary);
    }

    .sidebar-portfolio {
        background: rgba(0, 255, 163, 0.08);
        border-radius: 12px;
        padding: 14px;
        margin-top: 12px;
    }

    .sidebar-portfolio-label {
        font-size: 0.7rem;
        color: var(--text-muted);
        text-transform: uppercase;
        letter-spacing: 1px;
        margin-bottom: 4px;
    }

    .sidebar-portfolio-value {
        font-size: 1.5rem;
        font-weight: 800;
        color: var(--primary);
    }

    .sidebar-content {
        flex: 1;
        padding: 16px 12px;
        overflow-y: auto;
    }

    .sidebar-section-title {
        font-size: 0.7rem;
        color: var(--text-muted);
        text-transform: uppercase;
        letter-spacing: 1px;
        padding: 8px 12px;
        margin-top: 8px;
    }

    .sidebar-item {
        display: flex;
        align-items: center;
        gap: 14px;
        padding: 14px 16px;
        border-radius: 10px;
        cursor: pointer;
        transition: all 0.2s;
        color: var(--text-primary);
        font-size: 0.95rem;
        font-weight: 500;
    }

    .sidebar-item:hover {
        background: var(--bg-card-hover);
    }

    .sidebar-item.active {
        background: rgba(0, 255, 163, 0.1);
        color: var(--primary);
    }

    .sidebar-item-icon {
        font-size: 1.25rem;
        width: 28px;
        text-align: center;
    }

    .sidebar-footer {
        padding: 16px 12px;
        border-top: 1px solid #333;
    }

    .sidebar-logout {
        display: flex;
        align-items: center;
        gap: 14px;
        padding: 14px 16px;
        border-radius: 10px;
        cursor: pointer;
        transition: all 0.2s;
        color: #FF5252;
        font-size: 0.95rem;
        font-weight: 500;
    }

    .sidebar-logout:hover {
        background: rgba(255, 82, 82, 0.1);
    }

    /* ============================================ */
    /* CONTENIDO PRINCIPAL CON PADDING */
    /* ============================================ */
    .main-content {
        padding-top: 70px;
        padding-bottom: 85px;
        min-height: 100vh;
    }

    /* Ajuste para Streamlit */
    .block-container {
        padding-top: 70px !important;
        padding-bottom: 90px !important;
    }
</style>
""", unsafe_allow_html=True)

# --- ESTADO ---
if 'authenticated' not in st.session_state: st.session_state.authenticated = False
if 'user_info' not in st.session_state: st.session_state.user_info = None
if 'view_mode' not in st.session_state: st.session_state.view_mode = 'landing'
if 'onboarding_step' not in st.session_state: st.session_state.onboarding_step = 1
if 'manual_trx_submitted' not in st.session_state: st.session_state.manual_trx_submitted = False
if 'current_page' not in st.session_state: st.session_state.current_page = 'inicio'
if 'sidebar_open' not in st.session_state: st.session_state.sidebar_open = False


# ============================================================================
# SISTEMA DE NAVEGACIÓN - HEADER, BOTTOM NAV, SIDEBAR
# ============================================================================

def navigate_to(page):
    """Navega a una página específica"""
    st.session_state.current_page = page
    st.session_state.sidebar_open = False
    st.rerun()


def get_user_type():
    """
    Determina el tipo de usuario:
    - 'admin': Administradores/PYME
    - 'client_view': Clientes de admin (solo visualización)
    - 'client_ind': Clientes individuales (pueden operar)
    """
    if not st.session_state.get('user_info'):
        return 'client_ind'  # Default si no hay info

    rol = st.session_state.user_info.get('rol', 'cliente').lower().strip()
    pyme = st.session_state.user_info.get('pyme_asociada', 'General')

    # Verificar si es admin (case-insensitive)
    if rol in ['admin', 'pyme', 'administrador', 'administrator']:
        return 'admin'
    # Si tiene pyme asociada diferente de General, es cliente de un admin
    elif pyme and pyme != 'General' and pyme.strip() != '':
        return 'client_view'
    else:
        return 'client_ind'


def render_app_header():
    """Renderiza el header fijo con botón hamburguesa"""
    # Estilos CSS para el header
    st.markdown("""
    <style>
    /* Header fijo */
    .custom-header {
        position: fixed;
        top: 0;
        left: 0;
        right: 0;
        height: 56px;
        background: rgba(26, 26, 46, 0.98);
        border-bottom: 1px solid #333;
        z-index: 999;
        display: flex;
        align-items: center;
        padding: 0 16px;
        gap: 16px;
    }

    /* Botón hamburguesa */
    .hamburger-btn {
        background: transparent;
        border: 1px solid #444;
        border-radius: 8px;
        padding: 8px 12px;
        cursor: pointer;
        font-size: 1.4rem;
        color: #fff;
        transition: all 0.2s;
    }

    .hamburger-btn:hover {
        background: rgba(0, 255, 163, 0.15);
        border-color: #00FFA3;
    }

    /* Logo */
    .header-logo {
        font-size: 1.25rem;
        font-weight: 800;
        background: linear-gradient(135deg, #00FFA3, #3B82F6);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        background-clip: text;
    }

    /* Asegurar padding en el contenido principal */
    .main .block-container {
        padding-top: 70px !important;
    }
    </style>

    <div class="custom-header">
        <button class="hamburger-btn" id="hamburgerBtn" title="Abrir/Cerrar menú">☰</button>
        <span class="header-logo">PortfolioHub</span>
    </div>
    """, unsafe_allow_html=True)

    # JavaScript para toggle del sidebar usando components.html (mejor acceso al parent)
    st.components.v1.html("""
    <script>
    (function() {
        function toggleSidebar() {
            var doc = window.parent.document;

            // Buscar el botón de toggle del sidebar de Streamlit
            var toggleBtns = doc.querySelectorAll('button');
            for (var i = 0; i < toggleBtns.length; i++) {
                var btn = toggleBtns[i];
                var ariaLabel = (btn.getAttribute('aria-label') || '').toLowerCase();
                var testId = btn.closest('[data-testid]');

                // Buscar botón de expandir/colapsar sidebar
                if (ariaLabel.includes('sidebar') ||
                    ariaLabel.includes('close navigation') ||
                    ariaLabel.includes('open navigation') ||
                    (testId && testId.getAttribute('data-testid').includes('Sidebar'))) {
                    btn.click();
                    return;
                }
            }

            // Método alternativo: manipular sidebar directamente
            var sidebar = doc.querySelector('[data-testid="stSidebar"]');
            if (sidebar) {
                var currentMargin = window.getComputedStyle(sidebar).marginLeft;
                if (currentMargin === '0px' || parseInt(currentMargin) >= 0) {
                    sidebar.style.marginLeft = '-300px';
                } else {
                    sidebar.style.marginLeft = '0px';
                }
            }
        }

        // Buscar y enlazar el botón hamburguesa en el parent
        function bindHamburger() {
            var doc = window.parent.document;
            var hamburger = doc.getElementById('hamburgerBtn');
            if (hamburger && !hamburger.hasAttribute('data-bound')) {
                hamburger.setAttribute('data-bound', 'true');
                hamburger.onclick = toggleSidebar;
            }
        }

        // Intentar múltiples veces ya que el DOM puede no estar listo
        bindHamburger();
        setTimeout(bindHamburger, 100);
        setTimeout(bindHamburger, 300);
        setTimeout(bindHamburger, 500);
        setTimeout(bindHamburger, 1000);
    })();
    </script>
    """, height=0)


def render_sidebar_menu(valor_portfolio=0):
    """Renderiza el menú lateral (hamburguesa) usando st.sidebar"""
    user_info = st.session_state.get('user_info', {})
    nombre = user_info.get('nombre', 'Usuario')
    email = user_info.get('usuario', '')
    inicial = nombre[0].upper() if nombre else 'U'
    user_type = get_user_type()

    with st.sidebar:
        # Header del sidebar con info del usuario
        st.markdown(f"""
        <div style="padding: 1rem 0; border-bottom: 1px solid #333; margin-bottom: 1rem;">
            <div style="display: flex; align-items: center; gap: 14px; margin-bottom: 16px;">
                <div style="
                    width: 50px;
                    height: 50px;
                    border-radius: 50%;
                    background: linear-gradient(135deg, #00FFA3, #3B82F6);
                    display: flex;
                    align-items: center;
                    justify-content: center;
                    font-weight: bold;
                    font-size: 20px;
                    color: #000;
                ">{inicial}</div>
                <div>
                    <div style="font-weight: 600; color: #FFF; font-size: 1rem;">{nombre}</div>
                    <div style="font-size: 0.8rem; color: #888;">{email}</div>
                </div>
            </div>
            <div style="
                background: rgba(0, 255, 163, 0.08);
                border-radius: 12px;
                padding: 14px;
            ">
                <div style="font-size: 0.7rem; color: #666; text-transform: uppercase; letter-spacing: 1px; margin-bottom: 4px;">
                    Valor del Portfolio
                </div>
                <div style="font-size: 1.5rem; font-weight: 800; color: #00FFA3;">
                    ${valor_portfolio:,.2f}
                </div>
            </div>
        </div>
        """, unsafe_allow_html=True)

        # Navegación principal
        st.markdown("<div style='font-size: 0.7rem; color: #666; text-transform: uppercase; letter-spacing: 1px; padding: 8px 0;'>Navegación</div>", unsafe_allow_html=True)

        current = st.session_state.get('current_page', 'inicio')

        if st.button("🏠 Inicio", use_container_width=True, type="primary" if current == 'inicio' else "secondary"):
            navigate_to('inicio')

        # Solo mostrar "Agregar Transacción" si:
        # - Es admin, O
        # - Es cliente individual con pyme_asociada == "General"
        pyme_usuario = st.session_state.user_info.get('pyme_asociada', 'General')
        puede_editar = user_type == 'admin' or (user_type == 'client_ind' and pyme_usuario == 'General')

        if puede_editar:
            if st.button("➕ Agregar Transacción", use_container_width=True, type="primary" if current == 'agregar' else "secondary"):
                navigate_to('agregar')

        if st.button("📋 Mis Transacciones", use_container_width=True, type="primary" if current == 'transacciones' else "secondary"):
            navigate_to('transacciones')

        # Solo para administradores
        if user_type == 'admin':
            st.markdown("<div style='font-size: 0.7rem; color: #666; text-transform: uppercase; letter-spacing: 1px; padding: 16px 0 8px;'>Administración</div>", unsafe_allow_html=True)

            if st.button("👥 Mis Clientes", use_container_width=True, type="primary" if current == 'clientes' else "secondary"):
                navigate_to('clientes')

            if st.button("➕ Crear Usuario", use_container_width=True, type="primary" if current == 'crear_usuario' else "secondary"):
                navigate_to('crear_usuario')

        # Cerrar sesión al final
        st.markdown("---")
        if st.button("🚪 Cerrar Sesión", use_container_width=True):
            for key in list(st.session_state.keys()):
                del st.session_state[key]
            st.rerun()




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


# ============================================================================
# SECTORES DE TICKERS - VIA YFINANCE
# ============================================================================

# Mapeo de sectores de yfinance a español
SECTOR_TRADUCCION = {
    'Technology': 'Tecnología',
    'Consumer Cyclical': 'Consumo Cíclico',
    'Consumer Defensive': 'Consumo Básico',
    'Healthcare': 'Salud',
    'Financial Services': 'Finanzas',
    'Communication Services': 'Comunicaciones',
    'Industrials': 'Industrial',
    'Energy': 'Energía',
    'Basic Materials': 'Materiales',
    'Real Estate': 'Inmobiliario',
    'Utilities': 'Servicios Públicos',
}

@st.cache_data(ttl=3600, show_spinner=False)  # Cache 1 hora
def obtener_sector_ticker(ticker):
    """
    Obtiene el sector de un ticker usando yfinance.

    Args:
        ticker: str - Símbolo del ticker (ej: AAPL, TSLA)

    Returns:
        dict: {sector: str, industria: str, sector_es: str}
    """
    try:
        # Detectar si es cripto
        if ticker.endswith('-USD') or ticker in ['BTC', 'ETH', 'SOL', 'XRP', 'ADA', 'DOGE']:
            return {
                'sector': 'Cryptocurrency',
                'industria': 'Digital Currency',
                'sector_es': 'Criptomonedas'
            }

        # Detectar ETFs conocidos
        etfs = ['SPY', 'QQQ', 'VOO', 'VTI', 'IWM', 'DIA', 'SCHD', 'ARKK', 'JEPI', 'VT', 'VEA', 'VWO']
        if ticker.upper() in etfs:
            return {
                'sector': 'ETF',
                'industria': 'Exchange Traded Fund',
                'sector_es': 'ETF'
            }

        # Consultar yfinance
        stock = yf.Ticker(ticker)
        info = stock.info

        sector = info.get('sector', 'Desconocido')
        industria = info.get('industry', 'Desconocido')

        # Traducir sector
        sector_es = SECTOR_TRADUCCION.get(sector, sector)

        return {
            'sector': sector,
            'industria': industria,
            'sector_es': sector_es
        }
    except Exception as e:
        return {
            'sector': 'Desconocido',
            'industria': 'Desconocido',
            'sector_es': 'Otros'
        }


def obtener_sectores_portafolio(df_final):
    """
    Obtiene sectores para todos los tickers del portafolio.

    Args:
        df_final: DataFrame con columnas 'ticker' y 'valor_usd'

    Returns:
        DataFrame con columnas: ticker, valor_usd, sector, sector_es
    """
    if df_final.empty or 'ticker' not in df_final.columns:
        return pd.DataFrame()

    sectores = []
    for ticker in df_final['ticker'].unique():
        info = obtener_sector_ticker(ticker)
        sectores.append({
            'ticker': ticker,
            'sector': info['sector'],
            'industria': info['industria'],
            'sector_es': info['sector_es']
        })

    df_sectores = pd.DataFrame(sectores)

    # Merge con valores
    df_resultado = df_final[['ticker', 'valor_usd']].merge(
        df_sectores, on='ticker', how='left'
    )

    return df_resultado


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
    
    # 5. Si todo falla, ticker NO es válido
    return {
        'valid': False,
        'price': 0.0,
        'source': 'not_found',
        'error': f'Ticker "{ticker_clean}" no encontrado. Verifica el símbolo.'
    }


def obtener_precio_rapido(ticker):
    """
    Obtiene el precio de un ticker SIN consultar APIs externas.
    Usa precios ya cargados en session_state o precios de referencia.

    Args:
        ticker: str - Símbolo del ticker

    Returns:
        dict: {'valid': bool, 'price': float, 'source': str}
    """
    ticker_clean = ticker.upper().strip()

    # 1. Buscar en df_final_base (precios ya cargados)
    if 'df_final_base' in st.session_state:
        df = st.session_state['df_final_base']
        if not df.empty and 'ticker' in df.columns and 'precio_market' in df.columns:
            match = df[df['ticker'].str.upper() == ticker_clean]
            if not match.empty:
                precio = match['precio_market'].iloc[0]
                return {'valid': True, 'price': float(precio), 'source': 'portfolio'}

    # 2. Buscar en datos de admin
    if 'admin_data' in st.session_state:
        data = st.session_state['admin_data']
        df_global = data.get('df_final_global', pd.DataFrame())
        if not df_global.empty and 'ticker' in df_global.columns and 'precio_market' in df_global.columns:
            match = df_global[df_global['ticker'].str.upper() == ticker_clean]
            if not match.empty:
                precio = match['precio_market'].iloc[0]
                return {'valid': True, 'price': float(precio), 'source': 'admin_cache'}

    # 3. Precios de referencia estáticos (actualizados periódicamente)
    PRECIOS_REFERENCIA = {
        # Acciones populares
        'AAPL': 185.0, 'MSFT': 420.0, 'GOOGL': 175.0, 'AMZN': 185.0,
        'NVDA': 140.0, 'TSLA': 250.0, 'META': 500.0, 'NFLX': 650.0,
        'AMD': 160.0, 'INTC': 45.0, 'CRM': 270.0, 'ORCL': 125.0,
        'JPM': 200.0, 'V': 280.0, 'MA': 450.0, 'BAC': 35.0,
        'WMT': 165.0, 'PG': 165.0, 'KO': 60.0, 'PEP': 175.0,
        'DIS': 110.0, 'PYPL': 65.0, 'ADBE': 550.0, 'CSCO': 50.0,
        'NKE': 100.0, 'MCD': 290.0, 'COST': 750.0, 'HD': 380.0,
        # Crypto
        'BTC-USD': 100000.0, 'ETH-USD': 3500.0, 'SOL-USD': 200.0,
        'BNB-USD': 700.0, 'XRP-USD': 2.5, 'ADA-USD': 1.0,
        'DOGE-USD': 0.35, 'DOT-USD': 7.0, 'AVAX-USD': 40.0,
        'MATIC-USD': 1.0, 'LINK-USD': 20.0, 'UNI-USD': 12.0,
        # ETFs
        'SPY': 520.0, 'QQQ': 450.0, 'VOO': 480.0, 'VTI': 260.0,
        'IWM': 225.0, 'DIA': 400.0, 'ARKK': 55.0, 'SCHD': 80.0,
        'VT': 110.0, 'VEA': 50.0, 'VWO': 45.0, 'JEPI': 58.0,
    }

    if ticker_clean in PRECIOS_REFERENCIA:
        return {
            'valid': True,
            'price': PRECIOS_REFERENCIA[ticker_clean],
            'source': 'referencia'
        }

    # 4. Ticker válido pero sin precio conocido
    return {'valid': True, 'price': 0.0, 'source': 'manual'}


def validar_y_normalizar_ticker(ticker_input):
    """
    Valida y normaliza un ticker antes de agregarlo al portfolio.
    - Detecta criptomonedas y agrega -USD automáticamente
    - Valida que el ticker exista en el mercado
    - Retorna el ticker normalizado y el precio actual

    Args:
        ticker_input: str - Ticker ingresado por el usuario

    Returns:
        dict: {
            'valid': bool,
            'ticker': str (normalizado),
            'price': float,
            'type': 'stock' | 'crypto' | 'etf',
            'error': str (si no es válido)
        }
    """
    if not ticker_input:
        return {'valid': False, 'error': 'Ingresa un ticker'}

    ticker_clean = ticker_input.upper().strip()

    # Lista de criptomonedas conocidas (sin -USD)
    CRYPTOS_CONOCIDAS = {
        'BTC': 'BTC-USD',
        'ETH': 'ETH-USD',
        'SOL': 'SOL-USD',
        'XRP': 'XRP-USD',
        'ADA': 'ADA-USD',
        'DOGE': 'DOGE-USD',
        'DOT': 'DOT-USD',
        'MATIC': 'MATIC-USD',
        'LINK': 'LINK-USD',
        'AVAX': 'AVAX-USD',
        'ATOM': 'ATOM-USD',
        'UNI': 'UNI-USD',
        'LTC': 'LTC-USD',
        'BNB': 'BNB-USD',
        'SHIB': 'SHIB-USD',
        'TRX': 'TRX-USD',
        'NEAR': 'NEAR-USD',
        'APT': 'APT-USD',
        'ARB': 'ARB-USD',
        'OP': 'OP-USD',
        'JUP': 'JUP-USD',
        'JTO': 'JTO-USD',
        'BONK': 'BONK-USD',
        'WIF': 'WIF-USD',
        'PEPE': 'PEPE-USD',
        'USDT': 'USDT-USD',
        'USDC': 'USDC-USD',
    }

    # Detectar si es cripto y normalizar
    ticker_normalizado = ticker_clean
    asset_type = 'stock'

    # Si ya tiene -USD, es cripto
    if ticker_clean.endswith('-USD'):
        asset_type = 'crypto'
        ticker_normalizado = ticker_clean
    # Si es una cripto conocida sin -USD, agregar el sufijo
    elif ticker_clean in CRYPTOS_CONOCIDAS:
        ticker_normalizado = CRYPTOS_CONOCIDAS[ticker_clean]
        asset_type = 'crypto'

    # Detectar ETFs conocidos
    ETFS_CONOCIDOS = ['SPY', 'QQQ', 'VOO', 'VTI', 'IWM', 'DIA', 'ARKK', 'XLF', 'XLE', 'GLD', 'SLV', 'TLT']
    if ticker_normalizado in ETFS_CONOCIDOS:
        asset_type = 'etf'

    # Validar el ticker con yfinance
    try:
        t = yf.Ticker(ticker_normalizado)
        hist = t.history(period="5d")  # 5 días para más fiabilidad

        if hist.empty:
            # Intentar sin el -USD si no se encontró
            if ticker_normalizado.endswith('-USD'):
                # Ya intentamos con -USD y no funcionó
                return {
                    'valid': False,
                    'ticker': ticker_normalizado,
                    'error': f'Ticker "{ticker_input}" no encontrado. Verifica el símbolo.'
                }
            else:
                return {
                    'valid': False,
                    'ticker': ticker_normalizado,
                    'error': f'Ticker "{ticker_input}" no encontrado. Verifica el símbolo.'
                }

        # Ticker válido - obtener precio
        price = round(hist['Close'].iloc[-1], 2)

        return {
            'valid': True,
            'ticker': ticker_normalizado,
            'price': price,
            'type': asset_type,
            'name': ticker_normalizado  # Podríamos obtener el nombre real si quisiéramos
        }

    except Exception as e:
        error_msg = str(e).lower()

        # Si es rate limit, intentar con caché
        if "429" in error_msg or "many requests" in error_msg:
            # Usar precios de referencia
            PRECIOS_REFERENCIA = {
                'AAPL': 175.50, 'MSFT': 380.00, 'GOOGL': 140.00, 'AMZN': 150.00,
                'NVDA': 480.00, 'TSLA': 240.00, 'META': 350.00, 'NFLX': 450.00,
                'BTC-USD': 43000, 'ETH-USD': 2300, 'SOL-USD': 100, 'XRP-USD': 0.50,
                'SPY': 470.00, 'QQQ': 400.00, 'VOO': 420.00
            }

            if ticker_normalizado in PRECIOS_REFERENCIA:
                return {
                    'valid': True,
                    'ticker': ticker_normalizado,
                    'price': PRECIOS_REFERENCIA[ticker_normalizado],
                    'type': asset_type,
                    'warning': 'Precio de referencia (API temporalmente no disponible)'
                }

        return {
            'valid': False,
            'ticker': ticker_normalizado,
            'error': f'No se pudo validar "{ticker_input}". Intenta de nuevo.'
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
                            # Obtener precio (sin llamar API - usa cache)
                            precio_data = obtener_precio_rapido(resultado['ticker'])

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
            # Obtener tickers del portafolio del usuario (usar cache, sin llamar API)
            tickers_usuario = []

            # Primero intentar con datos ya cargados en session_state
            if 'df_final_base' in st.session_state and not st.session_state['df_final_base'].empty:
                df_portafolio = st.session_state['df_final_base']
                if 'ticker' in df_portafolio.columns:
                    if 'valor_usd' in df_portafolio.columns:
                        df_portafolio = df_portafolio.sort_values('valor_usd', ascending=False)
                    tickers_usuario = df_portafolio['ticker'].tolist()
            elif 'admin_data' in st.session_state:
                # Para admins, buscar tickers del cliente seleccionado
                data = st.session_state['admin_data']
                df_clean = data.get('df_clean_global', pd.DataFrame())
                if not df_clean.empty and 'id_cliente' in df_clean.columns:
                    df_cli = df_clean[df_clean['id_cliente'].astype(str).str.strip() == str(target_id_cli).strip()]
                    if not df_cli.empty and 'ticker' in df_cli.columns:
                        tickers_usuario = df_cli['ticker'].unique().tolist()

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
                            # Usar precio del cache (sin llamar API)
                            precio_data = obtener_precio_rapido(ticker)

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
                            # Usar precio del cache (sin llamar API)
                            precio_data = obtener_precio_rapido(resultado['ticker'])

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


def render_tab_transacciones(cliente_id, nombre_cliente, es_admin=False, puede_editar=True):
    """
    Renderiza el tab de gestión de transacciones con filtros y soft delete.

    Args:
        cliente_id: str - ID del cliente
        nombre_cliente: str - Nombre para mostrar
        es_admin: bool - Si True, es vista de admin
        puede_editar: bool - Si True, muestra botón de eliminar
    """
    st.markdown(f"### Transacciones de {nombre_cliente}")
    descripcion = "Historial de operaciones." if not puede_editar else "Historial de operaciones. Puedes eliminar transacciones incorrectas."
    st.markdown(f"<p style='color: var(--text-secondary); margin-bottom: 1rem;'>{descripcion}</p>", unsafe_allow_html=True)

    # ============ CARGAR DATOS ============
    df_trx = portfolio_manager.cargar_transacciones_cliente(cliente_id, incluir_inactivas=False)

    if df_trx.empty:
        st.info("No hay transacciones registradas.")
        return

    # ============ FILTROS MINIMALISTAS ============
    tickers_disponibles = sorted(df_trx['ticker'].dropna().unique().tolist())
    tipos_disponibles = sorted(df_trx['tipo_trx'].dropna().unique().tolist())
    plataformas_disponibles = sorted(df_trx['plataforma'].dropna().unique().tolist())

    # Barra de filtros compacta
    col_search, col_tipo, col_more = st.columns([2, 1.5, 0.5])

    with col_search:
        # Búsqueda por ticker
        filtro_ticker = st.selectbox(
            "🔍 Buscar ticker",
            options=["Todos"] + tickers_disponibles,
            index=0,
            key=f"filtro_ticker_{cliente_id}",
            label_visibility="collapsed",
            placeholder="Buscar ticker..."
        )

    with col_tipo:
        # Filtro de tipo con radio buttons horizontales
        tipo_opciones = ["Todos"] + tipos_disponibles
        filtro_tipo_sel = st.radio(
            "Tipo",
            tipo_opciones,
            horizontal=True,
            key=f"filtro_tipo_{cliente_id}",
            label_visibility="collapsed"
        )

    with col_more:
        # Botón para más filtros
        mostrar_mas = st.toggle("⚙️", key=f"mas_filtros_{cliente_id}", help="Más filtros")

    # Filtros expandidos (solo si se activa)
    if mostrar_mas:
        col_plat, col_fecha = st.columns(2)

        with col_plat:
            filtro_plataforma = st.selectbox(
                "Plataforma",
                options=["Todas"] + plataformas_disponibles,
                index=0,
                key=f"filtro_plataforma_{cliente_id}"
            )

        with col_fecha:
            fecha_min = df_trx['fecha'].min()
            fecha_max = df_trx['fecha'].max()
            if pd.notna(fecha_min) and pd.notna(fecha_max):
                filtro_fecha = st.date_input(
                    "Rango de fechas",
                    value=(fecha_min.date(), fecha_max.date()),
                    key=f"filtro_fecha_{cliente_id}"
                )
            else:
                filtro_fecha = None
    else:
        filtro_plataforma = "Todas"
        filtro_fecha = None

    # ============ APLICAR FILTROS ============
    df_filtrado = df_trx.copy()

    # Filtro ticker
    if filtro_ticker and filtro_ticker != "Todos":
        df_filtrado = df_filtrado[df_filtrado['ticker'] == filtro_ticker]

    # Filtro plataforma
    if filtro_plataforma and filtro_plataforma != "Todas":
        df_filtrado = df_filtrado[df_filtrado['plataforma'] == filtro_plataforma]

    # Filtro tipo
    if filtro_tipo_sel and filtro_tipo_sel != "Todos":
        df_filtrado = df_filtrado[df_filtrado['tipo_trx'] == filtro_tipo_sel]

    # Filtro fecha
    if mostrar_mas and filtro_fecha and len(filtro_fecha) == 2:
        fecha_inicio, fecha_fin = filtro_fecha
        df_filtrado = df_filtrado[
            (df_filtrado['fecha'].dt.date >= fecha_inicio) &
            (df_filtrado['fecha'].dt.date <= fecha_fin)
        ]

    st.write("")  # Espaciado

    # ============ TABLA DE TRANSACCIONES ============
    total_items = len(df_filtrado)
    st.markdown(f"#### Transacciones ({total_items} resultados)")

    if total_items > 0:
        # Paginación
        col_pag1, col_pag2, col_pag3 = st.columns([2, 1, 1])

        with col_pag1:
            items_per_page = st.selectbox(
                "Filas por página",
                [10, 20, 50],
                index=0,
                key=f"items_trx_{cliente_id}"
            )

        total_pages = max(1, (total_items + items_per_page - 1) // items_per_page)

        with col_pag2:
            page_number = st.number_input(
                "Página",
                min_value=1,
                max_value=total_pages,
                value=1,
                key=f"page_trx_{cliente_id}"
            )

        with col_pag3:
            st.metric("Total", total_items)

        start_idx = (page_number - 1) * items_per_page
        end_idx = min(start_idx + items_per_page, total_items)
        df_paginated = df_filtrado.iloc[start_idx:end_idx]

        # Tarjetas de transacciones (responsive para móvil)
        for idx, row in df_paginated.iterrows():
            id_trx = row.get('id_trx', f'row_{idx}')
            fecha_str = row['fecha'].strftime('%d/%m/%Y') if pd.notna(row['fecha']) else '-'
            ticker = row.get('ticker', '-')
            tipo_trx = row.get('tipo_trx', '-')
            cantidad = float(row['cantidad']) if pd.notna(row.get('cantidad')) else 0
            precio = float(row['precio_x_unit_usd']) if pd.notna(row.get('precio_x_unit_usd')) else 0
            total = float(row['costo_total_usd']) if pd.notna(row.get('costo_total_usd')) else 0
            plataforma = row.get('plataforma', '-')

            tipo_color = '#00FFA3' if tipo_trx == 'COMPRA' else '#FF5252'
            tipo_bg = 'rgba(0, 255, 163, 0.1)' if tipo_trx == 'COMPRA' else 'rgba(255, 82, 82, 0.1)'

            # Tarjeta de transacción
            st.markdown(f"""
            <div style="
                background: var(--bg-card, #1a1a2e);
                border: 1px solid #333;
                border-left: 4px solid {tipo_color};
                border-radius: 8px;
                padding: 12px;
                margin-bottom: 10px;
            ">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px;">
                    <div style="display: flex; align-items: center; gap: 10px;">
                        <span style="
                            background: {tipo_bg};
                            color: {tipo_color};
                            padding: 4px 8px;
                            border-radius: 4px;
                            font-size: 0.75rem;
                            font-weight: bold;
                        ">{tipo_trx}</span>
                        <span style="font-weight: bold; font-size: 1.1rem; color: #fff;">{ticker}</span>
                    </div>
                    <span style="color: #888; font-size: 0.8rem;">{fecha_str}</span>
                </div>
                <div style="display: flex; flex-wrap: wrap; gap: 12px; margin-bottom: 8px;">
                    <div style="min-width: 80px;">
                        <div style="color: #666; font-size: 0.7rem; text-transform: uppercase;">Cantidad</div>
                        <div style="color: #fff; font-weight: 500;">{cantidad:.4f}</div>
                    </div>
                    <div style="min-width: 80px;">
                        <div style="color: #666; font-size: 0.7rem; text-transform: uppercase;">Precio</div>
                        <div style="color: #fff; font-weight: 500;">${precio:.2f}</div>
                    </div>
                    <div style="min-width: 100px;">
                        <div style="color: #666; font-size: 0.7rem; text-transform: uppercase;">Total USD</div>
                        <div style="color: {tipo_color}; font-weight: bold; font-size: 1rem;">${total:,.2f}</div>
                    </div>
                    <div style="min-width: 70px;">
                        <div style="color: #666; font-size: 0.7rem; text-transform: uppercase;">Plataforma</div>
                        <div style="color: #888; font-size: 0.9rem;">{plataforma}</div>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)

            # Botón de eliminar (solo si puede editar)
            if puede_editar:
                if st.button(f"🗑️ Eliminar", key=f"del_{id_trx}_{cliente_id}", help="Eliminar transacción"):
                    st.session_state['keep_transacciones_tab'] = True
                    st.session_state[f'confirmar_delete_{id_trx}'] = True
                    st.rerun()

                # Modal de confirmación
                if st.session_state.get(f'confirmar_delete_{id_trx}', False):
                    with st.container():
                        st.warning(f"¿Eliminar {tipo_trx} {cantidad:.4f} {ticker} @ ${precio:.2f}?")
                        col_yes, col_no = st.columns(2)
                        with col_yes:
                            if st.button("Sí, eliminar", key=f"confirm_yes_{id_trx}", type="primary"):
                                exito, msg = portfolio_manager.actualizar_estado_transaccion(id_trx, 'INACTIVO')
                                if exito:
                                    st.success("Transacción eliminada")
                                    # Limpiar cache para forzar recarga
                                    st.cache_data.clear()
                                    if 'datos_cargados' in st.session_state:
                                        del st.session_state['datos_cargados']
                                    st.session_state['keep_transacciones_tab'] = True
                                    del st.session_state[f'confirmar_delete_{id_trx}']
                                    time.sleep(0.3)
                                    st.rerun()
                                else:
                                    st.error(msg)
                        with col_no:
                            if st.button("Cancelar", key=f"confirm_no_{id_trx}"):
                                st.session_state['keep_transacciones_tab'] = True
                                del st.session_state[f'confirmar_delete_{id_trx}']
                                st.rerun()

        st.caption(f"Mostrando {start_idx + 1}-{end_idx} de {total_items} transacciones")
    else:
        st.info("No se encontraron transacciones con los filtros aplicados.")


# --- VISTAS: LANDING, LOGIN, ONBOARDING ---

def mostrar_preview_landing():
    """
    Muestra un dashboard completo con los activos ingresados.
    Vista independiente que muestra todo el potencial de la plataforma.
    """
    preview_data = st.session_state.get('preview_data', {})
    activos = preview_data.get('activos', [])

    if not activos:
        return

    # Crear DataFrame temporal
    df_temp = pd.DataFrame(activos)
    df_temp['total_invertido'] = df_temp['cantidad'] * df_temp['precio_promedio']
    df_temp['costo_total_usd'] = df_temp['total_invertido']

    # Obtener precios actuales
    with st.spinner("Cargando tu dashboard personalizado..."):
        df_con_precios = market_data.obtener_precios(df_temp)
        # Obtener TRM
        try:
            trm = market_data.get_trm()
        except:
            trm = 4200  # Fallback

    # Calcular métricas
    df_con_precios['valor_actual'] = df_con_precios['cantidad'] * df_con_precios['precio_market']
    df_con_precios['pnl'] = df_con_precios['valor_actual'] - df_con_precios['costo_total_usd']
    df_con_precios['pnl_pct'] = (df_con_precios['pnl'] / df_con_precios['costo_total_usd'] * 100)

    # Determinar categoría por ticker
    plat_crypto = ['BINANCE', 'PHANTOM', 'WENIA']
    ticker_crypto = ['BTC-USD', 'ETH-USD', 'SOL-USD', 'USDT', 'USDC', 'BNB', 'XRP', 'ADA']

    def get_categoria(row):
        if row.get('plataforma', '').upper() in plat_crypto:
            return 'CRYPTO'
        if '-USD' in row.get('ticker', '').upper() or row.get('ticker', '').upper() in ticker_crypto:
            return 'CRYPTO'
        if row.get('tipo', '') == 'etf':
            return 'ETF'
        return 'ACCION'

    df_con_precios['categoria'] = df_con_precios.apply(get_categoria, axis=1)

    valor_total = df_con_precios['valor_actual'].sum()
    inversion_total = df_con_precios['costo_total_usd'].sum()
    pnl_total = valor_total - inversion_total
    pnl_pct_total = (pnl_total / inversion_total * 100) if inversion_total > 0 else 0
    color_pnl = "#00FFA3" if pnl_total >= 0 else "#FF5252"
    signo = "+" if pnl_total >= 0 else "-"
    valor_cop = valor_total * trm

    # Número de plataformas únicas
    num_plataformas = df_con_precios['plataforma'].nunique() if 'plataforma' in df_con_precios.columns else 1

    # ════════════════════════════════════════════════════════
    # HEADER CON LOGO Y NAVEGACIÓN
    # ════════════════════════════════════════════════════════
    col_head1, col_head2 = st.columns([4, 1])
    with col_head1:
        st.markdown("""
        <div style='padding: 0.5rem 0;'>
            <span style='font-size: 1.5rem; font-weight: 900; color: var(--primary);'>
                PortfolioHub
            </span>
            <span style='color: var(--text-muted); margin-left: 1rem; font-size: 0.9rem;'>
                Vista de Prueba
            </span>
        </div>
        """, unsafe_allow_html=True)
    with col_head2:
        if st.button("← Volver", key="preview_back_top"):
            st.session_state['mostrar_preview'] = False
            st.rerun()

    st.markdown("---")

    # ════════════════════════════════════════════════════════
    # KPIs PRINCIPALES - ESTILO DASHBOARD COMPLETO
    # ════════════════════════════════════════════════════════

    st.markdown(f"""
    <div class="cyber-card">
        <div style="display: flex; justify-content: space-between; align-items: center;">
            <span class='cyber-detail' style="margin:0;">TU PORTAFOLIO CONSOLIDADO</span>
            <span style="background: linear-gradient(135deg, #00FFA3 0%, #3B82F6 100%);
                        padding: 0.25rem 0.75rem;
                        border-radius: 1rem;
                        font-size: 0.75rem;
                        font-weight: bold;
                        color: #000;">
                DEMO
            </span>
        </div>
        <p class='cyber-big'>${valor_total:,.2f}</p>
        <p style='color: var(--text-muted); font-size: 0.9rem; margin: 0.25rem 0;'>
            ≈ ${valor_cop:,.0f} COP
        </p>
        <p class='cyber-sub' style='color: {color_pnl};'>
            {signo}${abs(pnl_total):,.2f} <span style="font-size:0.8em; opacity:0.8;">({signo}{abs(pnl_pct_total):.2f}%)</span>
        </p>
        <div style="margin-top: 15px; border-top: 1px dashed #333; padding-top: 10px; display: flex; gap: 20px; flex-wrap: wrap;">
            <div class='cyber-detail'>INV BASE<br><span style="color:#DDD; font-size:1rem;">${inversion_total:,.2f}</span></div>
            <div class='cyber-detail'>ACTIVOS<br><span style="color:#DDD; font-size:1rem;">{len(df_con_precios)}</span></div>
            <div class='cyber-detail'>PLATAFORMAS<br><span style="color:#DDD; font-size:1rem;">{num_plataformas}</span></div>
            <div class='cyber-detail'>TRM<br><span style="color:#DDD; font-size:1rem;">${trm:,.0f}</span></div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.write("")

    # ════════════════════════════════════════════════════════
    # GRÁFICO DE EVOLUCIÓN - BLOQUEADO (TEASER)
    # ════════════════════════════════════════════════════════

    st.subheader("📈 Evolución del Portfolio")

    # Crear gráfico placeholder con datos simulados
    import numpy as np
    from datetime import datetime, timedelta

    # Simular datos históricos para el teaser
    dates = pd.date_range(end=datetime.now(), periods=90, freq='D')
    base_value = inversion_total
    simulated_values = []
    current = base_value
    for i in range(90):
        change = np.random.uniform(-0.02, 0.025)  # Simular cambios diarios
        current = current * (1 + change)
        simulated_values.append(current)

    df_simulated = pd.DataFrame({
        'fecha': dates,
        'valor': simulated_values,
        'costo': [base_value] * 90
    })

    # Crear gráfico con blur overlay
    fig_teaser = go.Figure()
    fig_teaser.add_trace(go.Scatter(
        x=df_simulated['fecha'],
        y=df_simulated['valor'],
        mode='lines',
        line=dict(color='#00FFA3', width=2),
        name='Valor'
    ))
    fig_teaser.add_trace(go.Scatter(
        x=df_simulated['fecha'],
        y=df_simulated['costo'],
        mode='lines',
        line=dict(color='rgba(255,255,255,0.3)', width=1, dash='dot'),
        name='Inversión'
    ))
    fig_teaser.update_layout(
        template="plotly_dark",
        height=280,
        margin=dict(l=0, r=0, t=10, b=10),
        hovermode=False,
        showlegend=False,
        yaxis=dict(gridcolor='#1A1A1A', showticklabels=False),
        xaxis=dict(showgrid=False, showticklabels=False),
        paper_bgcolor='rgba(0,0,0,0)',
        plot_bgcolor='rgba(0,0,0,0)'
    )

    # Contenedor con blur
    st.markdown("""
    <div style='position: relative;'>
    """, unsafe_allow_html=True)

    st.plotly_chart(fig_teaser, use_container_width=True, config={'displayModeBar': False, 'staticPlot': True})

    # Overlay de bloqueo
    st.markdown("""
    <div style='
        background: linear-gradient(180deg, rgba(10,10,10,0.7) 0%, rgba(10,10,10,0.95) 100%);
        padding: 2rem;
        border-radius: 0.5rem;
        text-align: center;
        margin-top: -280px;
        position: relative;
        z-index: 10;
        backdrop-filter: blur(3px);
    '>
        <div style='font-size: 3rem; margin-bottom: 0.5rem;'>🔒</div>
        <h4 style='color: var(--text-primary); margin-bottom: 0.5rem;'>
            Gráfico Histórico Disponible con Cuenta
        </h4>
        <p style='color: var(--text-muted); font-size: 0.9rem;'>
            Visualiza la evolución de tu portfolio día a día.<br/>
            Registra tus operaciones y observa tu crecimiento.
        </p>
    </div>
    """, unsafe_allow_html=True)

    st.divider()

    # ════════════════════════════════════════════════════════
    # GRÁFICOS DE COMPOSICIÓN
    # ════════════════════════════════════════════════════════

    st.subheader("📊 Composición del Portfolio")

    if len(df_con_precios) > 0:
        tab_activos, tab_tipo, tab_sector, tab_plat = st.tabs(["Por Activo", "Por Categoría", "Por Sector", "Por Plataforma"])

        with tab_activos:
            fig_activos = px.pie(df_con_precios, values='valor_actual', names='ticker', hole=0.5,
                                 color_discrete_sequence=px.colors.qualitative.Set3)
            fig_activos.update_traces(marker=dict(line=dict(color='#030303', width=2)), textposition='inside', textinfo='percent')
            fig_activos.update_layout(template="plotly_dark", height=350,
                                      margin=dict(t=10, b=10, l=0, r=0),
                                      paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig_activos, use_container_width=True)

        with tab_tipo:
            color_map = {'CRYPTO': '#00FFA3', 'ACCION': '#4169E1', 'ETF': '#FFD700'}
            fig_tipo = px.pie(df_con_precios, values='valor_actual', names='categoria', hole=0.5,
                              color='categoria', color_discrete_map=color_map)
            fig_tipo.update_traces(textinfo='percent+label', marker=dict(line=dict(color='#030303', width=2)))
            fig_tipo.update_layout(template="plotly_dark", height=350,
                                   margin=dict(t=10, b=10, l=0, r=0),
                                   paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig_tipo, use_container_width=True)

        with tab_sector:
            # Preparar DataFrame para sectores
            df_para_sectores = df_con_precios[['ticker', 'valor_actual']].copy()
            df_para_sectores.columns = ['ticker', 'valor_usd']
            df_sectores = obtener_sectores_portafolio(df_para_sectores)
            if not df_sectores.empty:
                data_sector = df_sectores.groupby('sector_es')['valor_usd'].sum().reset_index()
                data_sector = data_sector.sort_values('valor_usd', ascending=False)

                sector_colors = {
                    'Tecnología': '#00D4FF',
                    'Finanzas': '#4169E1',
                    'Salud': '#00FFA3',
                    'Consumo Cíclico': '#FFD700',
                    'Consumo Básico': '#FF8C00',
                    'Comunicaciones': '#9370DB',
                    'Industrial': '#708090',
                    'Energía': '#FF4500',
                    'Materiales': '#8B4513',
                    'Inmobiliario': '#2E8B57',
                    'Servicios Públicos': '#4682B4',
                    'Criptomonedas': '#F7931A',
                    'ETF': '#6B8E23',
                    'Otros': '#808080',
                }

                fig_sector = px.pie(
                    data_sector,
                    values='valor_usd',
                    names='sector_es',
                    hole=0.5,
                    color='sector_es',
                    color_discrete_map=sector_colors
                )
                fig_sector.update_traces(
                    textinfo='percent+label',
                    marker=dict(line=dict(color='#030303', width=2))
                )
                fig_sector.update_layout(
                    template="plotly_dark", height=350,
                    margin=dict(t=10, b=10, l=0, r=0),
                    paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)'
                )
                st.plotly_chart(fig_sector, use_container_width=True)
            else:
                st.info("Cargando información de sectores...")

        with tab_plat:
            if 'plataforma' in df_con_precios.columns:
                data_plat = df_con_precios.groupby('plataforma')['valor_actual'].sum().reset_index()
                fig_plat = px.pie(data_plat, values='valor_actual', names='plataforma', hole=0.5,
                                  color_discrete_sequence=px.colors.qualitative.Pastel)
                fig_plat.update_traces(marker=dict(line=dict(color='#030303', width=2)), textinfo='percent+label')
                fig_plat.update_layout(template="plotly_dark", height=350,
                                       margin=dict(t=10, b=10, l=0, r=0),
                                       paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)')
                st.plotly_chart(fig_plat, use_container_width=True)

    st.divider()

    # ════════════════════════════════════════════════════════
    # TABLA DE DETALLE CON PAGINACIÓN
    # ════════════════════════════════════════════════════════

    st.subheader("📋 Detalle de Activos")

    df_display = df_con_precios[[
        'ticker', 'plataforma', 'categoria', 'cantidad', 'precio_promedio',
        'precio_market', 'valor_actual', 'pnl', 'pnl_pct'
    ]].copy()

    df_display.columns = ['Ticker', 'Plataforma', 'Tipo', 'Cantidad', 'Costo Prom', 'Precio', 'Valor USD', 'PnL $', 'PnL %']

    # Controles de paginación
    total_items = len(df_display)

    if total_items > 10:
        col_pag1, col_pag2, col_pag3 = st.columns([2, 1, 1])

        with col_pag1:
            items_per_page = st.selectbox(
                "Filas por página",
                [10, 20, 50],
                index=0,
                key="items_per_page_preview"
            )

        total_pages = max(1, (total_items + items_per_page - 1) // items_per_page)

        with col_pag2:
            page_number = st.number_input(
                "Página",
                min_value=1,
                max_value=total_pages,
                value=1,
                key="page_number_preview"
            )

        with col_pag3:
            st.metric("Total Activos", total_items)

        start_idx = (page_number - 1) * items_per_page
        end_idx = min(start_idx + items_per_page, total_items)
        df_paginated = df_display.iloc[start_idx:end_idx]
    else:
        df_paginated = df_display
        start_idx = 0
        end_idx = total_items

    # Estilo para PnL
    def estilo_pnl(val):
        if isinstance(val, (int, float)):
            color = '#00FFA3' if val >= 0 else '#FF5252'
            return f'color: {color}; font-weight: bold;'
        return ''

    st.dataframe(
        df_paginated.style.format({
            'Cantidad': '{:.4f}',
            'Costo Prom': '${:.2f}',
            'Precio': '${:.2f}',
            'Valor USD': '${:,.2f}',
            'PnL $': '${:+,.2f}',
            'PnL %': '{:+.2f}%'
        }).map(estilo_pnl, subset=['PnL $', 'PnL %']),
        hide_index=True,
        use_container_width=True,
        column_config={
            "Ticker": st.column_config.TextColumn("Activo", width="small"),
            "Tipo": st.column_config.TextColumn("Tipo", width="small"),
        }
    )

    if total_items > 10:
        st.caption(f"Mostrando {start_idx + 1}-{end_idx} de {total_items} activos")

    st.divider()

    # ════════════════════════════════════════════════════════
    # FUNCIONES ADICIONALES (TEASER)
    # ════════════════════════════════════════════════════════

    st.subheader("🎯 Más Funciones con tu Cuenta")

    col_f1, col_f2, col_f3 = st.columns(3)

    with col_f1:
        st.markdown("""
        <div style='background: var(--bg-card);
                    padding: 1.5rem;
                    border-radius: 0.75rem;
                    text-align: center;
                    height: 180px;
                    border: 1px solid #222;'>
            <div style='font-size: 2.5rem; margin-bottom: 0.75rem;'>📊</div>
            <h4 style='color: var(--text-primary); margin-bottom: 0.5rem; font-size: 1rem;'>
                Registrar Operaciones
            </h4>
            <p style='color: var(--text-muted); font-size: 0.8rem;'>
                Compras, ventas, dividendos. Todo en un solo lugar.
            </p>
        </div>
        """, unsafe_allow_html=True)

    with col_f2:
        st.markdown("""
        <div style='background: var(--bg-card);
                    padding: 1.5rem;
                    border-radius: 0.75rem;
                    text-align: center;
                    height: 180px;
                    border: 1px solid #222;'>
            <div style='font-size: 2.5rem; margin-bottom: 0.75rem;'>📈</div>
            <h4 style='color: var(--text-primary); margin-bottom: 0.5rem; font-size: 1rem;'>
                Historial Completo
            </h4>
            <p style='color: var(--text-muted); font-size: 0.8rem;'>
                Ve cómo ha crecido tu inversión con el tiempo.
            </p>
        </div>
        """, unsafe_allow_html=True)

    with col_f3:
        st.markdown("""
        <div style='background: var(--bg-card);
                    padding: 1.5rem;
                    border-radius: 0.75rem;
                    text-align: center;
                    height: 180px;
                    border: 1px solid #222;'>
            <div style='font-size: 2.5rem; margin-bottom: 0.75rem;'>🏦</div>
            <h4 style='color: var(--text-primary); margin-bottom: 0.5rem; font-size: 1rem;'>
                Multi-Plataforma
            </h4>
            <p style='color: var(--text-muted); font-size: 0.8rem;'>
                Consolida HAPI, IBKR, Binance y más.
            </p>
        </div>
        """, unsafe_allow_html=True)

    st.write("")

    # ════════════════════════════════════════════════════════
    # CTA PRINCIPAL - CREAR CUENTA (PROMINENTE)
    # ════════════════════════════════════════════════════════

    st.markdown("""
    <div style='background: linear-gradient(135deg, rgba(0,255,163,0.15) 0%, rgba(59,130,246,0.15) 100%);
                padding: 2.5rem;
                border-radius: 1rem;
                border: 2px solid var(--primary);
                text-align: center;
                margin: 1.5rem 0;'>
        <h2 style='color: var(--text-primary); margin-bottom: 0.75rem;'>
            ¿Listo para tomar el control de tus inversiones?
        </h2>
        <p style='color: var(--text-secondary); margin-bottom: 0.5rem; font-size: 1.1rem;'>
            Crea tu cuenta gratuita y guarda este portfolio.
        </p>
        <p style='color: var(--text-muted); font-size: 0.9rem;'>
            ✓ Sin tarjeta de crédito &nbsp;&nbsp; ✓ Datos seguros &nbsp;&nbsp; ✓ Gratis para siempre
        </p>
    </div>
    """, unsafe_allow_html=True)

    col_cta1, col_cta2, col_cta3 = st.columns([1, 2, 1])

    with col_cta2:
        if st.button(
            "🚀 Crear Cuenta Gratis y Guardar Portfolio",
            type="primary",
            use_container_width=True,
            key="preview_register"
        ):
            # Marcar para transferir datos después del registro
            st.session_state['transferir_preview'] = True
            st.session_state.view_mode = 'onboarding_ind'
            st.session_state.onboarding_method = 'snapshot'
            st.rerun()

    st.markdown("<br/>", unsafe_allow_html=True)

    col_btn1, col_btn2 = st.columns(2)

    with col_btn1:
        if st.button(
            "✏️ Modificar Activos",
            use_container_width=True,
            key="preview_edit"
        ):
            st.session_state['preview_activos_temp'] = activos.copy()
            st.session_state['mostrar_preview'] = False
            st.rerun()

    with col_btn2:
        if st.button(
            "🗑️ Empezar de Nuevo",
            use_container_width=True,
            key="preview_clear"
        ):
            st.session_state['preview_activos_temp'] = []
            st.session_state['preview_data'] = {}
            st.session_state['mostrar_preview'] = False
            st.rerun()

    st.markdown("---")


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

        # ════════════════════════════════════════════════════════
        # NUEVA SECCIÓN: Formulario de Preview (Prueba sin registrarte)
        # ════════════════════════════════════════════════════════

        # Mostrar preview/dashboard si existe
        if st.session_state.get('mostrar_preview', False):
            mostrar_preview_landing()
        else:
            # ════════════════════════════════════════════════════════
            # FORMULARIO DE PRUEBA CON LISTA DE ACTIVOS
            # ════════════════════════════════════════════════════════
            st.markdown("""
            <div style='background: linear-gradient(135deg, rgba(0,255,163,0.05) 0%, rgba(59,130,246,0.05) 100%);
                        padding: 2rem;
                        border-radius: 1rem;
                        border: 1px solid var(--primary);
                        margin-bottom: 1.5rem;'>
                <h3 style='color: var(--primary); margin-top: 0; text-align: center;'>
                    🚀 Prueba Sin Registrarte
                </h3>
                <p style='color: var(--text-secondary); text-align: center; margin-bottom: 0;'>
                    Agrega tus activos y ve cómo se vería tu dashboard
                </p>
            </div>
            """, unsafe_allow_html=True)

            # Inicializar lista de activos en session_state
            if 'preview_activos_temp' not in st.session_state:
                st.session_state['preview_activos_temp'] = []

            # Selector de plataforma (fuera del form)
            plataforma_prev = st.selectbox(
                "Plataforma",
                ["HAPI", "IBKR", "BINANCE", "PHANTOM", "TRII", "WENIA"],
                key="prev_plat_landing"
            )

            # Formulario para agregar activo
            with st.form("form_agregar_activo_landing", clear_on_submit=True):
                col_f1, col_f2 = st.columns(2)

                with col_f1:
                    ticker_prev = st.text_input(
                        "Ticker",
                        placeholder="AAPL, TSLA, BTC, ETH, SOL...",
                        help="Para criptos no necesitas agregar -USD",
                        key="prev_tick_landing"
                    )
                    cantidad_prev = st.number_input(
                        "Cantidad",
                        min_value=0.0001,
                        value=1.0,
                        step=1.0,
                        format="%.4f",
                        key="prev_qty_landing"
                    )

                with col_f2:
                    precio_prev = st.number_input(
                        "Precio Promedio (USD)",
                        min_value=0.01,
                        value=100.0,
                        step=1.0,
                        format="%.2f",
                        help="Tu precio de compra promedio",
                        key="prev_price_landing"
                    )
                    total_calc = cantidad_prev * precio_prev
                    st.metric("Total", f"${total_calc:,.2f}")

                agregar_btn = st.form_submit_button(
                    "➕ Validar y Agregar",
                    use_container_width=True
                )

                if agregar_btn:
                    if ticker_prev and cantidad_prev > 0 and precio_prev > 0:
                        # Validar el ticker antes de agregar
                        with st.spinner(f"Validando {ticker_prev}..."):
                            resultado = validar_y_normalizar_ticker(ticker_prev)

                        if resultado['valid']:
                            # Ticker válido - agregar con el ticker normalizado
                            st.session_state['preview_activos_temp'].append({
                                'ticker': resultado['ticker'],  # Usar ticker normalizado (ej: BTC → BTC-USD)
                                'cantidad': cantidad_prev,
                                'precio_promedio': precio_prev,
                                'plataforma': plataforma_prev,
                                'precio_actual': resultado.get('price', 0),
                                'tipo': resultado.get('type', 'stock')
                            })
                            st.rerun()
                        else:
                            # Ticker inválido - mostrar error
                            st.error(f"❌ {resultado.get('error', 'Ticker no válido')}")
                    else:
                        st.warning("⚠️ Completa todos los campos")

            # Mostrar lista de activos agregados
            activos_temp = st.session_state.get('preview_activos_temp', [])

            if activos_temp:
                st.markdown("### 📋 Tus Activos")

                df_temp = pd.DataFrame(activos_temp)
                df_temp['total'] = df_temp['cantidad'] * df_temp['precio_promedio']

                # Mostrar tabla
                st.dataframe(
                    df_temp[['ticker', 'plataforma', 'cantidad', 'precio_promedio', 'total']].style.format({
                        'cantidad': '{:.4f}',
                        'precio_promedio': '${:.2f}',
                        'total': '${:.2f}'
                    }),
                    hide_index=True,
                    use_container_width=True
                )

                # Resumen
                total_general = df_temp['total'].sum()
                st.info(f"💰 **Total invertido:** ${total_general:,.2f} en {len(activos_temp)} activos")

                # Botones
                col_btn1, col_btn2 = st.columns(2)

                with col_btn1:
                    if st.button("🗑️ Limpiar Lista", use_container_width=True, key="limpiar_preview"):
                        st.session_state['preview_activos_temp'] = []
                        st.rerun()

                with col_btn2:
                    if st.button("👀 Ver Mi Dashboard", type="primary", use_container_width=True, key="ver_dashboard_preview"):
                        # Guardar activos para el preview
                        st.session_state['preview_data'] = {
                            'activos': activos_temp.copy(),
                            'timestamp': time.time()
                        }
                        st.session_state['mostrar_preview'] = True
                        st.rerun()

            else:
                st.markdown("""
                <p style='text-align: center; color: var(--text-muted); padding: 1rem;'>
                    👆 Agrega activos usando el formulario de arriba
                </p>
                """, unsafe_allow_html=True)

            st.markdown("<div style='height: 1rem;'></div>", unsafe_allow_html=True)

            # CTA secundario
            st.markdown("""
            <p style='text-align: center; color: var(--text-muted); font-size: 0.85rem;'>
                ¿Ya tienes cuenta?
            </p>
            """, unsafe_allow_html=True)

        # CTA Login
        if st.button("🔐 Iniciar Sesión",
                     use_container_width=True,
                     key="cta_login_landing"):
            st.session_state.view_mode = 'login'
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
    """
    Onboarding para usuarios individuales con soporte para modo snapshot.
    """
    # Determinar método de carga
    method = st.session_state.get('onboarding_method')

    if not method and st.session_state.get('authenticated', False):
        # Usuario ya autenticado pero sin método → mostrar selector
        mostrar_selector_metodo_onboarding()
    elif method == 'snapshot':
        onboarding_snapshot_flow()
    else:
        # Flujo original (completo)
        onboarding_completo_flow()


def mostrar_selector_metodo_onboarding():
    """
    Pantalla para elegir método DESPUÉS del registro básico.
    """
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("## 🎯 ¿Cómo Quieres Empezar?")

        st.markdown("<br/>", unsafe_allow_html=True)

        # Opción 1: Snapshot (Destacada)
        st.markdown("""
        <div style='background: linear-gradient(135deg, rgba(0,255,163,0.1) 0%, rgba(59,130,246,0.1) 100%);
                    border: 2px solid var(--primary);
                    border-radius: 1rem;
                    padding: 2rem;
                    margin-bottom: 1.5rem;'>
            <div style='display: flex; align-items: center; gap: 1rem; margin-bottom: 1rem;'>
                <span style='font-size: 3rem;'>⚡</span>
                <div>
                    <h3 style='margin: 0; color: var(--primary);'>
                        Inicio Rápido
                    </h3>
                    <p style='margin: 0; color: var(--text-secondary); font-size: 0.9rem;'>
                        Recomendado · Dashboard en 2 minutos
                    </p>
                </div>
            </div>

            <ul style='list-style: none; padding: 0; margin: 0; color: var(--text-secondary);'>
                <li style='margin: 0.5rem 0;'>✅ Ingresa cuánto tienes HOY en cada activo</li>
                <li style='margin: 0.5rem 0;'>✅ No necesitas historial de transacciones</li>
                <li style='margin: 0.5rem 0;'>⚠️ Gráfico histórico empieza desde hoy</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

        if st.button(
            "⚡ Comenzar con Inicio Rápido",
            type="primary",
            use_container_width=True,
            key="select_snapshot_onb"
        ):
            st.session_state.onboarding_method = 'snapshot'
            st.session_state.onboarding_step = 2  # Saltar a selección de plataforma
            st.rerun()

        st.markdown("<br/>", unsafe_allow_html=True)

        # Opción 2: Completo
        st.markdown("""
        <div style='background: var(--bg-card);
                    border: 1px solid #333;
                    border-radius: 1rem;
                    padding: 2rem;'>
            <div style='display: flex; align-items: center; gap: 1rem; margin-bottom: 1rem;'>
                <span style='font-size: 3rem;'>📊</span>
                <div>
                    <h3 style='margin: 0; color: var(--text-primary);'>
                        Análisis Completo
                    </h3>
                    <p style='margin: 0; color: var(--text-secondary); font-size: 0.9rem;'>
                        Para usuarios organizados
                    </p>
                </div>
            </div>

            <ul style='list-style: none; padding: 0; margin: 0; color: var(--text-secondary);'>
                <li style='margin: 0.5rem 0;'>✅ Carga transacciones con fechas</li>
                <li style='margin: 0.5rem 0;'>✅ Gráfico histórico completo</li>
                <li style='margin: 0.5rem 0;'>✅ Análisis fiscal FIFO detallado</li>
            </ul>
        </div>
        """, unsafe_allow_html=True)

        if st.button(
            "Análisis Completo →",
            use_container_width=True,
            key="select_completo_onb"
        ):
            st.session_state.onboarding_method = 'completo'
            st.session_state.onboarding_step = 3  # Ir directo al dashboard
            st.rerun()


def onboarding_completo_flow():
    """
    Flujo original de onboarding (sin snapshot).
    """
    step = st.session_state.get('onboarding_step', 1)
    progress = step / 3
    st.progress(progress)

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        if step == 1:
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
        elif step == 2:
            # Mostrar selector de método
            mostrar_selector_metodo_onboarding()
        elif step == 3:
            st.success("¡Cuenta creada!")
            if st.button("Ir a mi Dashboard →", type="primary", use_container_width=True):
                st.session_state.view_mode = 'dashboard_active'
                st.rerun()


def onboarding_snapshot_flow():
    """
    Flujo completo de onboarding para modo snapshot.

    Steps:
    1. Registro básico (si no está autenticado)
    2. Selección de plataforma
    3. Formulario de activos
    4. Celebración
    """
    step = st.session_state.get('onboarding_step', 1)

    # Progress bar
    total_steps = 4
    progress = step / total_steps
    st.progress(progress)

    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:

        # ════════════════════════════════════════════════════════
        # STEP 1: Registro (si no está autenticado)
        # ════════════════════════════════════════════════════════

        if step == 1 and not st.session_state.get('authenticated', False):
            st.markdown("## 👋 Crear Cuenta")

            # Check si hay preview para transferir
            tiene_preview = st.session_state.get('transferir_preview', False)

            if tiene_preview:
                st.success("""
                ✨ **Detectamos tu preview**

                Vamos a guardar esos datos en tu cuenta.
                """)

            with st.form("registro_snapshot", clear_on_submit=False):
                nombre = st.text_input("Nombre completo")
                email = st.text_input("Email")
                password = st.text_input("Contraseña", type="password")

                registrar = st.form_submit_button(
                    "Crear Cuenta →",
                    type="primary",
                    use_container_width=True
                )

                if registrar:
                    if nombre and email and password:
                        ok, msg = registrar_usuario_backend(
                            email,
                            password,
                            nombre,
                            'INDIVIDUAL'
                        )

                        if ok:
                            # Actualizar metodo_carga
                            cliente_id = st.session_state.user_info['id_cliente']
                            portfolio_manager.actualizar_metodo_carga(cliente_id, 'snapshot')

                            # Si hay preview, guardarlo
                            if tiene_preview:
                                preview_data = st.session_state.get('preview_data', {})
                                activos_preview = preview_data.get('activos', [])

                                if activos_preview:
                                    plataforma = activos_preview[0].get('plataforma', 'HAPI')

                                    exito, msg_save, _ = portfolio_manager.guardar_snapshot_como_transacciones(
                                        cliente_id,
                                        plataforma,
                                        activos_preview
                                    )

                                    if exito:
                                        st.success("✅ Datos del preview guardados!")
                                        # Limpiar preview
                                        if 'preview_data' in st.session_state:
                                            del st.session_state['preview_data']
                                        if 'transferir_preview' in st.session_state:
                                            del st.session_state['transferir_preview']
                                        time.sleep(1)

                            st.session_state.onboarding_step = 2
                            st.rerun()
                        else:
                            st.error(msg)
                    else:
                        st.warning("Completa todos los campos")

        # ════════════════════════════════════════════════════════
        # STEP 2: Seleccionar Plataforma
        # ════════════════════════════════════════════════════════

        elif step == 2:
            st.markdown("## 📱 Plataforma a Agregar")

            st.info("""
            💡 **Tip:** Empieza con la plataforma donde tengas más inversión.
            Podrás agregar más después.
            """)

            plataformas = ["HAPI", "IBKR", "BINANCE", "PHANTOM", "WENIA", "TRII"]

            # Grid de botones
            cols = st.columns(3)

            iconos = {
                'HAPI': '📱',
                'IBKR': '🏦',
                'BINANCE': '🪙',
                'PHANTOM': '👻',
                'WENIA': '💳',
                'TRII': '🔷'
            }

            for idx, plat in enumerate(plataformas):
                col = cols[idx % 3]
                icono = iconos.get(plat, '📊')

                with col:
                    if st.button(
                        f"{icono} {plat}",
                        use_container_width=True,
                        key=f"plat_btn_{plat}"
                    ):
                        st.session_state['plataforma_actual'] = plat
                        st.session_state.onboarding_step = 3
                        st.rerun()

        # ════════════════════════════════════════════════════════
        # STEP 3: Formulario de Activos
        # ════════════════════════════════════════════════════════

        elif step == 3:
            plataforma = st.session_state.get('plataforma_actual', 'HAPI')

            st.markdown(f"## 💼 Activos en {plataforma}")

            # Inicializar lista temporal
            key_activos = f'activos_temp_{plataforma}'
            if key_activos not in st.session_state:
                st.session_state[key_activos] = []

            # Formulario para agregar activo
            st.markdown("### ➕ Agregar Activo")

            with st.form(f"form_activo_{plataforma}", clear_on_submit=True):
                col_f1, col_f2 = st.columns(2)

                with col_f1:
                    ticker_in = st.text_input(
                        "Ticker",
                        placeholder="AAPL, BTC, SOL...",
                        help="Símbolo del activo. Las criptos se detectan automáticamente (ej: BTC, ETH, SOL)"
                    )

                    cantidad_in = st.number_input(
                        "Cantidad",
                        min_value=0.0001,
                        value=1.0,
                        step=1.0,
                        format="%.4f",
                        help="¿Cuántas unidades tienes?"
                    )

                with col_f2:
                    precio_in = st.number_input(
                        "Precio Promedio de Compra (USD)",
                        min_value=0.01,
                        value=100.0,
                        step=1.0,
                        format="%.2f",
                        help="Precio promedio al que compraste"
                    )

                    # Mostrar total calculado
                    total_calc = cantidad_in * precio_in
                    st.metric(
                        "Total Invertido",
                        f"${total_calc:,.2f}"
                    )

                agregar = st.form_submit_button(
                    "➕ Agregar a la Lista",
                    use_container_width=True
                )

                if agregar:
                    if ticker_in and cantidad_in > 0 and precio_in > 0:
                        # Guardar datos temporalmente para validar después del form
                        st.session_state['_validar_ticker_temp'] = {
                            'ticker': ticker_in,
                            'cantidad': cantidad_in,
                            'precio_promedio': precio_in,
                            'key_activos': key_activos
                        }
                        st.rerun()
                    else:
                        st.error("⚠️ Completa todos los campos correctamente")

            # Validar ticker fuera del form (permite usar spinner)
            if '_validar_ticker_temp' in st.session_state:
                datos_temp = st.session_state.pop('_validar_ticker_temp')
                ticker_temp = datos_temp['ticker']

                with st.spinner(f"Validando {ticker_temp}..."):
                    resultado = validar_y_normalizar_ticker(ticker_temp)

                if resultado['valid']:
                    st.session_state[datos_temp['key_activos']].append({
                        'ticker': resultado['ticker'],  # Ticker normalizado
                        'cantidad': datos_temp['cantidad'],
                        'precio_promedio': datos_temp['precio_promedio'],
                        'precio_actual': resultado.get('price', 0),
                        'tipo': resultado.get('type', 'stock')
                    })
                    st.success(f"✅ {resultado['ticker']} agregado")
                    time.sleep(0.5)
                    st.rerun()
                else:
                    st.error(f"❌ {resultado.get('error', 'Ticker no válido')}")

            # Mostrar lista de activos agregados
            activos = st.session_state[key_activos]

            if activos:
                st.markdown("---")
                st.markdown("### 📋 Activos a Guardar")

                df_activos = pd.DataFrame(activos)
                df_activos['total'] = df_activos['cantidad'] * df_activos['precio_promedio']

                # Tabla editable
                df_edited = st.data_editor(
                    df_activos,
                    hide_index=True,
                    use_container_width=True,
                    num_rows="dynamic",
                    column_config={
                        "ticker": "Ticker",
                        "cantidad": st.column_config.NumberColumn("Cantidad", format="%.4f"),
                        "precio_promedio": st.column_config.NumberColumn("Precio Prom", format="$%.2f"),
                        "total": st.column_config.NumberColumn("Total", format="$%.2f")
                    },
                    disabled=["total"]
                )

                # Actualizar session_state con cambios
                if 'total' in df_edited.columns:
                    st.session_state[key_activos] = df_edited.drop('total', axis=1).to_dict('records')

                # Resumen
                total_general = df_activos['total'].sum()
                st.info(f"💰 **Total a invertir:** ${total_general:,.2f} en {len(activos)} activos")

                # Botones
                col_b1, col_b2 = st.columns(2)

                with col_b1:
                    if st.button("← Cambiar Plataforma"):
                        st.session_state.onboarding_step = 2
                        st.rerun()

                with col_b2:
                    if st.button(
                        f"💾 Guardar {len(activos)} Activos",
                        type="primary",
                        use_container_width=True
                    ):
                        # Guardar en Google Sheets
                        cliente_id = st.session_state.user_info['id_cliente']

                        with st.spinner(f"Guardando activos de {plataforma}..."):
                            exito, msg, num = portfolio_manager.guardar_snapshot_como_transacciones(
                                cliente_id,
                                plataforma,
                                activos
                            )

                        if exito:
                            st.success(f"✅ {num} transacciones guardadas!")

                            # Limpiar temporal
                            del st.session_state[key_activos]

                            # Limpiar caché para forzar recarga
                            _cargar_datos_cliente_cached.clear()

                            st.session_state.onboarding_step = 4
                            time.sleep(1)
                            st.rerun()
                        else:
                            st.error(f"❌ Error: {msg}")
            else:
                st.info("👆 Agrega al menos un activo para continuar")

        # ════════════════════════════════════════════════════════
        # STEP 4: Celebración y Próximos Pasos
        # ════════════════════════════════════════════════════════

        elif step == 4:
            st.balloons()

            st.markdown("""
            <div style='text-align: center; padding: 3rem 0;'>
                <div style='font-size: 5rem; margin-bottom: 1rem;'>🎉</div>
                <h2 style='color: var(--primary); font-weight: 900; font-size: 2.5rem;'>
                    ¡Portfolio Creado!
                </h2>
                <p style='color: var(--text-secondary); font-size: 1.2rem;'>
                    Ya puedes ver tu dashboard consolidado
                </p>
            </div>
            """, unsafe_allow_html=True)

            col_cta1, col_cta2 = st.columns(2)

            with col_cta1:
                if st.button(
                    "📊 Ver Mi Dashboard",
                    type="primary",
                    use_container_width=True
                ):
                    st.session_state.view_mode = 'dashboard_active'
                    if 'onboarding_step' in st.session_state:
                        del st.session_state['onboarding_step']
                    if 'onboarding_method' in st.session_state:
                        del st.session_state['onboarding_method']
                    st.rerun()

            with col_cta2:
                if st.button(
                    "➕ Agregar Otra Plataforma",
                    use_container_width=True
                ):
                    st.session_state.onboarding_step = 2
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

def render_formulario_snapshot_admin(id_cliente, nombre_cliente):
    """
    Formulario simplificado para que asesores carguen snapshots de clientes.
    """
    st.markdown(f"""
    <div style='background: var(--bg-card);
                padding: 1rem;
                border-radius: 0.5rem;
                margin-bottom: 1.5rem;
                border-left: 3px solid var(--primary);'>
        <strong style='color: var(--primary);'>Cliente:</strong> {nombre_cliente}
    </div>
    """, unsafe_allow_html=True)

    # Selector de plataforma
    plataforma_admin = st.selectbox(
        "Plataforma",
        ["HAPI", "IBKR", "BINANCE", "PHANTOM", "WENIA", "TRII"],
        key=f"plat_adm_{id_cliente}"
    )

    # Lista temporal de activos
    key_lista = f'lista_admin_{id_cliente}_{plataforma_admin}'
    if key_lista not in st.session_state:
        st.session_state[key_lista] = []

    # Formulario de ingreso
    with st.form(f"form_adm_{id_cliente}_{plataforma_admin}", clear_on_submit=True):
        st.markdown("#### Agregar Activo")

        col1, col2, col3 = st.columns(3)

        with col1:
            t_adm = st.text_input("Ticker", placeholder="AAPL, BTC...", key=f"t_adm_{id_cliente}",
                                  help="Las criptos se detectan automáticamente")

        with col2:
            q_adm = st.number_input(
                "Cantidad",
                min_value=0.0001,
                value=1.0,
                step=1.0,
                format="%.4f",
                key=f"q_adm_{id_cliente}"
            )

        with col3:
            p_adm = st.number_input(
                "Precio Promedio (USD)",
                min_value=0.01,
                value=100.0,
                step=1.0,
                format="%.2f",
                key=f"p_adm_{id_cliente}"
            )

        agregar_adm = st.form_submit_button(
            "➕ Agregar a la Lista",
            use_container_width=True
        )

        if agregar_adm:
            if t_adm and q_adm > 0 and p_adm > 0:
                # Guardar datos temporalmente para validar después del form
                st.session_state['_validar_ticker_admin_temp'] = {
                    'ticker': t_adm,
                    'cantidad': q_adm,
                    'precio_promedio': p_adm,
                    'key_lista': key_lista
                }
                st.rerun()
            else:
                st.error("⚠️ Completa todos los campos")

    # Validar ticker fuera del form (permite usar spinner)
    if '_validar_ticker_admin_temp' in st.session_state:
        datos_temp = st.session_state.pop('_validar_ticker_admin_temp')
        ticker_temp = datos_temp['ticker']

        with st.spinner(f"Validando {ticker_temp}..."):
            resultado = validar_y_normalizar_ticker(ticker_temp)

        if resultado['valid']:
            st.session_state[datos_temp['key_lista']].append({
                'ticker': resultado['ticker'],  # Ticker normalizado
                'cantidad': datos_temp['cantidad'],
                'precio_promedio': datos_temp['precio_promedio'],
                'precio_actual': resultado.get('price', 0),
                'tipo': resultado.get('type', 'stock')
            })
            st.success(f"✅ {resultado['ticker']} agregado")
            time.sleep(0.5)
            st.rerun()
        else:
            st.error(f"❌ {resultado.get('error', 'Ticker no válido')}")

    # Mostrar lista
    lista_activos = st.session_state[key_lista]

    if lista_activos:
        st.markdown("#### 📋 Activos a Guardar")

        df_adm = pd.DataFrame(lista_activos)
        df_adm['total'] = df_adm['cantidad'] * df_adm['precio_promedio']

        st.dataframe(
            df_adm.style.format({
                'cantidad': '{:.4f}',
                'precio_promedio': '${:.2f}',
                'total': '${:.2f}'
            }),
            hide_index=True,
            use_container_width=True
        )

        # Resumen
        total_general = df_adm['total'].sum()
        st.info(f"💰 **Total:** ${total_general:,.2f} en {len(lista_activos)} activos")

        col_adm1, col_adm2 = st.columns(2)

        with col_adm1:
            if st.button(
                "🗑️ Limpiar Lista",
                key=f"clear_adm_{id_cliente}"
            ):
                st.session_state[key_lista] = []
                st.rerun()

        with col_adm2:
            if st.button(
                f"💾 Guardar {len(lista_activos)} Activos",
                type="primary",
                use_container_width=True,
                key=f"save_adm_{id_cliente}"
            ):
                with st.spinner("Guardando..."):
                    exito, msg, num = portfolio_manager.guardar_snapshot_como_transacciones(
                        id_cliente,
                        plataforma_admin,
                        lista_activos
                    )

                if exito:
                    st.success(f"✅ {num} activos guardados para {nombre_cliente}")

                    # Actualizar método del cliente
                    portfolio_manager.actualizar_metodo_carga(id_cliente, 'snapshot')

                    # Limpiar lista
                    st.session_state[key_lista] = []

                    # Invalidar caché global
                    portfolio_manager.compute_global_portfolio_cached.clear()

                    time.sleep(1)
                    st.rerun()
                else:
                    st.error(f"❌ {msg}")
    else:
        st.info("👆 Agrega activos al formulario de arriba para cargarlos")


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
        st.markdown("### 📤 Gestión de Datos")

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

            # SUBTABS: Cargar Operaciones / Ver Transacciones
            subtab_carga, subtab_transacciones = st.tabs(["📤 Cargar Operaciones", "📋 Ver Transacciones"])

            # JavaScript para mantener el subtab de transacciones activo después de eliminar
            if st.session_state.get('keep_transacciones_tab', False):
                st.components.v1.html("""
                    <script>
                        setTimeout(function() {
                            // Buscar todos los tabs en el documento
                            const allTabs = window.parent.document.querySelectorAll('[data-baseweb="tab"]');
                            // El subtab de transacciones suele ser el último de los subtabs visibles
                            for (let i = allTabs.length - 1; i >= 0; i--) {
                                if (allTabs[i].textContent.includes('Ver Transacciones')) {
                                    allTabs[i].click();
                                    break;
                                }
                            }
                        }, 100);
                    </script>
                """, height=0)
                st.session_state['keep_transacciones_tab'] = False

            with subtab_carga:
                # Radio de método de carga
                metodo_carga_admin = st.radio(
                    "Método de carga",
                    ["📸 Inicio Rápido (Snapshot)", "➕ Operación Individual"],
                    horizontal=True,
                    key="metodo_admin_radio"
                )

                st.markdown("<br/>", unsafe_allow_html=True)

                if metodo_carga_admin == "📸 Inicio Rápido (Snapshot)":
                    # FORMULARIO SNAPSHOT PARA ADMIN
                    render_formulario_snapshot_admin(id_cliente_dest, cliente_selec)

                else:
                    # OPERACIÓN INDIVIDUAL (flujo existente)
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

            with subtab_transacciones:
                render_tab_transacciones(
                    cliente_id=id_cliente_dest,
                    nombre_cliente=cliente_selec,
                    es_admin=True,
                    puede_editar=True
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
    # ============ JAVASCRIPT PARA TABS - EJECUTAR PRIMERO ============
    # Script robusto con polling para cambiar al tab correcto
    if st.session_state.get('keep_transacciones_tab', False):
        st.components.v1.html("""
            <script>
                (function() {
                    let attempts = 0;
                    const maxAttempts = 50;
                    const targetTabIndex = 2;

                    function clickTab() {
                        const tabs = window.parent.document.querySelectorAll('[data-baseweb="tab"]');
                        if (tabs.length >= 3) {
                            tabs[targetTabIndex].click();
                            return true;
                        }
                        return false;
                    }

                    // Intento inmediato
                    if (!clickTab()) {
                        // Polling con intervalos cortos
                        const interval = setInterval(function() {
                            attempts++;
                            if (clickTab() || attempts >= maxAttempts) {
                                clearInterval(interval);
                            }
                        }, 100);
                    }
                })();
            </script>
        """, height=0)
        st.session_state['keep_transacciones_tab'] = False

    if st.session_state.get('keep_operacion_tab', False):
        st.components.v1.html("""
            <script>
                (function() {
                    let attempts = 0;
                    const maxAttempts = 50;
                    const targetTabIndex = 1;

                    function clickTab() {
                        const tabs = window.parent.document.querySelectorAll('[data-baseweb="tab"]');
                        if (tabs.length >= 2) {
                            tabs[targetTabIndex].click();
                            return true;
                        }
                        return false;
                    }

                    if (!clickTab()) {
                        const interval = setInterval(function() {
                            attempts++;
                            if (clickTab() || attempts >= maxAttempts) {
                                clearInterval(interval);
                            }
                        }, 100);
                    }
                })();
            </script>
        """, height=0)
        st.session_state['keep_operacion_tab'] = False
    # ============ FIN JAVASCRIPT PARA TABS ============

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

    # Detectar método de carga (una sola vez por sesión)
    if 'metodo_detectado' not in st.session_state:
        metodo = portfolio_manager.detectar_metodo_carga(current_client_id)
        st.session_state['metodo_detectado'] = metodo

    metodo_carga = st.session_state.get('metodo_detectado', 'completo')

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
        tab_portfolio, tab_operacion, tab_transacciones = st.tabs(["📊 Mi Portafolio", "📥 Registrar Operación", "📋 Mis Transacciones"])

        with tab_portfolio:
            _render_portfolio_content(df_final, df_history, df_clean_filtered, nombre_cliente, total_inv=None, trm=trm, metodo=metodo_carga)

        with tab_operacion:
            st.markdown(f"### 📥 Nueva Operación para {nombre_cliente}")
            st.markdown("<p style='color: var(--text-secondary);'>Agrega compras, ventas o movimientos a tu portafolio.</p>", unsafe_allow_html=True)
            render_modal_operacion_premium(
                st.session_state.user_info['id_cliente'],
                key_suffix="client",
                nombre_cliente=nombre_cliente
            )

        with tab_transacciones:
            render_tab_transacciones(
                cliente_id=st.session_state.user_info['id_cliente'],
                nombre_cliente=nombre_cliente,
                es_admin=False,
                puede_editar=True  # Clientes individuales (pyme_asociada=General) pueden editar
            )

    else:
        # Clientes de admin: solo vista de portafolio (sin opción de editar)
        _render_portfolio_content(df_final, df_history, df_clean_filtered, nombre_cliente, total_inv=None, trm=trm, metodo=metodo_carga)


def _render_portfolio_content(df_final, df_history, df_clean_filtered, nombre_cliente, total_inv, trm, metodo='completo'):
    """Renderiza el contenido del portafolio (KPIs, gráfico, tabla)"""

    # ════════════════════════════════════════════════════════
    # Banner informativo SOLO para snapshot SIN historial real
    # ════════════════════════════════════════════════════════
    if metodo == 'snapshot' and df_history.empty:
        st.info("""
        📸 **Modo Inicio Rápido Activo**

        Estás viendo tu portfolio actual basado en los datos que ingresaste.

        **✅ Disponible:** Valor total, distribución, PnL vs precio de compra

        **🔒 No disponible (aún):** Gráfico de evolución histórica

        💡 Para desbloquear el historial, registra tus compras/ventas con fecha específica.
        """)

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

    # GRAFICA EVOLUCION - Mostrar si hay datos históricos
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
    elif metodo == 'snapshot':
        # Placeholder solo para usuarios que cargaron snapshot sin historial
        st.subheader("📈 Evolución del Portfolio")
        st.markdown("""
        <div style='padding: 4rem 2rem;
                    text-align: center;
                    background: var(--bg-card);
                    border-radius: 1rem;
                    border: 1px dashed #333;'>
            <div style='font-size: 5rem; margin-bottom: 1rem; opacity: 0.2;'>📈</div>
            <h3 style='color: var(--text-secondary); margin-bottom: 1rem;'>
                Gráfico Histórico No Disponible
            </h3>
            <p style='color: var(--text-muted); margin-bottom: 2rem;'>
                Para ver la evolución de tu portfolio, registra tus<br/>
                compras y ventas con fecha específica.
            </p>
            <p style='color: var(--text-secondary); font-size: 0.9rem;'>
                💡 Cada nueva operación que registres se añadirá al historial.
            </p>
        </div>
        """, unsafe_allow_html=True)

    st.divider()
    
    # GRAFICOS DE TORTA
    st.subheader("📊 Composición Actual")
    if not df_final.empty:
        try:
            df_plataformas = portfolio_manager.calcular_kardex(df_clean_filtered, consolidar=False)
        except TypeError:
            df_plataformas = pd.DataFrame()

        tab_activos, tab_tipo, tab_sector, tab_plat = st.tabs(["Por Activo", "Por Categoría", "Por Sector", "Por Plataforma"])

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

        with tab_sector:
            # Obtener sectores de los tickers
            df_sectores = obtener_sectores_portafolio(df_final)
            if not df_sectores.empty:
                # Agrupar por sector
                data_sector = df_sectores.groupby('sector_es')['valor_usd'].sum().reset_index()
                data_sector = data_sector.sort_values('valor_usd', ascending=False)

                # Colores por sector
                sector_colors = {
                    'Tecnología': '#00D4FF',
                    'Finanzas': '#4169E1',
                    'Salud': '#00FFA3',
                    'Consumo Cíclico': '#FFD700',
                    'Consumo Básico': '#FF8C00',
                    'Comunicaciones': '#9370DB',
                    'Industrial': '#708090',
                    'Energía': '#FF4500',
                    'Materiales': '#8B4513',
                    'Inmobiliario': '#2E8B57',
                    'Servicios Públicos': '#4682B4',
                    'Criptomonedas': '#F7931A',
                    'ETF': '#6B8E23',
                    'Otros': '#808080',
                }

                fig_sector = px.pie(
                    data_sector,
                    values='valor_usd',
                    names='sector_es',
                    hole=0.5,
                    color='sector_es',
                    color_discrete_map=sector_colors
                )
                fig_sector.update_traces(
                    textinfo='percent+label',
                    marker=dict(line=dict(color='#030303', width=2))
                )
                fig_sector.update_layout(margin=dict(t=10, b=10, l=0, r=0), showlegend=True)
                st.plotly_chart(fig_sector, use_container_width=True)
            else:
                st.info("No se pudo obtener información de sectores")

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
# ============================================================================
# PÁGINAS DEL SISTEMA DE NAVEGACIÓN
# ============================================================================

def page_inicio():
    """Página de inicio - Dashboard del portafolio"""
    user_type = get_user_type()

    if user_type == 'admin':
        # Mostrar dashboard de admin con visión global
        page_inicio_admin()
    else:
        # Mostrar dashboard de cliente individual
        page_inicio_cliente()


def page_inicio_admin():
    """Dashboard de inicio para administradores - Visión global de clientes"""
    pyme_asociada = st.session_state.user_info.get('pyme_asociada', 'General')

    st.markdown(f"### 📊 Panel de {pyme_asociada}")

    # Botón de refresh
    if st.button("🔄 Actualizar", key="refresh_admin_inicio"):
        portfolio_manager.compute_global_portfolio_cached.clear()
        if 'admin_data_loaded' in st.session_state:
            del st.session_state['admin_data_loaded']
        st.rerun()

    # Cargar datos de admin
    if 'admin_data_loaded' not in st.session_state:
        with st.spinner("Cargando datos..."):
            data = portfolio_manager.compute_global_portfolio_cached(pyme_asociada, False)
            st.session_state['admin_data'] = data
            st.session_state['admin_data_loaded'] = True

    data = st.session_state.get('admin_data', {})
    df_final_global = data.get('df_final_global', pd.DataFrame())
    df_history_global = data.get('df_history_global', pd.DataFrame())
    df_all_users = data.get('df_all_users', pd.DataFrame())

    if df_final_global.empty:
        st.info("👋 ¡Bienvenido! Comienza registrando un cliente y cargando datos.")
        return

    # Métricas globales
    total_aum = df_final_global['valor_usd'].sum()
    total_inv_base = df_final_global['costo_total_usd'].sum()
    pnl_global = total_aum - total_inv_base
    pnl_pct_global = (pnl_global / total_inv_base * 100) if total_inv_base > 0 else 0
    num_clientes = df_all_users['id_cliente'].nunique() if not df_all_users.empty else 0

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
            {num_clientes} clientes · Total invertido: ${total_inv_base:,.2f}
        </div>
    </div>
    """, unsafe_allow_html=True)

    # Gráfico histórico global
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
            height=280,
            margin=dict(l=0, r=0, t=10, b=10),
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)'
        )
        st.plotly_chart(fig_global, use_container_width=True)

    # Obtener df_clean_global para los cálculos
    df_clean_global = data.get('df_clean_global', pd.DataFrame())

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

    if not df_clean_global.empty:
        # Calcular holdings y valores por cliente
        holdings_por_cliente = df_clean_global.groupby(['id_cliente', 'ticker'])['cantidad'].sum().reset_index()
        precios_ref = df_final_global[['ticker', 'precio_market']].drop_duplicates()
        holdings_por_cliente = holdings_por_cliente.merge(precios_ref, on='ticker', how='left')
        holdings_por_cliente['valor_usd'] = holdings_por_cliente['cantidad'] * holdings_por_cliente['precio_market']

        total_por_cliente = holdings_por_cliente.groupby('id_cliente')['valor_usd'].sum().reset_index()
        nombres_clientes = df_all_users[['id_cliente', 'nombre']].copy()
        nombres_clientes['id_cliente'] = nombres_clientes['id_cliente'].astype(str)
        total_por_cliente = total_por_cliente.merge(nombres_clientes, left_on='id_cliente', right_on='id_cliente', how='left')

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
            items_per_page_rank = st.selectbox("Clientes por página", [10, 20, 50], index=0, key="items_rank_admin")

        total_clients = len(ranking_final)
        total_pages_rank = max(1, (total_clients + items_per_page_rank - 1) // items_per_page_rank)

        with col_r2:
            page_rank = st.number_input("Página", min_value=1, max_value=total_pages_rank, value=1, key="page_rank_admin")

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
    elif not df_all_users.empty:
        st.info("No hay datos de portafolio para mostrar el leaderboard.")


def page_inicio_cliente():
    """Dashboard de inicio para clientes - Portafolio personal"""
    # Cargar datos si no están cargados
    if 'datos_cargados' not in st.session_state:
        cargar_datos_cliente()

    # Obtener datos del session_state
    df_clean = st.session_state.get('df_clean', pd.DataFrame())
    df_final_base = st.session_state.get('df_final_base', pd.DataFrame())
    df_history = st.session_state.get('df_history', pd.DataFrame())
    trm = st.session_state.get('trm', 4100)
    nombre_cliente = st.session_state.user_info.get('nombre', 'Inversionista')

    # Detectar método de carga
    if 'metodo_detectado' not in st.session_state:
        current_client_id = str(st.session_state.user_info['id_cliente'])
        metodo = portfolio_manager.detectar_metodo_carga(current_client_id)
        st.session_state['metodo_detectado'] = metodo
    metodo_carga = st.session_state.get('metodo_detectado', 'completo')

    df_final = df_final_base.copy() if not df_final_base.empty else pd.DataFrame()
    df_clean_filtered = df_clean.copy() if not df_clean.empty else pd.DataFrame()

    # Renderizar contenido del portafolio
    if not df_final.empty:
        _render_portfolio_content(df_final, df_history, df_clean_filtered, nombre_cliente, total_inv=None, trm=trm, metodo=metodo_carga)
    else:
        st.info("No tienes activos en tu portafolio. ¡Agrega tu primera operación!")


def page_agregar():
    """Página para agregar nuevas operaciones"""
    nombre_cliente = st.session_state.user_info.get('nombre', 'Inversionista')
    user_type = get_user_type()

    st.markdown(f"### ➕ Nueva Operación")
    st.markdown("<p style='color: var(--text-secondary);'>Registra compras, ventas o movimientos en tu portafolio.</p>", unsafe_allow_html=True)

    if user_type == 'admin':
        # Para admins, mostrar selector de cliente
        admin_page_agregar()
    else:
        # Para clientes individuales
        render_modal_operacion_premium(
            st.session_state.user_info['id_cliente'],
            key_suffix="client",
            nombre_cliente=nombre_cliente
        )


def admin_page_agregar():
    """Página de agregar operación para administradores"""
    pyme_asociada = st.session_state.user_info.get('pyme_asociada', 'General')

    # Cargar datos de admin si no están
    if 'admin_data_loaded' not in st.session_state:
        with st.spinner("Cargando datos..."):
            data = portfolio_manager.compute_global_portfolio_cached(pyme_asociada, False)
            st.session_state['admin_data'] = data
            st.session_state['admin_data_loaded'] = True

    data = st.session_state.get('admin_data', {})
    df_all_users = data.get('df_all_users', pd.DataFrame())

    if df_all_users.empty:
        st.warning("No hay clientes registrados. Crea uno en Gestión de Clientes.")
        return

    # Selector de cliente
    clientes_lista = df_all_users[['id_cliente', 'nombre']].drop_duplicates()
    opciones = [f"{row['nombre']} ({row['id_cliente']})" for _, row in clientes_lista.iterrows()]

    if opciones:
        cliente_selec = st.selectbox("Seleccionar cliente", opciones)
        id_cliente_dest = cliente_selec.split("(")[-1].replace(")", "").strip()
        nombre_dest = cliente_selec.split("(")[0].strip()

        render_modal_operacion_premium(
            target_id_cli=id_cliente_dest,
            key_suffix="admin",
            nombre_cliente=nombre_dest
        )


def page_historial():
    """Página de historial de transacciones"""
    nombre_cliente = st.session_state.user_info.get('nombre', 'Usuario')
    user_type = get_user_type()

    if user_type == 'admin':
        # Para admins, mostrar selector de cliente
        admin_page_historial()
    else:
        # Para clientes - verificar si pueden editar
        pyme_usuario = st.session_state.user_info.get('pyme_asociada', 'General')
        puede_editar = pyme_usuario == 'General'

        render_tab_transacciones(
            cliente_id=st.session_state.user_info['id_cliente'],
            nombre_cliente=nombre_cliente,
            es_admin=False,
            puede_editar=puede_editar
        )


def admin_page_historial():
    """Página de historial para administradores"""
    pyme_asociada = st.session_state.user_info.get('pyme_asociada', 'General')

    # Cargar datos de admin si no están
    if 'admin_data_loaded' not in st.session_state:
        with st.spinner("Cargando datos..."):
            data = portfolio_manager.compute_global_portfolio_cached(pyme_asociada, False)
            st.session_state['admin_data'] = data
            st.session_state['admin_data_loaded'] = True

    data = st.session_state.get('admin_data', {})
    df_all_users = data.get('df_all_users', pd.DataFrame())

    if df_all_users.empty:
        st.warning("No hay clientes registrados.")
        return

    # Selector de cliente
    clientes_lista = df_all_users[['id_cliente', 'nombre']].drop_duplicates()
    opciones = [f"{row['nombre']} ({row['id_cliente']})" for _, row in clientes_lista.iterrows()]

    if opciones:
        cliente_selec = st.selectbox("Seleccionar cliente", opciones, key="hist_cliente")
        id_cliente_dest = cliente_selec.split("(")[-1].replace(")", "").strip()
        nombre_dest = cliente_selec.split("(")[0].strip()

        render_tab_transacciones(
            cliente_id=id_cliente_dest,
            nombre_cliente=nombre_dest,
            es_admin=True,
            puede_editar=True  # Admins siempre pueden editar
        )


def page_gestion():
    """Página de gestión de clientes (solo admin)"""
    pyme_asociada = st.session_state.user_info.get('pyme_asociada', 'General')

    st.markdown("### 👥 Gestión de Clientes")
    st.markdown("<p style='color: var(--text-secondary);'>Administra tus clientes y sus portafolios.</p>", unsafe_allow_html=True)

    # Cargar datos de admin si no están
    if 'admin_data_loaded' not in st.session_state:
        with st.spinner("Cargando datos..."):
            data = portfolio_manager.compute_global_portfolio_cached(pyme_asociada, False)
            st.session_state['admin_data'] = data
            st.session_state['admin_data_loaded'] = True

    data = st.session_state.get('admin_data', {})
    df_all_users = data.get('df_all_users', pd.DataFrame())
    df_final_global = data.get('df_final_global', pd.DataFrame())

    tab_lista, tab_crear = st.tabs(["📋 Mis Clientes", "➕ Crear Nuevo"])

    with tab_lista:
        if not df_all_users.empty:
            # Resumen de clientes
            clientes = df_all_users[['id_cliente', 'nombre']].drop_duplicates()

            for _, cliente in clientes.iterrows():
                id_cli = cliente['id_cliente']
                nombre = cliente['nombre']

                # Calcular valor del portafolio
                if not df_final_global.empty and 'id_cliente' in df_final_global.columns:
                    valor = df_final_global[df_final_global['id_cliente'] == id_cli]['valor_usd'].sum()
                else:
                    valor = 0

                with st.expander(f"👤 {nombre} - ${valor:,.2f}"):
                    col1, col2 = st.columns(2)
                    with col1:
                        st.write(f"**ID:** {id_cli}")
                    with col2:
                        st.write(f"**Valor:** ${valor:,.2f}")

                    if st.button(f"Ver portafolio de {nombre}", key=f"ver_{id_cli}"):
                        st.session_state['admin_view_client'] = id_cli
                        navigate_to('inicio')
        else:
            st.info("No tienes clientes registrados. Crea uno nuevo.")

    with tab_crear:
        render_crear_cliente()


def render_crear_cliente():
    """Formulario para crear nuevo cliente"""
    st.markdown("#### Nuevo Cliente")

    with st.form("form_nuevo_cliente"):
        nombre = st.text_input("Nombre completo")
        email = st.text_input("Email")
        password = st.text_input("Contraseña temporal", type="password")

        submitted = st.form_submit_button("Crear Cliente", type="primary")

        if submitted:
            if not nombre or not email or not password:
                st.error("Todos los campos son obligatorios")
            else:
                # Crear usuario
                new_id = str(uuid.uuid4())[:12].upper()
                pyme_asoc = st.session_state.user_info.get('pyme_asociada', st.session_state.user_info.get('id_cliente', 'General'))
                hashed_password = portfolio_manager.hash_password(password)
                datos = [email, hashed_password, new_id, nombre, 'cliente', pyme_asoc]

                try:
                    ok, msg = portfolio_manager.crear_nuevo_usuario(datos)
                    if ok:
                        st.success(f"✅ Cliente creado exitosamente. ID: {new_id}")
                        # Limpiar cache
                        if 'admin_data_loaded' in st.session_state:
                            del st.session_state['admin_data_loaded']
                        portfolio_manager.compute_global_portfolio_cached.clear()
                    else:
                        st.error(f"Error: {msg}")
                except Exception as e:
                    st.error(f"Error: {str(e)}")


def page_clientes():
    """Página de lista de clientes (solo admin)"""
    pyme_asociada = st.session_state.user_info.get('pyme_asociada', 'General')

    st.markdown("### 👥 Mis Clientes")
    st.markdown("<p style='color: var(--text-secondary);'>Resumen de clientes y sus portafolios.</p>", unsafe_allow_html=True)

    # Cargar datos de admin si no están
    if 'admin_data_loaded' not in st.session_state:
        with st.spinner("Cargando datos..."):
            data = portfolio_manager.compute_global_portfolio_cached(pyme_asociada, False)
            st.session_state['admin_data'] = data
            st.session_state['admin_data_loaded'] = True

    data = st.session_state.get('admin_data', {})
    df_all_users = data.get('df_all_users', pd.DataFrame())
    df_clean_global = data.get('df_clean_global', pd.DataFrame())

    if not df_all_users.empty:
        # ============ FILTRO DE BÚSQUEDA ============
        filtro_busqueda = st.text_input(
            "🔍 Buscar cliente",
            placeholder="Nombre o ID del cliente...",
            key="filtro_clientes"
        )

        # Obtener lista de clientes únicos
        clientes = df_all_users[['id_cliente', 'nombre']].drop_duplicates()

        # Aplicar filtro si hay texto
        if filtro_busqueda:
            filtro_lower = filtro_busqueda.lower().strip()
            clientes = clientes[
                clientes['nombre'].str.lower().str.contains(filtro_lower, na=False) |
                clientes['id_cliente'].astype(str).str.lower().str.contains(filtro_lower, na=False)
            ]

        # ============ PRE-CALCULAR PRECIOS UNA SOLA VEZ ============
        precios_cache = {}
        if not df_clean_global.empty and 'ticker' in df_clean_global.columns:
            tickers_unicos = df_clean_global['ticker'].unique().tolist()
            if tickers_unicos:
                import market_data
                # Crear df temporal para obtener todos los precios de una vez
                df_temp = pd.DataFrame({'ticker': tickers_unicos, 'cantidad': [1]*len(tickers_unicos), 'costo_total_usd': [1]*len(tickers_unicos)})
                df_precios = market_data.obtener_precios(df_temp)
                if not df_precios.empty and 'precio_market' in df_precios.columns:
                    precios_cache = dict(zip(df_precios['ticker'], df_precios['precio_market']))

        # Calcular métricas por cliente usando df_clean_global
        clientes_data = []
        for _, cliente in clientes.iterrows():
            id_cli = str(cliente['id_cliente']).strip()
            nombre = cliente['nombre']

            valor = 0
            costo = 0
            pnl = 0
            num_activos = 0

            if not df_clean_global.empty and 'id_cliente' in df_clean_global.columns:
                # Filtrar transacciones del cliente
                df_cli = df_clean_global[df_clean_global['id_cliente'].astype(str).str.strip() == id_cli].copy()

                if not df_cli.empty:
                    # Calcular kardex individual para este cliente
                    df_kardex_cli = portfolio_manager.calcular_kardex(df_cli, consolidar=True)

                    if not df_kardex_cli.empty:
                        # Usar precios del cache (ya pre-calculados)
                        df_kardex_cli['precio_market'] = df_kardex_cli['ticker'].map(precios_cache).fillna(0)
                        df_kardex_cli['valor_usd'] = df_kardex_cli['precio_market'] * df_kardex_cli['cantidad']

                        valor = df_kardex_cli['valor_usd'].sum()
                        costo = df_kardex_cli['costo_total_usd'].sum()
                        pnl = valor - costo
                        num_activos = len(df_kardex_cli[df_kardex_cli['cantidad'] > 0])

            clientes_data.append({
                'nombre': nombre,
                'id': id_cli,
                'valor': valor,
                'costo': costo,
                'pnl': pnl,
                'activos': num_activos
            })

        # Ordenar por valor descendente
        clientes_data.sort(key=lambda x: x['valor'], reverse=True)

        # Verificar si hay clientes para mostrar
        if not clientes_data:
            if filtro_busqueda:
                st.info(f"No se encontraron clientes que coincidan con '{filtro_busqueda}'")
            else:
                st.info("No hay clientes con datos de portafolio.")
            return

        # Mostrar contador de resultados
        st.caption(f"Mostrando {len(clientes_data)} cliente(s)")

        # Mostrar cada cliente como tarjeta
        for cli in clientes_data:
            pnl_color = "#00FFA3" if cli['pnl'] >= 0 else "#FF5252"
            pnl_pct = (cli['pnl'] / cli['costo'] * 100) if cli['costo'] > 0 else 0

            st.markdown(f"""
            <div style="
                background: var(--bg-card, #1a1a2e);
                border: 1px solid #333;
                border-radius: 12px;
                padding: 16px;
                margin-bottom: 12px;
            ">
                <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 12px;">
                    <div style="display: flex; align-items: center; gap: 12px;">
                        <div style="
                            width: 40px;
                            height: 40px;
                            border-radius: 50%;
                            background: linear-gradient(135deg, #00FFA3, #3B82F6);
                            display: flex;
                            align-items: center;
                            justify-content: center;
                            font-weight: bold;
                            font-size: 16px;
                            color: #000;
                        ">{cli['nombre'][0].upper()}</div>
                        <div>
                            <div style="font-weight: 600; color: #FFF; font-size: 1rem;">{cli['nombre']}</div>
                            <div style="font-size: 0.75rem; color: #666;">{cli['id']}</div>
                        </div>
                    </div>
                    <div style="text-align: right;">
                        <div style="font-size: 1.2rem; font-weight: 700; color: #FFF;">${cli['valor']:,.2f}</div>
                        <div style="font-size: 0.8rem; color: {pnl_color};">
                            {'+' if cli['pnl'] >= 0 else ''}{cli['pnl']:,.2f} ({pnl_pct:+.1f}%)
                        </div>
                    </div>
                </div>
                <div style="display: flex; gap: 20px; flex-wrap: wrap;">
                    <div>
                        <span style="color: #666; font-size: 0.7rem; text-transform: uppercase;">Invertido</span>
                        <div style="color: #FFF; font-weight: 500;">${cli['costo']:,.2f}</div>
                    </div>
                    <div>
                        <span style="color: #666; font-size: 0.7rem; text-transform: uppercase;">Activos</span>
                        <div style="color: #FFF; font-weight: 500;">{cli['activos']}</div>
                    </div>
                </div>
            </div>
            """, unsafe_allow_html=True)

        # Resumen total
        total_valor = sum(c['valor'] for c in clientes_data)
        total_pnl = sum(c['pnl'] for c in clientes_data)
        total_color = "#00FFA3" if total_pnl >= 0 else "#FF5252"

        st.markdown("---")
        st.markdown(f"""
        <div style="display: flex; justify-content: space-between; padding: 12px 0;">
            <div>
                <span style="color: #666; font-size: 0.8rem;">Total Clientes: </span>
                <span style="color: #FFF; font-weight: 600;">{len(clientes_data)}</span>
            </div>
            <div>
                <span style="color: #666; font-size: 0.8rem;">Valor Total: </span>
                <span style="color: #FFF; font-weight: 600;">${total_valor:,.2f}</span>
            </div>
            <div>
                <span style="color: #666; font-size: 0.8rem;">PnL Total: </span>
                <span style="color: {total_color}; font-weight: 600;">${total_pnl:,.2f}</span>
            </div>
        </div>
        """, unsafe_allow_html=True)
    else:
        st.info("No tienes clientes registrados. Crea uno nuevo desde el menú.")


def page_crear_usuario():
    """Página para crear nuevo usuario (solo admin)"""
    st.markdown("### ➕ Crear Nuevo Cliente")
    st.markdown("<p style='color: var(--text-secondary);'>Registra un nuevo cliente en tu organización.</p>", unsafe_allow_html=True)

    render_crear_cliente()


def page_transacciones():
    """Página de gestión de transacciones (edición/eliminación)"""
    user_type = get_user_type()
    nombre_cliente = st.session_state.user_info.get('nombre', 'Usuario')

    if user_type == 'admin':
        # Para admins, mostrar selector de cliente
        pyme_asociada = st.session_state.user_info.get('pyme_asociada', 'General')

        # Cargar datos de admin si no están
        if 'admin_data_loaded' not in st.session_state:
            with st.spinner("Cargando datos..."):
                data = portfolio_manager.compute_global_portfolio_cached(pyme_asociada, False)
                st.session_state['admin_data'] = data
                st.session_state['admin_data_loaded'] = True

        data = st.session_state.get('admin_data', {})
        df_all_users = data.get('df_all_users', pd.DataFrame())

        if df_all_users.empty:
            st.warning("No hay clientes registrados.")
            return

        # Selector de cliente
        clientes_lista = df_all_users[['id_cliente', 'nombre']].drop_duplicates()
        opciones = [f"{row['nombre']} ({row['id_cliente']})" for _, row in clientes_lista.iterrows()]

        if opciones:
            cliente_selec = st.selectbox("Seleccionar cliente", opciones, key="trx_cliente")
            id_cliente_dest = cliente_selec.split("(")[-1].replace(")", "").strip()
            nombre_dest = cliente_selec.split("(")[0].strip()

            render_tab_transacciones(
                cliente_id=id_cliente_dest,
                nombre_cliente=nombre_dest,
                es_admin=True,
                puede_editar=True  # Admins siempre pueden editar
            )
    else:
        # Para clientes individuales - solo pueden editar si pyme_asociada == "General"
        pyme_usuario = st.session_state.user_info.get('pyme_asociada', 'General')
        puede_editar = pyme_usuario == 'General'

        render_tab_transacciones(
            cliente_id=st.session_state.user_info['id_cliente'],
            nombre_cliente=nombre_cliente,
            es_admin=False,
            puede_editar=puede_editar
        )


def main():
    if not st.session_state.authenticated:
        mode = st.session_state.view_mode
        if mode == 'landing': show_landing()
        elif mode == 'login': login_screen()
        elif mode == 'onboarding_ind': onboarding_individual()
        elif mode == 'onboarding_pyme': onboarding_pyme()
    else:
        user_type = get_user_type()

        # ============ CARGAR DATOS ANTES DEL SIDEBAR ============
        # Esto asegura que el valor del portafolio esté disponible
        if 'datos_cargados' not in st.session_state:
            if user_type in ['client_ind', 'client_view']:
                # Clientes individuales y clientes de pymes
                cargar_datos_cliente()
            elif user_type == 'admin':
                pyme_asociada = st.session_state.user_info.get('pyme_asociada', 'General')
                if 'admin_data_loaded' not in st.session_state:
                    data = portfolio_manager.compute_global_portfolio_cached(pyme_asociada, False)
                    st.session_state['admin_data'] = data
                    st.session_state['admin_data_loaded'] = True
                    # Calcular valor total para admins (suma de todos los clientes)
                    df_final_global = data.get('df_final_global', pd.DataFrame())
                    if not df_final_global.empty and 'valor_usd' in df_final_global.columns:
                        st.session_state['df_final_base'] = df_final_global
                st.session_state['datos_cargados'] = True

        # Calcular valor del portafolio para el sidebar
        valor_portfolio = 0
        if 'df_final_base' in st.session_state and not st.session_state['df_final_base'].empty:
            df_base = st.session_state['df_final_base']
            if 'valor_usd' in df_base.columns:
                valor_portfolio = df_base['valor_usd'].sum()

        # Header fijo
        render_app_header()

        # Sidebar con menú
        render_sidebar_menu(valor_portfolio)

        # Contenido principal según la página actual
        current_page = st.session_state.get('current_page', 'inicio')

        if current_page == 'inicio':
            page_inicio()
        elif current_page == 'agregar':
            # Solo pueden agregar: admins o clientes con pyme_asociada == "General"
            pyme_usuario = st.session_state.user_info.get('pyme_asociada', 'General')
            puede_editar = user_type == 'admin' or (user_type == 'client_ind' and pyme_usuario == 'General')
            if puede_editar:
                page_agregar()
            else:
                st.warning("No tienes permisos para agregar operaciones. Contacta a tu administrador.")
                navigate_to('inicio')
        elif current_page == 'historial':
            # Redirigir historial a transacciones (son lo mismo)
            navigate_to('transacciones')
        elif current_page == 'gestion':
            if user_type == 'admin':
                page_gestion()
            else:
                st.warning("No tienes permisos para acceder a esta página.")
                navigate_to('inicio')
        elif current_page == 'clientes':
            if user_type == 'admin':
                page_clientes()
            else:
                st.warning("No tienes permisos para acceder a esta página.")
                navigate_to('inicio')
        elif current_page == 'crear_usuario':
            if user_type == 'admin':
                page_crear_usuario()
            else:
                st.warning("No tienes permisos para acceder a esta página.")
                navigate_to('inicio')
        elif current_page == 'transacciones':
            page_transacciones()
        else:
            page_inicio()


if __name__ == "__main__":
    main()