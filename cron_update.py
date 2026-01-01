import pandas as pd
import gspread
from google.oauth2.service_account import Credentials
import os
import json
import time
import requests
from datetime import datetime, timedelta
from pycoingecko import CoinGeckoAPI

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

# --- AUTENTICACIÓN ---
def conectar_google():
    creds_json = os.environ.get("GCP_SERVICE_ACCOUNT")
    if creds_json:
        creds_dict = json.loads(creds_json)
        creds = Credentials.from_service_account_info(creds_dict, scopes=["https://www.googleapis.com/auth/spreadsheets"])
    else:
        creds = Credentials.from_service_account_file("credentials.json", scopes=["https://www.googleapis.com/auth/spreadsheets"])
    return gspread.authorize(creds)

def obtener_finnhub_key():
    key = os.environ.get("FINNHUB_KEY", "")
    return key.strip() # Quitamos espacios en blanco por seguridad

# --- FUNCIONES DE DESCARGA ---
def fetch_finnhub_history(ticker, start_date, end_date):
    api_key = obtener_finnhub_key()
    ts_start = int(start_date.timestamp())
    ts_end = int(end_date.timestamp()) + 86400
    
    url = f"https://finnhub.io/api/v1/stock/candle?symbol={ticker}&resolution=D&from={ts_start}&to={ts_end}&token={api_key}"
    try:
        r = requests.get(url)
        data = r.json()
        
        # Finnhub devuelve 's': 'ok' si todo bien, o 'no_data' / error
        if data.get('s') == 'ok':
            df = pd.DataFrame({'fecha': pd.to_datetime(data['t'], unit='s'), 'ticker': ticker, 'precio_cierre': data['c']})
            return df
        else:
            # Aquí capturamos por qué fallan las acciones
            print(f"⚠️ Finnhub {ticker} respondió: {data}")
    except Exception as e:
        print(f"❌ Error Conexión Finnhub {ticker}: {e}")
    return pd.DataFrame()

def fetch_coingecko_history(ticker, start_date):
    # CORRECCIÓN 1: Límite estricto de 365 días para Free Tier
    limite_free_tier = datetime.now() - timedelta(days=364)
    
    if start_date < limite_free_tier:
        print(f"⏳ Ajustando fecha {ticker} al límite de 365 días (Restricción API Gratis).")
        start_date = limite_free_tier

    days = (datetime.now() - start_date).days + 2
    cg_id = MAPEO_COINGECKO.get(ticker)
    
    if not cg_id: return pd.DataFrame()
    
    try:
        data = cg.get_coin_market_chart_by_id(id=cg_id, vs_currency='usd', days=days)
        if 'prices' in data:
            df = pd.DataFrame(data['prices'], columns=['timestamp', 'precio_cierre'])
            df['fecha'] = pd.to_datetime(df['timestamp'], unit='ms').dt.normalize()
            df['ticker'] = ticker
            return df[df['fecha'] >= start_date][['fecha', 'ticker', 'precio_cierre']]
        else:
             print(f"⚠️ CoinGecko {ticker} error: {data}")
    except Exception as e:
        # Imprimimos el error pero no rompemos el ciclo
        print(f"❌ Error CoinGecko {ticker}: {e}")
    return pd.DataFrame()

# --- MAIN ---
def main():
    print("🤖 Iniciando Robot (V2.0 - Corrección Fechas)...")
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
    print(f"✅ Activos a buscar: {tickers_activos}")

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
        if not df_db.empty and ticker in df_db['ticker'].values:
            ultima_fecha = df_db[df_db['ticker'] == ticker]['fecha'].max()
            start_date = ultima_fecha + timedelta(days=1) if pd.notna(ultima_fecha) else datetime(2025, 1, 1)
        else:
            start_date = datetime(2025, 1, 1)
            
        if start_date > hoy:
            continue
            
        print(f"📥 Descargando {ticker} desde {start_date.date()}... ", end="")
        
        df_new = pd.DataFrame()
        if ticker in MAPEO_COINGECKO:
            df_new = fetch_coingecko_history(ticker, start_date)
        else:
            df_new = fetch_finnhub_history(ticker, start_date, hoy)
            time.sleep(1.0)
            
        if not df_new.empty:
            print(f"✅ ¡{len(df_new)} OK!")
            df_new['fecha_str'] = df_new['fecha'].dt.strftime('%Y-%m-%d')
            for _, row in df_new.iterrows():
                nuevos_registros.append([row['fecha_str'], row['ticker'], float(row['precio_cierre'])])
        else:
            print("⚠️ 0 datos.")

    if nuevos_registros:
        print(f"💾 Guardando {len(nuevos_registros)} registros...")
        sheet_db.append_rows(nuevos_registros)
        print("🎉 ¡Base de datos actualizada!")
    else:
        print("💤 Sin datos nuevos.")

if __name__ == "__main__":
    main()