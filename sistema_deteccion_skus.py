#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SISTEMA DE DETECCIÓN DE SKUS - LÓGICA CORREGIDA v4.4
====================================================
✅ Detección correcta de reingresados usando availability
✅ Mantiene caché de estados para historial
✅ Validación cruzada con Google Sheets
"""

import json
import os
from datetime import datetime
from pathlib import Path


class SistemaDeteccionSKUs:
    """
    Sistema para detectar nuevos, agotados y reingresados
    basándose en comparación de listas de SKUs y availability
    """
    
    def __init__(self, cache_file="skus_cache.json"):
        self.cache_file = cache_file
        self.cache = self._cargar_cache()
    
    def _cargar_cache(self):
        """Carga caché de estados anteriores"""
        if os.path.exists(self.cache_file):
            try:
                with open(self.cache_file, 'r', encoding='utf-8') as f:
                    cache = json.load(f)
                print(f"📦 Caché cargado: {len(cache.get('historial_agotados', []))} SKUs en historial")
                return cache
            except Exception as e:
                print(f"⚠️  Error cargando caché: {e}")
        
        return {
            'ultima_actualizacion': None,
            'skus_droppers_anterior': [],
            'skus_consolidado_anterior': [],
            'historial_agotados': [],
            'ultima_comparacion': {}
        }
    
    def _guardar_cache(self):
        """Guarda caché actualizado"""
        try:
            with open(self.cache_file, 'w', encoding='utf-8') as f:
                json.dump(self.cache, f, indent=2, ensure_ascii=False)
            print(f"💾 Caché guardado correctamente")
        except Exception as e:
            print(f"⚠️  Error guardando caché: {e}")
    
    def _obtener_skus_marcados_agotados(self):
        """
        🆕 NUEVO: Obtiene SKUs marcados como "out of stock" en Sheets
        Esta es la fuente de verdad para detectar reingresados
        """
        try:
            from sheets_manager import SheetsManager
            
            manager = SheetsManager()
            df = manager.leer_catalogo_completo()
            
            if df.empty:
                return set()
            
            # Buscar columnas
            col_availability = None
            col_sku = None
            
            for idx, col in enumerate(df.columns):
                col_lower = str(col).lower().strip()
                if 'availability' in col_lower or 'disponibilidad' in col_lower:
                    col_availability = col
                if 'sku' in col_lower or idx == 2:
                    col_sku = col
            
            if not col_availability or not col_sku:
                print("   ⚠️  No se encontraron columnas requeridas en Sheets")
                return set()
            
            # Extraer SKUs con out of stock
            skus_agotados = set()
            for _, row in df.iterrows():
                sku = str(row.get(col_sku, '')).strip()
                availability = str(row.get(col_availability, 'in stock')).lower().strip()
                
                if availability == 'out of stock' and sku and sku != 'N/D':
                    skus_agotados.add(sku)
            
            print(f"   ℹ️  SKUs marcados como agotados en Sheets: {len(skus_agotados)}")
            return skus_agotados
            
        except Exception as e:
            print(f"   ⚠️  Error obteniendo availability desde Sheets: {e}")
            return set()
    
    def comparar_skus(self, skus_droppers, skus_consolidado):
        """
        🔧 LÓGICA CORREGIDA: Compara SKUs de Droppers vs CONSOLIDADO
        Usa availability de Sheets para detectar reingresados correctamente
        
        Args:
            skus_droppers: set() - SKUs obtenidos del scraping de Droppers
            skus_consolidado: set() - SKUs en la hoja CONSOLIDADO de Sheets
        
        Returns:
            dict con: nuevos, agotados, reingresados, sin_cambios, actualizar
        """
        
        print("\n" + "="*80)
        print("🔍 ANÁLISIS DE SKUs - LÓGICA CORREGIDA v4.4")
        print("="*80)
        print()
        
        # Limpiar y convertir a sets
        skus_droppers = set(skus_droppers)
        skus_consolidado = set(skus_consolidado)
        
        print(f"📊 SKUs en Droppers (scrapeados): {len(skus_droppers)}")
        print(f"📊 SKUs en CONSOLIDADO (sheet): {len(skus_consolidado)}")
        
        # 🆕 OBTENER AVAILABILITY DESDE SHEETS
        print(f"\n🔍 Verificando availability en Sheets...")
        skus_marcados_agotados = self._obtener_skus_marcados_agotados()
        
        print()
        print("="*80)
        print("📋 CLASIFICACIÓN DE PRODUCTOS")
        print("="*80)
        print()
        
        # ✅ REGLA 1: AGOTADOS
        # Productos que ESTÁN en Droppers pero NO están en CONSOLIDADO
        # O están en CONSOLIDADO pero marcados como agotados y NO están en Droppers
        skus_agotados = skus_consolidado - skus_droppers
        
        print(f"❌ AGOTADOS: {len(skus_agotados)}")
        print(f"   (Están en CONSOLIDADO pero NO en Droppers)")
        
        # ✅ REGLA 2: NUEVOS INGRESOS
        # Productos que ESTÁN en Droppers pero NO están en CONSOLIDADO
        skus_nuevos_brutos = skus_droppers - skus_consolidado
        
        # ✅ REGLA 3: REINGRESADOS (CORREGIDO)
        # Productos que:
        # 1. Están disponibles en Droppers (aparecen en scraping)
        # 2. Están en CONSOLIDADO (ya existen en la base)
        # 3. Están marcados como "out of stock" en Sheets
        skus_reingresados = skus_droppers & skus_consolidado & skus_marcados_agotados
        
        print(f"\n🔄 REINGRESADOS: {len(skus_reingresados)}")
        print(f"   (Estaban marcados agotados, ahora volvieron)")
        
        # Los "nuevos reales" son los que NO están en el historial ni son reingresados
        historial_agotados = set(self.cache.get('historial_agotados', []))
        skus_nuevos_reales = skus_nuevos_brutos - historial_agotados
        
        print(f"\n🆕 NUEVOS REALES: {len(skus_nuevos_reales)}")
        print(f"   (Primera vez en el sistema)")
        
        # ✅ REGLA 4: SIN CAMBIOS
        # Productos que:
        # 1. Están en ambos (Droppers y CONSOLIDADO)
        # 2. NO están marcados como agotados
        # 3. NO son reingresados
        skus_sin_cambios = (skus_droppers & skus_consolidado) - skus_marcados_agotados
        
        print(f"\n✅ SIN CAMBIOS: {len(skus_sin_cambios)}")
        print(f"   (Disponibles en ambos, sin cambio de estado)")
        
        # ACTUALIZAR HISTORIAL DE AGOTADOS
        # Agregar los nuevos agotados al historial
        historial_agotados.update(skus_agotados)
        # También mantener los que están marcados como agotados
        historial_agotados.update(skus_marcados_agotados)
        
        # Guardar en caché
        self.cache['ultima_actualizacion'] = datetime.now().isoformat()
        self.cache['skus_droppers_anterior'] = list(skus_droppers)
        self.cache['skus_consolidado_anterior'] = list(skus_consolidado)
        self.cache['historial_agotados'] = list(historial_agotados)
        self.cache['ultima_comparacion'] = {
            'nuevos': len(skus_nuevos_reales),
            'agotados': len(skus_agotados),
            'reingresados': len(skus_reingresados),
            'sin_cambios': len(skus_sin_cambios)
        }
        self._guardar_cache()
        
        # MOSTRAR RESUMEN
        print()
        print("="*80)
        print("📊 RESUMEN FINAL")
        print("="*80)
        print()
        print(f"🆕 NUEVOS REALES:        {len(skus_nuevos_reales):>6}")
        print(f"🔄 REINGRESADOS:         {len(skus_reingresados):>6}")
        print(f"❌ AGOTADOS:             {len(skus_agotados):>6}")
        print(f"✅ SIN CAMBIOS:          {len(skus_sin_cambios):>6}")
        print(f"📚 Historial agotados:   {len(historial_agotados):>6}")
        print()
        
        # PREVIEW DE CADA CATEGORÍA
        if skus_nuevos_reales:
            print(f"🆕 Primeros 5 NUEVOS:")
            for sku in list(skus_nuevos_reales)[:5]:
                print(f"   • {sku}")
            if len(skus_nuevos_reales) > 5:
                print(f"   ... y {len(skus_nuevos_reales) - 5} más")
            print()
        
        if skus_reingresados:
            print(f"🔄 Primeros 5 REINGRESADOS:")
            for sku in list(skus_reingresados)[:5]:
                print(f"   • {sku} (estaba agotado)")
            if len(skus_reingresados) > 5:
                print(f"   ... y {len(skus_reingresados) - 5} más")
            print()
        
        if skus_agotados:
            print(f"❌ Primeros 5 AGOTADOS:")
            for sku in list(skus_agotados)[:5]:
                print(f"   • {sku}")
            if len(skus_agotados) > 5:
                print(f"   ... y {len(skus_agotados) - 5} más")
            print()
        
        print("="*80)
        
        # ✅ VALIDACIÓN CRUZADA
        total_clasificados = len(skus_nuevos_reales) + len(skus_reingresados) + len(skus_sin_cambios)
        total_droppers = len(skus_droppers)
        
        if total_clasificados != total_droppers:
            print(f"\n⚠️  ADVERTENCIA: Discrepancia en clasificación")
            print(f"   Total en Droppers: {total_droppers}")
            print(f"   Total clasificados: {total_clasificados}")
            print(f"   Diferencia: {abs(total_droppers - total_clasificados)}")
            print()
        else:
            print(f"\n✅ Validación: Todos los SKUs clasificados correctamente")
            print()
        
        return {
            'nuevos': skus_nuevos_reales,
            'agotados': skus_agotados,
            'reingresados': skus_reingresados,
            'sin_cambios': skus_sin_cambios,
            'actualizar': skus_sin_cambios,  # Para actualización de precios
            'marcados_agotados_sheets': skus_marcados_agotados  # 🆕 Para referencia
        }
    
    def obtener_skus_agotados(self):
        """
        Obtiene la lista de SKUs actualmente agotados
        (están en CONSOLIDADO pero no en última lista de Droppers)
        """
        skus_consolidado = set(self.cache.get('skus_consolidado_anterior', []))
        skus_droppers = set(self.cache.get('skus_droppers_anterior', []))
        
        return skus_consolidado - skus_droppers
    
    def obtener_historial_agotados(self):
        """
        Obtiene el historial completo de SKUs que alguna vez estuvieron agotados
        """
        return set(self.cache.get('historial_agotados', []))
    
    def limpiar_cache(self):
        """Limpia el caché (usar con precaución)"""
        respuesta = input("\n⚠️  ¿Estás seguro de limpiar el caché? Perderás el historial (s/n): ").strip().lower()
        
        if respuesta != 's':
            print("❌ Operación cancelada")
            return False
        
        self.cache = {
            'ultima_actualizacion': None,
            'skus_droppers_anterior': [],
            'skus_consolidado_anterior': [],
            'historial_agotados': [],
            'ultima_comparacion': {}
        }
        self._guardar_cache()
        print("✅ Caché limpiado")
        return True
    
    def ver_estadisticas(self):
        """Muestra estadísticas del caché"""
        print("\n" + "="*80)
        print("📊 ESTADÍSTICAS DEL SISTEMA DE DETECCIÓN")
        print("="*80)
        print()
        
        ultima_act = self.cache.get('ultima_actualizacion')
        if ultima_act:
            fecha = datetime.fromisoformat(ultima_act).strftime('%Y-%m-%d %H:%M:%S')
            print(f"📅 Última actualización: {fecha}")
        else:
            print(f"📅 Última actualización: Nunca")
        print()
        
        print(f"📦 SKUs en Droppers (último scraping): {len(self.cache.get('skus_droppers_anterior', []))}")
        print(f"📦 SKUs en CONSOLIDADO (última lectura): {len(self.cache.get('skus_consolidado_anterior', []))}")
        print(f"📚 SKUs en historial de agotados: {len(self.cache.get('historial_agotados', []))}")
        print()
        
        ultima_comp = self.cache.get('ultima_comparacion', {})
        if ultima_comp:
            print("📊 Última comparación:")
            print(f"   🆕 Nuevos:       {ultima_comp.get('nuevos', 0):>6}")
            print(f"   🔄 Reingresados: {ultima_comp.get('reingresados', 0):>6}")
            print(f"   ❌ Agotados:     {ultima_comp.get('agotados', 0):>6}")
            print(f"   ✅ Sin cambios:  {ultima_comp.get('sin_cambios', 0):>6}")
        
        print()
        print("="*80)


# FUNCIONES AUXILIARES

def obtener_skus_de_consolidado():
    """
    Obtiene todos los SKUs de la hoja CONSOLIDADO
    """
    from sheets_manager import SheetsManager
    
    print("📊 Leyendo SKUs de hoja CONSOLIDADO...")
    manager = SheetsManager()
    df = manager.leer_catalogo_completo()
    
    if df.empty:
        print("❌ No se pudo leer CONSOLIDADO")
        return set()
    
    # Buscar columna de SKU
    col_sku = None
    for idx, col in enumerate(df.columns):
        if 'sku' in str(col).lower() or idx == 2:
            col_sku = col
            break
    
    if not col_sku:
        print("❌ No se encontró columna SKU")
        return set()
    
    skus = set()
    for _, row in df.iterrows():
        sku = str(row[col_sku]).strip()
        if sku and sku != 'N/D':
            skus.add(sku)
    
    print(f"✅ {len(skus)} SKUs encontrados en CONSOLIDADO")
    return skus


def obtener_skus_de_droppers():
    """
    Obtiene todos los SKUs scrapeados de Droppers
    """
    from droppers_scraper import DroppersSession, obtener_skus_disponibles
    from config import DROPPERS_EMAIL, DROPPERS_PASSWORD
    
    print("🔍 Scrapeando SKUs de Droppers...")
    
    droppers = DroppersSession(email=DROPPERS_EMAIL, password=DROPPERS_PASSWORD)
    
    if not droppers.login():
        print("❌ Error de login en Droppers")
        return set()
    
    resultado = obtener_skus_disponibles(droppers, skus_existentes=None)
    skus_droppers = resultado['skus_encontrados']
    
    print(f"✅ {len(skus_droppers)} SKUs encontrados en Droppers")
    
    return skus_droppers


def proceso_completo_deteccion():
    """
    Proceso completo de detección de cambios
    """
    print("\n" + "="*80)
    print("🚀 PROCESO COMPLETO DE DETECCIÓN DE SKUs")
    print("="*80)
    print()
    
    # 1. Obtener SKUs de CONSOLIDADO
    print("PASO 1: Leer SKUs de CONSOLIDADO")
    print("-" * 80)
    skus_consolidado = obtener_skus_de_consolidado()
    
    if not skus_consolidado:
        print("❌ No se pudieron obtener SKUs de CONSOLIDADO")
        return None
    
    # 2. Obtener SKUs de Droppers
    print("\nPASO 2: Scrapear SKUs de Droppers")
    print("-" * 80)
    skus_droppers = obtener_skus_de_droppers()
    
    if not skus_droppers:
        print("❌ No se pudieron obtener SKUs de Droppers")
        return None
    
    # 3. Comparar y detectar cambios
    print("\nPASO 3: Comparar y detectar cambios")
    print("-" * 80)
    sistema = SistemaDeteccionSKUs()
    resultado = sistema.comparar_skus(skus_droppers, skus_consolidado)
    
    return resultado


def obtener_clasificacion_skus(skus_droppers=None, skus_consolidado=None):
    """
    Función auxiliar para obtener la clasificación de SKUs
    Puede recibir las listas o las obtiene automáticamente
    """
    sistema = SistemaDeteccionSKUs()
    
    if skus_droppers is None:
        skus_droppers = obtener_skus_de_droppers()
    
    if skus_consolidado is None:
        skus_consolidado = obtener_skus_de_consolidado()
    
    return sistema.comparar_skus(skus_droppers, skus_consolidado)