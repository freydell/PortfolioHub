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
SHEET_TRX = "Hoja 5" # <--- Importante: Debe coincidir con tu hoja de transacciones

# Mapeo Cripto (Para convertir Ticker -> ID CoinGecko)
MAPEO_COINGECKO = {
    'NOS-USD': 'nosana', 'SHDW-USD': 'genesysgo-shadow', 
    'JUP-USD': 'jupiter-exchange-solana', 'JTO-USD': 'jito-governance-token',
    'SOL-USD': 'solana', 'BTC-USD': 'bitcoin', 'ETH-USD': 'ethereum',
    # Agrega aquí cualquier otra cripto rara si la compras en el futuro
}

cg = CoinGeckoAPI()

# --- AUTENTICACIÓN GOOGLE ---
def conectar_google():
    scope = ["https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive"]
    creds_json = os.environ.get("GCP_SERVICE_ACCOUNT")
    
    if creds_json:
        creds_dict = json.loads(creds_json)
        creds = Credentials.from_service_account_info(creds_dict, scopes=scope)
    else:
        try:
            creds = Credentials.from_service_account_file("credentials.json", scopes=scope)
        except:
            print("❌ ERROR: No se encontraron credenciales.")
            raise
    return gspread.authorize(creds)

# --- CARGAR HISTORIA EXISTENTE ---
def cargar_db_actual(sheet):
    try:
        data = sheet.get_all_values()
        if len(data) < 2: return set()
        df = pd.DataFrame(data[1:], columns=['fecha', 'ticker', 'precio_cierre'])
        existentes = set((str(row['fecha']).strip() + "_" + str(row['ticker']).strip()) for _, row in df.iterrows())
        return existentes
    except Exception as e:
        print(f"⚠️ Error leyendo DB actual: {e}")
        return set()

def get_last_date_from_set(ticker, existing_keys):
    fechas = []
    for key in existing_keys:
        if key.endswith(f"_{ticker}"):
            try:
                fechas.append(datetime.strptime(key.split('_')[0], '%Y-%m-%d'))
            except: pass
    
    if fechas:
        return max(fechas) + timedelta(days=1)
    
    # Si no hay datos, intentamos ir al inicio de 2025
    return datetime(2025, 1, 1)

# --- LEER TICKERS REALES DE LA HOJA 5 ---
def obtener_tickers_activos(client):
    """Lee la hoja de transacciones y devuelve la lista de tickers únicos."""
    print("🔍 Escaneando 'Hoja 5' para encontrar activos...")
    try:
        sheet = client.open_by_key(SHEET_ID).worksheet(SHEET_TRX)
        data = sheet.get_all_values()
        if not data: return []
        
        # Buscamos la columna 'Ticker' o 'ticker'
        headers = [h.strip().lower() for h in data[0]]
        df = pd.DataFrame(data[1:], columns=headers)
        
        if 'ticker' in df.columns:
            # Limpiamos y obtenemos únicos
            tickers = df['ticker'].astype(str).str.upper().str.strip().unique()
            tickers = [t for t in tickers if t and t != 'NAN' and t != '']
            print(f"   ✅ Encontrados {len(tickers)} activos únicos: {tickers}")
            return tickers
        else:
            print("   ❌ No se encontró la columna 'Ticker' en Hoja 5.")
            return []
    except Exception as e:
        print(f"   ❌ Error leyendo Hoja 5: {e}")
        return []

# --- FETCHERS ---
def fetch_coingecko_history(ticker, start_date):
    coin_id = MAPEO_COINGECKO.get(ticker)
    if not coin_id: return pd.DataFrame()
    
    now = datetime.now()
    if start_date.date() > now.date(): return pd.DataFrame()

    try:
        days_diff = (now - start_date).days
        if days_diff <= 0: days_diff = 1
        
        # --- FIX: LÍMITE DE 365 DÍAS (PLAN GRATUITO) ---
        if days_diff > 365:
            print(f"   ⚠️ Límite API: Ajustando petición de {days_diff} a 365 días.")
            days_diff = 365
            # Ajustamos la fecha de inicio efectiva para no perder tiempo buscando datos que la API no dará
            start_date = now - timedelta(days=365)

        data = cg.get_coin_market_chart_by_id(id=coin_id, vs_currency='usd', days=days_diff)
        prices = data.get('prices', [])
        if not prices: return pd.DataFrame()

        df = pd.DataFrame(prices, columns=['timestamp', 'price'])
        df['fecha'] = pd.to_datetime(df['timestamp'], unit='ms')
        
        # APLANAR: 1 precio por día
        df['fecha_str'] = df['fecha'].dt.strftime('%Y-%m-%d')
        df = df.sort_values('fecha').groupby('fecha_str').tail(1)
        
        df = df[pd.to_datetime(df['fecha_str']) >= start_date]
        return df[['fecha_str', 'price']].rename(columns={'price': 'precio_cierre', 'fecha_str': 'fecha'})
    except Exception as e:
        print(f"❌ Error CG {ticker}: {e}")
        return pd.DataFrame()

def fetch_stock_history_yfinance(ticker, start_date):
    if start_date.date() > datetime.now().date(): return pd.DataFrame()

    try:
        # Yahoo no tiene el límite estricto de 365 días como CG, pero validamos
        end_date = datetime.now() + timedelta(days=1)
        df = yf.download(ticker, start=start_date, end=end_date, progress=False)
        
        if df.empty: return pd.DataFrame()
        
        # Limpieza (MultiIndex fix)
        if isinstance(df.columns, pd.MultiIndex):
            try:
                if 'Close' in df.columns.get_level_values(0): df = df['Close']
                elif 'Adj Close' in df.columns.get_level_values(0): df = df['Adj Close']
                else: df = df.iloc[:, 0]
            except: df = df.iloc[:, 0]

        df = df.reset_index()
        df.columns = ['fecha', 'precio_cierre']
        df['fecha'] = pd.to_datetime(df['fecha']).dt.strftime('%Y-%m-%d')
        return df
    except Exception as e:
        print(f"❌ Error Yahoo {ticker}: {e}")
        return pd.DataFrame()

# --- PROCESO PRINCIPAL ---
def update_prices():
    print("🤖 Iniciando Robot V6 (Dinámico + Fix 365d)...")
    
    try:
        client = conectar_google()
        sheet_db = client.open_by_key(SHEET_ID).worksheet(SHEET_DB)
    except Exception as e:
        print(f"🔥 Error conectando a Google: {e}")
        return
    
    print("📚 Leyendo base de datos de precios actual...")
    claves_existentes = cargar_db_actual(sheet_db)
    print(f"   -> {len(claves_existentes)} registros históricos detectados.")

    # 1. OBTENER TICKERS DINÁMICAMENTE (Ya no usa lista fija)
    tickers_interes = obtener_tickers_activos(client)
    
    if not tickers_interes:
        print("⚠️ No se encontraron tickers en la Hoja 5. Finalizando.")
        return

    nuevos_registros = []

    for ticker in tickers_interes:
        start_date = get_last_date_from_set(ticker, claves_existentes)
        
        if start_date.date() > datetime.now().date():
            print(f"✅ {ticker} al día.")
            continue

        print(f"📥 Buscando {ticker} desde {start_date.date()}... ")
        
        df_new = pd.DataFrame()
        
        # Decide qué API usar
        if ticker in MAPEO_COINGECKO:
            df_new = fetch_coingecko_history(ticker, start_date)
        else:
            # Si tiene guion (ej BTC-USD) pero no está en el mapa, asume Yahoo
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
            if count > 0: print(f"   ✨ {count} nuevos.")
            else: print("   💤 Datos ya existían.")
        else:
            print("   ⚠️ Sin datos nuevos.")

    if nuevos_registros:
        print(f"💾 Guardando {len(nuevos_registros)} registros...")
        # Guardar en lotes de 500 para no saturar
        batch_size = 500
        for i in range(0, len(nuevos_registros), batch_size):
            batch = nuevos_registros[i:i + batch_size]
            try:
                sheet_db.append_rows(batch)
                print(f"   ...Lote {i//batch_size + 1} guardado.")
                time.sleep(1) # Pequeña pausa para API de Google
            except Exception as e:
                print(f"❌ Error guardando lote: {e}")
        print("🎉 ¡Sincronización Completada!")
    else:
        print("👍 Todo actualizado.")

if __name__ == "__main__":
    update_prices()