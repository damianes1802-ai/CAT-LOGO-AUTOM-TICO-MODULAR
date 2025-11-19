#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
WHATSAPP_MANAGER.PY - Gestión de mensajes y links de WhatsApp
==============================================================
Configuración de estilos de mensajes y regeneración de links
"""

import json
import os
from urllib.parse import quote


def generar_mensaje_whatsapp(titulo, precio=None, sku=None, estilo='simple'):
    """Genera mensajes de WhatsApp con diferentes estilos"""
    titulo_limpio = titulo[:100] if len(titulo) > 100 else titulo
    
    if estilo == 'simple':
        mensaje = f"Hola! Me interesa: {titulo_limpio}"
    elif estilo == 'completo' and precio:
        precio_str = str(precio).replace(' ARS', '').replace(',', '').strip()
        mensaje = f"Hola! Me interesa: {titulo_limpio} (${precio_str})"
    elif estilo == 'formal':
        mensaje = f"Hola! Quisiera consultar por: {titulo_limpio}"
    elif estilo == 'emoji':
        mensaje = f"👋 Hola! Me interesa este producto: {titulo_limpio} 🛒"
    elif estilo == 'con_sku' and sku:
        mensaje = f"Hola! Consulto por {titulo_limpio} (Ref: {sku})"
    else:
        mensaje = f"Hola! Me interesa: {titulo_limpio}"
    
    return quote(mensaje)


def configurar_estilo_mensaje_whatsapp():
    """Configura el estilo de mensajes de WhatsApp"""
    print("="*70)
    print("💬 CONFIGURACIÓN DE MENSAJES DE WHATSAPP")
    print("="*70)
    print()
    
    config_file = "whatsapp_mensaje_config.json"
    estilo_actual = 'simple'
    
    if os.path.exists(config_file):
        try:
            with open(config_file, 'r') as f:
                config = json.load(f)
            estilo_actual = config.get('estilo', 'simple')
        except:
            pass
    
    print(f"Estilo actual: {estilo_actual}")
    print()
    
    # Ejemplos
    titulo_ejemplo = "Organizador de Cocina Multiuso"
    precio_ejemplo = "5000 ARS"
    sku_ejemplo = "ORG-KIT-001"
    
    print("📋 ESTILOS DISPONIBLES:")
    print()
    print("  [1] 🎯 Simple (Recomendado)")
    print(f"      Ejemplo: Hola! Me interesa: {titulo_ejemplo}")
    print()
    print("  [2] 💰 Completo (con precio)")
    print(f"      Ejemplo: Hola! Me interesa: {titulo_ejemplo} ($5000)")
    print()
    print("  [3] 🤵 Formal")
    print(f"      Ejemplo: Hola! Quisiera consultar por: {titulo_ejemplo}")
    print()
    print("  [4] 😊 Con emojis")
    print(f"      Ejemplo: 👋 Hola! Me interesa este producto: {titulo_ejemplo} 🛒")
    print()
    print("  [5] 🔢 Con referencia SKU")
    print(f"      Ejemplo: Hola! Consulto por {titulo_ejemplo} (Ref: {sku_ejemplo})")
    print()
    print("  [0] ⬅️  Mantener actual")
    print()
    print("="*70)
    
    while True:
        opcion = input("\nSelecciona estilo (0-5): ").strip()
        
        estilos = {
            '1': 'simple',
            '2': 'completo',
            '3': 'formal',
            '4': 'emoji',
            '5': 'con_sku',
            '0': estilo_actual
        }
        
        if opcion in estilos:
            nuevo_estilo = estilos[opcion]
            
            try:
                with open(config_file, 'w') as f:
                    json.dump({'estilo': nuevo_estilo}, f, indent=2)
                print(f"\n✅ Estilo configurado: {nuevo_estilo}")
                return nuevo_estilo
            except Exception as e:
                print(f"⚠️  Error guardando: {e}")
                return nuevo_estilo
        else:
            print("❌ Opción inválida")


def cargar_estilo_mensaje_configurado():
    """Carga el estilo de mensaje configurado"""
    config_file = "whatsapp_mensaje_config.json"
    
    if os.path.exists(config_file):
        try:
            with open(config_file, 'r') as f:
                config = json.load(f)
            return config.get('estilo', 'simple')
        except:
            pass
    
    return 'simple'


def regenerar_links_whatsapp_en_catalogo(whatsapp_numero):
    """Regenera todos los links de WhatsApp usando títulos de productos"""
    from sheets_manager import SheetsManager
    
    print("\n" + "="*70)
    print("🔄 REGENERACIÓN DE LINKS DE WHATSAPP")
    print("="*70)
    print()
    
    # Cargar estilo
    estilo = cargar_estilo_mensaje_configurado()
    print(f"💬 Estilo de mensaje: {estilo}")
    print(f"📱 WhatsApp: {whatsapp_numero}")
    print()
    
    # Leer catálogo
    manager = SheetsManager()
    df = manager.leer_catalogo_completo()
    
    if df.empty:
        print("❌ No hay productos en el catálogo")
        return False
    
    print(f"📦 Total productos: {len(df)}")
    print()
    
    # Identificar columnas
    col_url = None
    col_titulo = None
    col_precio = None
    col_sku = None
    
    for idx, col in enumerate(df.columns):
        col_lower = str(col).lower()
        if idx == 0 or ('url' in col_lower and 'imagen' not in col_lower):
            col_url = col
        elif idx == 1 or 'titulo' in col_lower:
            col_titulo = col
        elif idx == 2 or 'sku' in col_lower:
            col_sku = col
        elif idx == 4 or 'venta' in col_lower:
            col_precio = col
    
    if not all([col_url, col_titulo, col_sku]):
        print("❌ No se encontraron columnas necesarias")
        return False
    
    print(f"📋 Columnas: URL={col_url}, Título={col_titulo}, SKU={col_sku}")
    print()
    
    # Preview
    print("👁️  PREVIEW (primeros 3 productos):")
    print("-" * 70)
    
    for idx in range(min(3, len(df))):
        row = df.iloc[idx]
        titulo = row[col_titulo]
        sku = row[col_sku]
        precio = row[col_precio] if col_precio else None
        
        mensaje = generar_mensaje_whatsapp(
            titulo,
            precio if estilo == 'completo' else None,
            sku if estilo == 'con_sku' else None,
            estilo
        )
        
        nuevo_link = f"https://wa.me/{whatsapp_numero}?text={mensaje}"
        print(f"\n{idx+1}. {titulo[:50]}...")
        print(f"   Link: {nuevo_link[:80]}...")
    
    print()
    print("="*70)
    respuesta = input("\n¿Regenerar TODOS los links? (escribe 'SI'): ").strip()
    
    if respuesta.upper() != 'SI':
        print("❌ Operación cancelada")
        return False
    
    # Regenerar
    print("\n🔄 Generando nuevos links...")
    
    links_actualizados = 0
    
    for idx, row in df.iterrows():
        try:
            titulo = row[col_titulo]
            sku = row[col_sku]
            precio = row[col_precio] if col_precio else None
            
            mensaje = generar_mensaje_whatsapp(
                titulo,
                precio if estilo == 'completo' else None,
                sku if estilo == 'con_sku' else None,
                estilo
            )
            
            nuevo_link = f"https://wa.me/{whatsapp_numero}?text={mensaje}"
            df.at[idx, col_url] = nuevo_link
            links_actualizados += 1
            
        except Exception as e:
            pass
        
        if (idx + 1) % 100 == 0:
            print(f"   Procesados: {idx + 1}/{len(df)}", end='\r')
    
    print(f"   Procesados: {len(df)}/{len(df)}")
    print()
    print(f"✅ Links actualizados: {links_actualizados}")
    print()
    
    # Guardar
    print("💾 Guardando catálogo actualizado...")
    
    if manager.guardar_catalogo(df, crear_backup=True):
        print("✅ Catálogo guardado exitosamente")
        return True
    else:
        print("❌ Error guardando catálogo")
        return False


def validar_numero_whatsapp(numero):
    """Valida formato de número de WhatsApp"""
    numero_limpio = ''.join(c for c in str(numero) if c.isdigit())
    
    if len(numero_limpio) < 10 or len(numero_limpio) > 15:
        return False, "El número debe tener entre 10 y 15 dígitos"
    
    if len(numero_limpio) == 13 and not numero_limpio.startswith('549'):
        return False, "Número argentino debe empezar con 549"
    
    if len(numero_limpio) == 10:
        numero_limpio = '54' + numero_limpio
    
    if len(numero_limpio) == 11 and numero_limpio.startswith('9'):
        numero_limpio = '54' + numero_limpio
    
    return True, numero_limpio