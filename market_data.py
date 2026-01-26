import pandas as pd
import requests
import streamlit as st
from pycoingecko import CoinGeckoAPI
import yfinance as yf
import logging

logger = logging.getLogger(__name__)

cg = CoinGeckoAPI()

# ============================================================================
# MAPEO DE CRIPTOMONEDAS - Acepta con o sin sufijo -USD
# ============================================================================
CRIPTOS_COINGECKO = {
    # Ticker sin sufijo → ID de CoinGecko
    'BTC': 'bitcoin',
    'ETH': 'ethereum',
    'SOL': 'solana',
    'XRP': 'ripple',
    'ADA': 'cardano',
    'DOGE': 'dogecoin',
    'DOT': 'polkadot',
    'MATIC': 'matic-network',
    'LINK': 'chainlink',
    'AVAX': 'avalanche-2',
    'UNI': 'uniswap',
    'ATOM': 'cosmos',
    'LTC': 'litecoin',
    'BCH': 'bitcoin-cash',
    'NEAR': 'near',
    'APT': 'aptos',
    'ARB': 'arbitrum',
    'OP': 'optimism',
    'FIL': 'filecoin',
    'HBAR': 'hedera-hashgraph',
    'VET': 'vechain',
    'ALGO': 'algorand',
    'ICP': 'internet-computer',
    'SAND': 'the-sandbox',
    'MANA': 'decentraland',
    'AXS': 'axie-infinity',
    'AAVE': 'aave',
    'MKR': 'maker',
    'CRV': 'curve-dao-token',
    'SNX': 'havven',
    'COMP': 'compound-governance-token',
    'LDO': 'lido-dao',
    'RPL': 'rocket-pool',
    'GMX': 'gmx',
    'PEPE': 'pepe',
    'SHIB': 'shiba-inu',
    'BONK': 'bonk',
    'WIF': 'dogwifcoin',
    # Solana ecosystem
    'JUP': 'jupiter-exchange-solana',
    'JTO': 'jito-governance-token',
    'NOS': 'nosana',
    'SHDW': 'genesysgo-shadow',
    'RAY': 'raydium',
    'ORCA': 'orca',
    'MNGO': 'mango-markets',
    # Stablecoins (precio ~1 USD)
    'USDT': 'tether',
    'USDC': 'usd-coin',
    'DAI': 'dai',
    'BUSD': 'binance-usd',
}


def normalizar_ticker_cripto(ticker):
    """
    Normaliza un ticker de cripto.
    Acepta: BTC, BTC-USD, btc, Btc → retorna 'BTC'
    """
    clean = ticker.upper().strip()
    # Quitar sufijos comunes
    for suffix in ['-USD', '-USDT', '-PERP', '/USD', '/USDT']:
        if clean.endswith(suffix):
            clean = clean[:-len(suffix)]
    return clean


def es_cripto(ticker):
    """Detecta si un ticker es criptomoneda conocida"""
    ticker_normalizado = normalizar_ticker_cripto(ticker)
    return ticker_normalizado in CRIPTOS_COINGECKO


def obtener_api_key():
    if "FINNHUB_KEY" in st.secrets:
        return st.secrets["FINNHUB_KEY"]
    elif "general" in st.secrets and "FINNHUB_API_KEY" in st.secrets["general"]:
        return st.secrets["general"]["FINNHUB_API_KEY"]
    else:
        return "TU_LLAVE_PEGADA_AQUI_SOLO_COMO_ULTIMO_RECURSO"


def obtener_trm_actual():
    """Consulta TRM oficial del Banco de la República de Colombia"""
    try:
        url = "https://www.datos.gov.co/resource/32sa-8pi3.json"
        params = {
            "$limit": 1,
            "$order": "vigenciadesde DESC"
        }
        response = requests.get(url, params=params, timeout=5)
        data = response.json()

        if data and len(data) > 0:
            trm = float(data[0]['valor'])
            logger.info(f"TRM actualizada: ${trm:,.2f}")
            return trm
        else:
            raise ValueError("API no retorno datos")

    except Exception as e:
        logger.warning(f"Error obteniendo TRM: {e}. Usando fallback.")
        return 4100.0  # Fallback razonable


def obtener_precio_finnhub(ticker, api_key):
    """Consulta oficial a Finnhub (mercado US)"""
    try:
        url = f"https://finnhub.io/api/v1/quote?symbol={ticker}&token={api_key}"
        response = requests.get(url, timeout=5)
        data = response.json()

        if 'c' in data and data['c'] > 0:
            logger.info(f"Finnhub: {ticker} = ${data['c']}")
            return float(data['c'])
        else:
            return 0.0
    except Exception as e:
        logger.error(f"Error Finnhub ({ticker}): {str(e)}")
        return 0.0


def obtener_precio_yfinance(ticker, sufijos_intentar=None):
    """
    Consulta precio via yfinance con fallback de sufijos.

    Args:
        ticker: str - Ticker a buscar
        sufijos_intentar: list - Lista de sufijos a probar si el directo falla
                         Default: ['', '.CL'] (directo, luego Colombia)

    Returns:
        tuple: (precio, ticker_encontrado) - precio=0 si no se encuentra
    """
    if sufijos_intentar is None:
        sufijos_intentar = ['', '.CL']  # Directo, luego Colombia

    ticker_clean = ticker.upper().strip()

    for sufijo in sufijos_intentar:
        ticker_intentar = f"{ticker_clean}{sufijo}"
        try:
            stock = yf.Ticker(ticker_intentar)

            # Intentar obtener precio de varias formas
            price = None

            # Método 1: fast_info (más rápido)
            try:
                price = stock.fast_info.get('lastPrice', 0)
            except:
                pass

            # Método 2: info (más completo pero más lento)
            if not price or price <= 0:
                try:
                    info = stock.info
                    price = info.get('currentPrice') or info.get('regularMarketPrice') or info.get('previousClose')
                except:
                    pass

            if price and price > 0:
                logger.info(f"yfinance: {ticker_intentar} = ${price}")
                return float(price), ticker_intentar

        except Exception as e:
            logger.debug(f"yfinance error para {ticker_intentar}: {e}")
            continue

    return 0.0, ticker_clean


def obtener_precio_coingecko(ticker):
    """
    Obtiene precio de cripto via CoinGecko.
    Acepta ticker con o sin sufijo -USD.
    """
    ticker_normalizado = normalizar_ticker_cripto(ticker)

    if ticker_normalizado not in CRIPTOS_COINGECKO:
        return 0.0

    try:
        cg_id = CRIPTOS_COINGECKO[ticker_normalizado]
        data = cg.get_price(ids=[cg_id], vs_currencies='usd')

        if cg_id in data and 'usd' in data[cg_id]:
            precio = data[cg_id]['usd']
            logger.info(f"CoinGecko: {ticker} ({cg_id}) = ${precio}")
            return float(precio)
    except Exception as e:
        logger.error(f"Error CoinGecko ({ticker}): {str(e)}")

    return 0.0


def obtener_precio_ticker(ticker):
    """
    Obtiene el precio de un ticker usando la cadena de fallbacks:

    1. Si es cripto conocida → CoinGecko
    2. Si es acción → Finnhub (mercado US)
    3. Si Finnhub = 0 → yfinance (directo)
    4. Si yfinance = 0 → yfinance con .CL (Colombia)

    Args:
        ticker: str - El ticker a consultar (ej: 'AAPL', 'BTC', 'PFBCOLOM')

    Returns:
        dict: {'price': float, 'source': str, 'ticker_usado': str}
    """
    ticker_clean = ticker.upper().strip()

    # 1. CRIPTOMONEDAS - CoinGecko
    if es_cripto(ticker_clean):
        precio = obtener_precio_coingecko(ticker_clean)
        if precio > 0:
            return {
                'price': precio,
                'source': 'CoinGecko',
                'ticker_usado': ticker_clean
            }

    # 2. ACCIONES - Finnhub (mercado US)
    api_key = obtener_api_key()
    precio = obtener_precio_finnhub(ticker_clean, api_key)
    if precio > 0:
        return {
            'price': precio,
            'source': 'Finnhub',
            'ticker_usado': ticker_clean
        }

    # 3. FALLBACK - yfinance (directo y luego con .CL para Colombia)
    precio, ticker_encontrado = obtener_precio_yfinance(ticker_clean)
    if precio > 0:
        return {
            'price': precio,
            'source': 'yfinance',
            'ticker_usado': ticker_encontrado
        }

    # 4. No se encontró precio
    logger.warning(f"No se pudo obtener precio para {ticker_clean} en ninguna fuente")
    return {
        'price': 0.0,
        'source': 'none',
        'ticker_usado': ticker_clean
    }


def obtener_precios(df_inventario):
    """
    Obtiene precios para todos los tickers en el inventario.
    Usa la cadena de fallbacks: CoinGecko → Finnhub → yfinance

    Args:
        df_inventario: DataFrame con columna 'ticker'

    Returns:
        DataFrame con columnas adicionales: 'precio_market', 'valor_usd'
    """
    logger.info(f"Consultando precios para {len(df_inventario)} activos...")
    precios = {}
    fuentes = {}

    tickers = df_inventario['ticker'].unique()

    # Separar criptos de acciones para optimizar consultas
    tickers_cripto = [t for t in tickers if es_cripto(t)]
    tickers_acciones = [t for t in tickers if not es_cripto(t)]

    # 1. CRIPTOMONEDAS - Consulta batch a CoinGecko (más eficiente)
    if tickers_cripto:
        logger.info(f"Procesando {len(tickers_cripto)} criptomonedas...")
        try:
            # Obtener IDs de CoinGecko
            ids_cg = []
            ticker_to_id = {}
            for t in tickers_cripto:
                t_norm = normalizar_ticker_cripto(t)
                if t_norm in CRIPTOS_COINGECKO:
                    cg_id = CRIPTOS_COINGECKO[t_norm]
                    ids_cg.append(cg_id)
                    ticker_to_id[t] = cg_id

            if ids_cg:
                data_cg = cg.get_price(ids=ids_cg, vs_currencies='usd')
                for t, cg_id in ticker_to_id.items():
                    if cg_id in data_cg and 'usd' in data_cg[cg_id]:
                        precios[t] = data_cg[cg_id]['usd']
                        fuentes[t] = 'CoinGecko'
                        logger.info(f"CoinGecko: {t} = ${precios[t]}")
        except Exception as e:
            logger.error(f"Error batch CoinGecko: {str(e)}")
            # Fallback individual si falla el batch
            for t in tickers_cripto:
                if t not in precios:
                    precio = obtener_precio_coingecko(t)
                    if precio > 0:
                        precios[t] = precio
                        fuentes[t] = 'CoinGecko'

    # 2. ACCIONES - Finnhub + fallback yfinance
    if tickers_acciones:
        logger.info(f"Procesando {len(tickers_acciones)} acciones...")
        api_key = obtener_api_key()

        for t in tickers_acciones:
            clean_ticker = t.strip().upper()

            # Intentar Finnhub primero
            price = obtener_precio_finnhub(clean_ticker, api_key)
            if price > 0:
                precios[t] = price
                fuentes[t] = 'Finnhub'
            else:
                # Fallback a yfinance
                price, ticker_usado = obtener_precio_yfinance(clean_ticker)
                if price > 0:
                    precios[t] = price
                    fuentes[t] = f'yfinance ({ticker_usado})'
                    logger.info(f"Fallback yfinance exitoso: {t} -> {ticker_usado} = ${price}")
                else:
                    precios[t] = 0.0
                    fuentes[t] = 'none'
                    logger.warning(f"Sin precio disponible para: {t}")

    # Mapeo final al DataFrame
    df_inventario['precio_market'] = df_inventario['ticker'].map(precios).fillna(0.0)
    df_inventario['valor_usd'] = df_inventario['cantidad'] * df_inventario['precio_market']

    # Log resumen
    tickers_sin_precio = [t for t, p in precios.items() if p == 0]
    if tickers_sin_precio:
        logger.warning(f"Tickers sin precio: {tickers_sin_precio}")

    return df_inventario


# ============================================================================
# COMPATIBILIDAD - Mantener mapeo antiguo para código legacy
# ============================================================================
MAPEO_COINGECKO = {
    'NOS-USD': 'nosana',
    'SHDW-USD': 'genesysgo-shadow',
    'JUP-USD': 'jupiter-exchange-solana',
    'JTO-USD': 'jito-governance-token',
    'SOL-USD': 'solana',
    'BTC-USD': 'bitcoin',
    'ETH-USD': 'ethereum'
}
