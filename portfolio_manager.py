import pandas as pd
import gspread
from google.oauth2.service_account import Credentials
import streamlit as st
from datetime import datetime

# --- CONFIGURACIÓN ---
SHEET_ID = "1Ho60bpw8w7L4XFkFmYtDX89LNDEgdNiiU9EQSZDOoxI"
SHEET_TRX = "Hoja 5"
SHEET_DB = "db_precios"

# --- CONEXIÓN ---
def conectar_google():
    scope = ["https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive"]
    try:
        if "gcp_service_account" in st.secrets:
            creds = Credentials.from_service_account_info(dict(st.secrets["gcp_service_account"]), scopes=scope)
        else:
            creds = Credentials.from_service_account_file("credentials.json", scopes=scope)
    except:
        creds = Credentials.from_service_account_file("credentials.json", scopes=scope)
    return gspread.authorize(creds)

def cargar_datos_generales():
    """Carga Transacciones y Precios Históricos en paralelo."""
    client = conectar_google()
    
    # 1. Transacciones
    try:
        sheet_trx = client.open_by_key(SHEET_ID).worksheet(SHEET_TRX)
        data_trx = sheet_trx.get_all_values()
        df_trx = pd.DataFrame(data_trx[1:], columns=[h.strip() for h in data_trx[0]])
    except Exception as e:
        st.error(f"Error cargando transacciones: {e}")
        df_trx = pd.DataFrame()
    
    # 2. DB Precios (Llenada por el Robot)
    try:
        sheet_db = client.open_by_key(SHEET_ID).worksheet(SHEET_DB)
        data_db = sheet_db.get_all_values()
        if len(data_db) > 1:
            df_db = pd.DataFrame(data_db[1:], columns=['fecha', 'ticker', 'precio_cierre'])
        else:
            df_db = pd.DataFrame(columns=['fecha', 'ticker', 'precio_cierre'])
    except:
        df_db = pd.DataFrame(columns=['fecha', 'ticker', 'precio_cierre'])
        
    return df_trx, df_db

# --- LÓGICA DE NEGOCIO (KARDEX ACTUAL) ---
def procesar_transacciones(df):
    """Limpia los datos crudos."""
    if df.empty: return df
    
    df.columns = [c.strip().lower().replace(' ', '_') for c in df.columns]
    
    # Limpieza numérica
    for col in ['cantidad', 'costo_total_usd']:
        if col in df.columns:
            df[col] = pd.to_numeric(df[col].astype(str).str.replace(',', ''), errors='coerce').fillna(0)
    
    if 'ticker' in df.columns:
        df['ticker'] = df['ticker'].astype(str).str.upper().str.strip()
    
    # Fecha (Importante para la gráfica)
    if 'fecha' in df.columns:
        df['fecha'] = pd.to_datetime(df['fecha'], errors='coerce')
        
    return df

def calcular_kardex(df):
    """Calcula el inventario ACTUAL (Snapshot) usando Promedio Ponderado."""
    portfolio = {}
    
    if df.empty: return pd.DataFrame()

    for index, row in df.iterrows():
        ticker = row['ticker']
        tipo = row['tipo_trx'].upper().strip()
        cantidad = abs(row['cantidad'])
        total_dinero = abs(row['costo_total_usd'])

        if ticker not in portfolio:
            portfolio[ticker] = {'cantidad': 0.0, 'costo_total_usd': 0.0}

        if tipo == 'COMPRA':
            portfolio[ticker]['cantidad'] += cantidad
            portfolio[ticker]['costo_total_usd'] += total_dinero
            
        elif tipo in ['VENTA', 'LIQUIDACION', 'PERP_LOSS']:
            if portfolio[ticker]['cantidad'] > 0:
                costo_promedio = portfolio[ticker]['costo_total_usd'] / portfolio[ticker]['cantidad']
            else:
                costo_promedio = 0
            
            portfolio[ticker]['cantidad'] -= cantidad
            portfolio[ticker]['costo_total_usd'] -= costo_promedio * cantidad
            
            # Limpieza de residuos por decimales
            if portfolio[ticker]['cantidad'] <= 0.000001: 
                portfolio[ticker]['cantidad'] = 0
                portfolio[ticker]['costo_total_usd'] = 0

    data_final = []
    for ticker, values in portfolio.items():
        if values['cantidad'] > 0.000001:
            data_final.append(values | {'ticker': ticker}) # Unimos diccionarios
            
    return pd.DataFrame(data_final)

# --- LÓGICA GRÁFICA (CRUCE HISTÓRICO AVANZADO) ---
def preparar_datos_grafico(df_trx, df_precios_db):
    """
    Cruza el inventario diario con los precios históricos usando Forward Fill.
    Soluciona el problema de fines de semana vacíos en acciones.
    """
    if df_trx.empty or df_precios_db.empty:
        return pd.DataFrame()

    # 1. Preparar Transacciones
    df = df_trx.copy()
    df = df.dropna(subset=['fecha'])
    
    # NORMALIZACIÓN DE FECHAS (CLAVE PARA EL CRUCE EXACTO) 🔑
    # Forzamos que todas las fechas sean YYYY-MM-DD 00:00:00 sin zona horaria
    df['fecha'] = pd.to_datetime(df['fecha']).dt.normalize().dt.tz_localize(None)
    
    # Calculamos flujos (+ Compras, - Ventas)
    df['flujo_qty'] = df.apply(lambda x: x['cantidad'] if x['tipo_trx'].upper() == 'COMPRA' else -x['cantidad'], axis=1)
    df['flujo_dinero'] = df.apply(lambda x: x['costo_total_usd'] if x['tipo_trx'].upper() == 'COMPRA' else -x['costo_total_usd'], axis=1)

    # 2. Crear Línea de Tiempo Maestra (Lunes a Domingo)
    df_precios_db['fecha'] = pd.to_datetime(df_precios_db['fecha']).dt.normalize().dt.tz_localize(None)
    df_precios_db['precio_cierre'] = pd.to_numeric(df_precios_db['precio_cierre'])
    
    min_date = df['fecha'].min()
    max_date = datetime.now()
    
    # Generamos rango completo diario
    all_dates = pd.date_range(start=min_date, end=max_date, freq='D').normalize().tz_localize(None)

    # 3. Calcular Inventario Diario Acumulado
    # Pivotamos: Filas=Días, Cols=Tickers, Val=Cantidad
    pivot_qty = df.pivot_table(index='fecha', columns='ticker', values='flujo_qty', aggfunc='sum').fillna(0)
    # Reindexamos para incluir días sin movimientos y hacemos suma acumulada
    daily_holdings = pivot_qty.reindex(all_dates).fillna(0).cumsum()

    # 4. Calcular Inversión Neta Diaria (Línea Punteada)
    pivot_cost = df.groupby('fecha')['flujo_dinero'].sum().reindex(all_dates).fillna(0).cumsum()

    # 5. Preparar Precios (EL FIX DE FIN DE SEMANA) 🛠️
    pivot_prices = df_precios_db.pivot_table(index='fecha', columns='ticker', values='precio_cierre')
    
    # A. Expandimos para tener todos los días (Sábados y Domingos quedarán como NaN)
    pivot_prices = pivot_prices.reindex(all_dates)
    
    # B. Forward Fill: Rellenamos huecos con el último precio conocido (Viernes -> Sábado)
    pivot_prices = pivot_prices.ffill() 
    
    # C. Backward Fill (Solo por seguridad si falta el primer día)
    pivot_prices = pivot_prices.bfill()

    # 6. Calcular Valor Total (Matricial)
    # Multiplicamos Holdings * Precio (Solo columnas coincidentes)
    common_cols = daily_holdings.columns.intersection(pivot_prices.columns)
    valor_diario = daily_holdings[common_cols].multiply(pivot_prices[common_cols], axis=0).sum(axis=1)

    # 7. Empaquetar Resultado Final
    history = pd.DataFrame({
        'fecha': all_dates,
        'valor_total': valor_diario,
        'costo_inversion': pivot_cost
    })

    # Retornamos solo desde que hay inversión real
    return history[history['costo_inversion'] > 0]