import pandas as pd
import gspread
from google.oauth2.service_account import Credentials
import streamlit as st
from datetime import datetime
import time
import random
import hashlib
import logging
import os

# --- CONFIGURACIÓN DE LOGGING ---
log_dir = 'logs'
if not os.path.exists(log_dir):
    os.makedirs(log_dir)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler(f'{log_dir}/portfolio_{datetime.now().strftime("%Y%m%d")}.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# --- CONFIGURACIÓN ---
SHEET_ID = "1Ho60bpw8w7L4XFkFmYtDX89LNDEgdNiiU9EQSZDOoxI"
SHEET_TRX = "Hoja 5" 
SHEET_DB = "db_precios"
SHEET_USERS = "Usuarios"

# --- SEGURIDAD: HASH DE PASSWORDS ---
def hash_password(password):
    """Hashea password con SHA-256 + salt para seguridad"""
    salt = "portfoliohub_secret_2024_v1"  # En producción: usar variable de entorno
    return hashlib.sha256((password + salt).encode()).hexdigest()

def verify_password(password, hashed_password):
    """Verifica si un password coincide con su hash"""
    return hash_password(password) == hashed_password

def sanitize_input(value):
    """
    Evita inyección de fórmulas en Google Sheets
    EXCEPCIÓN: No sanitizar fechas en formato DD/MM/YYYY
    """
    if value is None:
        return ""

    str_value = str(value).strip()

    # NO sanitizar fechas válidas - verificar si es fecha (dígitos y barras con formato XX/XX/XXXX)
    if str_value.count('/') == 2:
        parts = str_value.split('/')
        if len(parts) == 3 and all(p.isdigit() for p in parts):
            return str_value

    # Si empieza con caracteres de fórmula, agregar comilla simple
    if str_value.startswith(('=', '+', '@', '\t', '\r')):
        return "'" + str_value

    # EXCEPCIÓN: Permitir números negativos (no agregar comilla a "-123")
    if str_value.startswith('-') and len(str_value) > 1 and str_value[1:].replace('.', '', 1).isdigit():
        return str_value

    return str_value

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

def cargar_usuarios():
    client = conectar_google()
    try:
        sheet = client.open_by_key(SHEET_ID).worksheet(SHEET_USERS)
        data = sheet.get_all_values()
        logger.info(f"Usuarios cargados: {len(data)-1} registros")
        return pd.DataFrame(data[1:], columns=[h.strip().lower() for h in data[0]])
    except Exception as e:
        logger.error(f"Error cargando usuarios: {str(e)}", exc_info=True)
        st.error(f"❌ No se pudieron cargar los usuarios. Contacta al administrador.")
        return pd.DataFrame()

def cargar_datos_generales(cliente_id_filtro=None):
    client = conectar_google()
    
    # ========== CARGAR TRANSACCIONES ==========
    try:
        sheet_trx = client.open_by_key(SHEET_ID).worksheet(SHEET_TRX)
        data_trx = sheet_trx.get_all_values()
        df_trx = pd.DataFrame(data_trx[1:], columns=[h.strip() for h in data_trx[0]])
        
        # ===== 1. NORMALIZAR COLUMNAS PRIMERO (CRÍTICO) =====
        df_trx.columns = [c.strip().lower().replace(' ', '_') for c in df_trx.columns]
        
        logger.info(f"📊 Datos RAW cargados: {len(df_trx)} filas")
        logger.info(f"Columnas después de normalizar: {df_trx.columns.tolist()}")

        # ===== FILTRAR POR ESTADO (SOFT DELETE) =====
        if 'estado' in df_trx.columns:
            df_trx = df_trx[
                (df_trx['estado'].str.upper() == 'ACTIVO') |
                (df_trx['estado'].isna()) |
                (df_trx['estado'].str.strip() == '')
            ].copy()
            logger.info(f"📊 Filtrado por estado: {len(df_trx)} transacciones activas")

        # ===== 2. RENOMBRAR ALIAS CONOCIDOS =====
        if 'id_cli' in df_trx.columns and 'id_cliente' not in df_trx.columns:
            df_trx.rename(columns={'id_cli': 'id_cliente'}, inplace=True)
            logger.info("✅ Renombrado: id_cli → id_cliente")
        
        # ===== 3. VERIFICAR QUE EXISTA LA COLUMNA =====
        if 'id_cliente' not in df_trx.columns:
            logger.error("🚨 ERROR CRÍTICO: No existe columna 'id_cliente' después de normalizar")
            logger.error(f"Columnas disponibles: {df_trx.columns.tolist()}")
            return pd.DataFrame(), pd.DataFrame()
        
        # ===== 4. FILTRAR SI SE SOLICITA =====
        if cliente_id_filtro:
            # Normalizar IDs
            df_trx['id_cliente'] = df_trx['id_cliente'].astype(str).str.strip()
            cliente_id_str = str(cliente_id_filtro).strip()
            
            # Ver qué IDs existen ANTES de filtrar
            ids_unicos_antes = df_trx['id_cliente'].unique()
            logger.info(f"🔍 IDs únicos ANTES de filtrar: {ids_unicos_antes}")
            logger.info(f"🎯 Filtrando por: '{cliente_id_str}'")
            
            # APLICAR FILTRO
            df_trx = df_trx[df_trx['id_cliente'] == cliente_id_str].copy()
            
            # VERIFICAR RESULTADO
            if df_trx.empty:
                logger.warning(f"⚠️ No hay transacciones para cliente {cliente_id_str}")
            else:
                ids_unicos_despues = df_trx['id_cliente'].unique()
                logger.info(f"✅ IDs únicos DESPUÉS de filtrar: {ids_unicos_despues}")
                
                # VALIDACIÓN CRÍTICA: Solo debe haber UN ID
                if len(ids_unicos_despues) > 1:
                    logger.error(f"🚨 ERROR: Se encontraron múltiples IDs después de filtrar: {ids_unicos_despues}")
                    logger.error("Esto indica un problema grave en el filtro")
                elif str(ids_unicos_despues[0]) != cliente_id_str:
                    logger.error(f"🚨 ERROR: Se esperaba {cliente_id_str} pero se obtuvo {ids_unicos_despues[0]}")
                    # Forzar re-filtrado
                    df_trx = df_trx[df_trx['id_cliente'] == cliente_id_str].copy()
        
        logger.info(f"📊 Transacciones cargadas: {len(df_trx)} filas (filtro: {cliente_id_filtro})")
            
    except Exception as e:
        logger.error(f"Error cargando transacciones: {str(e)}", exc_info=True)
        st.error(f"❌ Error cargando transacciones")
        df_trx = pd.DataFrame()
    
    # ========== CARGAR PRECIOS HISTÓRICOS ==========
    try:
        sheet_db = client.open_by_key(SHEET_ID).worksheet(SHEET_DB)
        data_db = sheet_db.get_all_values()
        if len(data_db) > 1:
            df_db = pd.DataFrame(data_db[1:], columns=['fecha', 'ticker', 'precio_cierre'])
            logger.info(f"Precios históricos cargados: {len(df_db)} registros")
        else:
            df_db = pd.DataFrame(columns=['fecha', 'ticker', 'precio_cierre'])
    except Exception as e:
        logger.warning(f"Error cargando precios históricos: {str(e)}")
        df_db = pd.DataFrame(columns=['fecha', 'ticker', 'precio_cierre'])
        
    return df_trx, df_db

def procesar_transacciones(df):
    if df.empty: return df
    
    # 1. NORMALIZAR NOMBRES DE COLUMNAS PRIMERO
    df.columns = [c.strip().lower().replace(' ', '_') for c in df.columns]
    
    # 2. RENOMBRAR ALIAS CONOCIDOS A NOMBRES ESTÁNDAR
    COLUMN_ALIASES = {
        'id_cli': 'id_cliente',
        'trx_tipo': 'tipo_trx',
        'price': 'precio_x_unit_usd',
        'tipo': 'tipo_trx',
        'qty': 'cantidad',
        'amount': 'cantidad'
    }
    df.rename(columns=COLUMN_ALIASES, inplace=True)
    
    # 3. PROCESAR FECHAS
    if 'fecha' in df.columns:
        df['fecha'] = pd.to_datetime(df['fecha'], dayfirst=True, errors='coerce')
    
    # 4. NORMALIZAR COLUMNAS NUMÉRICAS
    cols_numericas = ['cantidad', 'costo_total_usd', 'precio_x_unit_usd', 'comision_usd']
    for col in cols_numericas:
        if col in df.columns:
            df[col] = pd.to_numeric(
                df[col].astype(str).str.replace(',', '', regex=False), 
                errors='coerce'
            ).fillna(0)
    
    # 5. ORDENAR POR FECHA
    if 'fecha' in df.columns:
        df = df.sort_values(by='fecha', ascending=True).reset_index(drop=True)
    
    logger.info(f"Transacciones procesadas: {len(df)} filas con columnas: {df.columns.tolist()}")
    
    return df

def calcular_kardex(df, consolidar=True):
    if df.empty: return pd.DataFrame()
    if 'fecha' in df.columns: 
        df = df.sort_values(by='fecha', ascending=True)

    cartera_lotes = {}

    for index, row in df.iterrows():
        if 'tipo_trx' not in row or pd.isna(row['tipo_trx']): 
            continue
            
        ticker = str(row['ticker']).strip().upper()
        plataforma = str(row['plataforma']).strip().upper() if 'plataforma' in df.columns and not pd.isna(row['plataforma']) else 'GENERAL'
        llave_inventario = (ticker, plataforma)
        
        tipo_raw = str(row['tipo_trx']).strip().upper()
        es_compra = tipo_raw in ['COMPRA', 'BUY', 'DEPOSIT']
        es_venta = tipo_raw in ['VENTA', 'SELL', 'LIQUIDACION']
        
        if not (es_compra or es_venta): 
            continue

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

    data_detalle = []
    for (tick, plat), lotes in cartera_lotes.items():
        qty_total = sum(l['qty'] for l in lotes)
        costo_total = sum(l['qty'] * l['price'] for l in lotes)
        if qty_total > 0.000001:
            data_detalle.append({
                'ticker': tick,
                'plataforma': plat,
                'cantidad': qty_total,
                'costo_total_usd': costo_total,
                'precio_promedio': costo_total / qty_total if qty_total > 0 else 0
            })
            
    df_detalle = pd.DataFrame(data_detalle)
    if df_detalle.empty: return pd.DataFrame()

    if not consolidar: return df_detalle

    df_consolidado = df_detalle.groupby('ticker', as_index=False).agg({
        'cantidad': 'sum', 
        'costo_total_usd': 'sum'
    })
    df_consolidado['precio_promedio'] = df_consolidado['costo_total_usd'] / df_consolidado['cantidad']
    
    return df_consolidado

def preparar_datos_grafico(df_trx, df_precios_db):
    if df_trx.empty or df_precios_db.empty: return pd.DataFrame()
    df = df_trx.copy().dropna(subset=['fecha'])
    df['fecha'] = pd.to_datetime(df['fecha']).dt.normalize().dt.tz_localize(None)
    df['flujo_qty'] = df.apply(lambda x: x['cantidad'] if str(x['tipo_trx']).upper() == 'COMPRA' else -x['cantidad'], axis=1)
    df['flujo_dinero'] = df.apply(lambda x: x['costo_total_usd'] if str(x['tipo_trx']).upper() == 'COMPRA' else -x['costo_total_usd'], axis=1)

    df_precios_db['fecha'] = pd.to_datetime(df_precios_db['fecha']).dt.normalize().dt.tz_localize(None)
    df_precios_db['precio_cierre'] = pd.to_numeric(df_precios_db['precio_cierre'], errors='coerce')
    
    min_date = df['fecha'].min()
    if pd.isna(min_date): return pd.DataFrame()
    
    all_dates = pd.date_range(start=min_date, end=datetime.now(), freq='D').normalize().tz_localize(None)
    pivot_qty = df.pivot_table(index='fecha', columns='ticker', values='flujo_qty', aggfunc='sum').fillna(0)
    daily_holdings = pivot_qty.reindex(all_dates).fillna(0).cumsum()
    pivot_cost = df.groupby('fecha')['flujo_dinero'].sum().reindex(all_dates).fillna(0).cumsum()
    pivot_prices = df_precios_db.pivot_table(index='fecha', columns='ticker', values='precio_cierre').reindex(all_dates).ffill().bfill()
    
    common_cols = daily_holdings.columns.intersection(pivot_prices.columns)
    valor_diario = daily_holdings[common_cols].multiply(pivot_prices[common_cols], axis=0).sum(axis=1)

    history = pd.DataFrame({'fecha': all_dates, 'valor_total': valor_diario, 'costo_inversion': pivot_cost})
    return history[history['costo_inversion'] > 0]

def crear_nuevo_usuario(datos_usuario):
    try:
        client = conectar_google()
        sheet = client.open_by_key(SHEET_ID).worksheet(SHEET_USERS)
        usuarios_existentes = sheet.col_values(1)
        if datos_usuario[0] in usuarios_existentes: 
            return False, "El usuario ya existe."
        sheet.append_row(datos_usuario)
        logger.info(f"Usuario creado: {datos_usuario[0]}")
        return True, "Usuario creado exitosamente."
    except Exception as e:
        logger.error(f"Error creando usuario: {str(e)}", exc_info=True)
        return False, f"Error: {str(e)}"

def guardar_transaccion(id_cli, fecha, ticker, tipo, cantidad, precio_unit, plataforma, comision, notas):
    """
    Guarda transacción con el orden CORRECTO según la estructura de Google Sheets
    """
    try:
        client = conectar_google()
        sheet = client.open_by_key(SHEET_ID).worksheet(SHEET_TRX)
        
        # 1. Generar ID Único
        id_trx = f"TRX-{int(time.time())}-{random.randint(100,999)}"
        
        # 2. Determinar Categoría (ACCION vs CRYPTO)
        plat_crypto = ['BINANCE', 'BYBIT', 'PHANTOM', 'WENIA', 'METAMASK', 'PHANTOM WALLET', 'COINBASE']
        ticker_crypto = ['BTC-USD', 'ETH-USD', 'SOL-USD', 'USDT', 'USDC', 'BNB', 'XRP', 'ADA', 'JUP-USD', 'JTO-USD', 'NOS-USD', 'SHDW-USD']
        
        categoria = "ACCION"
        if plataforma.upper() in plat_crypto or ticker.upper() in ticker_crypto or '-USD' in ticker.upper():
            categoria = "CRYPTO"
            
        # 3. Calcular Costo Total
        costo_total = float(cantidad) * float(precio_unit)
        
        # 4. Construir fila con el orden EXACTO de la hoja
        row = [
            sanitize_input(id_trx),                 # 1. ID_TRX
            str(fecha).strip(),                     # 2. FECHA (DD/MM/YYYY) - sin sanitizar
            sanitize_input(str(id_cli)),            # 3. ID_CLI
            sanitize_input(tipo.upper()),           # 4. TIPO_TRX (COMPRA/VENTA)
            sanitize_input(categoria),              # 5. CATEGORIA (ACCION/CRYPTO)
            sanitize_input(plataforma.upper()),     # 6. PLATAFORMA
            sanitize_input(ticker.upper()),         # 7. TICKER
            float(cantidad),                        # 8. CANTIDAD
            float(precio_unit),                     # 9. PRECIO_X_UNIT_USD
            "",                                     # 10. TRM (Vacío por ahora)
            float(costo_total),                     # 11. COSTO_TOTAL_USD
            float(comision),                        # 12. COMISION_USD
            "",                                     # 13. PALANCA_X (Vacío)
            "ACTIVO",                               # 14. ESTADO (soft delete)
        ]
        
        logger.info(f"💾 Guardando transacción: {tipo} {cantidad} {ticker} @ ${precio_unit}")
        logger.info(f"   Fecha recibida: '{fecha}' | Fecha en row: '{row[1]}'")
        logger.info(f"   Fila a guardar: {row}")
        
        sheet.append_row(row, value_input_option='USER_ENTERED')
        
        logger.info(f"✅ Transacción guardada: {ticker} para cliente {id_cli}")
        return True, "Transacción registrada correctamente"
        
    except Exception as e:
        logger.error(f"❌ Error guardando transacción: {str(e)}", exc_info=True)
        return False, f"Error al guardar en base de datos: {str(e)}"


def actualizar_estado_transaccion(id_trx, nuevo_estado):
    """
    Actualiza el estado de una transacción (soft delete).

    Args:
        id_trx: str - ID de la transacción (ej: TRX-1234567-123)
        nuevo_estado: str - "ACTIVO" o "INACTIVO"

    Returns:
        tuple: (bool exito, str mensaje)
    """
    try:
        client = conectar_google()
        sheet = client.open_by_key(SHEET_ID).worksheet(SHEET_TRX)
        data = sheet.get_all_values()

        if len(data) <= 1:
            return False, "No hay transacciones en la base de datos"

        headers = [h.strip().lower().replace(' ', '_') for h in data[0]]

        # Verificar/crear columna ESTADO si no existe
        if 'estado' not in headers:
            col_estado = len(headers) + 1
            sheet.update_cell(1, col_estado, 'ESTADO')
            headers.append('estado')
            logger.info(f"✅ Columna 'ESTADO' creada en posición {col_estado}")

        # Encontrar índices de columnas
        idx_estado = headers.index('estado') + 1  # gspread usa 1-indexed
        idx_id_trx = headers.index('id_trx') + 1 if 'id_trx' in headers else 1

        # Buscar la fila de la transacción
        for row_num, row in enumerate(data[1:], start=2):
            if len(row) > 0 and str(row[idx_id_trx - 1]).strip() == str(id_trx).strip():
                # Actualizar estado
                sheet.update_cell(row_num, idx_estado, nuevo_estado.upper())
                logger.info(f"✅ Transacción {id_trx} actualizada a estado '{nuevo_estado}'")
                return True, f"Transacción marcada como {nuevo_estado}"

        return False, f"Transacción {id_trx} no encontrada"

    except Exception as e:
        logger.error(f"❌ Error actualizando estado de transacción: {str(e)}", exc_info=True)
        return False, f"Error: {str(e)}"


def cargar_transacciones_cliente(cliente_id, incluir_inactivas=False):
    """
    Carga transacciones de un cliente para mostrar en UI.
    A diferencia de cargar_datos_generales(), retorna datos sin procesar
    para mostrar el historial completo.

    Args:
        cliente_id: str - ID del cliente
        incluir_inactivas: bool - Si True, incluye transacciones eliminadas

    Returns:
        pd.DataFrame con columnas originales
    """
    try:
        client = conectar_google()
        sheet = client.open_by_key(SHEET_ID).worksheet(SHEET_TRX)
        data = sheet.get_all_values()

        if len(data) <= 1:
            return pd.DataFrame()

        # Crear DataFrame
        df = pd.DataFrame(data[1:], columns=[h.strip() for h in data[0]])

        # Normalizar columnas
        df.columns = [c.strip().lower().replace(' ', '_') for c in df.columns]

        # Renombrar alias
        if 'id_cli' in df.columns and 'id_cliente' not in df.columns:
            df.rename(columns={'id_cli': 'id_cliente'}, inplace=True)

        # Filtrar por cliente
        df['id_cliente'] = df['id_cliente'].astype(str).str.strip()
        df = df[df['id_cliente'] == str(cliente_id).strip()].copy()

        # Filtrar por estado si es necesario
        if not incluir_inactivas and 'estado' in df.columns:
            df = df[
                (df['estado'].str.upper() == 'ACTIVO') |
                (df['estado'].isna()) |
                (df['estado'].str.strip() == '')
            ].copy()

        # Procesar fecha para ordenamiento
        if 'fecha' in df.columns:
            df['fecha'] = pd.to_datetime(df['fecha'], dayfirst=True, errors='coerce')
            df = df.sort_values('fecha', ascending=False)  # Más recientes primero

        return df

    except Exception as e:
        logger.error(f"❌ Error cargando transacciones para UI: {str(e)}", exc_info=True)
        return pd.DataFrame()


# --- PROCESAMIENTO COMPLETO CON CACHÉ ---
def procesar_portafolio_completo(cliente_id_filtro=None, incluir_historia=True):
    """
    Pipeline completo: Cargar → Limpiar → FIFO → Precios
    CON DOBLE VALIDACIÓN DE SEGURIDAD
    """
    df_raw, df_precios_db = cargar_datos_generales(cliente_id_filtro)
    
    if df_raw.empty:
        return pd.DataFrame(), pd.DataFrame(), pd.DataFrame(), df_precios_db
    
    # ===== DOBLE VALIDACIÓN DE SEGURIDAD =====
    if cliente_id_filtro is not None:
        if 'id_cliente' in df_raw.columns:
            cliente_id_str = str(cliente_id_filtro).strip()
            df_raw['id_cliente'] = df_raw['id_cliente'].astype(str).str.strip()
            
            # Verificar que SOLO hay datos del cliente correcto
            ids_presentes = df_raw['id_cliente'].unique()
            
            if len(ids_presentes) > 1:
                logger.error(f"🚨 VALIDACIÓN FALLÓ: Se encontraron {len(ids_presentes)} clientes diferentes: {ids_presentes}")
                logger.error(f"Se esperaba SOLO: {cliente_id_str}")
                # FILTRAR DE NUEVO (defensa en profundidad)
                df_raw = df_raw[df_raw['id_cliente'] == cliente_id_str].copy()
                logger.warning(f"♻️ Re-filtrado aplicado. Filas restantes: {len(df_raw)}")
            
            elif str(ids_presentes[0]) != cliente_id_str:
                logger.error(f"🚨 VALIDACIÓN FALLÓ: Se esperaba {cliente_id_str}, pero se encontró {ids_presentes[0]}")
                # FILTRAR DE NUEVO
                df_raw = df_raw[df_raw['id_cliente'] == cliente_id_str].copy()
                logger.warning(f"♻️ Re-filtrado aplicado. Filas restantes: {len(df_raw)}")
            else:
                logger.info(f"✅ Validación OK: Todos los datos pertenecen a {cliente_id_str}")
    
    # ===== CONTINUAR CON PROCESAMIENTO NORMAL =====
    df_clean = procesar_transacciones(df_raw)
    inventario = calcular_kardex(df_clean)
    
    if inventario.empty:
        return df_clean, pd.DataFrame(), pd.DataFrame(), df_precios_db
    
    # Obtener precios de mercado
    import market_data
    df_final = market_data.obtener_precios(inventario)
    
    # Agregar categorías
    if 'categoria' in df_clean.columns:
        mapa_cat = df_clean[['ticker', 'categoria']].drop_duplicates(subset='ticker').set_index('ticker')['categoria']
        df_final['categoria'] = df_final['ticker'].map(mapa_cat).fillna('Otros').str.upper()
    else:
        df_final['categoria'] = 'SIN CATEGORIA'
    
    # Calcular métricas adicionales
    df_final['valor_usd'] = df_final['precio_market'] * df_final['cantidad']
    df_final['costo_promedio'] = df_final.apply(
        lambda x: x['costo_total_usd'] / x['cantidad'] if x['cantidad'] > 0 else 0, 
        axis=1
    )
    df_final['PnL_Unitaria'] = df_final['valor_usd'] - df_final['costo_total_usd']
    
    # Preparar datos históricos
    df_history = pd.DataFrame()
    if incluir_historia:
        df_history = preparar_datos_grafico(df_clean, df_precios_db)
    
    return df_clean, df_final, df_history, df_precios_db

@st.cache_data(ttl=300, show_spinner=False)  # Cache por 5 minutos
def compute_global_portfolio_cached(pyme_name, force_refresh=False):
    """
    Versión cacheada del procesamiento global.
    force_refresh se usa como parte de la key para invalidar caché.
    """
    df_all_users = cargar_usuarios()
    
    if df_all_users.empty:
        return {
            'df_clean_global': pd.DataFrame(),
            'df_final_global': pd.DataFrame(),
            'df_history_global': pd.DataFrame(),
            'df_all_users': pd.DataFrame(),
            'ids_mis_clientes': []
        }
    
    # Filtrar usuarios: solo clientes de esta PYME
    df_users_pyme = df_all_users[
        (df_all_users['pyme_asociada'] == pyme_name) &
        (df_all_users['rol'] == 'cliente')
    ].copy()

    ids_mis_clientes = df_users_pyme['id_cliente'].astype(str).tolist()

    if not ids_mis_clientes:
        return {
            'df_clean_global': pd.DataFrame(),
            'df_final_global': pd.DataFrame(),
            'df_history_global': pd.DataFrame(),
            'df_all_users': df_users_pyme,
            'ids_mis_clientes': []
        }

    # Cargar todas las transacciones una sola vez
    df_raw_all, df_precios_db = cargar_datos_generales(cliente_id_filtro=None)

    if df_raw_all.empty:
        return {
            'df_clean_global': pd.DataFrame(),
            'df_final_global': pd.DataFrame(),
            'df_history_global': pd.DataFrame(),
            'df_all_users': df_users_pyme,
            'ids_mis_clientes': ids_mis_clientes
        }

    # Normalizar primero
    df_raw_all.columns = [c.strip().lower().replace(' ', '_') for c in df_raw_all.columns]

    # Filtrar por clientes de esta PYME
    col_id_raw = 'id_cliente' if 'id_cliente' in df_raw_all.columns else 'id_cli'
    if col_id_raw in df_raw_all.columns:
        df_raw_all[col_id_raw] = df_raw_all[col_id_raw].astype(str).str.strip()
        df_trx_pyme = df_raw_all[df_raw_all[col_id_raw].isin(ids_mis_clientes)].copy()
    else:
        df_trx_pyme = pd.DataFrame()

    if df_trx_pyme.empty:
        return {
            'df_clean_global': pd.DataFrame(),
            'df_final_global': pd.DataFrame(),
            'df_history_global': pd.DataFrame(),
            'df_all_users': df_users_pyme,
            'ids_mis_clientes': ids_mis_clientes
        }

    # Procesar
    df_clean = procesar_transacciones(df_trx_pyme)
    inventario_global = calcular_kardex(df_clean)

    if inventario_global.empty:
        return {
            'df_clean_global': df_clean,
            'df_final_global': pd.DataFrame(),
            'df_history_global': pd.DataFrame(),
            'df_all_users': df_users_pyme,
            'ids_mis_clientes': ids_mis_clientes
        }
    
    import market_data
    df_final_global = market_data.obtener_precios(inventario_global)
    
    if 'categoria' in df_clean.columns:
        mapa_cat = df_clean[['ticker', 'categoria']].drop_duplicates(subset='ticker').set_index('ticker')['categoria']
        df_final_global['categoria'] = df_final_global['ticker'].map(mapa_cat).fillna('Otros').str.upper()
    else:
        df_final_global['categoria'] = 'SIN CATEGORIA'
    
    df_final_global['valor_usd'] = df_final_global['precio_market'] * df_final_global['cantidad']
    df_final_global['costo_promedio'] = df_final_global.apply(
        lambda x: x['costo_total_usd'] / x['cantidad'] if x['cantidad'] > 0 else 0, 
        axis=1
    )
    df_final_global['PnL_Unitaria'] = df_final_global['valor_usd'] - df_final_global['costo_total_usd']
    
    df_history_global = preparar_datos_grafico(df_clean, df_precios_db)

    return {
        'df_clean_global': df_clean,
        'df_final_global': df_final_global,
        'df_history_global': df_history_global,
        'df_all_users': df_users_pyme,
        'ids_mis_clientes': ids_mis_clientes
    }


# ============================================================================
# MODO SNAPSHOT - FUNCIONES NUEVAS
# ============================================================================

def guardar_snapshot_como_transacciones(id_cliente, plataforma, activos_list):
    """
    Guarda el estado actual del portfolio como transacciones COMPRA.

    Args:
        id_cliente: str - ID del cliente
        plataforma: str - "HAPI" | "IBKR" | "BINANCE" | etc.
        activos_list: list[dict] - Lista de activos con estructura:
            [{'ticker': 'AAPL', 'cantidad': 10.5, 'precio_promedio': 150.25}, ...]

    Returns:
        tuple: (bool exito, str mensaje, int num_transacciones)
    """
    try:
        if not activos_list:
            return False, "No hay activos para guardar", 0

        fecha_actual = datetime.now().strftime("%d/%m/%Y")
        num_guardadas = 0
        errores = []

        for activo in activos_list:
            ticker = activo.get('ticker', '').upper().strip()
            cantidad = float(activo.get('cantidad', 0))
            precio_promedio = float(activo.get('precio_promedio', 0))

            if not ticker or cantidad <= 0 or precio_promedio <= 0:
                errores.append(f"Datos inválidos para {ticker}")
                continue

            # Usar la función existente para guardar
            ok, msg = guardar_transaccion(
                id_cli=id_cliente,
                fecha=fecha_actual,
                ticker=ticker,
                tipo="COMPRA",
                cantidad=cantidad,
                precio_unit=precio_promedio,
                plataforma=plataforma,
                comision=0,
                notas="[SNAPSHOT] Carga inicial"
            )

            if ok:
                num_guardadas += 1
                logger.info(f"✅ Snapshot guardado: {ticker} x {cantidad} @ ${precio_promedio}")
            else:
                errores.append(f"{ticker}: {msg}")

        if num_guardadas > 0:
            # Actualizar método de carga del usuario
            actualizar_metodo_carga(id_cliente, 'snapshot')

            if errores:
                return True, f"Guardadas {num_guardadas} transacciones. Errores: {'; '.join(errores)}", num_guardadas
            return True, f"Guardadas {num_guardadas} transacciones exitosamente", num_guardadas
        else:
            return False, f"No se pudo guardar ninguna transacción. Errores: {'; '.join(errores)}", 0

    except Exception as e:
        logger.error(f"❌ Error en guardar_snapshot: {str(e)}", exc_info=True)
        return False, f"Error: {str(e)}", 0


def detectar_metodo_carga(cliente_id):
    """
    Detecta si un cliente usa modo snapshot o completo.

    Returns:
        str: 'snapshot' | 'completo' | 'mixto' | 'vacio'
    """
    try:
        # 1. Primero intentar leer campo metodo_carga de la BD
        client = conectar_google()
        sheet = client.open_by_key(SHEET_ID).worksheet(SHEET_USERS)
        data = sheet.get_all_values()

        if len(data) <= 1:
            return 'vacio'

        headers = [h.strip().lower() for h in data[0]]

        # Buscar columna metodo_carga
        if 'metodo_carga' in headers:
            idx_metodo = headers.index('metodo_carga')
            idx_id = headers.index('id_cliente') if 'id_cliente' in headers else -1

            if idx_id >= 0:
                for row in data[1:]:
                    if len(row) > idx_id and str(row[idx_id]).strip() == str(cliente_id).strip():
                        if len(row) > idx_metodo and row[idx_metodo].strip():
                            return row[idx_metodo].strip().lower()
                        break

        # 2. Si no hay campo, inferir del historial de transacciones
        df_trx, _ = cargar_datos_generales(cliente_id_filtro=cliente_id)

        if df_trx.empty:
            return 'vacio'

        # Procesar fechas
        df_trx = procesar_transacciones(df_trx)

        if 'fecha' not in df_trx.columns or df_trx['fecha'].isna().all():
            return 'vacio'

        # Analizar fechas
        fechas_unicas = df_trx['fecha'].dropna().unique()

        if len(fechas_unicas) == 0:
            return 'vacio'
        elif len(fechas_unicas) == 1:
            # Todas las transacciones en una sola fecha → probablemente snapshot
            fecha_unica = pd.to_datetime(fechas_unicas[0])
            dias_desde = (datetime.now() - fecha_unica).days

            if dias_desde <= 7:
                return 'snapshot'
            else:
                return 'completo'
        else:
            # Múltiples fechas → completo o mixto
            fecha_min = pd.to_datetime(df_trx['fecha'].min())
            fecha_max = pd.to_datetime(df_trx['fecha'].max())
            rango_dias = (fecha_max - fecha_min).days

            if rango_dias <= 7:
                return 'snapshot'
            else:
                return 'completo'

    except Exception as e:
        logger.error(f"❌ Error detectando método: {str(e)}", exc_info=True)
        return 'vacio'


def actualizar_metodo_carga(cliente_id, nuevo_metodo):
    """
    Actualiza el campo metodo_carga en Sheet "Usuarios".
    Si la columna no existe, la crea.

    Args:
        cliente_id: str
        nuevo_metodo: str - "snapshot" | "completo" | "mixto"

    Returns:
        bool: True si exitoso
    """
    try:
        client = conectar_google()
        sheet = client.open_by_key(SHEET_ID).worksheet(SHEET_USERS)
        data = sheet.get_all_values()

        if len(data) <= 1:
            logger.warning("Sheet de usuarios vacía")
            return False

        headers = [h.strip().lower() for h in data[0]]

        # Verificar si existe la columna metodo_carga
        if 'metodo_carga' not in headers:
            # Agregar columna al final
            col_nueva = len(headers) + 1
            sheet.update_cell(1, col_nueva, 'metodo_carga')
            headers.append('metodo_carga')
            logger.info(f"✅ Columna 'metodo_carga' creada en posición {col_nueva}")

        # Encontrar índice de columnas
        idx_metodo = headers.index('metodo_carga') + 1  # +1 porque gspread usa 1-indexed
        idx_id = headers.index('id_cliente') + 1 if 'id_cliente' in headers else -1

        if idx_id < 0:
            logger.error("No se encontró columna id_cliente")
            return False

        # Buscar fila del cliente
        for row_num, row in enumerate(data[1:], start=2):
            if len(row) >= idx_id and str(row[idx_id - 1]).strip() == str(cliente_id).strip():
                # Actualizar valor
                sheet.update_cell(row_num, idx_metodo, nuevo_metodo)
                logger.info(f"✅ metodo_carga actualizado a '{nuevo_metodo}' para cliente {cliente_id}")
                return True

        logger.warning(f"Cliente {cliente_id} no encontrado en la BD")
        return False

    except Exception as e:
        logger.error(f"❌ Error actualizando método: {str(e)}", exc_info=True)
        return False


def procesar_portafolio_auto(cliente_id, incluir_historia=True):
    """
    Pipeline inteligente que procesa portfolio según método detectado.

    Proceso:
    1. Detectar método con detectar_metodo_carga()
    2. Si método == 'snapshot' o 'vacio':
       - incluir_historia = False (forzar)
       - df_history estará vacío
    3. Si método == 'completo' o 'mixto':
       - Usar incluir_historia según parámetro

    Returns:
        tuple: (df_clean, df_final, df_history, df_precios_db, metodo_usado)
    """
    # Detectar método
    metodo = detectar_metodo_carga(cliente_id)
    logger.info(f"📊 Método detectado para {cliente_id}: {metodo}")

    # Ajustar parámetro según método
    if metodo in ['snapshot', 'vacio']:
        incluir_historia_real = False
        logger.info(f"📸 Modo snapshot: deshabilitando historial")
    else:
        incluir_historia_real = incluir_historia

    # Llamar a la función existente
    df_clean, df_final, df_history, df_precios_db = procesar_portafolio_completo(
        cliente_id_filtro=cliente_id,
        incluir_historia=incluir_historia_real
    )

    # En modo snapshot, asegurar que df_history esté vacío
    if metodo == 'snapshot':
        df_history = pd.DataFrame()

    return df_clean, df_final, df_history, df_precios_db, metodo