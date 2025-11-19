#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DROPPERS AUTO SYNC v4.1 - Cloudinary Manager MEJORADO
=======================================================
Procesamiento paralelo de imágenes con validación
"""

import requests
import json
import os
from datetime import datetime
from io import BytesIO
from concurrent.futures import ThreadPoolExecutor, as_completed
from config import (
    CLOUDINARY_CONFIG, CACHE_FILE, IMAGE_TIMEOUT, 
    MAX_IMAGE_SIZE_MB, ESTADISTICAS, PARALLEL_IMAGE_WORKERS
)

try:
    import cloudinary
    import cloudinary.uploader
    import cloudinary.api
    from PIL import Image
    CLOUDINARY_AVAILABLE = True
except ImportError:
    CLOUDINARY_AVAILABLE = False
    print("⚠️  Cloudinary/Pillow no instalado. Ejecuta: pip install cloudinary pillow")


class CloudinaryManager:
    """Gestor de imágenes en Cloudinary con procesamiento paralelo"""
    
    def __init__(self):
        if not CLOUDINARY_AVAILABLE:
            raise ImportError("Cloudinary no está instalado")
        
        cloudinary.config(**CLOUDINARY_CONFIG)
        self.cache = self._load_cache()
        self.imagenes_existentes = {}  # Cache de imágenes en Cloudinary
    
    def _load_cache(self):
        """Carga caché de URLs desde archivo"""
        if os.path.exists(CACHE_FILE):
            try:
                with open(CACHE_FILE, 'r', encoding='utf-8') as f:
                    cache = json.load(f)
                print(f"📦 Caché cargado: {len(cache)} URLs")
                return cache
            except Exception as e:
                print(f"⚠️  Error cargando caché: {e}")
        
        return {}
    
    def _save_cache(self):
        """Guarda caché en archivo"""
        try:
            with open(CACHE_FILE, 'w', encoding='utf-8') as f:
                json.dump(self.cache, f, indent=2, ensure_ascii=False)
        except Exception as e:
            print(f"⚠️  Error guardando caché: {e}")
    
    def check_cache(self, url_original):
        """Verifica si la imagen ya está en caché"""
        # Si ya es URL de Cloudinary, retornar directamente
        if 'cloudinary.com' in url_original or 'res.cloudinary.com' in url_original:
            return url_original
        
        # Buscar en caché
        return self.cache.get(url_original)
    
    def descargar_imagen(self, url):
        """MEJORADO: Descarga y valida imagen"""
        try:
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                'Accept': 'image/webp,image/apng,image/*,*/*;q=0.8',
                'Referer': 'https://droppers.com.ar/'
            }
            
            response = requests.get(url, headers=headers, 
                                   timeout=IMAGE_TIMEOUT, stream=True)
            response.raise_for_status()
            
            # Validar tipo de contenido
            content_type = response.headers.get('Content-Type', '')
            if not content_type.startswith('image/'):
                return None
            
            # Descargar contenido
            image_data = response.content
            
            # Validar tamaño
            size_mb = len(image_data) / (1024 * 1024)
            if size_mb > MAX_IMAGE_SIZE_MB:
                print(f"   ⚠️  Imagen muy grande: {size_mb:.1f}MB")
                return None
            
            # NUEVO: Validar que es imagen válida
            try:
                img = Image.open(BytesIO(image_data))
                img.verify()  # Verifica integridad
            except Exception:
                print(f"   ⚠️  Imagen corrupta")
                return None
            
            return image_data
            
        except Exception as e:
            return None
    
    def cargar_imagenes_existentes_batch(self, skus):
        """NUEVO: Obtiene múltiples imágenes en batch (optimizado)"""
        if not skus or self.imagenes_existentes:
            return self.imagenes_existentes
        
        try:
            print("☁️  Obteniendo imágenes existentes de Cloudinary...")
            
            existentes = {}
            next_cursor = None
            
            while True:
                if next_cursor:
                    result = cloudinary.api.resources(
                        type="upload",
                        prefix="productos/",
                        max_results=500,
                        next_cursor=next_cursor
                    )
                else:
                    result = cloudinary.api.resources(
                        type="upload",
                        prefix="productos/",
                        max_results=500
                    )
                
                for resource in result.get('resources', []):
                    public_id = resource.get('public_id', '')
                    # Extraer SKU del public_id: productos/SKU_FECHA
                    if '/' in public_id:
                        nombre = public_id.split('/')[-1]
                        sku = nombre.split('_')[0] if '_' in nombre else nombre
                        
                        # Solo guardar si el SKU está en la lista solicitada
                        if sku in skus:
                            existentes[sku] = resource.get('secure_url')
                
                next_cursor = result.get('next_cursor')
                if not next_cursor:
                    break
            
            self.imagenes_existentes = existentes
            print(f"   ✅ {len(existentes)} imágenes encontradas")
            return existentes
            
        except Exception as e:
            print(f"   ⚠️  Error obteniendo imágenes: {e}")
            return {}
    
    def verificar_existe_cloudinary(self, sku):
        """Verifica si ya existe imagen en Cloudinary para este SKU"""
        # Buscar en cache de batch
        if sku in self.imagenes_existentes:
            return self.imagenes_existentes[sku]
        
        try:
            fecha_actual = datetime.now().strftime('%Y%m%d')
            public_id = f"productos/{sku}_{fecha_actual}"
            
            result = cloudinary.api.resource(public_id, resource_type="image")
            
            if result and result.get('secure_url'):
                return result['secure_url']
                
        except:
            pass
        
        return None
    
    def subir_imagen(self, image_data, sku):
        """Sube imagen a Cloudinary"""
        try:
            fecha_actual = datetime.now().strftime('%Y%m%d')
            public_id = f"productos/{sku}_{fecha_actual}"
            
            result = cloudinary.uploader.upload(
                BytesIO(image_data),
                public_id=public_id,
                resource_type="image",
                overwrite=False,
                unique_filename=False
            )
            
            return result.get('secure_url')
            
        except Exception as e:
            return None
    
    def rehostear_imagen_single(self, url_original, sku):
        """Rehostea UNA imagen (para uso en threads)"""
        # 1. Verificar caché
        url_cache = self.check_cache(url_original)
        if url_cache:
            ESTADISTICAS['imagenes_cache'] += 1
            return url_cache
        
        # 2. Verificar si existe en Cloudinary
        url_cloudinary = self.verificar_existe_cloudinary(sku)
        if url_cloudinary:
            self.cache[url_original] = url_cloudinary
            ESTADISTICAS['imagenes_cache'] += 1
            return url_cloudinary
        
        # 3. Descargar imagen
        image_data = self.descargar_imagen(url_original)
        if not image_data:
            ESTADISTICAS['imagenes_fallidas'] += 1
            return None
        
        # 4. Subir a Cloudinary
        url_nueva = self.subir_imagen(image_data, sku)
        
        if url_nueva:
            # Guardar en caché
            self.cache[url_original] = url_nueva
            ESTADISTICAS['imagenes_nuevas'] += 1
            return url_nueva
        else:
            ESTADISTICAS['imagenes_fallidas'] += 1
            return None
    
    def procesar_imagenes_dataframe(self, df, solo_nuevos=True):
        """MEJORADO: Procesa imágenes con threading paralelo"""
        print("\n" + "="*70)
        print("🖼️  PROCESAMIENTO DE IMÁGENES (PARALELO)")
        print("="*70)
        
        if df.empty:
            print("✅ No hay imágenes para procesar")
            return df
        
        # Preparar lista de trabajos
        trabajos = []
        for idx, row in df.iterrows():
            sku = row['sku']
            imagenes_str = row.get('imagenes', 'N/D')
            
            # Saltar si no hay imágenes
            if imagenes_str == 'N/D' or not imagenes_str:
                continue
            
            # Obtener primera imagen
            imagenes_list = [img.strip() for img in imagenes_str.split('\n') if img.strip()]
            if not imagenes_list:
                continue
            
            imagen_original = imagenes_list[0]
            
            # Si solo_nuevos, saltar si ya es Cloudinary
            if solo_nuevos and 'cloudinary.com' in imagen_original:
                ESTADISTICAS['imagenes_cache'] += 1
                continue
            
            trabajos.append((idx, sku, imagen_original))
        
        if not trabajos:
            print("✅ Todas las imágenes ya están procesadas")
            return df
        
        print(f"📦 Imágenes a procesar: {len(trabajos)}")
        print(f"⚡ Usando {PARALLEL_IMAGE_WORKERS} workers paralelos")
        
        # NUEVO: Cargar imágenes existentes en batch (optimización)
        skus_a_procesar = [sku for _, sku, _ in trabajos]
        self.cargar_imagenes_existentes_batch(set(skus_a_procesar))
        
        # Procesar en paralelo con ThreadPoolExecutor
        resultados = {}
        
        with ThreadPoolExecutor(max_workers=PARALLEL_IMAGE_WORKERS) as executor:
            # Enviar todos los trabajos
            futures = {
                executor.submit(self.rehostear_imagen_single, url, sku): (idx, sku)
                for idx, sku, url in trabajos
            }
            
            # Procesar resultados a medida que completan
            completados = 0
            for future in as_completed(futures):
                idx, sku = futures[future]
                completados += 1
                
                try:
                    url_nueva = future.result()
                    if url_nueva:
                        resultados[idx] = url_nueva
                except Exception as e:
                    print(f"\n   ⚠️  Error en {sku}: {e}")
                
                # Mostrar progreso
                print(f"\r🖼️  {completados}/{len(trabajos)} | "
                      f"Cache: {ESTADISTICAS['imagenes_cache']} | "
                      f"Nuevas: {ESTADISTICAS['imagenes_nuevas']} | "
                      f"Fallidas: {ESTADISTICAS['imagenes_fallidas']}", 
                      end='', flush=True)
        
        print()  # Nueva línea
        
        # Aplicar resultados al DataFrame
        for idx, url_nueva in resultados.items():
            df.at[idx, 'imagenes'] = url_nueva
        
        # Guardar caché
        self._save_cache()
        
        print(f"\n✅ Procesamiento completado:")
        print(f"   📦 Desde caché: {ESTADISTICAS['imagenes_cache']}")
        print(f"   🆕 Nuevas subidas: {ESTADISTICAS['imagenes_nuevas']}")
        print(f"   ❌ Fallidas: {ESTADISTICAS['imagenes_fallidas']}")
        
        return df
    
    def limpiar_imagenes_antiguas(self, skus_validos, dias=30):
        """Elimina imágenes de productos que ya no existen"""
        try:
            print(f"\n🗑️  Limpiando imágenes antiguas (>{dias} días)...")
            
            # Obtener todas las imágenes
            result = cloudinary.api.resources(
                type="upload",
                prefix="productos/",
                max_results=500
            )
            
            eliminadas = 0
            
            for resource in result.get('resources', []):
                public_id = resource.get('public_id', '')
                
                # Extraer SKU
                if '/' in public_id:
                    nombre = public_id.split('/')[-1]
                    sku = nombre.split('_')[0] if '_' in nombre else nombre
                    
                    # Si el SKU no está en válidos, eliminar
                    if sku not in skus_validos:
                        cloudinary.uploader.destroy(public_id)
                        eliminadas += 1
            
            print(f"   ✅ {eliminadas} imágenes eliminadas")
            
        except Exception as e:
            print(f"   ⚠️  Error limpiando imágenes: {e}")


def procesar_imagenes_productos(df, solo_nuevos=True):
    """Función auxiliar para procesar imágenes"""
    if not CLOUDINARY_AVAILABLE:
        print("❌ Cloudinary no disponible")
        return df
    
    manager = CloudinaryManager()
    return manager.procesar_imagenes_dataframe(df, solo_nuevos)


def obtener_skus_con_imagenes():
    """Obtiene SKUs que ya tienen imágenes en Cloudinary"""
    if not CLOUDINARY_AVAILABLE:
        return set()
    
    manager = CloudinaryManager()
    imagenes = manager.cargar_imagenes_existentes_batch(set())
    return set(imagenes.keys())
