"""
PortfolioHub - Investment Portfolio Demo
A demo application built with Python, Streamlit, and market APIs.
Data only persists during the current session.
"""

import streamlit as st
import pandas as pd
import plotly.express as px
import yfinance as yf
from market_data import obtener_precios

# ============================================================================
# KNOWN TICKERS DATABASE
# ============================================================================
TICKER_DATABASE = {
    # US Stocks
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
    'MCD': {'name': "McDonald's Corporation", 'type': 'stock', 'exchange': 'NYSE'},
    'SBUX': {'name': 'Starbucks Corporation', 'type': 'stock', 'exchange': 'NASDAQ'},
    'PLTR': {'name': 'Palantir Technologies', 'type': 'stock', 'exchange': 'NYSE'},
    'HOOD': {'name': 'Robinhood Markets Inc.', 'type': 'stock', 'exchange': 'NASDAQ'},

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

    # Cryptocurrencies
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
    'LINK-USD': {'name': 'Chainlink', 'type': 'crypto', 'exchange': 'Crypto'},
    'UNI-USD': {'name': 'Uniswap', 'type': 'crypto', 'exchange': 'Crypto'},
}

# Crypto mapping without suffix
CRYPTOS_KNOWN = {
    'BTC': 'BTC-USD', 'ETH': 'ETH-USD', 'SOL': 'SOL-USD',
    'XRP': 'XRP-USD', 'ADA': 'ADA-USD', 'DOGE': 'DOGE-USD',
    'DOT': 'DOT-USD', 'MATIC': 'MATIC-USD', 'LINK': 'LINK-USD',
    'AVAX': 'AVAX-USD', 'UNI': 'UNI-USD', 'BNB': 'BNB-USD',
}

# ============================================================================
# PAGE CONFIGURATION
# ============================================================================
st.set_page_config(
    page_title="PortfolioHub - Demo",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed"
)

# ============================================================================
# CSS STYLES
# ============================================================================
st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;600;700;800;900&display=swap');

    html, body, [class*="css"] {
        font-family: 'Inter', sans-serif;
        background-color: #0A0A0A;
        color: #FFFFFF;
    }

    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}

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

    .main { background-color: var(--bg-dark); }

    .gradient-text {
        background: linear-gradient(135deg, var(--primary) 0%, var(--secondary) 100%);
        -webkit-background-clip: text;
        -webkit-text-fill-color: transparent;
        font-weight: 900;
    }

    .cyber-card {
        background: linear-gradient(135deg, var(--bg-card) 0%, #1F1F1F 100%);
        border: 1px solid #333;
        border-radius: 12px;
        padding: 20px;
        margin-bottom: 10px;
        box-shadow: 0 4px 20px rgba(0, 255, 163, 0.1);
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

    .stTextInput > div > div > input,
    .stSelectbox > div > div > div,
    .stNumberInput > div > div > input {
        background-color: var(--bg-card);
        color: var(--text-primary);
        border: 1px solid #333;
        border-radius: 0.5rem;
    }

    ::-webkit-scrollbar { width: 10px; height: 10px; }
    ::-webkit-scrollbar-track { background: var(--bg-dark); }
    ::-webkit-scrollbar-thumb { background: #333; border-radius: 5px; }
    ::-webkit-scrollbar-thumb:hover { background: var(--primary); }
</style>
""", unsafe_allow_html=True)

# ============================================================================
# SESSION STATE INITIALIZATION
# ============================================================================
if 'portfolio' not in st.session_state:
    st.session_state.portfolio = []
if 'show_dashboard' not in st.session_state:
    st.session_state.show_dashboard = False

# ============================================================================
# TICKER SEARCH FUNCTIONS
# ============================================================================
def search_tickers(query):
    """Smart ticker search with fuzzy matching"""
    if not query or len(query) < 1:
        popular = ['AAPL', 'MSFT', 'GOOGL', 'TSLA', 'BTC-USD', 'ETH-USD', 'SOL-USD', 'SPY']
        return [
            {
                'ticker': t,
                'name': TICKER_DATABASE[t]['name'],
                'type': TICKER_DATABASE[t]['type'],
                'match_score': 1.0
            } for t in popular if t in TICKER_DATABASE
        ]

    query_upper = query.upper().strip()
    results = []

    for ticker, info in TICKER_DATABASE.items():
        score = 0
        if ticker == query_upper:
            score = 100
        elif ticker.startswith(query_upper):
            score = 90
        elif query_upper in ticker:
            score = 70
        elif query_upper in info['name'].upper():
            score = 50

        if score > 0:
            results.append({
                'ticker': ticker,
                'name': info['name'],
                'type': info['type'],
                'exchange': info.get('exchange', ''),
                'match_score': score
            })

    results.sort(key=lambda x: x['match_score'], reverse=True)
    return results[:10]


def validate_and_normalize_ticker(ticker_input):
    """Validates and normalizes a ticker before adding to portfolio"""
    if not ticker_input:
        return {'valid': False, 'error': 'Please enter a ticker'}

    ticker_clean = ticker_input.upper().strip()
    ticker_normalized = ticker_clean
    asset_type = 'stock'

    # Detect if it's a crypto
    if ticker_clean.endswith('-USD'):
        asset_type = 'crypto'
    elif ticker_clean in CRYPTOS_KNOWN:
        ticker_normalized = CRYPTOS_KNOWN[ticker_clean]
        asset_type = 'crypto'

    # Detect ETFs
    ETFS = ['SPY', 'QQQ', 'VOO', 'VTI', 'IWM', 'DIA', 'ARKK', 'SCHD', 'JEPI']
    if ticker_normalized in ETFS:
        asset_type = 'etf'

    # Validate with yfinance
    try:
        t = yf.Ticker(ticker_normalized)
        hist = t.history(period="5d")

        if hist.empty:
            return {
                'valid': False,
                'ticker': ticker_normalized,
                'error': f'Ticker "{ticker_input}" not found. Please verify the symbol.'
            }

        price = round(hist['Close'].iloc[-1], 2)
        return {
            'valid': True,
            'ticker': ticker_normalized,
            'price': price,
            'type': asset_type
        }

    except Exception as e:
        # Reference prices as fallback
        REFERENCE_PRICES = {
            'AAPL': 185.0, 'MSFT': 420.0, 'GOOGL': 175.0, 'NVDA': 140.0,
            'TSLA': 250.0, 'META': 500.0, 'BTC-USD': 100000.0, 'ETH-USD': 3500.0,
            'SOL-USD': 200.0, 'SPY': 520.0, 'QQQ': 450.0
        }
        if ticker_normalized in REFERENCE_PRICES:
            return {
                'valid': True,
                'ticker': ticker_normalized,
                'price': REFERENCE_PRICES[ticker_normalized],
                'type': asset_type,
                'warning': 'Reference price (API temporarily unavailable)'
            }
        return {
            'valid': False,
            'ticker': ticker_normalized,
            'error': f'Could not validate "{ticker_input}". Please try again.'
        }


# ============================================================================
# DASHBOARD FUNCTIONS
# ============================================================================
def get_category(ticker):
    """Determines the category of a ticker"""
    if ticker.endswith('-USD') or ticker in CRYPTOS_KNOWN:
        return 'CRYPTO'
    if ticker in ['SPY', 'QQQ', 'VOO', 'VTI', 'IWM', 'DIA', 'ARKK', 'SCHD', 'JEPI']:
        return 'ETF'
    return 'STOCK'


def render_dashboard():
    """Renders the portfolio dashboard"""
    assets = st.session_state.portfolio

    if not assets:
        st.info("No assets in portfolio. Add assets using the form.")
        return

    # Prepare DataFrame
    df = pd.DataFrame(assets)
    df['total_cost'] = df['quantity'] * df['avg_price']
    df['category'] = df['ticker'].apply(get_category)

    # Get current prices
    with st.spinner("Fetching market prices..."):
        df = df.rename(columns={'quantity': 'cantidad', 'avg_price': 'precio_promedio'})
        df = obtener_precios(df)
        df = df.rename(columns={'cantidad': 'quantity', 'precio_promedio': 'avg_price'})

    # Calculations
    df['pnl'] = df['valor_usd'] - df['total_cost']
    df['pnl_pct'] = (df['pnl'] / df['total_cost'] * 100).fillna(0)

    total_current = df['valor_usd'].sum()
    total_invested = df['total_cost'].sum()
    total_pnl = total_current - total_invested
    pnl_pct_total = (total_pnl / total_invested * 100) if total_invested > 0 else 0

    pnl_color = "#00FFA3" if total_pnl >= 0 else "#FF5252"
    sign = "+" if total_pnl >= 0 else ""

    # KPIs
    st.markdown(f"""
    <div class="cyber-card">
        <div style="display: flex; justify-content: space-between;">
            <span class='cyber-detail'>MY PORTFOLIO</span>
            <span>📊</span>
        </div>
        <p class='cyber-big'>${total_current:,.2f}</p>
        <p class='cyber-sub' style='color: {pnl_color};'>
            {sign}${total_pnl:,.2f} <span style="font-size:0.8em; opacity:0.8;">({sign}{pnl_pct_total:.2f}%)</span>
        </p>
        <div style="margin-top: 15px; border-top: 1px dashed #333; padding-top: 10px; display: flex; gap: 30px;">
            <div class='cyber-detail'>INVESTED<br><span style="color:#DDD; font-size:1rem;">${total_invested:,.2f}</span></div>
            <div class='cyber-detail'>ASSETS<br><span style="color:#DDD; font-size:1rem;">{len(df)}</span></div>
        </div>
    </div>
    """, unsafe_allow_html=True)

    st.write("")

    # Pie Charts
    st.subheader("📊 Portfolio Distribution")

    tab_asset, tab_type, tab_platform = st.tabs(["By Asset", "By Category", "By Platform"])

    with tab_asset:
        fig_assets = px.pie(df, values='valor_usd', names='ticker', hole=0.5)
        fig_assets.update_traces(marker=dict(line=dict(color='#030303', width=2)))
        fig_assets.update_layout(
            template="plotly_dark",
            margin=dict(t=10, b=10, l=0, r=0),
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)'
        )
        st.plotly_chart(fig_assets, use_container_width=True)

    with tab_type:
        df_type = df.groupby('category')['valor_usd'].sum().reset_index()
        color_map = {'CRYPTO': '#00FFA3', 'STOCK': '#4169E1', 'ETF': '#8B5CF6'}
        fig_type = px.pie(df_type, values='valor_usd', names='category', hole=0.5,
                          color='category', color_discrete_map=color_map)
        fig_type.update_traces(marker=dict(line=dict(color='#030303', width=2)))
        fig_type.update_layout(
            template="plotly_dark",
            margin=dict(t=10, b=10, l=0, r=0),
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)'
        )
        st.plotly_chart(fig_type, use_container_width=True)

    with tab_platform:
        df_platform = df.groupby('platform')['total_cost'].sum().reset_index()
        fig_platform = px.pie(df_platform, values='total_cost', names='platform', hole=0.5,
                              color_discrete_sequence=px.colors.qualitative.Pastel)
        fig_platform.update_traces(marker=dict(line=dict(color='#030303', width=2)))
        fig_platform.update_layout(
            template="plotly_dark",
            margin=dict(t=10, b=10, l=0, r=0),
            paper_bgcolor='rgba(0,0,0,0)',
            plot_bgcolor='rgba(0,0,0,0)'
        )
        st.plotly_chart(fig_platform, use_container_width=True)

    st.divider()

    # Asset Table
    st.subheader("📋 Asset Details")

    def style_pnl(val):
        color = '#00FFA3' if val >= 0 else '#FF5252'
        return f'color: {color}; font-weight: bold;'

    df_display = df[['ticker', 'category', 'platform', 'quantity', 'avg_price',
                     'precio_market', 'valor_usd', 'pnl']].copy()

    st.dataframe(
        df_display.style.format({
            "quantity": "{:.4f}",
            "avg_price": "${:,.2f}",
            "precio_market": "${:,.2f}",
            "valor_usd": "${:,.2f}",
            "pnl": "${:,.2f}"
        }).map(style_pnl, subset=['pnl']),
        hide_index=True,
        use_container_width=True,
        column_config={
            "ticker": "Asset",
            "category": "Type",
            "platform": "Platform",
            "quantity": "Quantity",
            "avg_price": "Avg Cost",
            "precio_market": "Current Price",
            "valor_usd": "Total Value",
            "pnl": "P/L ($)"
        }
    )


# ============================================================================
# MAIN PAGE
# ============================================================================
def main():
    # Header
    col_h1, col_h2 = st.columns([5, 1])
    with col_h1:
        st.markdown("""
        <div style='padding: 1rem 0;'>
            <span style='font-size: 1.5rem; font-weight: 900;' class='gradient-text'>
                PortfolioHub
            </span>
            <span style='font-size: 0.8rem; color: #666; margin-left: 10px;'>Demo</span>
        </div>
        """, unsafe_allow_html=True)

    with col_h2:
        if st.session_state.show_dashboard and len(st.session_state.portfolio) > 0:
            if st.button("🔄 Refresh"):
                st.rerun()

    # Show dashboard or form
    if st.session_state.show_dashboard and len(st.session_state.portfolio) > 0:
        # Button to go back to add assets
        if st.button("➕ Add more assets"):
            st.session_state.show_dashboard = False
            st.rerun()

        render_dashboard()
    else:
        render_landing()


def render_landing():
    """Renders the landing page with form"""

    # Hero Section
    col1, col2, col3 = st.columns([1, 2, 1])
    with col2:
        st.markdown("""
        <div style='text-align: center; margin-bottom: 2rem;'>
            <div style='display: inline-block;
                        background: linear-gradient(135deg, rgba(0, 255, 163, 0.1) 0%, rgba(59, 130, 246, 0.1) 100%);
                        border: 1px solid rgba(0, 255, 163, 0.3);
                        color: #00FFA3;
                        padding: 0.5rem 1.5rem;
                        border-radius: 2rem;
                        font-size: 0.85rem;
                        font-weight: 700;'>
                🚀 DEMO - INVESTMENT PORTFOLIO TRACKER
            </div>
        </div>
        """, unsafe_allow_html=True)

        st.markdown("""
        <h1 style='text-align: center; font-size: 2.5rem; font-weight: 900; line-height: 1.2; margin-bottom: 1rem;'>
            <span style='color: #FFF;'>Consolidate your investments</span><br/>
            <span class='gradient-text'>in one place</span>
        </h1>
        <p style='text-align: center; font-size: 1rem; color: #888; margin-bottom: 2rem;'>
            Add your assets and visualize your portfolio with real-time prices.<br/>
            <strong style='color: #00FFA3;'>Data only persists during this session.</strong>
        </p>
        """, unsafe_allow_html=True)

        # Form
        st.markdown("""
        <div style='background: linear-gradient(135deg, rgba(0,255,163,0.05) 0%, rgba(59,130,246,0.05) 100%);
                    padding: 1.5rem;
                    border-radius: 1rem;
                    border: 1px solid #00FFA3;
                    margin-bottom: 1.5rem;'>
            <h3 style='color: #00FFA3; margin-top: 0; text-align: center; font-size: 1.2rem;'>
                📊 Add Your Assets
            </h3>
        </div>
        """, unsafe_allow_html=True)

        # Platform selector outside form
        platform = st.selectbox(
            "Platform",
            ["HAPI", "IBKR", "BINANCE", "PHANTOM", "TRII", "WENIA", "OTHER"],
            key="platform_select"
        )

        # Form
        with st.form("form_add", clear_on_submit=True):
            col_f1, col_f2 = st.columns(2)

            with col_f1:
                ticker = st.text_input(
                    "Ticker",
                    placeholder="AAPL, TSLA, BTC, ETH...",
                    help="For cryptos, you don't need to add -USD"
                )
                quantity = st.number_input(
                    "Quantity",
                    min_value=0.0001,
                    value=1.0,
                    step=1.0,
                    format="%.4f"
                )

            with col_f2:
                avg_price = st.number_input(
                    "Average Purchase Price (USD)",
                    min_value=0.01,
                    value=100.0,
                    step=1.0,
                    format="%.2f",
                    help="Your average cost basis"
                )
                total_calc = quantity * avg_price
                st.metric("Total Invested", f"${total_calc:,.2f}")

            submitted = st.form_submit_button("➕ Validate and Add", use_container_width=True)

            if submitted:
                if ticker and quantity > 0 and avg_price > 0:
                    with st.spinner(f"Validating {ticker}..."):
                        result = validate_and_normalize_ticker(ticker)

                    if result['valid']:
                        st.session_state.portfolio.append({
                            'ticker': result['ticker'],
                            'quantity': quantity,
                            'avg_price': avg_price,
                            'platform': platform,
                            'type': result.get('type', 'stock')
                        })
                        st.success(f"✅ {result['ticker']} added to portfolio")
                        st.rerun()
                    else:
                        st.error(f"❌ {result.get('error', 'Invalid ticker')}")
                else:
                    st.warning("⚠️ Please fill in all fields")

        # List of added assets
        if st.session_state.portfolio:
            st.markdown("### 📋 Added Assets")

            df_temp = pd.DataFrame(st.session_state.portfolio)
            df_temp['total'] = df_temp['quantity'] * df_temp['avg_price']

            st.dataframe(
                df_temp[['ticker', 'platform', 'quantity', 'avg_price', 'total']].style.format({
                    'quantity': '{:.4f}',
                    'avg_price': '${:.2f}',
                    'total': '${:.2f}'
                }),
                hide_index=True,
                use_container_width=True
            )

            total_general = df_temp['total'].sum()
            st.info(f"💰 **Total invested:** ${total_general:,.2f} in {len(st.session_state.portfolio)} assets")

            col_btn1, col_btn2 = st.columns(2)

            with col_btn1:
                if st.button("🗑️ Clear List", use_container_width=True):
                    st.session_state.portfolio = []
                    st.rerun()

            with col_btn2:
                if st.button("👀 View Dashboard", type="primary", use_container_width=True):
                    st.session_state.show_dashboard = True
                    st.rerun()

        # Features
        st.markdown("<div style='height: 40px;'></div>", unsafe_allow_html=True)

        col_f1, col_f2, col_f3 = st.columns(3)

        with col_f1:
            st.markdown("""
            <div style='background: #1A1A1A; padding: 1.5rem; border-radius: 1rem; border: 1px solid #333; text-align: center;'>
                <div style='font-size: 2rem; margin-bottom: 0.5rem;'>📈</div>
                <h4 style='color: #00FFA3; margin-bottom: 0.5rem;'>Live Prices</h4>
                <p style='color: #888; font-size: 0.85rem;'>Data from yfinance and CoinGecko</p>
            </div>
            """, unsafe_allow_html=True)

        with col_f2:
            st.markdown("""
            <div style='background: #1A1A1A; padding: 1.5rem; border-radius: 1rem; border: 1px solid #333; text-align: center;'>
                <div style='font-size: 2rem; margin-bottom: 0.5rem;'>🔒</div>
                <h4 style='color: #00FFA3; margin-bottom: 0.5rem;'>No Database</h4>
                <p style='color: #888; font-size: 0.85rem;'>Data only in your session</p>
            </div>
            """, unsafe_allow_html=True)

        with col_f3:
            st.markdown("""
            <div style='background: #1A1A1A; padding: 1.5rem; border-radius: 1rem; border: 1px solid #333; text-align: center;'>
                <div style='font-size: 2rem; margin-bottom: 0.5rem;'>⚡</div>
                <h4 style='color: #00FFA3; margin-bottom: 0.5rem;'>Multi-Platform</h4>
                <p style='color: #888; font-size: 0.85rem;'>HAPI, IBKR, Binance and more</p>
            </div>
            """, unsafe_allow_html=True)

        # Footer
        st.markdown("""
        <div style='text-align: center; margin-top: 3rem; padding: 2rem; border-top: 1px solid #333;'>
            <p style='color: #666; font-size: 0.85rem;'>
                Demo built with <strong>Python</strong>, <strong>Streamlit</strong> and <strong>Market APIs</strong><br/>
                <a href="https://github.com" style="color: #00FFA3;">View code on GitHub</a>
            </p>
        </div>
        """, unsafe_allow_html=True)


# ============================================================================
# EXECUTION
# ============================================================================
if __name__ == "__main__":
    main()
