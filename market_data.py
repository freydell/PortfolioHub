import yfinance as yf
from pycoingecko import CoinGeckoAPI
import pandas as pd

# Inicializamos la API de CoinGecko
cg = CoinGeckoAPI()

# Mapeo: Ticker en tu Excel -> ID en CoinGecko
MAPEO_COINGECKO = {
    'NOS-USD': 'nosana',
    'SHDW-USD': 'genesysgo-shadow', 
    'JUP-USD': 'jupiter-exchange-solana',
    'JTO-USD': 'jito-governance-token',
    'SOL-USD': 'solana',
    'BTC-USD': 'bitcoin'
}

def obtener_trm_actual():
    """Obtiene la tasa de cambio USD -> COP"""
    try:
        trm = yf.Ticker("COP=X").history(period="1d")['Close'].iloc[-1]
        print(f"🇨🇴 TRM Actual: ${trm:,.2f} COP")
        return trm
    except:
        print("⚠️ No se pudo obtener TRM, usando 4100 por defecto")
        return 4100.0

def obtener_precios(df_inventario):
    """Recibe tu inventario y le pega el precio de mercado"""
    print("📡 Consultando precios en internet...")
    precios = {}
    
    tickers = df_inventario['ticker'].unique()
    
    # 1. YAHOO FINANCE (Para Acciones y Criptos grandes)
    # Filtramos lo que NO sea exclusivo de CoinGecko
    lista_yf = [t for t in tickers if t not in ['NOS-USD', 'SHDW-USD', 'JUP-USD', 'JTO-USD']]
    
    if lista_yf:
        try:
            datos = yf.download(lista_yf, period="1d", progress=False)['Close']
            # Manejo si es 1 solo activo o varios
            if isinstance(datos, pd.DataFrame) and not datos.empty:
                 vals = datos.iloc[-1]
                 for t in lista_yf:
                     if t in vals:
                         precios[t] = float(vals[t])
            elif isinstance(datos, pd.Series) and not datos.empty:
                precios[lista_yf[0]] = float(datos.iloc[-1])
        except Exception as e:
            print(f"   ⚠️ Error menor en YFinance: {e}")

    # 2. COINGECKO (Para Small Caps en Solana)
    faltantes = [t for t in tickers if t not in precios]
    if faltantes:
        ids_cg = [MAPEO_COINGECKO.get(t, t.lower()) for t in faltantes]
        try:
            data_cg = cg.get_price(ids=ids_cg, vs_currencies='usd')
            for t in faltantes:
                cg_id = MAPEO_COINGECKO.get(t, t.lower())
                if cg_id in data_cg:
                    precios[t] = data_cg[cg_id]['usd']
                else:
                    precios[t] = 0.0
        except:
            print("   ⚠️ Error conectando con CoinGecko")

    # 3. Calcular Valores
    df_inventario['precio_market'] = df_inventario['ticker'].map(precios).fillna(0)
    df_inventario['valor_usd'] = df_inventario['cantidad'] * df_inventario['precio_market']
    
    return df_inventario