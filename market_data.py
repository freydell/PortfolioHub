import pandas as pd
import requests
import streamlit as st
from pycoingecko import CoinGeckoAPI

cg = CoinGeckoAPI()

# Mapeo Cripto (Esto sigue igual, funciona perfecto)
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
    # TRM Fija por seguridad o podrías usar una API de Forex.
    # Finnhub también da forex pero usa símbolos distintos (ej: OANDA:USD_COP)
    # Por estabilidad, dejemos un valor fijo o usa Yahoo solo para esto (menos riesgo de bloqueo al ser 1 sola llamada)
    return 4180.0 

def obtener_precio_finnhub(ticker, api_key):
    """Consulta oficial a Finnhub"""
    try:
        # Finnhub espera tickers limpios: TSLA, AAPL.
        # Si tienes tickers raros, podría fallar, pero para stocks USA es perfecto.
        url = f"https://finnhub.io/api/v1/quote?symbol={ticker}&token={api_key}"
        response = requests.get(url)
        data = response.json()
        
        # 'c' es el precio actual (Current price)
        if 'c' in data and data['c'] > 0:
            return float(data['c'])
        else:
            return 0.0
    except Exception as e:
        print(f"❌ Error Finnhub ({ticker}): {e}")
        return 0.0

def obtener_precios(df_inventario):
    print("📡 Consultando precios (Finnhub + CoinGecko)...")
    precios = {}
    api_key = obtener_api_key()
    
    tickers = df_inventario['ticker'].unique()
    
    # Separamos Cripto vs Acciones
    tickers_cripto = [t for t in tickers if t in MAPEO_COINGECKO]
    tickers_acciones = [t for t in tickers if t not in MAPEO_COINGECKO]
    
    # 1. ACCIONES (Vía Finnhub)
    if tickers_acciones:
        print(f"   🏢 Finnhub procesando: {tickers_acciones}")
        for t in tickers_acciones:
            # Quitamos espacios por si acaso
            clean_ticker = t.strip().upper()
            
            # Caso especial: Si usaste STKE en Yahoo, verifica si en Finnhub es igual.
            # Normalmente es igual.
            
            price = obtener_precio_finnhub(clean_ticker, api_key)
            if price > 0:
                precios[t] = price
                print(f"      ✅ {t}: ${price}")
            else:
                print(f"      ⚠️ {t}: No data en Finnhub")
                precios[t] = 0.0

    # 2. CRIPTOS (Vía CoinGecko)
    if tickers_cripto:
        # ... (Tu lógica de CoinGecko que ya funcionaba bien) ...
        try:
            ids_cg = [MAPEO_COINGECKO[t] for t in tickers_cripto]
            data_cg = cg.get_price(ids=ids_cg, vs_currencies='usd')
            for t in tickers_cripto:
                cg_id = MAPEO_COINGECKO[t]
                if cg_id in data_cg:
                    precios[t] = data_cg[cg_id]['usd']
        except:
            pass

    # Mapeo final
    df_inventario['precio_market'] = df_inventario['ticker'].map(precios).fillna(0.0)
    df_inventario['valor_usd'] = df_inventario['cantidad'] * df_inventario['precio_market']
    
    return df_inventario