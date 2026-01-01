import pandas as pd
import gspread
from google.oauth2.service_account import Credentials
import os
import json
import time
import requests
from datetime import datetime, timedelta
from pycoingecko import CoinGeckoAPI
# ESTE CODIGO SE EJECUTA EN GITHUB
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
    # En GitHub Actions, el JSON de credenciales viene como texto en una variable de entorno
    creds_json = os.environ.get("GCP_SERVICE_ACCOUNT")
    
    if creds_json:
        creds_dict = json.loads(creds_json)
        creds = Credentials.from_service_account_info(creds_dict, scopes=["https://www.googleapis.com/auth/spreadsheets"])
    else:
        # Fallback local (por si quieres probarlo en tu PC)
        creds = Credentials.from_service_account_file("credentials.json", scopes=["https://www.googleapis.com/auth/spreadsheets"])
    
    return gspread.authorize(creds)

def obtener_finnhub_key():
    return os.environ.get("FINNHUB_KEY", "")

# --- FUNCIONES DE DESCARGA (API) ---
def fetch_finnhub_history(ticker, start_date, end_date):
    api_key = obtener_finnhub_key()
    ts_start = int(start_date.timestamp())
    ts_end = int(end_date.timestamp()) + 86400
    
    url = f"https://finnhub.io/api/v1/stock/candle?symbol={ticker}&resolution=D&from={ts_start}&to={ts_end}&token={api_key}"
    try:
        r = requests.get(url)
        data = r.json()
        if data.get('s') == 'ok':
            df = pd.DataFrame({'fecha': pd.to_datetime(data['t'], unit='s'), 'ticker': ticker, 'precio_cierre': data['c']})
            return df
    except Exception as e:
        print(f"Error Finnhub {ticker}: {e}")
    return pd.DataFrame()

def fetch_coingecko_history(ticker, start_date):
    days = (datetime.now() - start_date).days + 2
    cg_id = MAPEO_COINGECKO.get(ticker)
    if not cg_id: return pd.DataFrame()
    
    try:
        data = cg.get_coin_market_chart_by_id(id=cg_id, vs_currency='usd', days=days)
        df = pd.DataFrame(data['prices'], columns=['timestamp', 'precio_cierre'])
        df['fecha'] = pd.to_datetime(df['timestamp'], unit='ms').dt.normalize()
        df['ticker'] = ticker
        # Filtrar desde la fecha solicitada
        return df[df['fecha'] >= start_date][['fecha', 'ticker', 'precio_cierre']]
    except Exception as e:
        print(f"Error CG {ticker}: {e}")
    return pd.DataFrame()

# --- PROCESO PRINCIPAL ---
def main():
    print("🤖 Iniciando Robot de Precios...")
    client = conectar_google()
    
    # 1. Leer Activos
    sheet_trx = client.open_by_key(SHEET_ID).worksheet(SHEET_TRX)
    data_trx = sheet_trx.get_all_values()
    df_trx = pd.DataFrame(data_trx[1:], columns=[h.strip() for h in data_trx[0]])
    
    # --- AGREGA ESTA LÍNEA DE CORRECCIÓN AQUÍ ABAJO 👇 ---
    # Convertimos todos los encabezados a minúsculas para evitar errores (Ticker -> ticker)
    df_trx.columns = [c.lower().strip() for c in df_trx.columns]
    # -----------------------------------------------------

    # Imprimimos para verificar (esto saldrá en el log si vuelve a fallar)
    print(f"Columnas detectadas en Excel: {df_trx.columns.tolist()}")

    # Ahora sí buscamos 'ticker' seguro
    if 'ticker' not in df_trx.columns:
        print("❌ ERROR CRÍTICO: No encuentro la columna 'ticker' en tu hoja de Excel.")
        print("Por favor verifica que en la fila 1 de 'Hoja 5' tengas una columna llamada 'Ticker'.")
        return

    tickers_activos = df_trx['ticker'].astype(str).str.upper().str.strip().unique()
    
    # 2. Leer DB Actual
    sheet_db = client.open_by_key(SHEET_ID).worksheet(SHEET_DB)
    data_db = sheet_db.get_all_values()
    
    if len(data_db) > 1:
        df_db = pd.DataFrame(data_db[1:], columns=['fecha', 'ticker', 'precio_cierre'])
        df_db['fecha'] = pd.to_datetime(df_db['fecha'])
    else:
        df_db = pd.DataFrame(columns=['fecha', 'ticker', 'precio_cierre'])

    nuevos_registros = []
    hoy = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0)
    
    for ticker in tickers_activos:
        # Calcular fecha de inicio (Gap detection)
        if not df_db.empty and ticker in df_db['ticker'].values:
            ultima_fecha = df_db[df_db['ticker'] == ticker]['fecha'].max()
            start_date = ultima_fecha + timedelta(days=1)
        else:
            start_date = datetime(2025, 1, 1) # Backfill inicial
            
        if start_date > hoy:
            print(f"✅ {ticker} está al día.")
            continue
            
        print(f"📥 Descargando {ticker} desde {start_date.date()}...")
        
        if ticker in MAPEO_COINGECKO:
            df_new = fetch_coingecko_history(ticker, start_date)
        else:
            df_new = fetch_finnhub_history(ticker, start_date, hoy)
            time.sleep(0.5) # Respetar límites Finnhub
            
        if not df_new.empty:
            df_new['fecha_str'] = df_new['fecha'].dt.strftime('%Y-%m-%d')
            for _, row in df_new.iterrows():
                nuevos_registros.append([row['fecha_str'], row['ticker'], row['precio_cierre']])

    # 3. Guardar
    if nuevos_registros:
        print(f"💾 Guardando {len(nuevos_registros)} registros nuevos...")
        sheet_db.append_rows(nuevos_registros)
        print("🎉 ¡Base de datos actualizada con éxito!")
    else:
        print("💤 Nada nuevo para guardar hoy.")

if __name__ == "__main__":
    main()