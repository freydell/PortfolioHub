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

# --- AUTENTICACIÓN GOOGLE ---
def conectar_google():
    scope = ["https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive"]
    try:
        if "gcp_service_account" in st.secrets:
             creds = Credentials.from_service_account_info(dict(st.secrets["gcp_service_account"]), scopes=scope)
        else:
             # Fallback para local o si usas json directo
             creds_json = os.environ.get("GCP_SERVICE_ACCOUNT")
             if creds_json:
                 creds_dict = json.loads(creds_json)
                 creds = Credentials.from_service_account_info(creds_dict, scopes=scope)
             else:
                 creds = Credentials.from_service_account_file("credentials.json", scopes=scope)
    except:
        creds = Credentials.from_service_account_file("credentials.json", scopes=scope)
    return gspread.authorize(creds)

# --- CARGAR HISTORIA EXISTENTE (PARA EVITAR DUPLICADOS) ---
def cargar_db_actual(sheet):
    try:
        data = sheet.get_all_values()
        if len(data) < 2:
            return set()
        df = pd.DataFrame(data[1:], columns=['fecha', 'ticker', 'precio_cierre'])
        # Creamos un set de identificadores únicos: "FECHA_TICKER"
        existentes = set(
            (str(row['fecha']).strip() + "_" + str(row['ticker']).strip()) 
            for _, row in df.iterrows()
        )
        return existentes
    except Exception as e:
        print(f"⚠️ Error leyendo DB actual: {e}")
        return set()

def get_last_date_from_set(ticker, existing_keys):
    """Busca la fecha más reciente en el set de claves existentes."""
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
    
    # Si la fecha es HOY o FUTURO, paramos.
    if start_date.date() > datetime.now().date():
        return pd.DataFrame()

    try:
        days_diff = (datetime.now() - start_date).days
        if days_diff <= 0: days_diff = 1 # Mínimo traer 1 día
        
        # CoinGecko trae datos por HORA si days < 90. Esto causa el bug de múltiples precios.
        data = cg.get_coin_market_chart_by_id(id=coin_id, vs_currency='usd', days=days_diff)
        
        prices = data.get('prices', [])
        if not prices: return pd.DataFrame()

        df = pd.DataFrame(prices, columns=['timestamp', 'price'])
        df['fecha'] = pd.to_datetime(df['timestamp'], unit='ms')
        
        # --- FIX IMPORTANTE: APLANAR DATOS ---
        # Agrupamos por DÍA y nos quedamos con el ÚLTIMO precio de ese día.
        # Esto elimina las múltiples entradas horarias.
        df['fecha_str'] = df['fecha'].dt.strftime('%Y-%m-%d')
        df = df.sort_values('fecha').groupby('fecha_str').tail(1)
        
        # Filtramos para que sea mayor o igual a start_date
        df = df[pd.to_datetime(df['fecha_str']) >= start_date]
        
        return df[['fecha_str', 'price']].rename(columns={'price': 'precio_cierre', 'fecha_str': 'fecha'})
    except Exception as e:
        print(f"❌ Error CG {ticker}: {e}")
        return pd.DataFrame()

def fetch_stock_history_yfinance(ticker, start_date):
    # Si start_date es HOY o FUTURO, Yahoo falla. Retornamos vacío.
    if start_date.date() > datetime.now().date():
        return pd.DataFrame()

    try:
        # Añadimos 1 día al final para asegurar que Yahoo incluya el día actual si el mercado cerró
        end_date = datetime.now() + timedelta(days=1)
        df = yf.download(ticker, start=start_date, end=end_date, progress=False)
        
        if df.empty: return pd.DataFrame()
        
        # Aplanar MultiIndex si existe (Yahoo a veces devuelve estructuras complejas)
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)
            
        df = df.reset_index()
        
        # Asegurar nombres de columnas
        col_date = 'Date' if 'Date' in df.columns else 'index'
        col_close = 'Close' if 'Close' in df.columns else 'Adj Close'
        
        if col_close not in df.columns: return pd.DataFrame()

        df = df[[col_date, col_close]].copy()
        df.columns = ['fecha', 'precio_cierre']
        df['fecha'] = pd.to_datetime(df['fecha']).dt.strftime('%Y-%m-%d')
        
        return df
    except Exception as e:
        print(f"❌ Error Yahoo {ticker}: {e}")
        return pd.DataFrame()

# --- PROCESO PRINCIPAL ---
def update_prices():
    print("🤖 Iniciando Robot V4 (Anti-Duplicados + Fix Fechas)...")
    
    client = conectar_google()
    sheet_db = client.open_by_key(SHEET_ID).worksheet(SHEET_DB)
    
    # 1. Cargamos claves existentes para no duplicar
    print("📚 Leyendo base de datos actual...")
    claves_existentes = cargar_db_actual(sheet_db)
    print(f"   -> {len(claves_existentes)} registros históricos detectados.")

    # 2. Obtenemos lista de tickers (Hardcodeados o leídos, usamos tu lista)
    tickers_interes = list(MAPEO_COINGECKO.keys()) + [
        "HIMS", "QSI", "TSLA", "OKLO", "STKE", "HOOD", "AAPL", "PLTR", "NKE", "NU", "AMZN"
    ]
    
    nuevos_registros = []

    for ticker in tickers_interes:
        # Buscamos fecha inicio basada en lo que YA tenemos
        start_date = get_last_date_from_set(ticker, claves_existentes)
        
        # Si la fecha de inicio es mañana, significa que estamos al día.
        if start_date.date() > datetime.now().date():
            print(f"✅ {ticker} ya está actualizado (Hasta {start_date.date() - timedelta(days=1)}).")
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
                
                # VALIDACIÓN CRÍTICA: ¿Ya existe esta fecha+ticker?
                clave_unica = f"{fecha_str}_{ticker}"
                
                if clave_unica not in claves_existentes and precio > 0:
                    nuevos_registros.append([fecha_str, ticker, precio])
                    claves_existentes.add(clave_unica) # Agregamos al set temporal para no duplicar en este mismo loop
                    count += 1
            
            if count > 0:
                print(f"   ✨ {count} nuevos registros preparados.")
            else:
                print("   💤 Datos descargados pero ya existían en DB.")
        else:
            print("   ⚠️ No se encontraron datos nuevos.")

    # 3. Guardado en Lote
    if nuevos_registros:
        print(f"💾 Guardando {len(nuevos_registros)} registros en Google Sheets...")
        try:
            sheet_db.append_rows(nuevos_registros)
            print("🎉 ¡Sincronización Completada con éxito!")
        except Exception as e:
            print(f"❌ Error guardando en Google Sheets: {e}")
    else:
        print("👍 Todo está actualizado. No hay nada nuevo que guardar.")

if __name__ == "__main__":
    update_prices()