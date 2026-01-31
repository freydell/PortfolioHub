"""
Market Data - Module for fetching market prices
Uses yfinance for stocks/ETFs and CoinGecko for cryptocurrencies.
"""

from pycoingecko import CoinGeckoAPI
import yfinance as yf
import logging

logger = logging.getLogger(__name__)

cg = CoinGeckoAPI()

# ============================================================================
# CRYPTOCURRENCY MAPPING
# ============================================================================
CRYPTO_COINGECKO = {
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
    'JUP': 'jupiter-exchange-solana',
    'JTO': 'jito-governance-token',
    'NOS': 'nosana',
    'SHDW': 'genesysgo-shadow',
    'RAY': 'raydium',
    'ORCA': 'orca',
    'MNGO': 'mango-markets',
    'USDT': 'tether',
    'USDC': 'usd-coin',
    'DAI': 'dai',
    'BNB': 'binancecoin',
}


def normalize_crypto_ticker(ticker):
    """
    Normalizes a crypto ticker.
    Accepts: BTC, BTC-USD, btc -> returns 'BTC'
    """
    clean = ticker.upper().strip()
    for suffix in ['-USD', '-USDT', '-PERP', '/USD', '/USDT']:
        if clean.endswith(suffix):
            clean = clean[:-len(suffix)]
    return clean


def is_crypto(ticker):
    """Detects if a ticker is a known cryptocurrency"""
    normalized = normalize_crypto_ticker(ticker)
    return normalized in CRYPTO_COINGECKO


def get_price_yfinance(ticker):
    """
    Fetches price via yfinance.

    Args:
        ticker: str - Ticker to fetch

    Returns:
        float: price or 0 if not found
    """
    ticker_clean = ticker.upper().strip()

    try:
        stock = yf.Ticker(ticker_clean)

        # Try to get price
        price = None

        # Method 1: fast_info
        try:
            price = stock.fast_info.get('lastPrice', 0)
        except Exception:
            pass

        # Method 2: info
        if not price or price <= 0:
            try:
                info = stock.info
                price = info.get('currentPrice') or info.get('regularMarketPrice') or info.get('previousClose')
            except Exception:
                pass

        if price and price > 0:
            logger.info(f"yfinance: {ticker_clean} = ${price}")
            return float(price)

    except Exception as e:
        logger.debug(f"yfinance error for {ticker_clean}: {e}")

    return 0.0


def get_price_coingecko(ticker):
    """
    Fetches crypto price via CoinGecko.
    Accepts ticker with or without -USD suffix.
    """
    normalized = normalize_crypto_ticker(ticker)

    if normalized not in CRYPTO_COINGECKO:
        return 0.0

    try:
        cg_id = CRYPTO_COINGECKO[normalized]
        data = cg.get_price(ids=[cg_id], vs_currencies='usd')

        if cg_id in data and 'usd' in data[cg_id]:
            price = data[cg_id]['usd']
            logger.info(f"CoinGecko: {ticker} ({cg_id}) = ${price}")
            return float(price)
    except Exception as e:
        logger.error(f"CoinGecko error ({ticker}): {str(e)}")

    return 0.0


def get_ticker_price(ticker):
    """
    Gets the price of a ticker using fallback chain:
    1. If known crypto -> CoinGecko
    2. If stock/ETF -> yfinance

    Args:
        ticker: str - The ticker to query

    Returns:
        dict: {'price': float, 'source': str}
    """
    ticker_clean = ticker.upper().strip()

    # 1. CRYPTOCURRENCIES - CoinGecko
    if is_crypto(ticker_clean):
        price = get_price_coingecko(ticker_clean)
        if price > 0:
            return {
                'price': price,
                'source': 'CoinGecko',
            }

    # 2. STOCKS/ETFs - yfinance
    price = get_price_yfinance(ticker_clean)
    if price > 0:
        return {
            'price': price,
            'source': 'yfinance',
        }

    # 3. Price not found
    logger.warning(f"Could not get price for {ticker_clean}")
    return {
        'price': 0.0,
        'source': 'none',
    }


def obtener_precios(df_inventory):
    """
    Fetches prices for all tickers in the inventory.
    Uses CoinGecko for cryptos and yfinance for stocks.

    Args:
        df_inventory: DataFrame with 'ticker' column

    Returns:
        DataFrame with additional columns: 'precio_market', 'valor_usd'
    """
    logger.info(f"Fetching prices for {len(df_inventory)} assets...")
    prices = {}

    tickers = df_inventory['ticker'].unique()

    # Separate cryptos from stocks
    crypto_tickers = [t for t in tickers if is_crypto(t)]
    stock_tickers = [t for t in tickers if not is_crypto(t)]

    # 1. CRYPTOCURRENCIES - Batch query to CoinGecko
    if crypto_tickers:
        logger.info(f"Processing {len(crypto_tickers)} cryptocurrencies...")
        try:
            cg_ids = []
            ticker_to_id = {}
            for t in crypto_tickers:
                t_norm = normalize_crypto_ticker(t)
                if t_norm in CRYPTO_COINGECKO:
                    cg_id = CRYPTO_COINGECKO[t_norm]
                    cg_ids.append(cg_id)
                    ticker_to_id[t] = cg_id

            if cg_ids:
                cg_data = cg.get_price(ids=cg_ids, vs_currencies='usd')
                for t, cg_id in ticker_to_id.items():
                    if cg_id in cg_data and 'usd' in cg_data[cg_id]:
                        prices[t] = cg_data[cg_id]['usd']
                        logger.info(f"CoinGecko: {t} = ${prices[t]}")
        except Exception as e:
            logger.error(f"CoinGecko batch error: {str(e)}")
            # Individual fallback
            for t in crypto_tickers:
                if t not in prices:
                    price = get_price_coingecko(t)
                    if price > 0:
                        prices[t] = price

    # 2. STOCKS/ETFs - yfinance
    if stock_tickers:
        logger.info(f"Processing {len(stock_tickers)} stocks/ETFs...")

        for t in stock_tickers:
            clean_ticker = t.strip().upper()
            price = get_price_yfinance(clean_ticker)
            if price > 0:
                prices[t] = price
            else:
                prices[t] = 0.0
                logger.warning(f"No price available for: {t}")

    # Map prices to DataFrame
    df_inventory['precio_market'] = df_inventory['ticker'].map(prices).fillna(0.0)
    df_inventory['valor_usd'] = df_inventory['cantidad'] * df_inventory['precio_market']

    # Log summary
    tickers_without_price = [t for t, p in prices.items() if p == 0]
    if tickers_without_price:
        logger.warning(f"Tickers without price: {tickers_without_price}")

    return df_inventory
