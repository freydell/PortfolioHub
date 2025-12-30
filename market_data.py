import yfinance as yf
from pycoingecko import CoinGeckoAPI
import pandas as pd
import requests
import time

cg = CoinGeckoAPI()

# --- MAPEO ESTRICTO DE CRIPTOS ---
# Todo lo que esté aquí, SE PIDE A COINGECKO.
# Lo que NO esté aquí, se asume que es ACCIÓN (Yahoo).
MAPEO_COINGECKO = {
    'NOS-USD': 'nosana',
    'SHDW-USD': 'genesysgo-shadow', 
    'JUP-USD': 'jupiter-exchange-solana',
    'JTO-USD': 'jito-governance-token',
    'SOL-USD': 'solana',
    'BTC-USD': 'bitcoin',
    'ETH-USD': 'ethereum'
}

def crear_sesion_camuflada():
    session = requests.Session()
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36'
    })
    return session

def obtener_trm_actual():
    try:
        session = crear_sesion_camuflada()
        trm = yf.Ticker("COP=X", session=session).fast_info.get('last_price')
        if not trm:
             trm = yf.Ticker("COP=X", session=session).history(period="1d")['Close'].iloc[-1]
        return float(trm)
    except:
        return 4150.0

def obtener_precios(df_inventario):
    print("📡 Consultando precios con Estrategia Segregada...")
    precios = {}
    tickers = df_inventario['ticker'].unique()
    
    # --- GRUPO 1: CRIPTOS (CoinGecko) ---
    # Identificamos cuáles de tus tickers están en el mapa de criptos
    tickers_cripto = [t for t in tickers if t in MAPEO_COINGECKO]
    
    if tickers_cripto:
        print(f"   🦎 CoinGecko consultando: {tickers_cripto}")
        try:
            ids_cg = [MAPEO_COINGECKO[t] for t in tickers_cripto]
            # Hacemos una sola llamada eficiente
            data_cg = cg.get_price(ids=ids_cg, vs_currencies='usd')
            
            for t in tickers_cripto:
                cg_id = MAPEO_COINGECKO[t]
                if cg_id in data_cg:
                    precios[t] = data_cg[cg_id]['usd']
                else:
                    precios[t] = 0.0 # No encontrado en CG
        except Exception as e:
            print(f"   ⚠️ Error masivo CoinGecko: {e}")
            # Si falla masivo, asignamos 0 temporalmente para no romper el script
            for t in tickers_cripto: precios[t] = 0.0

    # --- GRUPO 2: ACCIONES (Yahoo Finance) ---
    # Todo lo que no sea cripto, va a Yahoo
    tickers_acciones = [t for t in tickers if t not in MAPEO_COINGECKO]
    
    if tickers_acciones:
        print(f"   🟣 Yahoo Finance consultando: {tickers_acciones}")
        session = crear_sesion_camuflada()
        
        for t in tickers_acciones:
            try:
                # Pequeña pausa para no saturar y que nos bloqueen
                time.sleep(0.5) 
                
                ticker_obj = yf.Ticker(t, session=session)
                price = ticker_obj.fast_info.get('last_price')
                
                if price is None or str(price) == 'nan':
                     hist = ticker_obj.history(period="1d")
                     if not hist.empty:
                         price = hist['Close'].iloc[-1]
                
                if price and str(price) != 'nan':
                    precios[t] = float(price)
                else:
                    precios[t] = 0.0
            except Exception as e:
                print(f"   ❌ Error Yahoo con {t}: {e}")
                precios[t] = 0.0

    # Mapeo final
    df_inventario['precio_market'] = df_inventario['ticker'].map(precios).fillna(0.0)
    df_inventario['valor_usd'] = df_inventario['cantidad'] * df_inventario['precio_market']
    
    return df_inventario