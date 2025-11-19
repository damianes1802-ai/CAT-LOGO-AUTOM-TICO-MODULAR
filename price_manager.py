#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PRICE_MANAGER.PY - Gestión de márgenes y precios
=================================================
Configuración y cálculo de precios de venta
"""

import json
import os


def configurar_margen_ganancia():
    """
    Configura el porcentaje de margen de ganancia
    """
    print("="*70)
    print("💰 CONFIGURACIÓN DE MARGEN DE GANANCIA")
    print("="*70)
    print()
    
    margen_file = "margen_config.json"
    margen_actual = 45
    
    if os.path.exists(margen_file):
        try:
            with open(margen_file, 'r') as f:
                config = json.load(f)
            margen_actual = config.get('margen_porcentaje', 45)
        except:
            pass
    
    print(f"Margen actual: {margen_actual}%")
    print()
    print("💡 Ejemplos de márgenes:")
    print("   • 30% - Margen bajo (competitivo)")
    print("   • 45% - Margen estándar (recomendado)")
    print("   • 60% - Margen alto")
    print("   • 80% - Margen premium")
    print()
    
    while True:
        try:
            entrada = input("Nuevo margen (% o Enter para mantener): ").strip()
            
            if not entrada:
                print(f"✅ Manteniendo margen actual: {margen_actual}%")
                return margen_actual
            
            nuevo_margen = float(entrada)
            
            if nuevo_margen < 0 or nuevo_margen > 300:
                print("⚠️  Margen debe estar entre 0% y 300%")
                continue
            
            # Guardar configuración
            try:
                with open(margen_file, 'w') as f:
                    json.dump({'margen_porcentaje': nuevo_margen}, f, indent=2)
                print(f"✅ Margen configurado: {nuevo_margen}%")
                return nuevo_margen
            except Exception as e:
                print(f"⚠️  Error guardando: {e}")
                return nuevo_margen
                
        except ValueError:
            print("⚠️  Ingresa un número válido")
        except KeyboardInterrupt:
            print("\n❌ Operación cancelada")
            return margen_actual


def cargar_margen_configurado():
    """Carga el margen de ganancia configurado"""
    margen_file = "margen_config.json"
    if os.path.exists(margen_file):
        try:
            with open(margen_file, 'r') as f:
                config = json.load(f)
            return config.get('margen_porcentaje', 45)
        except:
            pass
    return 45


def validar_estructura_sheets():
    """Valida que las columnas D y E tengan los datos correctos"""
    from sheets_manager import SheetsManager
    
    print("="*70)
    print("🔍 VALIDACIÓN DE ESTRUCTURA DE GOOGLE SHEETS")
    print("="*70)
    print()
    
    manager = SheetsManager()
    df = manager.leer_catalogo_completo()
    
    if df.empty:
        print("❌ No hay productos en el catálogo")
        return False
    
    print(f"📦 Total productos: {len(df)}")
    print()
    
    # Mostrar columnas
    print("📋 COLUMNAS DETECTADAS:")
    for idx, col in enumerate(df.columns):
        letra = manager._index_to_letter(idx)
        print(f"   {letra} (índice {idx}): {col}")
    
    print()
    
    # Validar datos
    col_sku = df.columns[2] if len(df.columns) > 2 else None
    col_precio = df.columns[3] if len(df.columns) > 3 else None
    col_precio_venta = df.columns[4] if len(df.columns) > 4 else None
    
    print("🎯 COLUMNAS CRÍTICAS:")
    print(f"   C (SKU): {col_sku}")
    print(f"   D (Precio Original): {col_precio}")
    print(f"   E (Precio Venta): {col_precio_venta}")
    print()
    
    # Analizar primeros 10
    print("📊 Muestra de primeros 10 productos:")
    print()
    
    problemas = []
    
    for idx in range(min(10, len(df))):
        row = df.iloc[idx]
        sku = row[col_sku] if col_sku else "N/D"
        precio = row[col_precio] if col_precio else "N/D"
        precio_venta = row[col_precio_venta] if col_precio_venta else "N/D"
        
        print(f"{idx + 1}. SKU: {sku}")
        print(f"   D: {precio}")
        print(f"   E: {precio_venta}")
        
        if precio_venta == 'N/D' or not precio_venta:
            problemas.append(f"Fila {idx+2}: Sin precio de venta")
            print(f"   ⚠️  PROBLEMA: Precio de venta faltante")
        
        print()
    
    # Estadísticas
    print("="*70)
    print("📊 ESTADÍSTICAS")
    print("="*70)
    print()
    
    sin_precio = 0
    
    for idx, row in df.iterrows():
        precio_venta = row[col_precio_venta] if col_precio_venta else "N/D"
        if precio_venta == 'N/D' or not str(precio_venta).strip():
            sin_precio += 1
    
    print(f"Total productos: {len(df)}")
    print(f"✅ Con precio de venta: {len(df) - sin_precio}")
    print(f"⚠️  Sin precio de venta: {sin_precio}")
    print()
    
    if problemas:
        print("🔴 PROBLEMAS DETECTADOS:")
        for prob in problemas[:10]:
            print(f"   • {prob}")
        if len(problemas) > 10:
            print(f"   ... y {len(problemas) - 10} más")
    else:
        print("✅ No se detectaron problemas")
    
    print()
    print("="*70)
    
    return len(problemas) == 0