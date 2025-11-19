#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
UTILS_MANAGER.PY - Utilidades Consolidadas MODULARIZADAS v4.3
==============================================================
Importa y expone todas las utilidades desde módulos especializados
"""

# ==================== IMPORTACIONES DE MÓDULOS ====================

# Limpieza de TXT
from txt_cleaner import (
    limpiar_txt_antiguos,
    limpiar_agotados_de_txt,
    extraer_skus_de_reporte_cambios,
    extraer_skus_agotados_desde_sheets
)

# Generación de reportes
from report_manager import (
    generar_reporte_cambios,
    generar_reporte_cambios_mejorado
)

# Gestión de precios
from price_manager import (
    configurar_margen_ganancia,
    cargar_margen_configurado,
    validar_estructura_sheets
)

# Gestión de WhatsApp
from whatsapp_manager import (
    generar_mensaje_whatsapp,
    configurar_estilo_mensaje_whatsapp,
    cargar_estilo_mensaje_configurado,
    regenerar_links_whatsapp_en_catalogo,
    validar_numero_whatsapp
)

# Limpieza de imágenes
from image_cleaner import (
    limpiar_imagenes_duplicadas,
    calcular_hash_imagen
)

# Generación de TXT
from txt_generator import (
    generar_archivos_txt_productos
)

# Validación de Facebook
from facebook_validator import (
    verificar_token_facebook,
    actualizar_token_facebook
)


# ==================== EXPORTACIONES ====================

__all__ = [
    # TXT Cleaner
    'limpiar_txt_antiguos',
    'limpiar_agotados_de_txt',
    'extraer_skus_de_reporte_cambios',
    'extraer_skus_agotados_desde_sheets',
    
    # Report Manager
    'generar_reporte_cambios',
    'generar_reporte_cambios_mejorado',
    
    # Price Manager
    'configurar_margen_ganancia',
    'cargar_margen_configurado',
    'validar_estructura_sheets',
    
    # WhatsApp Manager
    'generar_mensaje_whatsapp',
    'configurar_estilo_mensaje_whatsapp',
    'cargar_estilo_mensaje_configurado',
    'regenerar_links_whatsapp_en_catalogo',
    'validar_numero_whatsapp',
    
    # Image Cleaner
    'limpiar_imagenes_duplicadas',
    'calcular_hash_imagen',
    
    # TXT Generator
    'generar_archivos_txt_productos',
    
    # Facebook Validator
    'verificar_token_facebook',
    'actualizar_token_facebook',
]


# ==================== INFORMACIÓN DEL MÓDULO ====================

def info_modulos():
    """Muestra información sobre los módulos disponibles"""
    print("="*70)
    print("📦 UTILIDADES DISPONIBLES - DROPPERS AUTO SYNC v4.3")
    print("="*70)
    print()
    
    modulos = {
        "txt_cleaner.py": [
            "limpiar_txt_antiguos()",
            "limpiar_agotados_de_txt()",
            "extraer_skus_de_reporte_cambios()",
            "extraer_skus_agotados_desde_sheets()"
        ],
        "report_manager.py": [
            "generar_reporte_cambios()",
            "generar_reporte_cambios_mejorado()"
        ],
        "price_manager.py": [
            "configurar_margen_ganancia()",
            "cargar_margen_configurado()",
            "validar_estructura_sheets()"
        ],
        "whatsapp_manager.py": [
            "generar_mensaje_whatsapp()",
            "configurar_estilo_mensaje_whatsapp()",
            "cargar_estilo_mensaje_configurado()",
            "regenerar_links_whatsapp_en_catalogo()",
            "validar_numero_whatsapp()"
        ],
        "image_cleaner.py": [
            "limpiar_imagenes_duplicadas()",
            "calcular_hash_imagen()"
        ],
        "txt_generator.py": [
            "generar_archivos_txt_productos()"
        ],
        "facebook_validator.py": [
            "verificar_token_facebook()",
            "actualizar_token_facebook()"
        ]
    }
    
    for modulo, funciones in modulos.items():
        print(f"📄 {modulo}")
        for func in funciones:
            print(f"   • {func}")
        print()
    
    print("="*70)


if __name__ == "__main__":
    info_modulos()