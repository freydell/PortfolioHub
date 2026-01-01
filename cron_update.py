import pandas as pd
import gspread
from google.oauth2.service_account import Credentials
import os
import json
import time
from datetime import datetime, timedelta
from pycoingecko import CoinGeckoAPI
import yfinance as yf # <--- La nueva arma secreta

# --- CONFIGURACIÓN ---
SHEET_ID = "1Ho60bpw8w7L4XFkFmYtDX89LNDEgdNiiU9EQSZDOoxI"
SHEET_TRX = "Hoja 5"
SHEET_DB = "db_precios"

MAPEO_COINGECKO = {
    'NOS-USD': 'nosana', 'SHDW-USD': 'genesysgo-shadow', 
    'JUP-USD': 'jupiter-exchange-solana', 'JTO-USD': 'jito-governance-token',
    'SOL-USD': 'solana', 'BTC-USD': 'bitcoin', 'ETH-USD': 'ethereum'
}

cg = CoinGeckoAPI()

# --- AUTENTICACIÓN GOOGLE ---
def conectar_google():
    creds_json = os.environ.get("GCP_SERVICE_ACCOUNT")
    if creds_json:
        creds_dict = json.loads(creds_json)
        creds = Credentials.from_service_account_info(creds_dict, scopes=["https://www.googleapis.com/auth/spreadsheets"])
    else:
        creds = Credentials.from_service_account_file("credentials.json", scopes=["https://www.googleapis.com/auth/spreadsheets"])
    return gspread.authorize(creds)

# --- FUNCIONES DE DESCARGA ---

def fetch_stock_history_yfinance(ticker, start_date):
    """Descarga historia usando Yahoo Finance (Funciona bien en GitHub Actions)."""
    try:
        # yfinance maneja los tickers crypto con sufijo -USD, pero las acciones normal
        # Si el ticker es cripto y llega aquí por error, lo intentamos arreglar, pero idealmente va a CoinGecko
        print(f"   👉 Consultando Yahoo Finance para {ticker}...")
        
        # Descarga masiva optimizada
        df = yf.download(ticker, start=start_date, end=datetime.now(), progress=False)
        
        if not df.empty:
            # yfinance devuelve MultiIndex en columnas a veces, simplificamos
            if isinstance(df.columns, pd.MultiIndex):
                df = df['Close'] # Tomamos solo el cierre
                df = df.reset_index() # Fecha pasa a ser columna
                df.columns = ['fecha', 'precio_cierre']
            else:
                df = df.reset_index()
                df = df[['Date', 'Close']]
                df.columns = ['fecha', 'precio_cierre']
            
            df['ticker'] = ticker
            # Asegurar formato fecha y limpieza de timezone
            df['fecha'] = pd.to_datetime(df['fecha']).dt.tz_localize(None).dt.normalize()
            return df
            
    except Exception as e:
        print(f"❌ Error Yahoo Finance {ticker}: {e}")
    
    return pd.DataFrame()

def fetch_coingecko_history(ticker, start_date):
    # Límite estricto de 365 días para Free Tier
    # Calculamos la diferencia en días
    dias_diferencia = (datetime.now() - start_date).days
    
    # Si pedimos más de 365, CoinGecko falla. Ajustamos a 365 exactos.
    if dias_diferencia >= 365:
        print(f"   ⏳ Limitando {ticker} a 365 días (Límite API).")
        days_param = '365' 
        # Ajustamos start_date solo para filtrar el resultado después, la API trae los últimos 365
        start_date = datetime.now() - timedelta(days=365) 
    else:
        days_param = str(dias_diferencia + 1) # +1 para asegurar el día de hoy

    cg_id = MAPEO_COINGECKO.get(ticker)
    if not cg_id: return pd.DataFrame()
    
    try:
        data = cg.get_coin_market_chart_by_id(id=cg_id, vs_currency='usd', days=days_param)
        if 'prices' in data:
            df = pd.DataFrame(data['prices'], columns=['timestamp', 'precio_cierre'])
            df['fecha'] = pd.to_datetime(df['timestamp'], unit='ms').dt.normalize()
            df['ticker'] = ticker
            return df[df['fecha'] >= start_date][['fecha', 'ticker', 'precio_cierre']]
    except Exception as e:
        print(f"❌ Error CoinGecko {ticker}: {e}")
    return pd.DataFrame()

# --- MAIN ---
def main():
    print("🤖 Iniciando Robot V3 (Yahoo Finance + CoinGecko Fix)...")
    client = conectar_google()
    
    # 1. Leer Activos
    sheet_trx = client.open_by_key(SHEET_ID).worksheet(SHEET_TRX)
    data_trx = sheet_trx.get_all_values()
    df_trx = pd.DataFrame(data_trx[1:], columns=[h.strip() for h in data_trx[0]])
    df_trx.columns = [c.lower().strip() for c in df_trx.columns]
    
    if 'ticker' not in df_trx.columns:
        print("❌ ERROR: No columna 'ticker'.")
        return

    tickers_activos = df_trx['ticker'].astype(str).str.upper().str.strip().unique()
    
    # 2. Leer DB
    sheet_db = client.open_by_key(SHEET_ID).worksheet(SHEET_DB)
    data_db = sheet_db.get_all_values()
    
    if len(data_db) > 1:
        df_db = pd.DataFrame(data_db[1:], columns=['fecha', 'ticker', 'precio_cierre'])
        df_db['fecha'] = pd.to_datetime(df_db['fecha'], errors='coerce')
    else:
        df_db = pd.DataFrame(columns=['fecha', 'ticker', 'precio_cierre'])

    nuevos_registros = []
    hoy = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    
    for ticker in tickers_activos:
        # Calcular fecha de inicio
        if not df_db.empty and ticker in df_db['ticker'].values:
            ultima_fecha = df_db[df_db['ticker'] == ticker]['fecha'].max()
            start_date = ultima_fecha + timedelta(days=1) if pd.notna(ultima_fecha) else datetime(2025, 1, 1)
        else:
            start_date = datetime(2025, 1, 1)
            
        if start_date > hoy:
            continue
            
        print(f"📥 Buscando {ticker} desde {start_date.date()}... ")
        
        df_new = pd.DataFrame()
        
        # ESTRATEGIA HÍBRIDA
        if ticker in MAPEO_COINGECKO:
            df_new = fetch_coingecko_history(ticker, start_date)
        else:
            # Acciones -> Yahoo Finance
            df_new = fetch_stock_history_yfinance(ticker, start_date)
            
        if not df_new.empty:
            print(f"   ✅ ¡{len(df_new)} días encontrados!")
            df_new['fecha_str'] = df_new['fecha'].dt.strftime('%Y-%m-%d')
            for _, row in df_new.iterrows():
                # Validación de seguridad: Precio debe ser positivo
                precio = float(row['precio_cierre'])
                if precio > 0:
                    nuevos_registros.append([row['fecha_str'], row['ticker'], precio])
        else:
            print("   ⚠️ No se encontraron datos.")

    if nuevos_registros:
        print(f"💾 Guardando {len(nuevos_registros)} registros en la nube...")
        # Loteamos por seguridad (Google Sheets a veces falla con muchos datos de golpe)
        chunk_size = 500
        for i in range(0, len(nuevos_registros), chunk_size):
            chunk = nuevos_registros[i:i + chunk_size]
            sheet_db.append_rows(chunk)
            print(f"   ... Lote {i // chunk_size + 1} guardado.")
        print("🎉 ¡Sincronización Completada!")
    else:
        print("💤 Todo está al día.")

if __name__ == "__main__":
    main()