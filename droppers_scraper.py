#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DROPPERS AUTO SYNC v4.1 - Scraper MEJORADO
===========================================
Scraping optimizado con caché de sesión y extracción robusta
"""

import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
import re
import gzip
import pickle
import os
from datetime import datetime
from urllib.parse import urlparse, urljoin
from config import (
    DROPPERS_EMAIL, DROPPERS_PASSWORD, CATEGORIAS_DROPPERS,
    SLEEP_BETWEEN_PRODUCTS, SLEEP_BETWEEN_CATEGORIES,
    MAX_PRODUCTOS_POR_CATEGORIA, ESTADISTICAS, SESSION_FILE
)

class DroppersSession:
    """Gestión de sesión en Droppers con caché"""
    
    def __init__(self, email, password):
        self.email = email
        self.password = password
        self.session = requests.Session()
        self.base_url = "https://droppers.com.ar"
        self.is_logged_in = False
        
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'es-ES,es;q=0.9',
            'Connection': 'keep-alive'
        })
    
    def _get_page_content(self, url):
        """Obtiene contenido de página manejando gzip"""
        response = self.session.get(url, timeout=30)
        
        if response.headers.get('Content-Encoding') == 'gzip':
            try:
                return gzip.decompress(response.content).decode('utf-8')
            except:
                pass
        
        return response.text
    
    def guardar_sesion(self):
        """NUEVO: Guarda cookies de sesión para reuso"""
        try:
            with open(SESSION_FILE, 'wb') as f:
                pickle.dump(self.session.cookies, f)
            print("   💾 Sesión guardada")
        except Exception as e:
            print(f"   ⚠️ No se pudo guardar sesión: {e}")
    
    def cargar_sesion(self):
        """NUEVO: Carga cookies guardadas"""
        if os.path.exists(SESSION_FILE):
            try:
                with open(SESSION_FILE, 'rb') as f:
                    self.session.cookies.update(pickle.load(f))
                
                # Verificar que siga válida
                if self._verify_login():
                    print("   ✅ Sesión restaurada desde caché")
                    self.is_logged_in = True
                    return True
                else:
                    print("   ⚠️ Sesión expirada")
                    os.remove(SESSION_FILE)
            except Exception as e:
                print(f"   ⚠️ Error cargando sesión: {e}")
        
        return False
    
    def login(self):
        """Inicia sesión en Droppers (intenta caché primero)"""
        # NUEVO: Intentar cargar sesión guardada
        if self.cargar_sesion():
            return True
        
        try:
            print("🔐 Iniciando sesión en Droppers...")
            
            # Obtener página inicial
            self.session.get(f"{self.base_url}/")
            time.sleep(1)
            
            # Obtener form_key
            login_url = f"{self.base_url}/customer/account/login/"
            html_content = self._get_page_content(login_url)
            soup = BeautifulSoup(html_content, "html.parser")
            
            form_key_input = soup.find("input", {"name": "form_key"})
            if not form_key_input:
                print("❌ No se encontró form_key")
                return False
            
            form_key = form_key_input["value"]
            
            # Encontrar formulario
            login_form = soup.find("form", {"class": "form-login"}) or \
                        soup.find("form", {"id": "login-form"})
            
            if not login_form:
                print("❌ No se encontró formulario de login")
                return False
            
            action_url = login_form.get("action") or \
                        f"{self.base_url}/customer/account/loginPost/"
            
            if not action_url.startswith("http"):
                action_url = self.base_url + action_url
            
            # Realizar login
            login_data = {
                "form_key": form_key,
                "login[username]": self.email,
                "login[password]": self.password
            }
            
            post_headers = {
                'Content-Type': 'application/x-www-form-urlencoded',
                'Origin': self.base_url,
                'Referer': login_url
            }
            
            self.session.post(action_url, data=login_data, 
                            headers=post_headers, allow_redirects=True)
            
            # Verificar login
            if self._verify_login():
                print("✅ Login exitoso")
                self.is_logged_in = True
                self.guardar_sesion()  # NUEVO: Guardar sesión
                return True
            else:
                print("❌ Login falló")
                return False
                
        except Exception as e:
            print(f"❌ Error durante login: {e}")
            return False
    
    def _verify_login(self):
        """Verifica si el login fue exitoso"""
        try:
            html_content = self._get_page_content(f"{self.base_url}/productos.html")
            soup = BeautifulSoup(html_content, "html.parser")
            
            # Buscar indicadores de sesión activa
            logout_links = soup.find_all("a", href=lambda x: x and "logout" in x)
            precios = soup.find_all("span", class_="price")
            
            return bool(logout_links or (precios and len(precios) > 5))
        except:
            return False


def extraer_sku_de_url(url):
    """MEJORADO: Extrae SKU con múltiples estrategias"""
    # Estrategia 1: Patrones comunes en URL
    patterns = [
        r'/producto/([^/]+)\.html',
        r'/([A-Z0-9\-_]+)\.html',
        r'/sku-([^/]+)',
        r'/p/([^/]+)',
    ]
    
    for pattern in patterns:
        match = re.search(pattern, url, re.IGNORECASE)
        if match:
            sku = match.group(1)
            # Limpiar caracteres extraños
            sku = sku.replace('.html', '').strip()
            if len(sku) > 2:  # SKU válido debe tener al menos 3 chars
                return sku
    
    # Estrategia 2: Último segmento de la URL
    parts = url.rstrip('/').split('/')
    if parts:
        sku = parts[-1].replace('.html', '').strip()
        if len(sku) > 2:
            return sku
    
    return None


def obtener_skus_disponibles(droppers_session, skus_existentes=None):
    """
    Obtiene SKUs entrando a cada página de producto (método original confiable)
    """
    
    if not droppers_session.is_logged_in:
        print("❌ Sesión no iniciada")
        return {'skus_encontrados': set(), 'skus_por_categoria': {}, 'urls_por_sku': {}}
    
    skus_encontrados = set()
    skus_por_categoria = {}
    urls_por_sku = {}
    
    print("\n" + "="*70)
    print("📋 FASE 1: OBTENCIÓN DE SKUs (MÉTODO COMPLETO)")
    print("="*70)
    
    total_cats = len(CATEGORIAS_DROPPERS)
    
    for idx, (nombre_cat, url_cat) in enumerate(CATEGORIAS_DROPPERS.items(), 1):
        print(f"\n📂 Categoría {idx}/{total_cats}: {nombre_cat}")
        
        skus_categoria = set()
        pagina = 1
        productos_sin_encontrar = 0
        
        while True:
            page_url = url_cat if pagina == 1 else \
                      f"{url_cat}{'&' if '?' in url_cat else '?'}p={pagina}"
            
            try:
                html_content = droppers_session._get_page_content(page_url)
                soup = BeautifulSoup(html_content, "html.parser")
                
                # Buscar productos
                items = soup.select("li.item.product.product-item")
                
                if not items:
                    productos_sin_encontrar += 1
                    if productos_sin_encontrar >= 2:
                        break
                    pagina += 1
                    time.sleep(2)
                    continue
                
                productos_sin_encontrar = 0
                
                # Procesar cada producto de esta página
                for item in items:
                    link_tag = item.select_one("a.product-item-link")
                    if not link_tag:
                        continue
                    
                    url_producto = urljoin(droppers_session.base_url, link_tag["href"])
                    
                    # EXTRAER SKU REAL ENTRANDO A LA PÁGINA
                    try:
                        html_prod = droppers_session._get_page_content(url_producto)
                        soup_prod = BeautifulSoup(html_prod, "html.parser")
                        
                        sku_tag = soup_prod.select_one("div.product.attribute.sku .value")
                        if sku_tag:
                            sku = sku_tag.get_text(strip=True)
                            if sku:
                                skus_encontrados.add(sku)
                                skus_categoria.add(sku)
                                urls_por_sku[sku] = url_producto
                        
                        time.sleep(0.3)  # Pequeña pausa entre productos
                    except Exception as e:
                        continue
                
                print(f"   Pág {pagina}: {len(items)} productos | Total SKUs: {len(skus_encontrados)}")
                
                # Detectar última página
                pagination_next = soup.select("li.pages-item-next")
                if not pagination_next or not pagination_next[0].find("a"):
                    print(f"   ✅ Última página alcanzada")
                    break
                
                # Límite de seguridad
                if len(skus_categoria) >= MAX_PRODUCTOS_POR_CATEGORIA:
                    print(f"   ⚠️ Límite de {MAX_PRODUCTOS_POR_CATEGORIA} alcanzado")
                    break
                
                pagina += 1
                time.sleep(1.5)
                
            except Exception as e:
                print(f"   ❌ Error en página {pagina}: {e}")
                productos_sin_encontrar += 1
                if productos_sin_encontrar >= 2:
                    break
                pagina += 1
                time.sleep(5)
        
        skus_por_categoria[nombre_cat] = skus_categoria
        print(f"   ✅ {nombre_cat}: {len(skus_categoria)} SKUs")
        
        # Pausa entre categorías
        if idx < total_cats:
            time.sleep(SLEEP_BETWEEN_CATEGORIES)
    
    print(f"\n✅ Total SKUs encontrados en Droppers: {len(skus_encontrados)}")
    
    # Comparar con existentes
    if skus_existentes:
        nuevos = skus_encontrados - skus_existentes
        agotados = skus_existentes - skus_encontrados
        comunes = skus_encontrados & skus_existentes
        
        print(f"\n📊 Comparación con catálogo actual:")
        print(f"   🆕 Nuevos: {len(nuevos)}")
        print(f"   ❌ Agotados: {len(agotados)}")
        print(f"   ✅ Sin cambios: {len(comunes)}")
    
    return {
        'skus_encontrados': skus_encontrados,
        'skus_por_categoria': skus_por_categoria,
        'urls_por_sku': urls_por_sku
    }


def scrape_producto_completo(droppers_session, url_producto, sku, categoria):
    """Scrapea detalles completos de UN producto específico"""
    try:
        html_detalle = droppers_session._get_page_content(url_producto)
        soup_det = BeautifulSoup(html_detalle, "html.parser")
        
        # Título
        titulo_tag = soup_det.select_one("h1.page-title span.base") or \
                     soup_det.select_one("h1.page-title")
        titulo = titulo_tag.get_text(strip=True) if titulo_tag else "N/D"
        
        # SKU REAL (CORREGIDO) - Prioridad al que está en la página
        sku_tag = soup_det.select_one("div.product.attribute.sku .value")
        if sku_tag:
            sku_real = sku_tag.get_text(strip=True)
            if sku_real:  # Si encontró SKU válido, usar ese
                sku = sku_real
        # Si no se encontró en la página, mantiene el SKU de la URL (fallback)
        
        # Precio
        precio_tag = soup_det.select_one("span.price-wrapper span.price")
        if not precio_tag:  # Fallback
            precio_tag = soup_det.select_one("span.price")
        precio = extraer_precio_limpio(precio_tag.get_text(strip=True)) if precio_tag else "N/D"
        
        # Descripción
        descripcion = "N/D"
        desc_tag = soup_det.select_one("div.product.attribute.description .value")
        if desc_tag:
            descripcion = desc_tag.get_text(" ", strip=True)
        
        # Imágenes
        imagenes = extraer_imagenes_producto(soup_det)
        imagenes_str = "\n".join(imagenes) if imagenes else "N/D"
        
        producto = {
            "url": url_producto,
            "titulo": titulo,
            "precio": precio,
            "precio_venta": precio,
            "descripcion": descripcion,
            "sku": sku,  # Ya contiene el SKU real de la página
            "imagenes": imagenes_str,
            "categoria": categoria,
            "fecha_scraping": datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
        
        ESTADISTICAS['skus_scrapeados'] += 1
        return producto
        
    except Exception as e:
        print(f"   ⚠️ Error scrapeando {sku}: {e}")
        return None


def extraer_precio_limpio(precio_text):
    """Extrae precio numérico de texto"""
    if not precio_text:
        return "N/D"
    
    precio_limpio = re.sub(r'[^\d,.]', '', precio_text)
    precio_limpio = precio_limpio.replace('.', '').replace(',', '.')
    
    return precio_limpio if precio_limpio else "N/D"


def extraer_imagenes_producto(soup_producto):
    """Extrae todas las imágenes de un producto"""
    imagenes_encontradas = set()
    base_url = "https://droppers.com.ar"
    
    # Buscar en scripts de galería
    scripts = soup_producto.find_all("script", 
                                    string=re.compile(r"mage/gallery/gallery|gallery.*data"))
    
    for script in scripts:
        if script.string:
            patterns = [
                r'"thumb":\s*"([^"]*\.(?:jpg|jpeg|png|webp))"',
                r'"img":\s*"([^"]*\.(?:jpg|jpeg|png|webp))"',
                r'"full":\s*"([^"]*\.(?:jpg|jpeg|png|webp))"'
            ]
            
            for pattern in patterns:
                matches = re.findall(pattern, script.string, re.IGNORECASE)
                for match in matches:
                    url_limpia = match.replace(r'\/', '/').replace('\\/', '/')
                    
                    if "media/catalog/product" in url_limpia and \
                       "wysiwyg" not in url_limpia:
                        imagenes_encontradas.add(url_limpia)
    
    # Normalizar URLs
    imagenes_finales = []
    for img_url in imagenes_encontradas:
        img_limpia = img_url.split("?")[0].strip()
        
        if not img_limpia.startswith('http'):
            if img_limpia.startswith('//'):
                img_limpia = 'https:' + img_limpia
            elif img_limpia.startswith('/'):
                img_limpia = base_url + img_limpia
            else:
                img_limpia = base_url + '/' + img_limpia
        
        if (img_limpia not in imagenes_finales and 
            len(img_limpia) > 30 and 
            '/media/catalog/product/' in img_limpia and 
            img_limpia.endswith(('.jpg', '.jpeg', '.png', '.webp'))):
            imagenes_finales.append(img_limpia)
    
    return imagenes_finales[:10]


def scrape_productos_nuevos(droppers_session, skus_nuevos, urls_por_sku, skus_por_categoria):
    """Scrapea SOLO los productos nuevos"""
    print("\n" + "="*70)
    print("📦 FASE 2: SCRAPING DE PRODUCTOS NUEVOS")
    print("="*70)
    
    if not skus_nuevos:
        print("✅ No hay productos nuevos para scrapear")
        return pd.DataFrame()
    
    print(f"🆕 Productos a scrapear: {len(skus_nuevos)}")
    
    productos = []
    total = len(skus_nuevos)
    
    for idx, sku in enumerate(skus_nuevos, 1):
        print(f"\r📥 Scrapeando {idx}/{total}: {sku}...", end='', flush=True)
        
        url = urls_por_sku.get(sku)
        if not url:
            continue
        
        # Encontrar categoría
        categoria = "Sin categoría"
        for cat_nombre, skus_cat in skus_por_categoria.items():
            if sku in skus_cat:
                categoria = cat_nombre
                break
        
        # Scrapear producto completo
        producto = scrape_producto_completo(droppers_session, url, sku, categoria)
        
        if producto:
            productos.append(producto)
        
        time.sleep(SLEEP_BETWEEN_PRODUCTS)
    
    print(f"\n✅ {len(productos)} productos nuevos scrapeados")
    
    return pd.DataFrame(productos) if productos else pd.DataFrame()


def actualizar_solo_precios(droppers_session, skus_actualizar, urls_por_sku):
    """
    NUEVO: Actualiza solo precios sin re-scrapear todo.
    Mucho más rápido para productos existentes.
    """
    if not skus_actualizar:
        return {}
    
    print("\n" + "="*70)
    print("💰 ACTUALIZACIÓN DE PRECIOS")
    print("="*70)
    print(f"🔄 Actualizando precios de {len(skus_actualizar)} productos...")
    
    precios_actualizados = {}
    total = len(skus_actualizar)
    
    for idx, sku in enumerate(skus_actualizar, 1):
        print(f"\r💰 {idx}/{total}: {sku}...", end='', flush=True)
        
        url = urls_por_sku.get(sku)
        if not url:
            continue
        
        try:
            # Solo GET del HTML (no scrapea todo)
            html = droppers_session._get_page_content(url)
            soup = BeautifulSoup(html, "html.parser")
            
            precio_tag = soup.select_one("span.price")
            if precio_tag:
                precio_limpio = extraer_precio_limpio(precio_tag.get_text(strip=True))
                precios_actualizados[sku] = precio_limpio
                ESTADISTICAS['precios_actualizados'] += 1
            
            time.sleep(0.3)  # Más rápido que scraping completo
            
        except Exception:
            continue
    
    print(f"\n✅ {len(precios_actualizados)} precios actualizados")
    
    return precios_actualizados


def scrapear_inteligente(droppers_session, skus_existentes_sheets=None):
    """
    Flujo completo optimizado con actualización de precios
    """
    
    # Fase 1: Obtener SKUs disponibles
    resultado_skus = obtener_skus_disponibles(droppers_session, skus_existentes_sheets)
    
    skus_droppers = resultado_skus['skus_encontrados']
    urls_por_sku = resultado_skus['urls_por_sku']
    skus_por_categoria = resultado_skus['skus_por_categoria']
    
    # Si no hay SKUs existentes, todos son nuevos
    if not skus_existentes_sheets:
        skus_nuevos = skus_droppers
        skus_actualizar = set()
        skus_agotados = set()
    else:
        # Comparar
        skus_nuevos = skus_droppers - skus_existentes_sheets
        skus_actualizar = skus_droppers & skus_existentes_sheets
        skus_agotados = skus_existentes_sheets - skus_droppers
    
    # Actualizar estadísticas
    ESTADISTICAS['productos_nuevos'] = len(skus_nuevos)
    ESTADISTICAS['productos_agotados'] = len(skus_agotados)
    ESTADISTICAS['productos_sin_cambios'] = len(skus_actualizar)
    
    print("\n" + "="*70)
    print("📊 ANÁLISIS DE CAMBIOS")
    print("="*70)
    print(f"🆕 Nuevos: {len(skus_nuevos)}")
    print(f"🔄 A actualizar: {len(skus_actualizar)}")
    print(f"❌ Agotados: {len(skus_agotados)}")
    
    # Fase 2: Scrapear solo nuevos
    df_nuevos = scrape_productos_nuevos(
        droppers_session, 
        skus_nuevos, 
        urls_por_sku, 
        skus_por_categoria
    )
    
    # NUEVO: Fase 3: Actualizar solo precios de existentes
    precios_actualizados = actualizar_solo_precios(
        droppers_session,
        skus_actualizar,
        urls_por_sku
    )
    
    resultado = {
        'df_nuevos': df_nuevos,
        'skus_nuevos': skus_nuevos,
        'skus_actualizar': skus_actualizar,
        'skus_agotados': skus_agotados,
        'urls_por_sku': urls_por_sku,
        'skus_por_categoria': skus_por_categoria,
        'precios_actualizados': precios_actualizados
    }
    
    return resultado
