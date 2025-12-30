import yfinance as yf
from pycoingecko import CoinGeckoAPI
import pandas as pd
import requests # Necesario para el disfraz

cg = CoinGeckoAPI()

MAPEO_COINGECKO = {
    'NOS-USD': 'nosana',
    'SHDW-USD': 'genesysgo-shadow', 
    'JUP-USD': 'jupiter-exchange-solana',
    'JTO-USD': 'jito-governance-token',
    'SOL-USD': 'solana',
    'BTC-USD': 'bitcoin'
}

def crear_sesion_camuflada():
    """Crea una sesión que simula ser un navegador Chrome"""
    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    })
    return session

def obtener_trm_actual():
    try:
        session = crear_sesion_camuflada()
        # Pasamos la sesión al Ticker
        trm = yf.Ticker("COP=X", session=session).fast_info.get('last_price')
        if not trm:
             # Fallback histórico
             trm = yf.Ticker("COP=X", session=session).history(period="1d")['Close'].iloc[-1]
        return float(trm)
    except:
        return 4150.0

def obtener_precios(df_inventario):
    print("📡 Consultando precios...")
    precios = {}
    tickers = df_inventario['ticker'].unique()
    
    # Preparamos el camuflaje
    session = crear_sesion_camuflada()
    
    # 1. YAHOO FINANCE
    lista_yf = [t for t in tickers if t not in ['NOS-USD', 'SHDW-USD', 'JUP-USD', 'JTO-USD']]
    
    for t in lista_yf:
        try:
            # Inyectamos la sesión aquí
            ticker_obj = yf.Ticker(t, session=session)
            
            # Intento 1: Fast Info
            price = ticker_obj.fast_info.get('last_price')
            
            # Intento 2: History (Respaldo)
            if price is None or str(price) == 'nan':
                 hist = ticker_obj.history(period="1d")
                 if not hist.empty:
                     price = hist['Close'].iloc[-1]
            
            if price and str(price) != 'nan':
                precios[t] = float(price)
            else:
                precios[t] = 0.0
                
        except Exception as e:
            # ESTO ES CLAVE: Si falla en nube, queremos saber por qué.
            # Puedes descomentar la siguiente línea si quieres ver el error en la web:
            # import streamlit as st; st.error(f"Error con {t}: {e}")
            print(f"Error con {t}: {e}")
            precios[t] = 0.0

    # 2. COINGECKO (Igual que antes)
    faltantes = [t for t in tickers if t not in precios]
    if faltantes:
        ids_cg = [MAPEO_COINGECKO.get(t, t.lower()) for t in faltantes if MAPEO_COINGECKO.get(t, t.lower())]
        if ids_cg:
            try:
                data_cg = cg.get_price(ids=ids_cg, vs_currencies='usd')
                for t in faltantes:
                    cg_id = MAPEO_COINGECKO.get(t, t.lower())
                    if cg_id in data_cg:
                        precios[t] = data_cg[cg_id]['usd']
            except:
                pass

    df_inventario['precio_market'] = df_inventario['ticker'].map(precios).fillna(0.0)
    df_inventario['valor_usd'] = df_inventario['cantidad'] * df_inventario['precio_market']
    
    return df_inventario