#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DROPPERS AUTO SYNC v4.3 - Google Sheets Manager CONSOLIDADO
============================================================
Gestión completa con cálculo de precios, validación y backups
✅ NUEVO: Función para obtener SKUs por availability
"""

import pandas as pd
import os
import math
import json
from google.oauth2 import service_account
from googleapiclient.discovery import build
from datetime import datetime
from config import (
    GOOGLE_CREDENTIALS, SPREADSHEET_ID_CATALOGO, SPREADSHEET_ID_FACEBOOK,
    HOJA_CONSOLIDADA, HOJA_FACEBOOK
)


class SheetsManager:
    """Gestor completo de operaciones con Google Sheets"""
    
    def __init__(self):
        try:
            self.creds = service_account.Credentials.from_service_account_info(
                GOOGLE_CREDENTIALS,
                scopes=['https://www.googleapis.com/auth/spreadsheets']
            )
            self.service = build('sheets', 'v4', credentials=self.creds)
            self.sku_column = None
            print("✅ Conexión con Google Sheets establecida")
        except Exception as e:
            print(f"❌ Error inicializando Google Sheets: {e}")
            raise
    
    def _index_to_letter(self, index):
        """Convierte índice a letra (0->A, 25->Z, 26->AA)"""
        result = ""
        while index >= 0:
            result = chr(index % 26 + 65) + result
            index = index // 26 - 1
        return result
    
    def _cargar_margen_configurado(self):
        """Carga margen de ganancia desde config"""
        margen_file = "margen_config.json"
        if os.path.exists(margen_file):
            try:
                with open(margen_file, 'r') as f:
                    config = json.load(f)
                return config.get('margen_porcentaje', 45)
            except:
                pass
        return 45
    
    def _calcular_precio_venta(self, precio_original_str):
        """
        Calcula precio de venta con margen configurable y redondeo comercial
        Consolidado desde corregir_precios_venta.py
        """
        try:
            margen_porcentaje = self._cargar_margen_configurado()
            
            # Limpiar precio
            precio_limpio = str(precio_original_str).replace('$', '').replace('ARS', '').strip()
            
            # Manejar diferentes formatos (argentino e inglés)
            if ',' in precio_limpio and '.' in precio_limpio:
                # 1.234,56 (argentino)
                precio_limpio = precio_limpio.replace('.', '').replace(',', '.')
            elif ',' in precio_limpio:
                partes = precio_limpio.split(',')
                if len(partes[-1]) <= 2:
                    # 1234,56 (decimal argentino)
                    precio_limpio = precio_limpio.replace(',', '.')
                else:
                    # 1,234 (separador de miles)
                    precio_limpio = precio_limpio.replace(',', '')
            elif '.' in precio_limpio:
                partes = precio_limpio.split('.')
                if len(partes[-1]) > 2:
                    # 1.234 (separador de miles argentino)
                    precio_limpio = precio_limpio.replace('.', '')
            
            precio_base = float(precio_limpio) if precio_limpio else 0
            
            if precio_base <= 0:
                return 'N/D'
            
            # Aplicar margen
            precio_con_margen = precio_base * (1 + margen_porcentaje / 100)
            
            # Redondeo comercial según rangos
            if precio_con_margen < 100:
                redondeado = int(math.ceil(precio_con_margen / 10) * 10)
            elif precio_con_margen < 500:
                redondeado = int(math.ceil(precio_con_margen / 50) * 50)
            elif precio_con_margen < 1000:
                redondeado = int(math.ceil(precio_con_margen / 100) * 100)
            elif precio_con_margen < 2000:
                if precio_con_margen < 1200:
                    redondeado = 1000
                elif precio_con_margen < 1700:
                    redondeado = 1500
                else:
                    redondeado = 2000
            elif precio_con_margen < 5000:
                redondeado = int(math.ceil(precio_con_margen / 500) * 500)
            elif precio_con_margen < 10000:
                redondeado = int(math.ceil(precio_con_margen / 1000) * 1000)
            elif precio_con_margen < 50000:
                if precio_con_margen < 20000:
                    redondeado = int(math.ceil(precio_con_margen / 2000) * 2000)
                else:
                    redondeado = int(math.ceil(precio_con_margen / 5000) * 5000)
            else:
                redondeado = int(math.ceil(precio_con_margen / 10000) * 10000)
            
            return f"{redondeado} ARS"
            
        except Exception as e:
            return 'N/D'
    
    def _encontrar_columna_sku(self):
        """Encuentra columna SKU dinámicamente"""
        if self.sku_column:
            return self.sku_column
        
        try:
            result = self.service.spreadsheets().values().get(
                spreadsheetId=SPREADSHEET_ID_CATALOGO,
                range=f"{HOJA_CONSOLIDADA}!1:1"
            ).execute()
            
            headers = result.get('values', [[]])[0]
            
            for idx, header in enumerate(headers):
                if header.lower().strip() == 'sku':
                    self.sku_column = self._index_to_letter(idx)
                    return self.sku_column
            
            # Default: columna C (índice 2)
            self.sku_column = 'C'
            return self.sku_column
            
        except Exception as e:
            self.sku_column = 'C'
            return self.sku_column
    
    def leer_skus_existentes(self):
        """Lee SOLO los SKUs (optimizado)"""
        try:
            print("📋 Leyendo SKUs del catálogo...")
            
            sku_col = self._encontrar_columna_sku()
            
            result = self.service.spreadsheets().values().get(
                spreadsheetId=SPREADSHEET_ID_CATALOGO,
                range=f"{HOJA_CONSOLIDADA}!{sku_col}:{sku_col}"
            ).execute()
            
            values = result.get('values', [])
            
            if not values or len(values) < 2:
                print("   ℹ️  Catálogo vacío")
                return set()
            
            skus = set()
            for row in values[1:]:
                if row and row[0] and row[0] != 'N/D':
                    skus.add(str(row[0]).strip())
            
            print(f"   ✅ {len(skus)} SKUs encontrados")
            return skus
            
        except Exception as e:
            print(f"   ❌ Error leyendo SKUs: {e}")
            print("   💡 Verifica tu conexión a Internet")
            return set()
    
    def leer_catalogo_completo(self):
        """Lee el catálogo completo"""
        try:
            print("📊 Leyendo catálogo completo...")
            
            result = self.service.spreadsheets().values().get(
                spreadsheetId=SPREADSHEET_ID_CATALOGO,
                range=f"{HOJA_CONSOLIDADA}!A:Z"
            ).execute()
            
            values = result.get('values', [])
            
            if not values or len(values) < 2:
                print("   ℹ️  Catálogo vacío")
                return pd.DataFrame()
            
            df = pd.DataFrame(values[1:], columns=values[0])
            print(f"   ✅ {len(df)} productos leídos")
            
            return df
            
        except Exception as e:
            print(f"   ❌ Error leyendo catálogo: {e}")
            print("   💡 Verifica tu conexión a Internet y credenciales")
            return pd.DataFrame()
    
    def obtener_skus_con_availability(self, availability_status="out of stock"):
        """
        ✅ NUEVO: Obtiene SKUs filtrados por availability
        
        Args:
            availability_status: Estado a buscar (default: "out of stock")
        
        Returns:
            set: SKUs que tienen ese availability
        
        Ejemplo:
            manager = SheetsManager()
            skus_agotados = manager.obtener_skus_con_availability("out of stock")
            skus_disponibles = manager.obtener_skus_con_availability("in stock")
        """
        try:
            print(f"🔍 Buscando SKUs con availability '{availability_status}'...")
            
            df = self.leer_catalogo_completo()
            
            if df.empty:
                print("   ℹ️  Catálogo vacío")
                return set()
            
            # Buscar columna availability
            col_availability = None
            for col in df.columns:
                if 'availability' in str(col).lower():
                    col_availability = col
                    break
            
            if not col_availability:
                print("   ⚠️  No se encontró columna 'availability'")
                return set()
            
            # Buscar columna SKU
            col_sku = None
            for idx, col in enumerate(df.columns):
                if 'sku' in str(col).lower() or idx == 2:
                    col_sku = col
                    break
            
            if not col_sku:
                print("   ⚠️  No se encontró columna 'sku'")
                return set()
            
            # Filtrar por availability
            skus_filtrados = set()
            for _, row in df.iterrows():
                avail = str(row.get(col_availability, '')).lower().strip()
                if avail == availability_status.lower():
                    sku = str(row[col_sku]).strip()
                    if sku and sku != 'N/D':
                        skus_filtrados.add(sku)
            
            print(f"   ✅ {len(skus_filtrados)} SKUs encontrados con '{availability_status}'")
            return skus_filtrados
            
        except Exception as e:
            print(f"   ❌ Error: {e}")
            import traceback
            traceback.print_exc()
            return set()
    
    def _crear_backup(self):
        """Crea backup automático"""
        try:
            timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
            nombre_backup = f"BACKUP_{timestamp}"
            
            print(f"   💾 Creando backup: {nombre_backup}...")
            
            spreadsheet = self.service.spreadsheets().get(
                spreadsheetId=SPREADSHEET_ID_CATALOGO
            ).execute()
            
            source_sheet_id = None
            for sheet in spreadsheet.get('sheets', []):
                if sheet['properties']['title'] == HOJA_CONSOLIDADA:
                    source_sheet_id = sheet['properties']['sheetId']
                    break
            
            if not source_sheet_id:
                return False
            
            request_body = {
                'requests': [{
                    'duplicateSheet': {
                        'sourceSheetId': source_sheet_id,
                        'newSheetName': nombre_backup
                    }
                }]
            }
            
            self.service.spreadsheets().batchUpdate(
                spreadsheetId=SPREADSHEET_ID_CATALOGO,
                body=request_body
            ).execute()
            
            print(f"   ✅ Backup creado")
            return True
            
        except Exception as e:
            print(f"   ⚠️  No se pudo crear backup: {e}")
            return False
    
    def _validar_dataframe(self, df):
        """Valida DataFrame antes de guardar"""
        errores = []
        
        if df.empty:
            errores.append("DataFrame vacío")
            return False, errores
        
        # Validar columnas requeridas
        requeridas = ['sku', 'titulo', 'precio']
        for col in requeridas:
            if col not in df.columns:
                errores.append(f"Falta columna: {col}")
        
        if errores:
            return False, errores
        
        # Validar SKUs únicos
        if 'sku' in df.columns and df['sku'].duplicated().any():
            duplicados = df[df['sku'].duplicated()]['sku'].tolist()
            errores.append(f"SKUs duplicados: {duplicados[:5]}")
        
        return len(errores) == 0, errores
    
    def _corregir_estructura_columnas(self, df):
        """
        Asegura estructura correcta de columnas
        Consolidado desde migrar_columnas.py
        """
        print("   🔧 Verificando estructura de columnas...")
        
        # Definir orden correcto
        columnas_correctas = [
            'url', 'titulo', 'sku', 'precio', 'precio_venta',
            'descripcion', 'imagenes', 'categoria', 'availability',
            'fecha_scraping'
        ]
        
        # Crear DataFrame con estructura correcta
        df_corregido = pd.DataFrame()
        
        for col in columnas_correctas:
            if col in df.columns:
                df_corregido[col] = df[col]
            elif col == 'precio_venta':
                # Calcular si no existe
                if 'precio' in df.columns:
                    df_corregido['precio_venta'] = df['precio'].apply(self._calcular_precio_venta)
                else:
                    df_corregido['precio_venta'] = 'N/D'
            else:
                df_corregido[col] = 'N/D'
        
        return df_corregido
    
    def guardar_catalogo(self, df, crear_backup=True, validar_estructura=True):
        """Guarda catálogo con validación y corrección automática"""
        try:
            print("\n📊 Guardando catálogo...")
            
            # Corregir estructura si es necesario
            if validar_estructura:
                df = self._corregir_estructura_columnas(df)
            
            # Validar
            valido, errores = self._validar_dataframe(df)
            if not valido:
                print("   ⚠️  Advertencias:")
                for error in errores:
                    print(f"      • {error}")
                return False
            
            # Backup
            if crear_backup:
                self._crear_backup()
            
            # Limpiar hoja
            self.service.spreadsheets().values().clear(
                spreadsheetId=SPREADSHEET_ID_CATALOGO,
                range=f"{HOJA_CONSOLIDADA}!A:Z"
            ).execute()
            
            # Preparar datos
            headers = df.columns.tolist()
            values = [headers] + df.fillna("N/D").astype(str).values.tolist()
            
            # Escribir
            self.service.spreadsheets().values().update(
                spreadsheetId=SPREADSHEET_ID_CATALOGO,
                range=f"{HOJA_CONSOLIDADA}!A1",
                valueInputOption='RAW',
                body={'values': values}
            ).execute()
            
            print(f"   ✅ {len(df)} productos guardados")
            return True
            
        except Exception as e:
            print(f"   ❌ Error guardando: {e}")
            import traceback
            traceback.print_exc()
            return False
    
    def guardar_facebook_feed(self, df):
        """Guarda feed optimizado para Facebook"""
        try:
            print("📱 Guardando feed de Facebook...")
            
            df_fb = self._preparar_feed_facebook(df)
            
            # Limpiar hoja
            self.service.spreadsheets().values().clear(
                spreadsheetId=SPREADSHEET_ID_FACEBOOK,
                range=f"{HOJA_FACEBOOK}!A:Z"
            ).execute()
            
            # Escribir
            headers = df_fb.columns.tolist()
            values = [headers] + df_fb.fillna("N/D").astype(str).values.tolist()
            
            self.service.spreadsheets().values().update(
                spreadsheetId=SPREADSHEET_ID_FACEBOOK,
                range=f"{HOJA_FACEBOOK}!A1",
                valueInputOption='RAW',
                body={'values': values}
            ).execute()
            
            print(f"   ✅ {len(df_fb)} productos en feed")
            return True
            
        except Exception as e:
            print(f"   ❌ Error guardando feed: {e}")
            return False
    
    def _preparar_feed_facebook(self, df):
        """Prepara DataFrame con formato de Facebook Catalog"""
        df_fb = df.copy()
        
        # Validar precios antes de enviar
        if 'precio_venta' in df_fb.columns:
            for idx, row in df_fb.iterrows():
                precio_str = str(row.get('precio_venta', '0 ARS'))
                try:
                    precio_num = ''.join(c for c in precio_str if c.isdigit() or c == '.')
                    precio_val = float(precio_num) if precio_num else 0
                    
                    if precio_val < 100 or precio_val > 1000000:
                        df_fb.at[idx, 'precio_venta'] = '0 ARS'
                except:
                    df_fb.at[idx, 'precio_venta'] = '0 ARS'
        
        # Asegurar columnas requeridas por Facebook
        if 'id' not in df_fb.columns:
            df_fb['id'] = df_fb['sku']
        
        if 'availability' not in df_fb.columns:
            df_fb['availability'] = 'in stock'
        
        if 'condition' not in df_fb.columns:
            df_fb['condition'] = 'new'
        
        if 'image_link' not in df_fb.columns:
            df_fb['image_link'] = df_fb['imagenes'].apply(
                lambda x: x.split('\n')[0] if x != 'N/D' else ''
            )
        
        if 'title' not in df_fb.columns:
            df_fb['title'] = df_fb['titulo']
        
        if 'price' not in df_fb.columns:
            df_fb['price'] = df_fb['precio_venta']
        
        # Columnas finales para Facebook
        columnas_fb = [
            'id', 'title', 'description', 'availability',
            'condition', 'price', 'image_link', 'categoria'
        ]
        
        for col in columnas_fb:
            if col not in df_fb.columns:
                df_fb[col] = 'N/D'
        
        return df_fb[columnas_fb]
    
    def marcar_agotados_en_sheets(self, skus_agotados, df_actual):
        """Marca productos agotados"""
        if not skus_agotados or df_actual.empty:
            return df_actual
        
        print(f"\n🚫 Marcando {len(skus_agotados)} productos como agotados...")
        
        df_actualizado = df_actual.copy()
        
        if 'availability' not in df_actualizado.columns:
            df_actualizado['availability'] = 'in stock'
        
        if 'sku' not in df_actualizado.columns:
            print("   ⚠️  No se encontró columna 'sku'")
            return df_actual
        
        for sku in skus_agotados:
            mask = df_actualizado['sku'] == sku
            df_actualizado.loc[mask, 'availability'] = 'out of stock'
        
        print(f"   ✅ Productos marcados")
        return df_actualizado
    
    def actualizar_precios_en_sheets(self, precios_actualizados, df_actual):
        """Actualiza precios en DataFrame"""
        if not precios_actualizados or df_actual.empty:
            return df_actual
        
        print(f"\n💰 Actualizando {len(precios_actualizados)} precios...")
        
        df_actualizado = df_actual.copy()
        
        if 'sku' not in df_actualizado.columns:
            print("   ⚠️  No se encontró columna 'sku'")
            return df_actual
        
        if 'precio' not in df_actualizado.columns:
            df_actualizado['precio'] = 'N/D'
        
        if 'precio_venta' not in df_actualizado.columns:
            df_actualizado['precio_venta'] = 'N/D'
        
        for sku, precio_nuevo in precios_actualizados.items():
            mask = df_actualizado['sku'] == sku
            df_actualizado.loc[mask, 'precio'] = precio_nuevo
            df_actualizado.loc[mask, 'precio_venta'] = self._calcular_precio_venta(precio_nuevo)
        
        print(f"   ✅ Precios actualizados")
        return df_actualizado
    
    def agregar_productos_nuevos(self, df_actual, df_nuevos):
        """Agrega productos nuevos al catálogo"""
        if df_nuevos.empty:
            return df_actual
        
        print(f"\n🆕 Agregando {len(df_nuevos)} productos nuevos...")
        
        if df_actual.empty:
            # Calcular precios de venta para todos
            if 'precio_venta' not in df_nuevos.columns and 'precio' in df_nuevos.columns:
                df_nuevos['precio_venta'] = df_nuevos['precio'].apply(self._calcular_precio_venta)
            return df_nuevos
        
        # Calcular precio_venta para productos nuevos
        if 'precio_venta' not in df_nuevos.columns and 'precio' in df_nuevos.columns:
            print("   💰 Calculando precios de venta...")
            df_nuevos['precio_venta'] = df_nuevos['precio'].apply(self._calcular_precio_venta)
        
        # Sincronizar columnas
        for col in df_actual.columns:
            if col not in df_nuevos.columns:
                df_nuevos[col] = 'N/D'
        
        for col in df_nuevos.columns:
            if col not in df_actual.columns:
                df_actual[col] = 'N/D'
        
        df_nuevos = df_nuevos[df_actual.columns]
        
        # Concatenar
        df_combinado = pd.concat([df_actual, df_nuevos], ignore_index=True)
        
        # Eliminar duplicados
        if 'sku' in df_combinado.columns:
            df_combinado = df_combinado.drop_duplicates(subset=['sku'], keep='last')
        
        print(f"   ✅ Total productos: {len(df_combinado)}")
        return df_combinado
    
    def actualizar_catalogo_completo(self, df_nuevos, skus_agotados, precios_actualizados=None):
        """Actualización completa del catálogo"""
        print("\n" + "="*70)
        print("💾 ACTUALIZACIÓN DE GOOGLE SHEETS")
        print("="*70)
        
        # Leer catálogo actual
        df_actual = self.leer_catalogo_completo()
        
        if df_actual.empty and not df_nuevos.empty:
            print("   ⚠️  Catálogo actual vacío, creando nuevo")
            df_actual = pd.DataFrame()
        
        # Marcar agotados
        if skus_agotados and not df_actual.empty:
            df_actual = self.marcar_agotados_en_sheets(skus_agotados, df_actual)
        
        # Actualizar precios
        if precios_actualizados and not df_actual.empty:
            df_actual = self.actualizar_precios_en_sheets(precios_actualizados, df_actual)
        
        # Agregar nuevos
        df_final = self.agregar_productos_nuevos(df_actual, df_nuevos)
        
        # Guardar
        if not self.guardar_catalogo(df_final):
            print("   ⚠️  Error guardando, devolviendo catálogo actual")
            return df_actual if not df_actual.empty else df_final
        
        # Guardar feed Facebook
        self.guardar_facebook_feed(df_final)
        
        return df_final
    
    def corregir_precios_catalogo(self, margen_porcentaje=None):
        """
        Corrige todos los precios de venta en el catálogo
        Consolidado desde corregir_precios_venta.py
        """
        print("\n" + "="*70)
        print("🔧 CORRECCIÓN DE PRECIOS DE VENTA")
        print("="*70)
        print()
        
        if margen_porcentaje is not None:
            # Guardar nuevo margen
            try:
                with open("margen_config.json", 'w') as f:
                    json.dump({'margen_porcentaje': margen_porcentaje}, f)
                print(f"💰 Usando margen: {margen_porcentaje}%")
            except:
                pass
        else:
            margen_porcentaje = self._cargar_margen_configurado()
            print(f"💰 Usando margen configurado: {margen_porcentaje}%")
        
        print()
        
        # Leer catálogo
        df = self.leer_catalogo_completo()
        
        if df.empty:
            print("❌ No hay productos en el catálogo")
            return False
        
        print(f"📦 Total productos: {len(df)}")
        print()
        
        # Identificar columnas
        col_precio_original = None
        col_precio_venta = None
        
        for idx, col in enumerate(df.columns):
            col_lower = str(col).lower().strip()
            if idx == 3 or ('precio' in col_lower and 'venta' not in col_lower):
                col_precio_original = col
            elif idx == 4 or 'venta' in col_lower:
                col_precio_venta = col
        
        if not col_precio_original:
            print("❌ No se encontró columna de precio original")
            return False
        
        # Crear columna si no existe
        if not col_precio_venta:
            col_precio_venta = 'precio_venta'
            df[col_precio_venta] = ''
        
        # Calcular precios
        print("💰 Calculando precios de venta...")
        
        precios_actualizados = 0
        for idx, row in df.iterrows():
            precio_original = row[col_precio_original]
            precio_venta = self._calcular_precio_venta(precio_original)
            
            if precio_venta != 'N/D':
                df.at[idx, col_precio_venta] = precio_venta
                precios_actualizados += 1
            
            if (idx + 1) % 100 == 0:
                print(f"   Procesados: {idx + 1}/{len(df)}", end='\r')
        
        print(f"   Procesados: {len(df)}/{len(df)}")
        print()
        print(f"✅ Precios actualizados: {precios_actualizados}")
        print()
        
        # Guardar
        print("💾 Guardando catálogo actualizado...")
        
        if self.guardar_catalogo(df, crear_backup=True):
            print("✅ Catálogo guardado exitosamente")
            return True
        else:
            print("❌ Error guardando catálogo")
            return False


# Funciones auxiliares
def obtener_skus_existentes():
    """Obtiene SKUs existentes"""
    try:
        manager = SheetsManager()
        return manager.leer_skus_existentes()
    except Exception as e:
        print(f"❌ Error obteniendo SKUs: {e}")
        return set()


def actualizar_sheets_completo(df_nuevos, skus_agotados, precios_actualizados=None):
    """Actualización completa"""
    try:
        manager = SheetsManager()
        return manager.actualizar_catalogo_completo(df_nuevos, skus_agotados, precios_actualizados)
    except Exception as e:
        print(f"❌ Error actualizando Sheets: {e}")
        return pd.DataFrame()