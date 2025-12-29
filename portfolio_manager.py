import pandas as pd
import gspread
from google.oauth2.service_account import Credentials
import market_data  # <--- IMPORTAMOS TU NUEVO ARCHIVO
import streamlit as st
import json

# --- CONFIGURACIÓN ---
SHEET_ID = "1Ho60bpw8w7L4XFkFmYtDX89LNDEgdNiiU9EQSZDOoxI"
SHEET_NAME = "Hoja 5" 

def conectar_y_cargar():
    print("🔌 Conectando a Google Sheets...")
    scope = ["https://www.googleapis.com/auth/spreadsheets", "https://www.googleapis.com/auth/drive"]
    
    # LÓGICA HÍBRIDA: Nube vs Local
    try:
        # Intento 1: ¿Estoy en la nube? (Busco en Secretos de Streamlit)
        if "gcp_service_account" in st.secrets:
            # Parseamos el secreto que viene como objeto TOML
            creds_dict = dict(st.secrets["gcp_service_account"])
            creds = Credentials.from_service_account_info(creds_dict, scopes=scope)
            print("☁️ Usando credenciales de la Nube")
            
        # Intento 2: ¿Estoy en local? (Busco el archivo json)
        else:
            creds = Credentials.from_service_account_file("credentials.json", scopes=scope)
            print("💻 Usando credenciales Locales")
            
    except Exception as e:
        # Fallback de emergencia por si algo sale mal con el formato
        print(f"⚠️ Error leyendo secretos, intentando local... Detalle: {e}")
        creds = Credentials.from_service_account_file("credentials.json", scopes=scope)

    client = gspread.authorize(creds)
    sheet = client.open_by_key(SHEET_ID).worksheet(SHEET_NAME)
    data = sheet.get_all_values()
    return pd.DataFrame(data[1:], columns=data[0])

def procesar_transacciones(df):
    df.columns = [c.strip().lower().replace(' ', '_') for c in df.columns]
    cols_num = ['cantidad', 'precio_x_unit_usd', 'costo_total_usd']
    for col in cols_num:
        df[col] = pd.to_numeric(df[col].astype(str).str.replace(',', ''), errors='coerce').fillna(0)
    
    # Signos negativos para salidas
    tipos_salida = ['VENTA', 'LIQUIDACION', 'PERP_LOSS']
    mask_salida = df['tipo_trx'].str.upper().isin(tipos_salida)
    df.loc[mask_salida, 'cantidad'] = df.loc[mask_salida, 'cantidad'].abs() * -1
    
    return df

def main():
    # 1. Obtener Datos
    df_raw = conectar_y_cargar()
    df_clean = procesar_transacciones(df_raw)
    
    # 2. Calcular Inventario
    inventario = df_clean.groupby('ticker')[['cantidad']].sum().reset_index()
    inventario = inventario[inventario['cantidad'].abs() > 0.000001] # Quitar saldos cero
    
    # 3. ENRIQUECER CON PRECIOS (La magia nueva) 🌟
    inventario = market_data.obtener_precios(inventario)
    
    # 4. Obtener TRM y convertir
    trm_hoy = market_data.obtener_trm_actual()
    inventario['valor_cop'] = inventario['valor_usd'] * trm_hoy
    
    # 5. IMPRIMIR RESULTADOS FINALES
    print("\n" + "="*50)
    print("🚀 ESTADO ACTUAL DEL PORTAFOLIO")
    print("="*50)
    
    # Formato bonito para imprimir
    display_df = inventario.copy()
    display_df['precio_market'] = display_df['precio_market'].map('${:,.2f}'.format)
    display_df['valor_usd'] = display_df['valor_usd'].map('${:,.2f}'.format)
    display_df['valor_cop'] = display_df['valor_cop'].map('${:,.0f}'.format)
    
    print(display_df[['ticker', 'cantidad', 'precio_market', 'valor_usd', 'valor_cop']])
    
    total_usd = inventario['valor_usd'].sum()
    total_cop = inventario['valor_cop'].sum()
    
    print("-" * 50)
    print(f"💰 PATRIMONIO TOTAL USD:  ${total_usd:,.2f}")
    print(f"🇨🇴 PATRIMONIO TOTAL COP:  ${total_cop:,.0f}")
    print("=" * 50)

if __name__ == "__main__":
    main()