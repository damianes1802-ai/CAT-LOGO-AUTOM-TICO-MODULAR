#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
REPORT_MANAGER.PY - Generación de reportes optimizados
======================================================
Genera reportes en JSON para fácil procesamiento + TXT para lectura humana
"""

import json
from datetime import datetime
from pathlib import Path


def generar_reporte_cambios_mejorado(skus_nuevos, skus_agotados, skus_actualizar, 
                                    precios_actualizados=None, df_actual=None):
    """
    Genera reporte en DOBLE FORMATO:
    - JSON: Para procesamiento automático
    - TXT: Para lectura humana
    """
    from sheets_manager import SheetsManager
    
    carpeta_cambios = Path("CAMBIOS")
    carpeta_cambios.mkdir(exist_ok=True)
    
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    
    # ========== DETECTAR REINGRESADOS ==========
    skus_reingresados = set()
    skus_realmente_nuevos = set()
    
    manager = SheetsManager()
    df_sheets = manager.leer_catalogo_completo()
    
    if not df_sheets.empty:
        col_availability = None
        col_sku = None
        
        for col in df_sheets.columns:
            if 'availability' in str(col).lower():
                col_availability = col
            if 'sku' in str(col).lower() or col == df_sheets.columns[2]:
                col_sku = col
        
        if col_availability and col_sku:
            skus_agotados_sheets = set()
            for _, row in df_sheets.iterrows():
                sku = row[col_sku]
                availability = str(row.get(col_availability, 'in stock')).lower().strip()
                if availability == 'out of stock':
                    skus_agotados_sheets.add(sku)
            
            skus_reingresados = skus_nuevos & skus_agotados_sheets
            skus_realmente_nuevos = skus_nuevos - skus_agotados_sheets
    else:
        skus_realmente_nuevos = skus_nuevos
    
    # ========== RECOPILAR INFORMACIÓN COMPLETA ==========
    def obtener_info_producto(sku, buscar_en_sheets=False):
        """Extrae información completa del producto"""
        info = {
            'sku': sku,
            'titulo': 'N/D',
            'precio_costo': 'N/D',
            'precio_venta': 'N/D',
            'url': 'N/D',
            'categoria': 'N/D'
        }
        
        # Buscar en df_actual (productos scrapeados)
        if df_actual is not None and not df_actual.empty:
            try:
                if 'sku' in df_actual.columns:
                    producto = df_actual[df_actual['sku'] == sku]
                else:
                    producto = df_actual[df_actual.iloc[:, 2] == sku]
                
                if not producto.empty:
                    row = producto.iloc[0]
                    info['titulo'] = row.iloc[1] if len(row) > 1 else 'N/D'
                    info['precio_costo'] = str(row.iloc[3]) if len(row) > 3 else 'N/D'
                    info['precio_venta'] = str(row.iloc[4]) if len(row) > 4 else 'N/D'
                    info['url'] = row.iloc[0] if len(row) > 0 else 'N/D'
                    info['categoria'] = row.iloc[7] if len(row) > 7 else 'N/D'
                    return info
            except:
                pass
        
        # Buscar en Sheets
        if buscar_en_sheets and not df_sheets.empty:
            try:
                col_sku = None
                for idx, col in enumerate(df_sheets.columns):
                    if 'sku' in str(col).lower() or idx == 2:
                        col_sku = col
                        break
                
                if col_sku:
                    producto = df_sheets[df_sheets[col_sku] == sku]
                    if not producto.empty:
                        row = producto.iloc[0]
                        info['titulo'] = row.iloc[1] if len(row) > 1 else 'N/D'
                        info['precio_costo'] = str(row.iloc[3]) if len(row) > 3 else 'N/D'
                        info['precio_venta'] = str(row.iloc[4]) if len(row) > 4 else 'N/D'
                        info['url'] = row.iloc[0] if len(row) > 0 else 'N/D'
                        info['categoria'] = row.iloc[7] if len(row) > 7 else 'N/D'
            except:
                pass
        
        return info
    
    # ========== CONSTRUIR DATOS JSON ==========
    datos_json = {
        'metadata': {
            'fecha_generacion': datetime.now().isoformat(),
            'timestamp': timestamp,
            'version': '4.3'
        },
        'resumen': {
            'nuevos_reales': len(skus_realmente_nuevos),
            'reingresados': len(skus_reingresados),
            'agotados': len(skus_agotados),
            'actualizados': len(skus_actualizar),
            'precios_modificados': len(precios_actualizados) if precios_actualizados else 0
        },
        'productos': {
            'nuevos_reales': [],
            'reingresados': [],
            'agotados': [],
            'actualizados': []
        }
    }
    
    # Nuevos reales
    for sku in sorted(skus_realmente_nuevos):
        datos_json['productos']['nuevos_reales'].append(
            obtener_info_producto(sku, buscar_en_sheets=False)
        )
    
    # Reingresados
    for sku in sorted(skus_reingresados):
        info = obtener_info_producto(sku, buscar_en_sheets=True)
        info['estado_cambio'] = 'AGOTADO → DISPONIBLE'
        datos_json['productos']['reingresados'].append(info)
    
    # Agotados (CRÍTICO PARA LIMPIEZA)
    for sku in sorted(skus_agotados):
        info = obtener_info_producto(sku, buscar_en_sheets=True)
        info['accion_requerida'] = 'ELIMINAR_DE_CATALOGO'
        datos_json['productos']['agotados'].append(info)
    
    # Actualizados
    for sku in sorted(skus_actualizar):
        info = obtener_info_producto(sku, buscar_en_sheets=True)
        if precios_actualizados and sku in precios_actualizados:
            info['precio_nuevo'] = str(precios_actualizados[sku])
        datos_json['productos']['actualizados'].append(info)
    
    # ========== GUARDAR JSON ==========
    archivo_json = carpeta_cambios / f"cambios_{timestamp}.json"
    try:
        with open(archivo_json, 'w', encoding='utf-8') as f:
            json.dump(datos_json, f, indent=2, ensure_ascii=False)
        print(f"✅ JSON generado: {archivo_json.name}")
    except Exception as e:
        print(f"❌ Error guardando JSON: {e}")
        return False
    
    # ========== GENERAR TXT LEGIBLE ==========
    archivo_txt = carpeta_cambios / f"cambios_{timestamp}.txt"
    
    contenido_txt = f"""
{'='*80}
REPORTE DE CAMBIOS EN CATÁLOGO
{'='*80}
Fecha: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}
Archivo JSON: cambios_{timestamp}.json

RESUMEN:
  🆕 Nuevos reales: {len(skus_realmente_nuevos)}
  🔄 Reingresados: {len(skus_reingresados)}
  ❌ Agotados: {len(skus_agotados)}
  📝 Actualizados: {len(skus_actualizar)}

{'='*80}

"""
    
    # Sección de agotados (SIMPLIFICADA)
    if skus_agotados:
        contenido_txt += f"❌ PRODUCTOS AGOTADOS ({len(skus_agotados)}):\n\n"
        for sku in sorted(skus_agotados):
            info = obtener_info_producto(sku, buscar_en_sheets=True)
            contenido_txt += f"SKU: {sku}\n"
            contenido_txt += f"  Título: {info['titulo']}\n"
            contenido_txt += f"  Acción: ELIMINAR DE CATÁLOGOS\n\n"
    
    # Nuevos y reingresados
    if skus_realmente_nuevos:
        contenido_txt += f"\n🆕 PRODUCTOS NUEVOS ({len(skus_realmente_nuevos)}):\n\n"
        for sku in sorted(skus_realmente_nuevos):
            info = obtener_info_producto(sku)
            contenido_txt += f"SKU: {sku} - {info['titulo']}\n"
    
    if skus_reingresados:
        contenido_txt += f"\n🔄 PRODUCTOS REINGRESADOS ({len(skus_reingresados)}):\n\n"
        for sku in sorted(skus_reingresados):
            info = obtener_info_producto(sku, buscar_en_sheets=True)
            contenido_txt += f"SKU: {sku} - {info['titulo']}\n"
    
    contenido_txt += "\n" + "="*80 + "\n"
    
    try:
        with open(archivo_txt, 'w', encoding='utf-8') as f:
            f.write(contenido_txt)
        print(f"✅ TXT generado: {archivo_txt.name}")
    except Exception as e:
        print(f"⚠️ Error guardando TXT: {e}")
    
    print(f"\n📊 Estadísticas:")
    print(f"   🆕 Nuevos reales: {len(skus_realmente_nuevos)}")
    print(f"   🔄 Reingresados: {len(skus_reingresados)}")
    print(f"   ❌ Agotados: {len(skus_agotados)}")
    print(f"   📝 Actualizados: {len(skus_actualizar)}")
    
    return True


def generar_reporte_cambios(skus_nuevos, skus_agotados, skus_actualizar, 
                           precios_actualizados=None, df_productos=None):
    """Wrapper para compatibilidad"""
    return generar_reporte_cambios_mejorado(
        skus_nuevos, skus_agotados, skus_actualizar, 
        precios_actualizados, df_productos
    )