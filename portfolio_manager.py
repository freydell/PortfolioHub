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

def procesar_transacciones(df):
    """Limpia los datos, convierte fechas y ORDENA CRONOLÓGICAMENTE."""
    if df.empty: return df
    
    # 1. Normalizar columnas a MINÚSCULAS (Esto arregla el KeyError de 'ticker')
    df.columns = [c.strip().lower().replace(' ', '_') for c in df.columns]
    
    # 2. Convertir Fechas (dayfirst=True para formato DD/MM/YY)
    if 'fecha' in df.columns:
        df['fecha'] = pd.to_datetime(df['fecha'], dayfirst=True, errors='coerce')
    
    # 3. Limpieza Numérica (Convertir strings con comas a números)
    cols_numericas = ['cantidad', 'costo_total_usd', 'precio_x_unit_usd', 'comision_usd']
    for col in cols_numericas:
        if col in df.columns:
            df[col] = pd.to_numeric(
                df[col].astype(str).str.replace(',', '', regex=False), 
                errors='coerce'
            ).fillna(0)
    
    # 4. ORDENAR POR FECHA (Vital para FIFO)
    # Ordenamos de más antiguo a más nuevo para que FIFO venda lo viejo primero
    if 'fecha' in df.columns:
        df = df.sort_values(by='fecha', ascending=True).reset_index(drop=True)
        
    return df

def calcular_kardex(df, consolidar=True):
    """
    Calcula inventario FIFO.
    - consolidar=True: Devuelve 1 fila por Ticker (Para la tabla principal).
    - consolidar=False: Devuelve filas por Ticker y Plataforma (Para el gráfico de torta).
    """
    if df.empty: return pd.DataFrame()

    if 'fecha' in df.columns:
        df = df.sort_values(by='fecha', ascending=True)

    cartera_lotes = {} 

    for index, row in df.iterrows():
        if 'tipo_trx' not in row or pd.isna(row['tipo_trx']): continue
        
        ticker = str(row['ticker']).strip().upper()
        
        # Detectar plataforma
        if 'plataforma' in df.columns and not pd.isna(row['plataforma']):
            plataforma = str(row['plataforma']).strip().upper()
        else:
            plataforma = 'GENERAL'

        llave_inventario = (ticker, plataforma)
        
        tipo_raw = str(row['tipo_trx']).strip().upper()
        es_compra = tipo_raw in ['COMPRA', 'BUY', 'DEPOSIT']
        es_venta = tipo_raw in ['VENTA', 'SELL', 'LIQUIDACION', 'PERP_LOSS']
        
        if not (es_compra or es_venta): continue

        try:
            cantidad = abs(float(row['cantidad']))
            total_dinero = abs(float(row['costo_total_usd']))
        except:
            continue

        precio_unitario = total_dinero / cantidad if cantidad > 0 else 0

        if llave_inventario not in cartera_lotes:
            cartera_lotes[llave_inventario] = []

        if es_compra:
            cartera_lotes[llave_inventario].append({
                'qty': cantidad,
                'price': precio_unitario,
                'total_cost': total_dinero
            })
            
        elif es_venta:
            qty_por_vender = cantidad
            while qty_por_vender > 0 and cartera_lotes[llave_inventario]:
                lote_mas_viejo = cartera_lotes[llave_inventario][0]
                if lote_mas_viejo['qty'] > qty_por_vender:
                    lote_mas_viejo['qty'] -= qty_por_vender
                    lote_mas_viejo['total_cost'] = lote_mas_viejo['qty'] * lote_mas_viejo['price']
                    qty_por_vender = 0
                else:
                    qty_vendida = lote_mas_viejo['qty']
                    qty_por_vender -= qty_vendida
                    cartera_lotes[llave_inventario].pop(0)
            if not cartera_lotes[llave_inventario]:
                cartera_lotes[llave_inventario] = []

    # --- FASE DE RESULTADOS ---
    data_detalle = []
    for (tick, plat), lotes in cartera_lotes.items():
        qty_total = sum(l['qty'] for l in lotes)
        costo_total = sum(l['qty'] * l['price'] for l in lotes)
        
        if qty_total > 0.000001:
            data_detalle.append({
                'ticker': tick,
                'plataforma': plat, # Guardamos la plataforma
                'cantidad': qty_total,
                'costo_total_usd': costo_total,
                'precio_promedio': costo_total / qty_total if qty_total > 0 else 0
            })
            
    df_detalle = pd.DataFrame(data_detalle)
    
    if df_detalle.empty: return pd.DataFrame()

    # SI NO QUEREMOS CONSOLIDAR (Para Gráficos de Plataforma)
    if not consolidar:
        return df_detalle

    # SI QUEREMOS CONSOLIDAR (Para Tabla Principal - Evitar duplicados)
    df_consolidado = df_detalle.groupby('ticker', as_index=False).agg({
        'cantidad': 'sum',
        'costo_total_usd': 'sum'
    })
    df_consolidado['precio_promedio'] = df_consolidado['costo_total_usd'] / df_consolidado['cantidad']
    
    return df_consolidado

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