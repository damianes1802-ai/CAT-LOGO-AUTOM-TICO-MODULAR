#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
VARIANT_DETECTOR.PY - Detector de Variantes de Productos
========================================================
Busca y detecta variantes de un producto en Droppers
con sistema de logs completo
"""

import requests
from bs4 import BeautifulSoup
import re
import json
import time
from datetime import datetime
from pathlib import Path
from difflib import SequenceMatcher
from config import DROPPERS_EMAIL, DROPPERS_PASSWORD
from droppers_scraper import DroppersSession


class VariantDetector:
    """Detector de variantes de productos en Droppers"""
    
    def __init__(self):
        self.session = None
        self.log_dir = Path("logs")
        self.log_dir.mkdir(exist_ok=True)
        self.session_log = []
        self.timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.log_file = self.log_dir / f"variant_detection_{self.timestamp}.txt"
        
        self._log("="*80)
        self._log("🔍 DETECTOR DE VARIANTES DE PRODUCTOS")
        self._log("="*80)
        self._log(f"Sesión iniciada: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        self._log("")
    
    def _log(self, mensaje):
        """Registra mensaje en consola y archivo"""
        print(mensaje)
        self.session_log.append(mensaje)
    
    def _save_log(self):
        """Guarda log en archivo"""
        try:
            with open(self.log_file, 'w', encoding='utf-8') as f:
                f.write('\n'.join(self.session_log))
            self._log(f"\n✅ Log guardado: {self.log_file.name}")
        except Exception as e:
            print(f"⚠️ Error guardando log: {e}")
    
    def _normalizar_texto(self, texto):
        """Normaliza texto para comparación"""
        if not texto:
            return ""
        
        texto = str(texto).lower().strip()
        
        # Eliminar caracteres especiales pero mantener espacios
        texto = re.sub(r'[^\w\s]', ' ', texto)
        
        # Eliminar espacios múltiples
        texto = re.sub(r'\s+', ' ', texto)
        
        return texto
    
    def _extraer_variante_de_titulo(self, titulo_completo, titulo_base):
        """
        Extrae solo la parte de la variante de un título completo
        Ejemplo: 
          - titulo_completo: "Mochila Infantil Capibara Carpincho"
          - titulo_base: "Mochila Infantil"
          - retorna: "CAPIBARA CARPINCHO"
        """
        titulo_completo_norm = self._normalizar_texto(titulo_completo)
        titulo_base_norm = self._normalizar_texto(titulo_base)
        
        # Si el título completo es exactamente igual a la base
        if titulo_completo_norm == titulo_base_norm:
            return "PRODUCTO BASE"
        
        # Si comienza con el título base, extraer lo que viene después
        if titulo_completo_norm.startswith(titulo_base_norm):
            variante = titulo_completo_norm[len(titulo_base_norm):].strip()
            return variante.upper() if variante else "PRODUCTO BASE"
        
        return "NO ES VARIANTE"
    
    def _es_variante(self, titulo_base, titulo_candidato):
        """
        Determina si un producto es variante de otro
        
        LÓGICA: El título candidato DEBE COMENZAR con el título base
        
        Args:
            titulo_base: Título del producto madre (búsqueda)
            titulo_candidato: Título del candidato a variante
        
        Returns:
            bool: True si es variante (comienza con el título base)
        """
        base_normalizada = self._normalizar_texto(titulo_base)
        candidato_normalizado = self._normalizar_texto(titulo_candidato)
        
        # El candidato DEBE COMENZAR con el título base
        return candidato_normalizado.startswith(base_normalizada)
    
    def _realizar_busqueda(self, termino_busqueda):
        """
        Realiza búsqueda usando el buscador de Droppers
        
        Args:
            termino_busqueda: Término a buscar
            
        Returns:
            str: HTML de la página de resultados o None si hay error
        """
        try:
            # Preparar datos de búsqueda
            from urllib.parse import quote
            query_encoded = quote(termino_busqueda)
            url_busqueda = f"https://droppers.com.ar/catalogsearch/result/?q={query_encoded}"
            
            self._log(f"   🌐 URL de búsqueda: {url_busqueda}")
            
            # Usar el método _get_page_content de DroppersSession que maneja correctamente la sesión
            html = self.session._get_page_content(url_busqueda)
            
            return html
            
        except Exception as e:
            self._log(f"   ❌ Error en búsqueda: {e}")
            import traceback
            self._log(f"   📋 Traceback: {traceback.format_exc()}")
            return None
    
    def buscar_producto_y_variantes(self, titulo_busqueda):
        """
        Busca un producto y sus variantes en Droppers usando el BUSCADOR
        
        Args:
            titulo_busqueda: Título o parte del título a buscar
        
        Returns:
            dict con resultados
        """
        self._log(f"\n📋 BÚSQUEDA: '{titulo_busqueda}'")
        self._log("-" * 80)
        
        if not self.session:
            self._log("❌ No hay sesión activa")
            return None
        
        # Normalizar búsqueda
        busqueda_normalizada = self._normalizar_texto(titulo_busqueda)
        self._log(f"🔍 Búsqueda normalizada: '{busqueda_normalizada}'")
        self._log("")
        
        productos_encontrados = []
        productos_totales_escaneados = 0
        paginas_procesadas = 0
        max_paginas = 5  # Analizar hasta 5 páginas
        
        self._log(f"🔍 Usando buscador de Droppers")
        self._log("")
        
        # Procesar páginas de resultados
        for pagina in range(1, max_paginas + 1):
            self._log(f"📄 Procesando página {pagina}/{max_paginas}...")
            
            try:
                # Realizar búsqueda
                if pagina == 1:
                    html = self._realizar_busqueda(titulo_busqueda)
                else:
                    # Para páginas siguientes, agregar parámetro de paginación
                    from urllib.parse import quote
                    query_encoded = quote(titulo_busqueda)
                    url_pagina = f"https://droppers.com.ar/catalogsearch/result/?q={query_encoded}&p={pagina}"
                    self._log(f"   🌐 URL: {url_pagina}")
                    html = self.session._get_page_content(url_pagina)
                
                if not html:
                    self._log(f"   ⚠️ No se pudo obtener HTML de página {pagina}")
                    break
                
                soup = BeautifulSoup(html, "html.parser")
                
                # Verificar si hay mensaje de "sin resultados"
                no_results = soup.select_one(".message.notice")
                if no_results and "no encontramos" in no_results.get_text().lower():
                    self._log(f"   ⚠️ No se encontraron resultados para la búsqueda")
                    if pagina == 1:
                        break
                
                # SELECTOR CORRECTO basado en el HTML real de Droppers
                self._log(f"   🔍 Buscando productos en HTML...")
                items = soup.select("li.item.product.product-item")
                
                if not items:
                    self._log(f"   ❌ No se encontraron productos en página {pagina}")
                    
                    # Guardar HTML para debug solo en primera página
                    if pagina == 1:
                        debug_file = self.log_dir / f"debug_html_page{pagina}.html"
                        with open(debug_file, 'w', encoding='utf-8') as f:
                            f.write(html)
                        self._log(f"   💾 HTML guardado para análisis: {debug_file.name}")
                    break
                
                self._log(f"   ✅ Productos encontrados en página: {len(items)}")
                
                # Extraer información de cada producto
                productos_en_pagina = 0
                for item in items:
                    productos_totales_escaneados += 1
                    
                    # Buscar el link del producto - SELECTOR CORRECTO
                    link_tag = item.select_one("a.product-item-link")
                    if not link_tag:
                        continue
                    
                    titulo = link_tag.get_text(strip=True)
                    url = link_tag.get("href", "")
                    
                    if not titulo or not url:
                        continue
                    
                    # Normalizar título
                    titulo_normalizado = self._normalizar_texto(titulo)
                    
                    # Agregar producto
                    productos_encontrados.append({
                        'titulo': titulo,
                        'titulo_normalizado': titulo_normalizado,
                        'url': url,
                        'categoria': 'Búsqueda'
                    })
                    
                    productos_en_pagina += 1
                
                self._log(f"   ✅ Productos extraídos: {productos_en_pagina}")
                
                paginas_procesadas += 1
                
                # Pausa entre páginas
                if pagina < max_paginas and productos_en_pagina > 0:
                    time.sleep(1)
                elif productos_en_pagina == 0:
                    break
                
            except Exception as e:
                self._log(f"   ❌ Error en página {pagina}: {e}")
                import traceback
                self._log(f"   📋 Traceback: {traceback.format_exc()}")
                break
        
        self._log("")
        self._log(f"✅ Búsqueda completada:")
        self._log(f"   • Páginas procesadas: {paginas_procesadas}")
        self._log(f"   • Productos escaneados: {productos_totales_escaneados}")
        self._log(f"   • Total encontrados: {len(productos_encontrados)}")
        self._log("")
        
        if not productos_encontrados:
            self._log("❌ NO SE ENCONTRARON PRODUCTOS")
            return {
                'titulo_busqueda': titulo_busqueda,
                'productos_encontrados': 0,
                'tiene_variantes': False,
                'variantes': [],
                'productos': [],
                'productos_escaneados': productos_totales_escaneados,
                'paginas_procesadas': paginas_procesadas
            }
        
        # Análisis de variantes
        self._log("="*80)
        self._log("🔬 ANÁLISIS DE VARIANTES")
        self._log("="*80)
        self._log("")
        
        # El título de búsqueda es el criterio de filtro
        titulo_madre = self._normalizar_texto(titulo_busqueda)
        
        self._log(f"📌 Filtro de búsqueda:")
        self._log(f"   '{titulo_busqueda}'")
        self._log(f"   Normalizado: '{titulo_madre}'")
        self._log("")
        
        # DEBUG: Mostrar primeros productos
        self._log("🔍 DEBUG - Primeros 5 productos encontrados:")
        for i, prod in enumerate(productos_encontrados[:5], 1):
            self._log(f"   {i}. Título: '{prod['titulo']}'")
            self._log(f"      Normalizado: '{prod['titulo_normalizado']}'")
            comienza = "✅ SÍ" if prod['titulo_normalizado'].startswith(titulo_madre) else "✗ NO"
            self._log(f"      ¿Comienza con '{titulo_madre}'? {comienza}")
        self._log("")
        
        # Clasificar productos
        variantes = []
        producto_principal = None
        productos_no_variantes = 0
        
        self._log(f"🔍 Filtrando productos que COMIENCEN con: '{titulo_madre}'")
        self._log("")
        
        for producto in productos_encontrados:
            # Verificar si COMIENZA con el título madre
            if self._es_variante(titulo_busqueda, producto['titulo']):
                # Extraer la variante específica
                nombre_variante = self._extraer_variante_de_titulo(
                    producto['titulo'], 
                    titulo_busqueda
                )
                
                # Obtener detalles completos del producto
                self._log(f"   ✅ Variante detectada: {producto['titulo'][:60]}...")
                detalles = self._obtener_detalles_producto(producto['url'])
                
                es_producto_base = (self._normalizar_texto(producto['titulo']) == titulo_madre)
                
                producto_completo = {
                    **producto,
                    'sku': detalles.get('sku', 'N/D'),
                    'precio': detalles.get('precio', 'N/D'),
                    'imagen_principal': detalles.get('imagen_principal'),
                    'es_producto_base': es_producto_base,
                    'nombre_variante': nombre_variante
                }
                
                variantes.append(producto_completo)
                
                if es_producto_base:
                    producto_principal = producto_completo
            else:
                productos_no_variantes += 1
        
        self._log("")
        self._log(f"🎯 Variantes detectadas: {len(variantes)}")
        self._log(f"❌ Productos descartados (no son variantes): {productos_no_variantes}")
        self._log("")
        
        # Mostrar variantes
        if variantes:
            self._log("📋 LISTA DE VARIANTES:")
            self._log("-" * 80)
            
            for i, variante in enumerate(variantes, 1):
                icono = "⭐" if variante.get('es_producto_base') else "  "
                self._log(f"{icono} {i}. {variante['titulo']}")
                self._log(f"      Variante: {variante['nombre_variante']}")
                self._log(f"      SKU: {variante['sku']}")
                self._log(f"      Precio: ${variante['precio']}")
                self._log(f"      Categoría: {variante['categoria']}")
                self._log(f"      Imagen: {'✅' if variante.get('imagen_principal') else '❌'}")
                self._log("")
        
        # Descargar imágenes y crear archivos si hay variantes
        carpeta_imagenes = None
        if variantes:
            self._log("="*80)
            self._log("📥 DESCARGA DE IMÁGENES Y GENERACIÓN DE ARCHIVOS")
            self._log("="*80)
            self._log("")
            
            carpeta_imagenes = self._descargar_imagenes_variantes(variantes, titulo_busqueda)
            
            # Crear archivo de títulos
            if carpeta_imagenes:
                self._crear_archivo_titulos(variantes, carpeta_imagenes, titulo_busqueda)
        
        # Resultado final
        resultado = {
            'titulo_busqueda': titulo_busqueda,
            'titulo_madre': titulo_busqueda,
            'productos_encontrados': len(productos_encontrados),
            'tiene_variantes': len(variantes) > 0,
            'total_variantes': len(variantes),
            'variantes': variantes,
            'carpeta_imagenes': str(carpeta_imagenes) if carpeta_imagenes else None,
            'productos_escaneados': productos_totales_escaneados
        }
        
        return resultado
    
    def _obtener_detalles_producto(self, url):
        """Obtiene detalles de un producto específico"""
        try:
            html = self.session._get_page_content(url)
            soup = BeautifulSoup(html, "html.parser")
            
            # SKU
            sku_tag = soup.select_one("div.product.attribute.sku .value")
            sku = sku_tag.get_text(strip=True) if sku_tag else "N/D"
            
            # Precio
            precio_tag = soup.select_one("span.price-wrapper span.price")
            if not precio_tag:
                precio_tag = soup.select_one("span.price")
            precio = precio_tag.get_text(strip=True) if precio_tag else "N/D"
            precio = re.sub(r'[^\d,.]', '', precio)
            
            # Imagen principal
            imagen_principal = None
            
            # Buscar en scripts de galería
            scripts = soup.find_all("script", string=re.compile(r"mage/gallery/gallery|gallery.*data"))
            
            for script in scripts:
                if script.string:
                    patterns = [
                        r'"full":\s*"([^"]*\.(?:jpg|jpeg|png|webp))"',
                        r'"img":\s*"([^"]*\.(?:jpg|jpeg|png|webp))"',
                    ]
                    
                    for pattern in patterns:
                        matches = re.findall(pattern, script.string, re.IGNORECASE)
                        if matches:
                            url_imagen = matches[0].replace(r'\/', '/').replace('\\/', '/')
                            
                            if "media/catalog/product" in url_imagen:
                                if not url_imagen.startswith('http'):
                                    if url_imagen.startswith('//'):
                                        url_imagen = 'https:' + url_imagen
                                    elif url_imagen.startswith('/'):
                                        url_imagen = 'https://droppers.com.ar' + url_imagen
                                
                                imagen_principal = url_imagen.split("?")[0].strip()
                                break
                
                if imagen_principal:
                    break
            
            time.sleep(0.3)
            
            return {
                'sku': sku,
                'precio': precio,
                'imagen_principal': imagen_principal
            }
            
        except Exception as e:
            self._log(f"   ⚠️ Error obteniendo detalles: {e}")
            return {
                'sku': 'N/D',
                'precio': 'N/D',
                'imagen_principal': None
            }
    
    def _descargar_imagenes_variantes(self, variantes, base_titulo):
        """Descarga imágenes de todas las variantes"""
        
        # Crear nombre de carpeta limpio
        nombre_carpeta = self._limpiar_nombre_archivo(base_titulo)
        carpeta_base = Path("variantes_productos") / nombre_carpeta
        carpeta_base.mkdir(parents=True, exist_ok=True)
        
        self._log(f"📁 Carpeta creada: {carpeta_base}")
        self._log("")
        
        imagenes_descargadas = 0
        imagenes_fallidas = 0
        
        for i, variante in enumerate(variantes, 1):
            titulo = variante['titulo']
            sku = variante['sku']
            url_imagen = variante.get('imagen_principal')
            
            self._log(f"📥 [{i}/{len(variantes)}] {titulo[:50]}...")
            
            if not url_imagen:
                self._log(f"   ⚠️ Sin imagen disponible")
                imagenes_fallidas += 1
                continue
            
            try:
                # Descargar imagen
                headers = {
                    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36',
                    'Accept': 'image/webp,image/apng,image/*,*/*;q=0.8',
                    'Referer': 'https://droppers.com.ar/'
                }
                
                response = requests.get(url_imagen, headers=headers, timeout=30)
                response.raise_for_status()
                
                # Obtener extensión
                extension = url_imagen.split('.')[-1].split('?')[0]
                if extension not in ['jpg', 'jpeg', 'png', 'webp']:
                    extension = 'jpg'
                
                # Nombre de archivo
                nombre_limpio = self._limpiar_nombre_archivo(titulo)
                nombre_archivo = f"{sku}_{nombre_limpio}.{extension}"
                ruta_archivo = carpeta_base / nombre_archivo
                
                # Guardar
                with open(ruta_archivo, 'wb') as f:
                    f.write(response.content)
                
                tamaño_kb = len(response.content) / 1024
                self._log(f"   ✅ Guardada: {nombre_archivo} ({tamaño_kb:.1f} KB)")
                imagenes_descargadas += 1
                
                time.sleep(0.5)
                
            except Exception as e:
                self._log(f"   ❌ Error: {e}")
                imagenes_fallidas += 1
        
        self._log("")
        self._log(f"📊 Resumen de descargas:")
        self._log(f"   ✅ Exitosas: {imagenes_descargadas}")
        self._log(f"   ❌ Fallidas: {imagenes_fallidas}")
        self._log(f"   📁 Ubicación: {carpeta_base.absolute()}")
        
        # Crear archivo resumen JSON
        self._crear_resumen_json(variantes, carpeta_base)
        
        return carpeta_base
    
    def _crear_archivo_titulos(self, variantes, carpeta, titulo_madre):
        """Crea archivo TXT con todos los títulos completos de las variantes"""
        try:
            archivo_txt = carpeta / "variantes_titulos.txt"
            
            contenido = f"""
{'='*80}
LISTA DE VARIANTES - {titulo_madre}
{'='*80}
Fecha de análisis: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
Total de variantes: {len(variantes)}

TÉRMINO DE BÚSQUEDA:
{titulo_madre}

{'='*80}
VARIANTES DETECTADAS:
{'='*80}

"""
            
            for i, variante in enumerate(variantes, 1):
                icono = "⭐" if variante.get('es_producto_base') else "  "
                contenido += f"{icono} {i}. {variante['titulo']}\n"
                contenido += f"      Variante: {variante['nombre_variante']}\n"
                contenido += f"      SKU: {variante['sku']}\n"
                contenido += f"      Precio: ${variante['precio']}\n"
                contenido += "\n"
            
            contenido += f"\n{'='*80}\n"
            contenido += f"FIN DEL LISTADO - Total: {len(variantes)} variantes\n"
            contenido += f"{'='*80}\n"
            
            with open(archivo_txt, 'w', encoding='utf-8') as f:
                f.write(contenido)
            
            self._log(f"\n📄 Archivo de títulos creado: {archivo_txt.name}")
            
        except Exception as e:
            self._log(f"\n⚠️ Error creando archivo de títulos: {e}")
    
    def _limpiar_nombre_archivo(self, nombre):
        """Limpia nombre para usar como nombre de archivo/carpeta"""
        # Remover caracteres no permitidos
        nombre_limpio = re.sub(r'[<>:"/\\|?*]', '', nombre)
        
        # Reemplazar espacios por guiones bajos
        nombre_limpio = nombre_limpio.replace(' ', '_')
        
        # Limitar longitud
        if len(nombre_limpio) > 100:
            nombre_limpio = nombre_limpio[:100]
        
        return nombre_limpio.strip('_')
    
    def _crear_resumen_json(self, variantes, carpeta):
        """Crea archivo JSON con resumen de variantes"""
        try:
            resumen = {
                'fecha_analisis': datetime.now().isoformat(),
                'total_variantes': len(variantes),
                'variantes': []
            }
            
            for variante in variantes:
                resumen['variantes'].append({
                    'titulo': variante['titulo'],
                    'sku': variante['sku'],
                    'precio': variante['precio'],
                    'url': variante['url'],
                    'categoria': variante['categoria'],
                    'tiene_imagen': variante.get('imagen_principal') is not None
                })
            
            archivo_json = carpeta / "resumen_variantes.json"
            with open(archivo_json, 'w', encoding='utf-8') as f:
                json.dump(resumen, f, indent=2, ensure_ascii=False)
            
            self._log(f"\n📄 Resumen JSON creado: {archivo_json.name}")
            
        except Exception as e:
            self._log(f"\n⚠️ Error creando resumen JSON: {e}")
    
    def iniciar_sesion(self):
        """Inicia sesión en Droppers"""
        self._log("\n🔐 Iniciando sesión en Droppers...")
        self._log("-" * 80)
        
        try:
            self.session = DroppersSession(
                email=DROPPERS_EMAIL,
                password=DROPPERS_PASSWORD
            )
            
            if self.session.login():
                self._log("✅ Sesión iniciada correctamente")
                return True
            else:
                self._log("❌ Error en login")
                return False
                
        except Exception as e:
            self._log(f"❌ Error: {e}")
            return False
    
    def cerrar_sesion(self):
        """Cierra sesión y guarda log"""
        if self.session:
            self.session = None
        
        self._log("")
        self._log("="*80)
        self._log(f"📋 Sesión finalizada: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        self._log("="*80)
        
        self._save_log()


def main():
    """Función principal interactiva"""
    detector = VariantDetector()
    
    # Iniciar sesión
    if not detector.iniciar_sesion():
        print("\n❌ No se pudo iniciar sesión. Verifica tus credenciales.")
        return
    
    print("\n" + "="*80)
    print("🔍 DETECTOR DE VARIANTES - MODO INTERACTIVO")
    print("="*80)
    print()
    
    while True:
        print("\nOpciones:")
        print("  [1] 🔍 Buscar producto y variantes")
        print("  [2] 📊 Ver último log")
        print("  [0] ❌ Salir")
        print()
        
        opcion = input("Selecciona opción: ").strip()
        
        if opcion == '1':
            print()
            titulo = input("📝 Ingresa el título del producto a buscar: ").strip()
            
            if not titulo:
                print("⚠️ Debes ingresar un título")
                continue
            
            print("\n🔄 Buscando...")
            resultado = detector.buscar_producto_y_variantes(titulo)
            
            if resultado:
                print("\n" + "="*80)
                print("📊 RESULTADO FINAL")
                print("="*80)
                
                if resultado['tiene_variantes']:
                    print(f"✅ SE ENCONTRARON {resultado['total_variantes']} VARIANTES")
                    print(f"\n📁 Imágenes guardadas en:")
                    print(f"   {resultado['carpeta_imagenes']}")
                else:
                    print("❌ ESTE PRODUCTO NO TIENE VARIANTES")
                
                print("\n📊 Estadísticas:")
                print(f"   • Productos escaneados: {resultado['productos_escaneados']}")
                print(f"   • Coincidencias totales: {resultado['productos_encontrados']}")
        
        elif opcion == '2':
            print(f"\n📄 Último log: {detector.log_file}")
            print("\nPresiona Enter para continuar...")
            input()
        
        elif opcion == '0':
            break
        
        else:
            print("❌ Opción inválida")
    
    detector.cerrar_sesion()
    print("\n👋 ¡Hasta luego!")


if __name__ == "__main__":
    main()