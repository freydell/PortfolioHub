import pandas as pd
import gspread
from google.oauth2.service_account import Credentials
import os
import json
import time
from datetime import datetime, timedelta
from pycoingecko import CoinGeckoAPI
import yfinance as yf

# --- CONFIGURACIÓN ---
SHEET_ID = "1Ho60bpw8w7L4XFkFmYtDX89LNDEgdNiiU9EQSZDOoxI"
SHEET_DB = "db_precios"

MAPEO_COINGECKO = {
    'NOS-USD': 'nosana', 'SHDW-USD': 'genesysgo-shadow', 
    'JUP-USD': 'jupiter-exchange-solana', 'JTO-USD': 'jito-governance-token',
    'SOL-USD': 'solana', 'BTC-USD': 'bitcoin', 'ETH-USD': 'ethereum'
}

cg = CoinGeckoAPI()

# --- AUTENTICACIÓN GOOGLE (CORREGIDA PARA ROBOT) ---
def conectar_google():
    scope = ["https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive"]
    
    # 1. Intentamos leer desde la Variable de Entorno (GitHub Actions)
    creds_json = os.environ.get("GCP_SERVICE_ACCOUNT")
    
    if creds_json:
        # Si estamos en la nube (GitHub), usamos el secreto
        creds_dict = json.loads(creds_json)
        creds = Credentials.from_service_account_info(creds_dict, scopes=scope)
    else:
        # 2. Fallback: Intentamos leer archivo local (Tu PC)
        try:
            creds = Credentials.from_service_account_file("credentials.json", scopes=scope)
        except Exception:
            # Si falla todo, lanzamos error claro
            print("❌ ERROR CRÍTICO DE CREDENCIALES")
            print("No se encontró la variable de entorno 'GCP_SERVICE_ACCOUNT' ni el archivo 'credentials.json'.")
            raise

    return gspread.authorize(creds)

# --- CARGAR HISTORIA EXISTENTE ---
def cargar_db_actual(sheet):
    try:
        data = sheet.get_all_values()
        if len(data) < 2:
            return set()
        df = pd.DataFrame(data[1:], columns=['fecha', 'ticker', 'precio_cierre'])
        # Clave única: FECHA_TICKER
        existentes = set(
            (str(row['fecha']).strip() + "_" + str(row['ticker']).strip()) 
            for _, row in df.iterrows()
        )
        return existentes
    except Exception as e:
        print(f"⚠️ Error leyendo DB actual: {e}")
        return set()

def get_last_date_from_set(ticker, existing_keys):
    """Busca la fecha más reciente para un ticker específico."""
    fechas = []
    for key in existing_keys:
        if key.endswith(f"_{ticker}"):
            date_part = key.split('_')[0]
            try:
                fechas.append(datetime.strptime(date_part, '%Y-%m-%d'))
            except:
                pass
    
    if fechas:
        return max(fechas) + timedelta(days=1)
    return datetime(2025, 1, 1)

# --- FETCHERS ---
def fetch_coingecko_history(ticker, start_date):
    coin_id = MAPEO_COINGECKO.get(ticker)
    if not coin_id: return pd.DataFrame()
    
    if start_date.date() > datetime.now().date():
        return pd.DataFrame()

    try:
        days_diff = (datetime.now() - start_date).days
        if days_diff <= 0: days_diff = 1 
        
        # Descarga
        data = cg.get_coin_market_chart_by_id(id=coin_id, vs_currency='usd', days=days_diff)
        prices = data.get('prices', [])
        if not prices: return pd.DataFrame()

        df = pd.DataFrame(prices, columns=['timestamp', 'price'])
        df['fecha'] = pd.to_datetime(df['timestamp'], unit='ms')
        
        # APLANAR DATOS (1 Precio por día)
        df['fecha_str'] = df['fecha'].dt.strftime('%Y-%m-%d')
        df = df.sort_values('fecha').groupby('fecha_str').tail(1) # Último precio del día
        
        # Filtro fecha
        df = df[pd.to_datetime(df['fecha_str']) >= start_date]
        
        return df[['fecha_str', 'price']].rename(columns={'price': 'precio_cierre', 'fecha_str': 'fecha'})
    except Exception as e:
        print(f"❌ Error CG {ticker}: {e}")
        return pd.DataFrame()

def fetch_stock_history_yfinance(ticker, start_date):
    if start_date.date() > datetime.now().date():
        return pd.DataFrame()

    try:
        end_date = datetime.now() + timedelta(days=1)
        df = yf.download(ticker, start=start_date, end=end_date, progress=False)
        
        if df.empty: return pd.DataFrame()
        
        # Limpieza MultiIndex
        if isinstance(df.columns, pd.MultiIndex):
            try:
                # Intentamos obtener 'Close' o 'Adj Close'
                if 'Close' in df.columns.get_level_values(0):
                    df = df['Close']
                elif 'Adj Close' in df.columns.get_level_values(0):
                    df = df['Adj Close']
                else:
                    df = df.iloc[:, 0] # Fallback: primera columna
            except:
                df = df.iloc[:, 0]

        df = df.reset_index()
        df.columns = ['fecha', 'precio_cierre']
        df['fecha'] = pd.to_datetime(df['fecha']).dt.strftime('%Y-%m-%d')
        
        return df
    except Exception as e:
        print(f"❌ Error Yahoo {ticker}: {e}")
        return pd.DataFrame()

# --- PROCESO PRINCIPAL ---
def update_prices():
    print("🤖 Iniciando Robot V5 (Corrección Auth)...")
    
    try:
        client = conectar_google()
        sheet_db = client.open_by_key(SHEET_ID).worksheet(SHEET_DB)
    except Exception as e:
        print(f"🔥 Error conectando a Google: {e}")
        return
    
    print("📚 Leyendo base de datos actual...")
    claves_existentes = cargar_db_actual(sheet_db)
    print(f"   -> {len(claves_existentes)} registros históricos detectados.")

    # Lista de Tickers
    tickers_interes = list(MAPEO_COINGECKO.keys()) + [
        "HIMS", "QSI", "TSLA", "OKLO", "STKE", "HOOD", "AAPL", "PLTR", "NKE", "NU", "AMZN"
    ]
    
    nuevos_registros = []

    for ticker in tickers_interes:
        start_date = get_last_date_from_set(ticker, claves_existentes)
        
        if start_date.date() > datetime.now().date():
            print(f"✅ {ticker} al día.")
            continue

        print(f"📥 Buscando {ticker} desde {start_date.date()}... ")
        
        df_new = pd.DataFrame()
        if ticker in MAPEO_COINGECKO:
            df_new = fetch_coingecko_history(ticker, start_date)
        else:
            df_new = fetch_stock_history_yfinance(ticker, start_date)
            
        if not df_new.empty:
            count = 0
            for _, row in df_new.iterrows():
                fecha_str = str(row['fecha'])
                precio = float(row['precio_cierre'])
                clave_unica = f"{fecha_str}_{ticker}"
                
                if clave_unica not in claves_existentes and precio > 0:
                    nuevos_registros.append([fecha_str, ticker, precio])
                    claves_existentes.add(clave_unica)
                    count += 1
            
            if count > 0:
                print(f"   ✨ {count} nuevos.")
            else:
                print("   💤 Datos ya existían.")
        else:
            print("   ⚠️ Sin datos nuevos.")

    if nuevos_registros:
        print(f"💾 Guardando {len(nuevos_registros)} registros...")
        try:
            sheet_db.append_rows(nuevos_registros)
            print("🎉 ¡Sincronización Completada!")
        except Exception as e:
            print(f"❌ Error guardando: {e}")
    else:
        print("👍 Todo actualizado.")

if __name__ == "__main__":
    update_prices()