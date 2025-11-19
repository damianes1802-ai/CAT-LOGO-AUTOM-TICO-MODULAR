#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FACEBOOK_SYNC.PY - CORREGIDO
=============================
✅ Solo sincroniza productos con cambios REALES
✅ Evita actualización masiva innecesaria
"""

import requests
import json
import time
from config import (
    CATALOG_ID, ACCESS_TOKEN, MAX_BATCH_SIZE, 
    MAX_RETRIES, RETRY_DELAY, TU_DOMINIO, TU_WHATSAPP
)


class FacebookCatalogSync:
    """Gestor de sincronización con Facebook Catalog"""
    
    def __init__(self, catalog_id=None, access_token=None):
        self.catalog_id = catalog_id or CATALOG_ID
        self.access_token = access_token or ACCESS_TOKEN
        self.base_url = "https://graph.facebook.com/v21.0"
        self.productos_omitidos = []
    
    def _handle_rate_limit(self, response):
        """Detecta y maneja rate limiting"""
        if response.status_code == 429:
            retry_after = int(response.headers.get('Retry-After', 60))
            print(f"\n   ⏳ Rate limit alcanzado. Esperando {retry_after}s...")
            time.sleep(retry_after)
            return True
        
        try:
            data = response.json()
            if 'error' in data:
                error_code = data['error'].get('code')
                if error_code in [4, 17, 32, 613]:
                    print(f"\n   ⏳ Rate limit detectado (código {error_code}). Esperando 60s...")
                    time.sleep(60)
                    return True
        except:
            pass
        
        return False
    
    def get_existing_products(self):
        """Obtiene productos existentes en el catálogo"""
        url = f"{self.base_url}/{self.catalog_id}/products"
        headers = {"Authorization": f"Bearer {self.access_token}"}
        params = {"fields": "retailer_id,id", "limit": 500}
        
        existing = {}
        page_count = 0
        
        try:
            print("📊 Obteniendo productos de Facebook...")
            
            while True:
                print(f"\r   Página {page_count + 1}...", end='', flush=True)
                
                response = requests.get(url, headers=headers, params=params, timeout=30)
                
                if self._handle_rate_limit(response):
                    continue
                
                response.raise_for_status()
                data = response.json()
                
                if "error" in data:
                    print(f"\n❌ Error API: {data['error']}")
                    break
                
                for product in data.get("data", []):
                    existing[product["retailer_id"]] = product["id"]
                
                page_count += 1
                
                if "paging" in data and "next" in data["paging"]:
                    url = data["paging"]["next"]
                    params = {}
                else:
                    break
            
            print(f"\n   ✅ {len(existing)} productos en Facebook")
            return existing
            
        except Exception as e:
            print(f"\n❌ Error obteniendo productos: {e}")
            return {}
    
    def _validar_precio(self, precio_str):
        """Valida que el precio sea correcto"""
        try:
            precio_num = ''.join(c for c in str(precio_str) if c.isdigit() or c == '.')
            precio_val = float(precio_num) if precio_num else 0
            
            # Validar rango razonable
            if precio_val < 100 or precio_val > 1000000:
                return None
            
            return int(precio_val)
            
        except:
            return None
    
    def _validar_imagen(self, imagen_str):
        """Valida que la imagen sea válida"""
        if not imagen_str or imagen_str == 'N/D':
            return None
        
        # Si hay múltiples imágenes, tomar la primera
        if '\n' in imagen_str:
            imagen_str = imagen_str.split('\n')[0]
        
        imagen_str = imagen_str.strip()
        
        if not imagen_str.startswith('http'):
            return None
        
        return imagen_str
    
    def preparar_producto_data(self, row):
        """
        MEJORADO: Prepara datos con validación estricta
        Usa precio de COLUMNA E (precio de venta)
        """
        # Identificar columnas por posición o nombre
        col_precio_venta = None
        
        # Buscar columna de precio de venta
        for col_name in row.index:
            col_lower = str(col_name).lower().strip()
            if 'venta' in col_lower or (row.name is not None and col_name == row.index[4]):
                col_precio_venta = col_name
                break
        
        # Si no se encuentra, intentar con índice directo
        if col_precio_venta is None and len(row) > 4:
            col_precio_venta = row.index[4]  # Columna E (índice 4)
        
        # Obtener precio de venta
        if col_precio_venta:
            precio_str = str(row.get(col_precio_venta, '0'))
        else:
            # Fallback: buscar cualquier columna con "precio"
            precio_str = '0'
            for col_name in row.index:
                if 'precio' in str(col_name).lower():
                    precio_str = str(row.get(col_name, '0'))
                    break
        
        # VALIDAR PRECIO
        precio_val = self._validar_precio(precio_str)
        if precio_val is None:
            self.productos_omitidos.append({
                'sku': row.get('sku', row.get(row.index[2], '?')),
                'razon': f'Precio inválido: {precio_str}'
            })
            return None
        
        # VALIDAR IMAGEN
        col_imagen = None
        for col_name in row.index:
            if 'imagen' in str(col_name).lower():
                col_imagen = col_name
                break
        
        imagen = self._validar_imagen(row.get(col_imagen, 'N/D') if col_imagen else 'N/D')
        if imagen is None:
            self.productos_omitidos.append({
                'sku': row.get('sku', row.get(row.index[2], '?')),
                'razon': 'Imagen inválida o faltante'
            })
            return None
        
        # VALIDAR TÍTULO
        col_titulo = None
        for col_name in row.index:
            if 'titulo' in str(col_name).lower() or 'title' in str(col_name).lower():
                col_titulo = col_name
                break
        
        titulo = str(row.get(col_titulo, 'Producto') if col_titulo else 'Producto')
        if len(titulo) < 3:
            self.productos_omitidos.append({
                'sku': row.get('sku', row.get(row.index[2], '?')),
                'razon': 'Título demasiado corto'
            })
            return None
        
        # Obtener SKU (columna C o buscar)
        sku = None
        for col_name in row.index:
            if 'sku' in str(col_name).lower() or col_name == row.index[2]:
                sku = row.get(col_name)
                break
        
        if not sku:
            return None
        
        # Determinar link del producto
        if TU_DOMINIO:
            link = f"{TU_DOMINIO}/productos/{sku}"
        else:
            # Generar mensaje con título del producto
            from urllib.parse import quote
            mensaje = f"Hola! Me interesa: {titulo[:100]}"
            link = f"https://wa.me/{TU_WHATSAPP}?text={quote(mensaje)}"
        
        # Descripción
        col_descripcion = None
        for col_name in row.index:
            if 'descripcion' in str(col_name).lower() or 'description' in str(col_name).lower():
                col_descripcion = col_name
                break
        
        descripcion = str(row.get(col_descripcion, '') if col_descripcion else '')
        
        # Formatear precio correctamente: "NUMERO ARS"
        precio_formateado = f"{precio_val} ARS"
        
        data = {
            "id": str(sku),
            "title": titulo[:150],
            "description": descripcion[:5000],
            "availability": row.get('availability', 'in stock'),
            "condition": "new",
            "price": precio_formateado,
            "link": link,
            "image_link": imagen
        }
        
        # Agregar categoría si existe
        col_categoria = None
        for col_name in row.index:
            if 'categoria' in str(col_name).lower():
                col_categoria = col_name
                break
        
        if col_categoria and row.get(col_categoria) and row.get(col_categoria) != 'N/D':
            data["google_product_category"] = str(row.get(col_categoria))
        
        return data
    
    def preparar_batch_requests(self, df, skus_a_sincronizar):
        """
        MEJORADO: Filtra productos inválidos antes de preparar batch
        """
        requests_list = []
        self.productos_omitidos = []
        
        for idx, row in df.iterrows():
            # Obtener SKU
            sku = None
            for col_name in row.index:
                if 'sku' in str(col_name).lower() or col_name == row.index[2]:
                    sku = row.get(col_name)
                    break
            
            if not sku or sku not in skus_a_sincronizar:
                continue
            
            data = self.preparar_producto_data(row)
            
            # Validar que el producto sea válido
            if data is None:
                continue
            
            requests_list.append({
                "method": "UPDATE",
                "retailer_id": str(sku),
                "data": data
            })
        
        if self.productos_omitidos:
            print(f"\n⚠️  {len(self.productos_omitidos)} productos omitidos por datos inválidos:")
            for prod in self.productos_omitidos[:5]:
                print(f"   • {prod['sku']}: {prod['razon']}")
            if len(self.productos_omitidos) > 5:
                print(f"   ... y {len(self.productos_omitidos) - 5} más")
        
        return requests_list
    
    def send_batch_request(self, batch_requests, batch_num, total_batches):
        """
        MEJORADO: Mejor manejo de errores con detalles
        """
        url = f"{self.base_url}/{self.catalog_id}/items_batch"
        
        payload = {
            "item_type": "PRODUCT_ITEM",
            "requests": json.dumps(batch_requests),
            "access_token": self.access_token
        }
        
        for attempt in range(MAX_RETRIES):
            try:
                print(f"📤 Lote {batch_num}/{total_batches} "
                      f"({len(batch_requests)} productos)...", end=' ', flush=True)
                
                response = requests.post(url, data=payload, timeout=60)
                
                # Manejar rate limiting
                if self._handle_rate_limit(response):
                    continue
                
                # Mostrar detalles del error si falla
                if response.status_code != 200:
                    print(f"❌ Error {response.status_code}")
                    
                    try:
                        error_detail = response.json()
                        print(f"\n   📋 Detalles del error:")
                        print(f"   {json.dumps(error_detail, indent=2)[:500]}")
                        
                        # Mostrar ejemplo de producto del lote
                        if batch_requests:
                            print(f"\n   📦 Ejemplo de producto enviado:")
                            ejemplo = batch_requests[0]
                            print(f"   SKU: {ejemplo.get('retailer_id')}")
                            print(f"   Precio: {ejemplo.get('data', {}).get('price')}")
                            print(f"   Imagen: {ejemplo.get('data', {}).get('image_link', '')[:80]}...")
                    
                    except:
                        print(f"\n   Respuesta: {response.text[:300]}")
                    
                    if attempt < MAX_RETRIES - 1:
                        wait_time = RETRY_DELAY * (attempt + 1)
                        print(f"\n   ⏳ Reintento {attempt + 2}/{MAX_RETRIES} en {wait_time}s...")
                        time.sleep(wait_time)
                        continue
                    else:
                        raise Exception(f"Error {response.status_code} después de {MAX_RETRIES} intentos")
                
                response.raise_for_status()
                result = response.json()
                
                if "error" in result:
                    print(f"❌ Error: {result['error']}")
                    
                    if attempt < MAX_RETRIES - 1:
                        wait_time = RETRY_DELAY * (attempt + 1)
                        print(f"   ⏳ Reintento en {wait_time}s...")
                        time.sleep(wait_time)
                        continue
                else:
                    print("✅")
                
                return result
                
            except requests.exceptions.RequestException as e:
                print(f"❌ Error de red: {e}")
                
                if attempt < MAX_RETRIES - 1:
                    wait_time = RETRY_DELAY * (attempt + 1)
                    print(f"   ⏳ Reintento en {wait_time}s...")
                    time.sleep(wait_time)
                else:
                    raise
        
        return {"error": "Max retries alcanzado"}
    
    def marcar_agotados(self, skus_agotados, existing_fb):
        """Marca productos como agotados en Facebook"""
        if not skus_agotados:
            return
        
        print(f"\n🚫 Marcando {len(skus_agotados)} productos como agotados...")
        
        marcados = 0
        total = len(skus_agotados)
        
        for idx, sku in enumerate(skus_agotados, 1):
            print(f"\r   Marcando {idx}/{total}...", end='', flush=True)
            
            if sku not in existing_fb:
                continue
            
            fb_id = existing_fb[sku]
            
            try:
                url = f"{self.base_url}/{fb_id}"
                payload = {
                    "availability": "out of stock",
                    "access_token": self.access_token
                }
                
                response = requests.post(url, data=payload, timeout=30)
                
                if self._handle_rate_limit(response):
                    response = requests.post(url, data=payload, timeout=30)
                
                if response.status_code == 200:
                    marcados += 1
                
                time.sleep(0.2)
                
            except Exception as e:
                continue
        
        print(f"\n   ✅ {marcados}/{total} productos marcados")
    
    def sincronizar_productos(self, df, skus_nuevos, skus_actualizar, skus_agotados):
        """
        🔧 SINCRONIZACIÓN CORREGIDA
        Solo envía productos con cambios REALES
        """
        print("\n" + "="*70)
        print("📱 SINCRONIZACIÓN CON FACEBOOK")
        print("="*70)
        
        try:
            # Obtener productos existentes
            existing_fb = self.get_existing_products()
            
            # Marcar agotados
            if skus_agotados:
                self.marcar_agotados(skus_agotados, existing_fb)
            
            # 🔧 CORRECCIÓN: Solo productos con cambios reales
            skus_a_sincronizar = skus_nuevos | skus_actualizar  # skus_actualizar ya tiene SOLO cambios
            
            if not skus_a_sincronizar:
                print("\n✅ No hay productos para sincronizar")
                return True
            
            print(f"\n📦 Productos a sincronizar: {len(skus_a_sincronizar)}")
            print(f"   🆕 Nuevos: {len(skus_nuevos)}")
            print(f"   🔄 Con cambios: {len(skus_actualizar)}")
            
            # Preparar requests
            requests_list = self.preparar_batch_requests(df, skus_a_sincronizar)
            
            if not requests_list:
                print("\n⚠️  No se generaron requests válidos")
                print("   Todos los productos fueron omitidos por datos inválidos")
                return False
            
            print(f"\n📤 Productos válidos a enviar: {len(requests_list)}")
            
            # Enviar en lotes
            total_batches = (len(requests_list) + MAX_BATCH_SIZE - 1) // MAX_BATCH_SIZE
            
            print(f"\n📤 Enviando en {total_batches} lotes...\n")
            
            for i in range(0, len(requests_list), MAX_BATCH_SIZE):
                batch = requests_list[i:i + MAX_BATCH_SIZE]
                batch_num = (i // MAX_BATCH_SIZE) + 1
                
                self.send_batch_request(batch, batch_num, total_batches)
                
                # Pausa entre lotes
                if batch_num < total_batches:
                    time.sleep(2)
            
            print("\n✅ Sincronización completada")
            
            # Mostrar resumen final
            if self.productos_omitidos:
                print(f"\n⚠️  Resumen de productos omitidos: {len(self.productos_omitidos)}")
                print("   Revisa el catálogo para corregir estos productos")
            
            return True
            
        except Exception as e:
            print(f"\n❌ Error en sincronización: {e}")
            import traceback
            traceback.print_exc()
            return False


def sincronizar_con_facebook(df, skus_nuevos, skus_actualizar, skus_agotados):
    """Función auxiliar para sincronizar con Facebook"""
    sync = FacebookCatalogSync()
    return sync.sincronizar_productos(df, skus_nuevos, skus_actualizar, skus_agotados)