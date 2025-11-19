#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
TXT_CLEANER.PY - Limpieza optimizada usando JSON
================================================
Procesa reportes JSON para limpieza rápida y precisa
"""

import json
import re
from datetime import datetime
from pathlib import Path
from sheets_manager import SheetsManager


def obtener_skus_agotados_desde_json():
    """
    🆕 MÉTODO OPTIMIZADO: Lee SKUs agotados desde JSON
    10x más rápido que parsear TXT con regex
    """
    try:
        carpeta_cambios = Path("CAMBIOS")
        
        if not carpeta_cambios.exists():
            print("❌ Carpeta CAMBIOS no existe")
            return set()
        
        # Buscar archivo JSON más reciente
        archivos_json = sorted(
            carpeta_cambios.glob("cambios_*.json"),
            key=lambda x: x.stat().st_mtime,
            reverse=True
        )
        
        if not archivos_json:
            print("⚠️ No hay reportes JSON - buscando TXT...")
            return extraer_skus_de_reporte_cambios(None)
        
        archivo_json = archivos_json[0]
        print(f"📄 Usando reporte JSON: {archivo_json.name}")
        
        # Leer JSON
        with open(archivo_json, 'r', encoding='utf-8') as f:
            datos = json.load(f)
        
        # Extraer SKUs agotados
        skus_agotados = set()
        for producto in datos.get('productos', {}).get('agotados', []):
            sku = producto.get('sku')
            if sku:
                skus_agotados.add(sku)
        
        print(f"   ✅ {len(skus_agotados)} SKUs agotados detectados")
        
        # Mostrar preview
        if skus_agotados:
            print("\n   Preview de agotados:")
            for sku in list(skus_agotados)[:5]:
                print(f"      • {sku}")
            if len(skus_agotados) > 5:
                print(f"      ... y {len(skus_agotados) - 5} más")
        
        return skus_agotados
        
    except Exception as e:
        print(f"❌ Error leyendo JSON: {e}")
        print("   Intentando método TXT alternativo...")
        return extraer_skus_de_reporte_cambios(None)


def extraer_skus_de_reporte_cambios(archivo_reporte):
    """
    MÉTODO LEGACY: Extrae SKUs desde TXT (fallback)
    Se mantiene por compatibilidad
    """
    try:
        carpeta_cambios = Path("CAMBIOS")
        
        if not carpeta_cambios.exists():
            print("❌ Carpeta CAMBIOS no existe")
            return set()
        
        if archivo_reporte is None:
            archivos = sorted(
                carpeta_cambios.glob("cambios_*.txt"),
                key=lambda x: x.stat().st_mtime,
                reverse=True
            )
            
            if not archivos:
                print("❌ No hay reportes de cambios")
                return set()
            
            archivo_reporte = archivos[0]
            print(f"📄 Usando reporte TXT: {archivo_reporte.name}")
        
        with open(archivo_reporte, 'r', encoding='utf-8') as f:
            contenido = f.read()
        
        skus_agotados = set()
        
        # Extraer SKUs de la sección de agotados
        patron_seccion = r'❌ PRODUCTOS AGOTADOS.*?(?=─{70,}|═{70,}|$)'
        match_seccion = re.search(patron_seccion, contenido, re.DOTALL)
        
        if match_seccion:
            seccion_agotados = match_seccion.group(0)
            patron_sku = r'SKU:\s*([A-Z0-9\-_]+)'
            skus_encontrados = re.findall(patron_sku, seccion_agotados, re.IGNORECASE)
            skus_agotados.update(skus_encontrados)
        
        print(f"   ✅ {len(skus_agotados)} SKUs agotados detectados en TXT")
        
        return skus_agotados
        
    except Exception as e:
        print(f"❌ Error leyendo reporte TXT: {e}")
        return set()


def extraer_skus_agotados_desde_sheets():
    """Extrae SKUs agotados directamente de Google Sheets"""
    try:
        print("📊 Leyendo estado desde Google Sheets...")
        manager = SheetsManager()
        df_sheets = manager.leer_catalogo_completo()
        
        if df_sheets.empty:
            print("❌ No se pudo leer el catálogo")
            return set()
        
        skus_agotados = set()
        
        col_availability = None
        col_sku = None
        
        for col in df_sheets.columns:
            if 'availability' in str(col).lower():
                col_availability = col
            if 'sku' in str(col).lower() or col == df_sheets.columns[2]:
                col_sku = col
        
        if col_availability and col_sku:
            for _, row in df_sheets.iterrows():
                sku = str(row[col_sku]).strip()
                availability = str(row.get(col_availability, 'in stock')).lower().strip()
                
                if availability == 'out of stock':
                    skus_agotados.add(sku)
        
        print(f"   ✅ {len(skus_agotados)} productos agotados en Sheets")
        return skus_agotados
        
    except Exception as e:
        print(f"❌ Error leyendo Sheets: {e}")
        return set()


def limpiar_agotados_de_txt(carpeta="productos_txt", metodo='json'):
    """
    🆕 VERSIÓN OPTIMIZADA con múltiples métodos
    
    Args:
        carpeta: Carpeta con archivos TXT
        metodo: 'json' (rápido), 'txt' (legacy), 'sheets' (directo)
    """
    print("\n" + "="*80)
    print("🧹 LIMPIEZA INTELIGENTE DE PRODUCTOS AGOTADOS")
    print("="*80)
    print()
    
    carpeta_path = Path(carpeta)
    
    if not carpeta_path.exists():
        print(f"❌ La carpeta '{carpeta}' no existe")
        return False
    
    archivos_txt = list(carpeta_path.glob("*.txt"))
    
    if not archivos_txt:
        print(f"❌ No hay archivos TXT en la carpeta")
        return False
    
    print(f"📁 Carpeta: {carpeta_path.absolute()}")
    print(f"📄 Total archivos: {len(archivos_txt)}")
    print()
    
    # Obtener SKUs agotados según método
    print(f"🔍 Método seleccionado: {metodo.upper()}")
    print("-" * 80)
    
    if metodo == 'json':
        skus_agotados = obtener_skus_agotados_desde_json()
    elif metodo == 'txt':
        skus_agotados = extraer_skus_de_reporte_cambios(None)
    elif metodo == 'sheets':
        skus_agotados = extraer_skus_agotados_desde_sheets()
    else:
        print(f"❌ Método inválido: {metodo}")
        return False
    
    if not skus_agotados:
        print("\n✅ No hay productos agotados - archivos limpios")
        return True
    
    print(f"\n❌ Total SKUs a eliminar: {len(skus_agotados)}")
    print()
    
    # Opciones de limpieza
    print("="*80)
    print("OPCIONES DE LIMPIEZA:")
    print()
    print("  [1] 📝 Modificar archivos existentes (sobrescribir)")
    print("  [2] 📋 Crear versiones limpias (sufijo '_limpio')")
    print("  [3] 📊 Solo analizar (preview)")
    print("  [0] ⬅️ Cancelar")
    print()
    print("="*80)
    
    opcion = input("\nSelecciona opción: ").strip()
    
    if opcion == '0':
        print("\n❌ Operación cancelada")
        return False
    
    # Procesar archivos
    archivos_procesados = 0
    productos_eliminados_total = 0
    errores = 0
    
    print()
    print("🔄 Procesando archivos...")
    print()
    
    for archivo in archivos_txt:
        try:
            with open(archivo, 'r', encoding='utf-8') as f:
                contenido = f.read()
            
            # 🆕 PARSING OPTIMIZADO: Buscar bloques de productos
            patron_producto = r'(─{70,}\nPRODUCTO #\d+ - ([^\s]+).*?)(?=─{70,}\nPRODUCTO|={70,}\nFIN DEL LOTE|$)'
            productos_encontrados = re.findall(patron_producto, contenido, re.DOTALL)
            
            productos_a_mantener = []
            productos_eliminados = 0
            
            for bloque_completo, sku in productos_encontrados:
                sku_limpio = sku.strip()
                
                if sku_limpio not in skus_agotados:
                    productos_a_mantener.append(bloque_completo)
                else:
                    productos_eliminados += 1
            
            if productos_eliminados == 0:
                print(f"✅ {archivo.name}: Sin productos agotados")
                continue
            
            # Extraer encabezado
            match_encabezado = re.search(r'^(.*?)(?=─{70,}\nPRODUCTO)', contenido, re.DOTALL)
            encabezado = match_encabezado.group(1) if match_encabezado else ""
            
            # Actualizar estadísticas
            productos_originales = len(productos_encontrados)
            productos_finales = len(productos_a_mantener)
            
            encabezado = re.sub(r'Productos: \d+', f'Productos: {productos_finales}', encabezado)
            
            # Nota de limpieza
            nota_limpieza = f"""
╔════════════════════════════════════════════════════════════════╗
║              ARCHIVO LIMPIADO AUTOMÁTICAMENTE                  ║
╚════════════════════════════════════════════════════════════════╝

📊 RESUMEN:
   • Productos originales: {productos_originales}
   • Productos eliminados: {productos_eliminados}
   • Productos finales: {productos_finales}
   • Fecha: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
   • Método: {metodo.upper()}

"""
            
            # Extraer pie
            match_pie = re.search(r'(={70,}\nFIN DEL LOTE.*?)$', contenido, re.DOTALL)
            pie = match_pie.group(1) if match_pie else f"\n{'='*70}\nFIN DEL LOTE\n{'='*70}\n"
            
            # Reconstruir contenido
            contenido_limpio = encabezado + nota_limpieza
            for bloque in productos_a_mantener:
                contenido_limpio += bloque
            contenido_limpio += "\n" + pie
            
            # Guardar según opción
            if opcion == '1':
                with open(archivo, 'w', encoding='utf-8') as f:
                    f.write(contenido_limpio)
                print(f"✅ {archivo.name}: {productos_eliminados} eliminados (modificado)")
            
            elif opcion == '2':
                nombre_limpio = archivo.stem + '_limpio.txt'
                ruta_limpia = archivo.parent / nombre_limpio
                with open(ruta_limpia, 'w', encoding='utf-8') as f:
                    f.write(contenido_limpio)
                print(f"✅ {archivo.name}: {productos_eliminados} eliminados → {nombre_limpio}")
            
            elif opcion == '3':
                print(f"📊 {archivo.name}:")
                print(f"   Total: {productos_originales}")
                print(f"   Agotados: {productos_eliminados}")
                print(f"   Disponibles: {productos_finales}")
            
            archivos_procesados += 1
            productos_eliminados_total += productos_eliminados
            
        except Exception as e:
            errores += 1
            print(f"❌ Error en {archivo.name}: {e}")
    
    # Resumen final
    print()
    print("="*80)
    
    if opcion == '3':
        print("📊 ANÁLISIS COMPLETADO")
        print("="*80)
        print(f"📄 Archivos analizados: {archivos_procesados}")
        print(f"❌ Productos agotados: {productos_eliminados_total}")
    else:
        print("✅ LIMPIEZA COMPLETADA")
        print("="*80)
        print(f"📄 Archivos procesados: {archivos_procesados}")
        print(f"❌ Productos eliminados: {productos_eliminados_total}")
        print(f"⚠️ Errores: {errores}")
    
    print("="*80)
    
    return True


def limpiar_txt_antiguos(carpeta="productos_txt"):
    """
    🗑️ Limpia archivos TXT antiguos
    """
    print("\n" + "="*80)
    print("🗑️ LIMPIEZA DE ARCHIVOS TXT ANTIGUOS")
    print("="*80)
    print()
    
    carpeta_path = Path(carpeta)
    
    if not carpeta_path.exists():
        print(f"❌ La carpeta '{carpeta}' no existe")
        return False
    
    archivos_txt = list(carpeta_path.glob("*.txt"))
    
    if not archivos_txt:
        print(f"✅ No hay archivos TXT")
        return True
    
    print(f"📁 Carpeta: {carpeta_path.absolute()}")
    print(f"📄 Total archivos: {len(archivos_txt)}")
    print()
    
    # Agrupar por fecha
    from collections import defaultdict
    archivos_por_fecha = defaultdict(list)
    
    for archivo in archivos_txt:
        fecha_mod = datetime.fromtimestamp(archivo.stat().st_mtime)
        fecha_str = fecha_mod.strftime("%Y-%m-%d")
        archivos_por_fecha[fecha_str].append({
            'archivo': archivo,
            'fecha': fecha_mod,
            'tamano': archivo.stat().st_size
        })
    
    print("📊 ARCHIVOS POR FECHA:")
    print()
    
    total_tamano = 0
    for fecha, archivos in sorted(archivos_por_fecha.items(), reverse=True):
        tamano_grupo = sum(a['tamano'] for a in archivos)
        total_tamano += tamano_grupo
        print(f"📅 {fecha}: {len(archivos)} archivos ({tamano_grupo / 1024:.1f} KB)")
    
    print()
    print(f"💾 Espacio total: {total_tamano / (1024*1024):.2f} MB")
    print()
    
    # Menú de opciones
    print("="*80)
    print("OPCIONES:")
    print()
    print("  [1] 🗑️ Eliminar anteriores a 30 días")
    print("  [2] 🗑️ Eliminar anteriores a 7 días")
    print("  [3] 🔥 Mantener solo últimas 24 horas")
    print("  [4] ⚠️ ELIMINAR TODOS")
    print("  [0] ⬅️ Cancelar")
    print()
    print("="*80)
    
    opcion = input("\nSelecciona opción: ").strip()
    
    archivos_a_eliminar = []
    
    if opcion == '1':
        limite = datetime.now().timestamp() - (30 * 24 * 60 * 60)
        archivos_a_eliminar = [a for a in archivos_txt if a.stat().st_mtime < limite]
    
    elif opcion == '2':
        limite = datetime.now().timestamp() - (7 * 24 * 60 * 60)
        archivos_a_eliminar = [a for a in archivos_txt if a.stat().st_mtime < limite]
    
    elif opcion == '3':
        limite = datetime.now().timestamp() - (24 * 60 * 60)
        archivos_a_eliminar = [a for a in archivos_txt if a.stat().st_mtime < limite]
    
    elif opcion == '4':
        confirmacion = input("⚠️ Escribe 'SI ELIMINAR TODO': ").strip()
        if confirmacion == 'SI ELIMINAR TODO':
            archivos_a_eliminar = archivos_txt
        else:
            print("\n❌ Cancelado")
            return False
    
    elif opcion == '0':
        print("\n❌ Cancelado")
        return False
    
    else:
        print("\n❌ Opción inválida")
        return False
    
    if not archivos_a_eliminar:
        print("\n✅ No hay archivos para eliminar")
        return True
    
    espacio = sum(a.stat().st_size for a in archivos_a_eliminar)
    
    print()
    print("="*80)
    print("⚠️ CONFIRMACIÓN")
    print("="*80)
    print(f"📄 Archivos: {len(archivos_a_eliminar)}")
    print(f"💾 Espacio: {espacio / (1024*1024):.2f} MB")
    print()
    
    confirmacion = input("¿Eliminar? (escribe 'SI'): ").strip()
    
    if confirmacion.upper() != 'SI':
        print("\n❌ Cancelado")
        return False
    
    print("\n🗑️ Eliminando...")
    eliminados = 0
    errores = 0
    
    for archivo in archivos_a_eliminar:
        try:
            archivo.unlink()
            eliminados += 1
        except Exception as e:
            errores += 1
            print(f"  ⚠️ Error: {archivo.name}")
    
    print()
    print("="*80)
    print("✅ COMPLETADO")
    print("="*80)
    print(f"📄 Eliminados: {eliminados}")
    print(f"❌ Errores: {errores}")
    print(f"💾 Espacio liberado: {espacio / (1024*1024):.2f} MB")
    print("="*80)
    
    return True