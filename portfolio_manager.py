import pandas as pd
import gspread
from google.oauth2.service_account import Credentials
import streamlit as st
from datetime import datetime

# --- CONFIGURACIÓN ---
SHEET_ID = "1Ho60bpw8w7L4XFkFmYtDX89LNDEgdNiiU9EQSZDOoxI"
SHEET_TRX = "Hoja 5"
SHEET_DB = "db_precios"
SHEET_USERS = "Usuarios" # <--- NUEVA HOJA

# --- CONEXIÓN ---
def conectar_google():
    scope = ["https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive"]
    try:
        if "gcp_service_account" in st.secrets:
            creds = Credentials.from_service_account_info(dict(st.secrets["gcp_service_account"]), scopes=scope)
        else:
            creds = Credentials.from_service_account_file("credentials.json", scopes=scope)
    except:
        # Fallback para desarrollo local
        creds = Credentials.from_service_account_file("credentials.json", scopes=scope)
    return gspread.authorize(creds)

def cargar_usuarios():
    """Carga la base de datos de usuarios para el Login."""
    client = conectar_google()
    try:
        sheet = client.open_by_key(SHEET_ID).worksheet(SHEET_USERS)
        data = sheet.get_all_values()
        # Asumimos que la fila 1 son headers: usuario, password, id_cliente, nombre
        return pd.DataFrame(data[1:], columns=[h.strip().lower() for h in data[0]])
    except Exception as e:
        st.error(f"Error cargando usuarios: {e}")
        return pd.DataFrame()

def cargar_datos_generales(cliente_id_filtro=None):
    """
    Carga Transacciones y Precios.
    Si se pasa 'cliente_id_filtro', filtra las transacciones para ese cliente.
    """
    client = conectar_google()
    
    # 1. Transacciones
    try:
        sheet_trx = client.open_by_key(SHEET_ID).worksheet(SHEET_TRX)
        data_trx = sheet_trx.get_all_values()
        df_trx = pd.DataFrame(data_trx[1:], columns=[h.strip() for h in data_trx[0]])
        
        # --- FILTRADO DE SEGURIDAD ---
        if cliente_id_filtro:
            # Aseguramos que ambos sean strings para comparar
            df_trx['ID_CLI'] = df_trx['ID_CLI'].astype(str).str.strip()
            cliente_id_str = str(cliente_id_filtro).strip()
            
            # Filtramos: Solo dejamos pasar las filas de este cliente
            df_trx = df_trx[df_trx['ID_CLI'] == cliente_id_str]
            
    except Exception as e:
        st.error(f"Error cargando transacciones: {e}")
        df_trx = pd.DataFrame()
    
    # 2. DB Precios (Esta es compartida para todos, no se filtra)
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
    
    # Normalizamos nombres de columnas
    df.columns = [c.strip().lower().replace(' ', '_') for c in df.columns]
    
    # Limpieza numérica
    cols_numericas = ['cantidad', 'costo_total_usd', 'precio_x_unit_usd', 'comision_usd']
    for col in cols_numericas:
        if col in df.columns:
            # Quitamos comas y convertimos a numero
            df[col] = pd.to_numeric(df[col].astype(str).str.replace(',', ''), errors='coerce').fillna(0)
    
    if 'ticker' in df.columns:
        df['ticker'] = df['ticker'].astype(str).str.upper().str.strip()
    
    # Fecha (Importante para la gráfica)
    if 'fecha' in df.columns:
        # Intentamos varios formatos por si acaso (dd/mm/yy o yyyy-mm-dd)
        df['fecha'] = pd.to_datetime(df['fecha'], dayfirst=True, errors='coerce')
        
    return df

def calcular_kardex(df):
    """Calcula el inventario ACTUAL (Snapshot) usando Promedio Ponderado."""
    portfolio = {}
    
    if df.empty: return pd.DataFrame()

    for index, row in df.iterrows():
        ticker = row['ticker']
        # Validar que tipo_trx exista
        if 'tipo_trx' not in row or pd.isna(row['tipo_trx']): continue
            
        tipo = str(row['tipo_trx']).upper().strip()
        cantidad = abs(row['cantidad'])
        total_dinero = abs(row['costo_total_usd'])

        if ticker not in portfolio:
            portfolio[ticker] = {'cantidad': 0.0, 'costo_total_usd': 0.0}

        if tipo == 'COMPRA':
            portfolio[ticker]['cantidad'] += cantidad
            portfolio[ticker]['costo_total_usd'] += total_dinero
            
        elif tipo in ['VENTA', 'LIQUIDACION', 'PERP_LOSS']:
            # Lógica FIFO/Promedio
            if portfolio[ticker]['cantidad'] > 0:
                costo_promedio = portfolio[ticker]['costo_total_usd'] / portfolio[ticker]['cantidad']
            else:
                costo_promedio = 0
            
            portfolio[ticker]['cantidad'] -= cantidad
            portfolio[ticker]['costo_total_usd'] -= costo_promedio * cantidad
            
            # Limpieza de residuos
            if portfolio[ticker]['cantidad'] <= 0.000001: 
                portfolio[ticker]['cantidad'] = 0
                portfolio[ticker]['costo_total_usd'] = 0

    data_final = []
    for ticker, values in portfolio.items():
        if values['cantidad'] > 0.000001:
            data_final.append(values | {'ticker': ticker}) 
            
    return pd.DataFrame(data_final)

# --- LÓGICA GRÁFICA ---
def preparar_datos_grafico(df_trx, df_precios_db):
    """Cruza historial con precios."""
    if df_trx.empty or df_precios_db.empty:
        return pd.DataFrame()

    df = df_trx.copy()
    df = df.dropna(subset=['fecha'])
    
    # Normalización Fechas
    df['fecha'] = pd.to_datetime(df['fecha']).dt.normalize().dt.tz_localize(None)
    
    # Flujos
    df['flujo_qty'] = df.apply(lambda x: x['cantidad'] if str(x['tipo_trx']).upper() == 'COMPRA' else -x['cantidad'], axis=1)
    df['flujo_dinero'] = df.apply(lambda x: x['costo_total_usd'] if str(x['tipo_trx']).upper() == 'COMPRA' else -x['costo_total_usd'], axis=1)

    # Precios
    df_precios_db['fecha'] = pd.to_datetime(df_precios_db['fecha']).dt.normalize().dt.tz_localize(None)
    df_precios_db['precio_cierre'] = pd.to_numeric(df_precios_db['precio_cierre'], errors='coerce')
    
    min_date = df['fecha'].min()
    max_date = datetime.now()
    
    if pd.isna(min_date): return pd.DataFrame() # Si no hay fechas válidas

    all_dates = pd.date_range(start=min_date, end=max_date, freq='D').normalize().tz_localize(None)

    # Inventario Diario
    pivot_qty = df.pivot_table(index='fecha', columns='ticker', values='flujo_qty', aggfunc='sum').fillna(0)
    daily_holdings = pivot_qty.reindex(all_dates).fillna(0).cumsum()

    # Inversión
    pivot_cost = df.groupby('fecha')['flujo_dinero'].sum().reindex(all_dates).fillna(0).cumsum()

    # Cruce Precios
    pivot_prices = df_precios_db.pivot_table(index='fecha', columns='ticker', values='precio_cierre')
    pivot_prices = pivot_prices.reindex(all_dates).ffill().bfill()

    # Valor Total
    common_cols = daily_holdings.columns.intersection(pivot_prices.columns)
    valor_diario = daily_holdings[common_cols].multiply(pivot_prices[common_cols], axis=0).sum(axis=1)

    history = pd.DataFrame({
        'fecha': all_dates,
        'valor_total': valor_diario,
        'costo_inversion': pivot_cost
    })

    return history[history['costo_inversion'] > 0]

# --- GESTIÓN DE USUARIOS (ADMIN) ---
def crear_nuevo_usuario(datos_usuario):
    """
    Registra un nuevo usuario en la hoja 'Usuarios'.
    datos_usuario: lista [usuario, password, id_cliente, nombre, rol, pyme_asociada]
    """
    try:
        client = conectar_google()
        sheet = client.open_by_key(SHEET_ID).worksheet(SHEET_USERS)
        
        # Validación simple: Verificar si el usuario ya existe
        usuarios_existentes = sheet.col_values(1) # Columna 'usuario'
        if datos_usuario[0] in usuarios_existentes:
            return False, "El nombre de usuario ya existe."
            
        # Validación de ID: Verificar si el ID ya existe
        ids_existentes = sheet.col_values(3) # Columna 'id_cliente'
        if str(datos_usuario[2]) in ids_existentes:
            return False, "Este ID de cliente ya está registrado."

        # Guardar
        sheet.append_row(datos_usuario)
        return True, "Usuario creado exitosamente."
    except Exception as e:
        return False, f"Error de conexión: {str(e)}"