#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
IMAGE_CLEANER.PY - Limpieza de imágenes duplicadas
===================================================
Identifica y elimina imágenes duplicadas en carpetas de productos
"""

import hashlib
from pathlib import Path


def calcular_hash_imagen(ruta_archivo):
    """Calcula hash MD5 de una imagen para detectar duplicados"""
    try:
        hash_md5 = hashlib.md5()
        with open(ruta_archivo, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                hash_md5.update(chunk)
        return hash_md5.hexdigest()
    except Exception as e:
        return None


def limpiar_imagenes_duplicadas(carpeta_base="imagenes_productos"):
    """
    Limpia imágenes duplicadas en la carpeta de productos
    Identifica carpetas vacías
    """
    print("\n" + "="*80)
    print("🖼️  LIMPIEZA DE IMÁGENES DUPLICADAS")
    print("="*80)
    print()
    
    carpeta_imagenes = Path(carpeta_base)
    
    if not carpeta_imagenes.exists():
        print(f"❌ La carpeta '{carpeta_base}' no existe")
        return False
    
    print(f"📂 Analizando carpeta: {carpeta_imagenes.absolute()}")
    print()
    
    # Estadísticas
    total_archivos = 0
    total_carpetas = 0
    carpetas_vacias = []
    imagenes_por_hash = {}
    duplicados_encontrados = []
    espacio_liberado = 0
    
    # Extensiones de imagen válidas
    extensiones_imagen = {'.jpg', '.jpeg', '.png', '.webp', '.gif', '.bmp'}
    
    print("🔍 Fase 1: Escaneando archivos...")
    print()
    
    # Recorrer todas las subcarpetas (SKUs)
    for carpeta_sku in sorted(carpeta_imagenes.iterdir()):
        if not carpeta_sku.is_dir():
            continue
        
        total_carpetas += 1
        archivos_en_carpeta = []
        
        # Buscar imágenes en esta carpeta
        for archivo in carpeta_sku.iterdir():
            if archivo.is_file() and archivo.suffix.lower() in extensiones_imagen:
                archivos_en_carpeta.append(archivo)
                total_archivos += 1
        
        # Detectar carpetas vacías
        if not archivos_en_carpeta:
            carpetas_vacias.append(carpeta_sku.name)
            continue
        
        # Calcular hash de cada imagen
        for archivo in archivos_en_carpeta:
            hash_img = calcular_hash_imagen(archivo)
            
            if hash_img:
                if hash_img in imagenes_por_hash:
                    # Duplicado encontrado
                    duplicados_encontrados.append({
                        'original': imagenes_por_hash[hash_img],
                        'duplicado': archivo,
                        'tamano': archivo.stat().st_size
                    })
                else:
                    # Primera vez que vemos este hash
                    imagenes_por_hash[hash_img] = archivo
        
        # Mostrar progreso
        if total_carpetas % 10 == 0:
            print(f"   Procesadas: {total_carpetas} carpetas | {total_archivos} archivos", end='\r')
    
    print(f"   Procesadas: {total_carpetas} carpetas | {total_archivos} archivos")
    print()
    
    # REPORTE DE CARPETAS VACÍAS
    print("="*80)
    print(f"📁 CARPETAS VACÍAS ({len(carpetas_vacias)})")
    print("="*80)
    print()
    
    if carpetas_vacias:
        print(f"⚠️  Se encontraron {len(carpetas_vacias)} carpetas sin imágenes:")
        print()
        for idx, carpeta in enumerate(carpetas_vacias, 1):
            print(f"{idx:3d}. {carpeta}")
            if idx >= 50:
                print(f"... y {len(carpetas_vacias) - 50} más")
                break
    else:
        print("✅ No hay carpetas vacías")
    
    print()
    
    # REPORTE DE DUPLICADOS
    print("="*80)
    print(f"🔍 IMÁGENES DUPLICADAS ({len(duplicados_encontrados)})")
    print("="*80)
    print()
    
    if not duplicados_encontrados:
        print("✅ No se encontraron imágenes duplicadas")
        print()
        print("="*80)
        print("📊 RESUMEN FINAL")
        print("="*80)
        print(f"   Total carpetas escaneadas: {total_carpetas}")
        print(f"   Total imágenes analizadas: {total_archivos}")
        print(f"   Carpetas vacías: {len(carpetas_vacias)}")
        print(f"   Duplicados encontrados: 0")
        print("="*80)
        return True
    
    # Mostrar preview de duplicados
    print(f"⚠️  Se encontraron {len(duplicados_encontrados)} imágenes duplicadas:")
    print()
    
    espacio_duplicado = sum(d['tamano'] for d in duplicados_encontrados)
    print(f"💾 Espacio ocupado por duplicados: {espacio_duplicado / (1024*1024):.2f} MB")
    print()
    
    # Mostrar primeros 20 duplicados
    for idx, dup in enumerate(duplicados_encontrados[:20], 1):
        tamano_kb = dup['tamano'] / 1024
        print(f"{idx:3d}. DUPLICADO ({tamano_kb:.1f} KB):")
        print(f"     Original: {dup['original'].parent.name}/{dup['original'].name}")
        print(f"     Duplicado: {dup['duplicado'].parent.name}/{dup['duplicado'].name}")
        print()
    
    if len(duplicados_encontrados) > 20:
        print(f"... y {len(duplicados_encontrados) - 20} duplicados más")
        print()
    
    # CONFIRMACIÓN PARA ELIMINAR
    print("="*80)
    print("⚠️  ADVERTENCIA: Se eliminarán PERMANENTEMENTE los archivos duplicados")
    print("="*80)
    respuesta = input("\n¿Eliminar imágenes duplicadas? (escribe 'SI' para confirmar): ").strip()
    
    if respuesta.upper() != 'SI':
        print("\n❌ Operación cancelada - No se eliminaron archivos")
        return False
    
    # ELIMINAR DUPLICADOS
    print("\n🗑️  Eliminando imágenes duplicadas...")
    print()
    
    eliminados = 0
    errores = 0
    
    for idx, dup in enumerate(duplicados_encontrados, 1):
        try:
            # Eliminar el duplicado (mantener el original)
            dup['duplicado'].unlink()
            espacio_liberado += dup['tamano']
            eliminados += 1
            
            if eliminados % 10 == 0:
                print(f"   Eliminados: {eliminados}/{len(duplicados_encontrados)}", end='\r')
        except Exception as e:
            errores += 1
            print(f"\n   ⚠️  Error eliminando {dup['duplicado'].name}: {e}")
    
    print(f"   Eliminados: {eliminados}/{len(duplicados_encontrados)}")
    print()
    
    # REPORTE FINAL
    print("="*80)
    print("✅ LIMPIEZA COMPLETADA")
    print("="*80)
    print()
    print("📊 RESUMEN FINAL:")
    print(f"   Total carpetas escaneadas: {total_carpetas}")
    print(f"   Total imágenes analizadas: {total_archivos}")
    print(f"   Carpetas vacías encontradas: {len(carpetas_vacias)}")
    print(f"   Duplicados encontrados: {len(duplicados_encontrados)}")
    print(f"   Duplicados eliminados: {eliminados}")
    print(f"   Errores: {errores}")
    print(f"   💾 Espacio liberado: {espacio_liberado / (1024*1024):.2f} MB")
    print()
    print("="*80)
    
    # Preguntar si eliminar carpetas vacías
    if carpetas_vacias:
        print()
        respuesta_carpetas = input(f"¿Eliminar las {len(carpetas_vacias)} carpetas vacías? (s/n): ").strip().lower()
        
        if respuesta_carpetas == 's':
            print("\n🗑️  Eliminando carpetas vacías...")
            eliminadas_carpetas = 0
            
            for carpeta in carpetas_vacias:
                try:
                    carpeta_path = carpeta_imagenes / carpeta
                    carpeta_path.rmdir()
                    eliminadas_carpetas += 1
                except Exception as e:
                    print(f"   ⚠️  Error eliminando {carpeta}: {e}")
            
            print(f"✅ {eliminadas_carpetas} carpetas vacías eliminadas")
    
    return True