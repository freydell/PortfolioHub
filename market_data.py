import yfinance as yf
from pycoingecko import CoinGeckoAPI
import pandas as pd

cg = CoinGeckoAPI()

MAPEO_COINGECKO = {
    'NOS-USD': 'nosana',
    'SHDW-USD': 'genesysgo-shadow', 
    'JUP-USD': 'jupiter-exchange-solana',
    'JTO-USD': 'jito-governance-token',
    'SOL-USD': 'solana',
    'BTC-USD': 'bitcoin'
}

def obtener_trm_actual():
    try:
        # Usamos fast_info para la TRM también, es más rápido
        trm = yf.Ticker("COP=X").fast_info.get('last_price')
        if not trm:
             trm = yf.Ticker("COP=X").history(period="1d")['Close'].iloc[-1]
        return float(trm)
    except:
        return 4150.0

def obtener_precios(df_inventario):
    print("📡 Consultando precios...")
    precios = {}
    tickers = df_inventario['ticker'].unique()
    
    # 1. YAHOO FINANCE (Método Individual - Compatible con la Nube)
    lista_yf = [t for t in tickers if t not in ['NOS-USD', 'SHDW-USD', 'JUP-USD', 'JTO-USD']]
    
    for t in lista_yf:
        try:
            # Este método 'fast_info' es el que arregla el problema de los ceros
            ticker_obj = yf.Ticker(t)
            price = ticker_obj.fast_info.get('last_price')
            
            # Fallback si fast_info falla
            if price is None or str(price) == 'nan':
                 hist = ticker_obj.history(period="1d")
                 if not hist.empty:
                     price = hist['Close'].iloc[-1]
            
            if price and str(price) != 'nan':
                precios[t] = float(price)
            else:
                precios[t] = 0.0
                
        except Exception as e:
            print(f"Error con {t}: {e}")
            precios[t] = 0.0

    # 2. COINGECKO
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