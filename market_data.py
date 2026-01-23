import pandas as pd
import requests
import streamlit as st
from pycoingecko import CoinGeckoAPI
import logging

logger = logging.getLogger(__name__)

cg = CoinGeckoAPI()

# Mapeo Cripto
MAPEO_COINGECKO = {
    'NOS-USD': 'nosana',
    'SHDW-USD': 'genesysgo-shadow', 
    'JUP-USD': 'jupiter-exchange-solana',
    'JTO-USD': 'jito-governance-token',
    'SOL-USD': 'solana',
    'BTC-USD': 'bitcoin',
    'ETH-USD': 'ethereum'
}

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
            logger.info(f"✅ TRM actualizada: ${trm:,.2f}")
            return trm
        else:
            raise ValueError("API no retornó datos")
            
    except Exception as e:
        logger.warning(f"⚠️ Error obteniendo TRM: {e}. Usando fallback.")
        return 4100.0  # Fallback razonable

def obtener_precio_finnhub(ticker, api_key):
    """Consulta oficial a Finnhub con logging"""
    try:
        url = f"https://finnhub.io/api/v1/quote?symbol={ticker}&token={api_key}"
        response = requests.get(url, timeout=5)
        data = response.json()
        
        if 'c' in data and data['c'] > 0:
            logger.info(f"Precio Finnhub obtenido: {ticker} = ${data['c']}")
            return float(data['c'])
        else:
            logger.warning(f"Finnhub sin datos para {ticker}: {data}")
            return 0.0
    except Exception as e:
        logger.error(f"Error Finnhub ({ticker}): {str(e)}")
        st.toast(f"⚠️ No se pudo obtener precio de {ticker}", icon="⚠️")
        return 0.0

def obtener_precios(df_inventario):
    logger.info(f"Consultando precios para {len(df_inventario)} activos...")
    precios = {}
    api_key = obtener_api_key()
    
    tickers = df_inventario['ticker'].unique()
    
    # Separamos Cripto vs Acciones
    tickers_cripto = [t for t in tickers if t in MAPEO_COINGECKO]
    tickers_acciones = [t for t in tickers if t not in MAPEO_COINGECKO]
    
    # 1. ACCIONES (Vía Finnhub)
    if tickers_acciones:
        logger.info(f"Procesando acciones: {tickers_acciones}")
        for t in tickers_acciones:
            clean_ticker = t.strip().upper()
            price = obtener_precio_finnhub(clean_ticker, api_key)
            if price > 0:
                precios[t] = price
            else:
                logger.warning(f"No se obtuvo precio para {t}")
                precios[t] = 0.0

    # 2. CRIPTOS (Vía CoinGecko)
    if tickers_cripto:
        try:
            ids_cg = [MAPEO_COINGECKO[t] for t in tickers_cripto]
            data_cg = cg.get_price(ids=ids_cg, vs_currencies='usd')
            for t in tickers_cripto:
                cg_id = MAPEO_COINGECKO[t]
                if cg_id in data_cg:
                    precios[t] = data_cg[cg_id]['usd']
                    logger.info(f"Precio CoinGecko: {t} = ${precios[t]}")
        except Exception as e:
            logger.error(f"Error CoinGecko: {str(e)}")

    # Mapeo final
    df_inventario['precio_market'] = df_inventario['ticker'].map(precios).fillna(0.0)
    df_inventario['valor_usd'] = df_inventario['cantidad'] * df_inventario['precio_market']
    
    return df_inventario