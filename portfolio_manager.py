import pandas as pd
import gspread
from google.oauth2.service_account import Credentials
import streamlit as st

# --- CONFIGURACIÓN ---
# Ajusta el nombre de tu hoja si es necesario
SHEET_ID = "1Ho60bpw8w7L4XFkFmYtDX89LNDEgdNiiU9EQSZDOoxI"
SHEET_NAME = "Hoja 5" 

def conectar_y_cargar():
    """Conecta a Google Sheets y descarga los datos crudos."""
    scope = ["https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive"]
    
    try:
        if "gcp_service_account" in st.secrets:
            creds_dict = dict(st.secrets["gcp_service_account"])
            creds = Credentials.from_service_account_info(creds_dict, scopes=scope)
        else:
            creds = Credentials.from_service_account_file("credentials.json", scopes=scope)
    except Exception as e:
        # Fallback local para pruebas
        creds = Credentials.from_service_account_file("credentials.json", scopes=scope)

    client = gspread.authorize(creds)
    sheet = client.open_by_key(SHEET_ID).worksheet(SHEET_NAME)
    data = sheet.get_all_values()
    
    headers = [h.strip() for h in data[0]]
    return pd.DataFrame(data[1:], columns=headers)

def procesar_transacciones(df):
    """Limpia los tipos de datos básicos."""
    # 1. Limpieza de nombres de columnas
    df.columns = [c.strip().lower().replace(' ', '_') for c in df.columns]
    
    # 2. Convertir números
    cols_num = ['cantidad', 'precio_x_unit_usd', 'costo_total_usd']
    for col in cols_num:
        df[col] = pd.to_numeric(df[col].astype(str).str.replace(',', ''), errors='coerce').fillna(0)
    
    # Normalizar Ticker
    df['ticker'] = df['ticker'].astype(str).str.upper().str.strip()
    
    return df

def calcular_kardex(df):
    """
    Calcula el inventario real usando Promedio Ponderado.
    Esta función 'reproduce' la historia transacción por transacción.
    """
    portfolio = {}

    # Aseguramos que estén ordenadas por fecha si tienes columna fecha (opcional)
    # df = df.sort_values('fecha') 

    for index, row in df.iterrows():
        ticker = row['ticker']
        tipo = row['tipo_trx'].upper().strip()
        cantidad = abs(row['cantidad'])
        total_dinero = abs(row['costo_total_usd']) # Cuánto costó la compra o cuánto entró por venta

        if ticker not in portfolio:
            portfolio[ticker] = {'cantidad': 0.0, 'costo_total_usd': 0.0}

        # LÓGICA DE PROMEDIO PONDERADO
        if tipo == 'COMPRA':
            portfolio[ticker]['cantidad'] += cantidad
            portfolio[ticker]['costo_total_usd'] += total_dinero
            
        elif tipo in ['VENTA', 'LIQUIDACION', 'PERP_LOSS']:
            # Calculamos el costo promedio actual ANTES de vender
            if portfolio[ticker]['cantidad'] > 0:
                costo_promedio = portfolio[ticker]['costo_total_usd'] / portfolio[ticker]['cantidad']
            else:
                costo_promedio = 0
            
            # Restamos la cantidad
            portfolio[ticker]['cantidad'] -= cantidad
            
            # IMPORTANTE: Al costo total le restamos el (Costo Promedio * Cantidad Vendida)
            # NO le restamos el 'total_dinero' (que es el precio de venta)
            costo_de_lo_vendido = costo_promedio * cantidad
            portfolio[ticker]['costo_total_usd'] -= costo_de_lo_vendido

            # Seguridad para evitar costos negativos por redondeo si cantidad es 0
            if portfolio[ticker]['cantidad'] <= 0.000001:
                portfolio[ticker]['cantidad'] = 0
                portfolio[ticker]['costo_total_usd'] = 0

    # Convertir el diccionario a DataFrame
    data_final = []
    for ticker, values in portfolio.items():
        if values['cantidad'] > 0.000001: # Solo mostramos lo que tienes activo
            data_final.append({
                'ticker': ticker,
                'cantidad': values['cantidad'],
                'costo_total_usd': values['costo_total_usd']
            })
            
    return pd.DataFrame(data_final)