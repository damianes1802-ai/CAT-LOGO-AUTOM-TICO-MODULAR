#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TXT_GENERATOR.PY - Generación optimizada con auto-limpieza
==========================================================
Limpia automáticamente archivos antiguos antes de generar nuevos
"""

from datetime import datetime
from pathlib import Path
from urllib.parse import quote


def limpiar_archivos_antiguos_auto(dir_salida):
    """
    🆕 AUTO-LIMPIEZA: Elimina archivos antiguos antes de generar nuevos
    Evita duplicados y mantiene solo lo más reciente
    """
    output_path = Path(dir_salida)
    
    if not output_path.exists():
        return
    
    archivos_antiguos = list(output_path.glob("productos_lote_*.txt"))
    
    if not archivos_antiguos:
        return
    
    print("\n🧹 Auto-limpieza activada")
    print(f"   📄 Archivos antiguos detectados: {len(archivos_antiguos)}")
    
    # Calcular espacio
    espacio_total = sum(a.stat().st_size for a in archivos_antiguos)
    
    print(f"   💾 Espacio a liberar: {espacio_total / (1024*1024):.2f} MB")
    print()
    
    respuesta = input("   ¿Eliminar archivos antiguos? (s/n): ").strip().lower()
    
    if respuesta == 's':
        eliminados = 0
        for archivo in archivos_antiguos:
            try:
                archivo.unlink()
                eliminados += 1
            except Exception as e:
                print(f"   ⚠️ Error eliminando {archivo.name}: {e}")
        
        print(f"   ✅ {eliminados} archivos eliminados")
        print()
    else:
        print("   ⏭️ Conservando archivos antiguos")
        print()


def generar_archivos_txt_productos(dir_imagenes="imagenes_productos", 
                                   dir_salida="productos_txt", 
                                   solo_disponibles=True,
                                   auto_limpiar=True):
    """
    🆕 Genera archivos TXT con auto-limpieza integrada
    
    Args:
        dir_imagenes: Directorio con imágenes
        dir_salida: Directorio de salida
        solo_disponibles: Si True, excluye agotados
        auto_limpiar: Si True, elimina archivos antiguos antes de generar
    """
    from sheets_manager import SheetsManager
    from config import TU_WHATSAPP
    
    print("\n" + "="*70)
    print("📝 GENERADOR DE ARCHIVOS TXT (CON AUTO-LIMPIEZA)")
    print("="*70)
    print()
    
    # Crear carpeta de salida
    output_path = Path(dir_salida)
    output_path.mkdir(exist_ok=True)
    
    # 🆕 AUTO-LIMPIEZA OPCIONAL
    if auto_limpiar:
        limpiar_archivos_antiguos_auto(dir_salida)
    
    # Leer productos
    print("📊 Leyendo productos de Google Sheets...")
    manager = SheetsManager()
    df = manager.leer_catalogo_completo()
    
    if df.empty:
        print("❌ No hay productos")
        return False
    
    total_original = len(df)
    print(f"✅ {total_original} productos encontrados")
    
    # Filtrar por disponibilidad
    if solo_disponibles:
        col_availability = None
        for col in df.columns:
            if 'availability' in str(col).lower() or 'disponibilidad' in str(col).lower():
                col_availability = col
                break
        
        if col_availability:
            df_original = df.copy()
            df = df[df[col_availability].str.lower().str.strip() != 'out of stock']
            agotados = total_original - len(df)
            
            print(f"🔍 Filtrado:")
            print(f"   ✅ Disponibles: {len(df)}")
            print(f"   ❌ Agotados (excluidos): {agotados}")
        else:
            print("⚠️ Columna 'availability' no encontrada - incluyendo todos")
    else:
        print("ℹ️ Modo: Todos los productos (incluye agotados)")
    
    if df.empty:
        print("\n❌ No hay productos disponibles")
        return False
    
    print()
    
    # Verificar imágenes
    images_path = Path(dir_imagenes)
    if not images_path.exists():
        print(f"⚠️ Directorio de imágenes no encontrado: {dir_imagenes}")
    
    # Configuración de archivos
    productos_por_archivo = 10
    total_archivos = (len(df) + productos_por_archivo - 1) // productos_por_archivo
    
    print(f"📦 Generando {total_archivos} archivos...")
    print(f"   Productos por archivo: {productos_por_archivo}")
    print(f"   Modo: {'SOLO DISPONIBLES' if solo_disponibles else 'TODOS'}")
    print()
    
    archivos_generados = 0
    
    for inicio in range(0, len(df), productos_por_archivo):
        fin = min(inicio + productos_por_archivo, len(df))
        grupo = df.iloc[inicio:fin]
        
        archivos_generados += 1
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        
        sufijo = "disponibles" if solo_disponibles else "todos"
        nombre_archivo = f"productos_lote_{archivos_generados:03d}_{sufijo}_{timestamp}.txt"
        ruta_archivo = output_path / nombre_archivo
        
        # Construir contenido
        contenido = f"""
{'='*70}
CATÁLOGO DE PRODUCTOS - LOTE {archivos_generados}/{total_archivos}
{'='*70}
Fecha: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
Productos: {len(grupo)}
Rango: {inicio + 1} - {fin}
Modo: {'SOLO DISPONIBLES' if solo_disponibles else 'TODOS'}
{'='*70}
"""
        
        for idx, (_, row) in enumerate(grupo.iterrows(), 1):
            numero_producto = inicio + idx
            
            # Extraer datos
            url = row.iloc[0] if len(row) > 0 else "N/D"
            titulo = row.iloc[1] if len(row) > 1 else "N/D"
            sku = row.iloc[2] if len(row) > 2 else "N/D"
            precio = row.iloc[3] if len(row) > 3 else "N/D"
            precio_venta = row.iloc[4] if len(row) > 4 else "N/D"
            descripcion = row.iloc[5] if len(row) > 5 else "N/D"
            categoria = row.iloc[7] if len(row) > 7 else "N/D"
            
            # Obtener disponibilidad
            availability = "in stock"
            for col in row.index:
                if 'availability' in str(col).lower():
                    availability = row[col] if row[col] else "in stock"
                    break
            
            estado_emoji = "✅" if availability.lower() != "out of stock" else "❌"
            estado_texto = "DISPONIBLE" if availability.lower() != "out of stock" else "AGOTADO"
            
            # Buscar imágenes locales
            imagenes_locales = []
            if sku and sku != "N/D" and images_path.exists():
                sku_path = images_path / str(sku)
                if sku_path.exists():
                    extensiones = ['.jpg', '.jpeg', '.png', '.webp']
                    for ext in extensiones:
                        imagenes_locales.extend(list(sku_path.glob(f'*{ext}')))
            
            # WhatsApp link
            mensaje = quote(f"Hola! Me interesa: {titulo[:100]}")
            url_whatsapp = f"https://wa.me/{TU_WHATSAPP}?text={mensaje}"
            
            # Agregar al contenido
            contenido += f"""

{'─'*70}
PRODUCTO #{numero_producto} - {sku} {estado_emoji} {estado_texto}
{'─'*70}

TÍTULO: {titulo}
CATEGORÍA: {categoria}

PRECIOS:
  • Precio Original: ${precio}
  • Precio de Venta: ${precio_venta}

ESTADO: {estado_emoji} {estado_texto}

DESCRIPCIÓN:
{descripcion[:500]}{'...' if len(str(descripcion)) > 500 else ''}

ENLACES:
  🔗 URL: {url}
  💬 WhatsApp: {url_whatsapp}

IMÁGENES LOCALES ({len(imagenes_locales)} archivos):
"""
            
            if imagenes_locales:
                for i, img_path in enumerate(imagenes_locales[:10], 1):
                    contenido += f"\n  [{i}] {img_path}"
            else:
                contenido += "\n  ⚠️ No se encontraron imágenes locales"
        
        contenido += f"\n\n{'='*70}\nFIN DEL LOTE {archivos_generados}\n{'='*70}\n"
        
        # Guardar archivo
        try:
            with open(ruta_archivo, 'w', encoding='utf-8') as f:
                f.write(contenido)
            
            print(f"✅ Lote {archivos_generados}/{total_archivos}: {nombre_archivo}")
        except Exception as e:
            print(f"❌ Error generando {nombre_archivo}: {e}")
    
    print()
    print("="*70)
    print("✅ GENERACIÓN COMPLETADA")
    print("="*70)
    print(f"📦 Productos procesados: {len(df)}")
    if solo_disponibles:
        print(f"✅ Solo productos disponibles")
        print(f"❌ Agotados excluidos: {total_original - len(df)}")
    else:
        print(f"📋 Todos los productos")
    print(f"📄 Archivos generados: {archivos_generados}")
    print(f"📂 Ubicación: {output_path.absolute()}")
    print("="*70)
    
    return True