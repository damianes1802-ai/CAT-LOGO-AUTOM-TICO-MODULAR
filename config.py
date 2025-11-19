#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
DROPPERS AUTO SYNC v4.1 - Configuración MEJORADA
=================================================
Configuración centralizada con soporte para variables de entorno
"""

import os
import json
from datetime import datetime
from dotenv import load_dotenv

# Cargar variables de entorno desde .env si existe
load_dotenv()

# ==================== CREDENCIALES ====================

# Droppers (prioriza variables de entorno)
DROPPERS_EMAIL = os.getenv('DROPPERS_EMAIL', "des1802@gmail.com")
DROPPERS_PASSWORD = os.getenv('DROPPERS_PASSWORD', "$4ga3eg2cPk8b8$")

# Facebook Catalog (prioriza variables de entorno)
CATALOG_ID = os.getenv('FB_CATALOG_ID', "1868174707109721")
ACCESS_TOKEN = os.getenv('FB_ACCESS_TOKEN', "EAAY3Tqv3ZAGUBPu1odBnNlNRf8lYFiXHMzLRvdszN0ByhedN2fscOr2nmPnXCiSubQzZAXvmbzt7rJckFZArHZBFZBJI51iizM8eT77GrV4IQmSlIw9Ck4Cxz05aCBg87syhD0pTm58ZAc4SMS0wABnjdNEBZC6sJMuJjR9ZCF9UTan8ZCabh3wdvQ2grpO8KkCj5LZApEwaz2FwU6y2Xn43A3FfZBMyzcn7VFZCivAGCfYXFh6MZCAZDZD")

# Cloudinary (prioriza variables de entorno)
CLOUDINARY_CONFIG = {
    "cloud_name": os.getenv('CLOUDINARY_CLOUD_NAME', "dsq9mx90r"),
    "api_key": os.getenv('CLOUDINARY_API_KEY', "524948972184785"),
    "api_secret": os.getenv('CLOUDINARY_API_SECRET', "logP3jFPzXmKcDwX71Wc7HyqSB4")
}

# Google Sheets
GOOGLE_CREDENTIALS = {
    "type": "service_account",
    "project_id": "droppers-sync",
    "private_key_id": "94db8e8db8eb1a3548fa5eef33e61f40cbc49a9b",
    "private_key": "-----BEGIN PRIVATE KEY-----\nMIIEvQIBADANBgkqhkiG9w0BAQEFAASCBKcwggSjAgEAAoIBAQC7dWGdL9IrfiNm\n+B33i2rhggsBNMTPWuJ6lpRRuugqchBBZ/3vW7VfHr1dBv5nTOQkCvdEH2U55a8W\nRBH8henxSWkNdzV5fdFVHN3wEGHUnrkf2J0Vcarjuf8tpb3wMTJAfVABiO+TeLVT\na/vsH0runPqNDOV64EFl4f4toXnqcbK6m9Pj22l8Bf8CufXzDvRpQBW8l0Q4ktXF\nzq5A86GIKcS3g2xSB3jsuSBUQj67lJBKiUHmAiry8MFBKPCbuC15IM+DAqO3plJJ\nE2WW0Si7Vz+kJXxEgb/kwdfA6brpcRweV/nEQlbz6aeNkXwsTbDLFA9zJ4FdK1EJ\n+vLweDH7AgMBAAECggEAKKAgvosNlkVo8LjW7b32NNcVAXbpLDL7ICwgCrJh/Ejq\nAvLBkq0iWnH0AgQxADwmuTTzL31KV8jSMBYie8Kd15/cN4HdQe4lfreZ1ZwHR6f6\nYM92A561tVKq3b6ssjBHPriprRt7KE+hpGmjmCGUALBekFD6Lq4JHkZi6oqzPD52\nfzjs2byjdjmc9BjSRO27E2q4ZpSgenkYwYZy+MlFvZ8wFy8tisx/Cew0ccGCa3Ig\n6Fghh8898M7laJoeND0wOMbv5azOQTQ1NIjgcN7Wc+mJkjqEhtNGdo0PE/1jwQMb\nGkpaYLby1tWKhPqfvRKAoRYZOYy2HqYXKbA7LddWQQKBgQDuPgiU3Gn5gkuCWsXR\nErZAwNqNXW+68CwZyJmJL/MCElNkg8v3kD8z8cKroH24+u8W0jfLo1zWkjxjR3m5\nVHM8l0TVXFiVDKpfS9Phi2llfw0iqUHgKJyDpZVHegx5TtduQpzzwOkyUHz06ylL\nHwceAvKqUlV+a5BghET0VEIA4QKBgQDJblQNLgZCzxTbnRbMXPwliHYL2p7ttnc4\n9XQTr8rrN/YIINccnkYL3yDzYM1nwsNss0HWS5JtMkbY390zFx6BNDWwtXDLkCM3\nhcNdS/asBk6FPLZkHn6ZdDE9E1L++odKzqw2pD7s+6o+nsgReoj2ZExlQr5MfqRe\noxn/AWQiWwKBgQDo6b6sAdydMNOvahzw7FE/dwtznwBnivwibOolo7n4sX/TycHz\nkpMnrlh6P9oJqVFrRzODI3/Uyny9Nph7JmPOvbhuuuxjM1Gw/snzO79bmd12oHCl\nvC5fydbqXRiq0/hrdDZLW7LgHK49J1Zkeb4Uih9BgmLQyEoLAeUD1Qf+IQKBgBgT\nOLaOjq8DgzGwd94bKwPtaHaIPcCZs2w6YhJMS4uLl7tm+W7xN9wJYi3UnxhMvgDK\n+A5939VvUepv70dA9yNoMxaYyQ97fcoQEcaf4q6y3kWsePxEbMs4iP4Mxjm1heAa\nDZlGTkMS3Uk4vx7fr2kLmdnsfUQ1Sr4I7n19FBPLAoGAZxvxs7Ee1uXiB5O5Qitq\nPbbrg1QWzvKoNZDJU1ljMEi4F9ki47AfJwVvrR04tML2Fu2p6DPJ/Tt90xsRHabU\nIStcuwiZHY/EQ9bl+r9M3D4Fhxt3t48BvZWzLgEvhvEoNipgz/oCf6vnCY/xjYuo\nFhqVwmf2YTrFhpL+Q89/EpI=\n-----END PRIVATE KEY-----\n",
    "client_email": "droppers-sync-sa@droppers-sync.iam.gserviceaccount.com",
    "client_id": "116189895317386007330",
    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
    "token_uri": "https://oauth2.googleapis.com/token",
    "auth_provider_x509_cert_url": "https://www.googleapis.com/oauth2/v1/certs",
    "client_x509_cert_url": "https://www.googleapis.com/robot/v1/metadata/x509/droppers-sync-sa%40droppers-sync.iam.gserviceaccount.com",
    "universe_domain": "googleapis.com"
}

# IDs de Google Sheets (prioriza variables de entorno)
SPREADSHEET_ID_CATALOGO = os.getenv('SHEETS_CATALOGO_ID', "1jBU75jVfSNKRoLoYoLbMmcT9lCC3RfMFZ1wBIyOEayo")
SPREADSHEET_ID_FACEBOOK = os.getenv('SHEETS_FACEBOOK_ID', "1K6DE1LlBP-DiSRYlWg790MJUmvPtRjfzcbmHMYMhcAs")
HOJA_CONSOLIDADA = "CONSOLIDADO"
HOJA_FACEBOOK = "Hoja 1"

# ==================== CONFIGURACIÓN DE NEGOCIO ====================

TU_DOMINIO = os.getenv('DOMINIO', "")
TU_WHATSAPP = os.getenv('WHATSAPP', "5491134567890")

# ==================== CATEGORÍAS DROPPERS ====================

CATEGORIAS_DROPPERS = {
    "Home y Deco": "https://droppers.com.ar/productos/home-y-deco.html",
    "Bazar y Cocina": "https://droppers.com.ar/productos/bazar-y-cocina.html",
    "Bano y Limpieza": "https://droppers.com.ar/productos/ba-o-y-limpieza.html",
    "Electronica": "https://droppers.com.ar/productos/electronica.html",
    "Nuevos Ingresos": "https://droppers.com.ar/productos/nuevos-ingresos.html",
    "Accesorios de Mascotas": "https://droppers.com.ar/productos/accesorios-de-mascotas.html",
    "Estetica y Belleza": "https://droppers.com.ar/productos/estetica-y-belleza.html",
    "Fitness": "https://droppers.com.ar/productos/fitness.html",
    "Verano": "https://droppers.com.ar/productos/verano.html",
    "Articulos Infantiles": "https://droppers.com.ar/productos/articulos-infantiles.html",
    "Adultos": "https://droppers.com.ar/productos/adultos.html"
}

# ==================== PARÁMETROS DE RENDIMIENTO ====================

# Facebook API
MAX_BATCH_SIZE = 200
MAX_RETRIES = 3
RETRY_DELAY = 2

# Scraping
SLEEP_BETWEEN_PRODUCTS = 0.5  # Reducido de 1 a 0.5
SLEEP_BETWEEN_CATEGORIES = 20  # Reducido de 30 a 20
MAX_PRODUCTOS_POR_CATEGORIA = 1000

# Imágenes
MAX_IMAGE_SIZE_MB = 32
IMAGE_TIMEOUT = 30
MAX_IMAGES_PER_PRODUCT = 10
PARALLEL_IMAGE_WORKERS = 5  # NUEVO: Procesamiento paralelo

# ==================== ARCHIVOS DEL SISTEMA ====================

CONFIG_FILE = "config.json"
CACHE_FILE = "url_cache_persistent.json"
CHECKPOINT_FILE = "sync_checkpoint.json"
SESSION_FILE = "droppers_session.pkl"  # NUEVO: Caché de sesión
LOG_FILE = f'auto_sync_{datetime.now().strftime("%Y%m%d_%H%M%S")}.log'

# ==================== ESTADÍSTICAS GLOBALES ====================

ESTADISTICAS = {
    'productos_nuevos': 0,
    'productos_actualizados': 0,
    'productos_agotados': 0,
    'productos_sin_cambios': 0,
    'imagenes_cache': 0,
    'imagenes_nuevas': 0,
    'imagenes_fallidas': 0,
    'skus_scrapeados': 0,
    'skus_omitidos': 0,
    'precios_actualizados': 0  # NUEVO
}

# ==================== FUNCIONES DE CONFIGURACIÓN ====================

def load_config():
    """Carga configuración desde archivo JSON"""
    global ACCESS_TOKEN, CATALOG_ID, DROPPERS_EMAIL, DROPPERS_PASSWORD
    global TU_DOMINIO, TU_WHATSAPP, SPREADSHEET_ID_CATALOGO, SPREADSHEET_ID_FACEBOOK
    global CLOUDINARY_CONFIG
    
    if os.path.exists(CONFIG_FILE):
        try:
            with open(CONFIG_FILE, 'r', encoding='utf-8') as f:
                config = json.load(f)
                
                # Facebook
                if 'access_token' in config:
                    ACCESS_TOKEN = config['access_token']
                if 'catalog_id' in config:
                    CATALOG_ID = config['catalog_id']
                
                # Droppers
                if 'droppers_email' in config:
                    DROPPERS_EMAIL = config['droppers_email']
                if 'droppers_password' in config:
                    DROPPERS_PASSWORD = config['droppers_password']
                
                # Negocio
                if 'dominio' in config:
                    TU_DOMINIO = config['dominio']
                if 'whatsapp' in config:
                    TU_WHATSAPP = config['whatsapp']
                
                # Google Sheets
                if 'spreadsheet_catalogo' in config:
                    SPREADSHEET_ID_CATALOGO = config['spreadsheet_catalogo']
                if 'spreadsheet_facebook' in config:
                    SPREADSHEET_ID_FACEBOOK = config['spreadsheet_facebook']
                
                # Cloudinary
                if 'cloudinary' in config:
                    CLOUDINARY_CONFIG.update(config['cloudinary'])
                
                return config
        except Exception as e:
            print(f"Error cargando config: {e}")
    
    return {}

def get_config_dict():
    """Obtiene configuración actual como diccionario"""
    return {
        'access_token': ACCESS_TOKEN,
        'catalog_id': CATALOG_ID,
        'droppers_email': DROPPERS_EMAIL,
        'droppers_password': DROPPERS_PASSWORD,
        'dominio': TU_DOMINIO,
        'whatsapp': TU_WHATSAPP,
        'spreadsheet_catalogo': SPREADSHEET_ID_CATALOGO,
        'spreadsheet_facebook': SPREADSHEET_ID_FACEBOOK,
        'cloudinary': CLOUDINARY_CONFIG.copy(),
        'updated_at': datetime.now().isoformat()
    }

def save_config_data(config=None):
    """Guarda configuración en archivo JSON"""
    try:
        if config is None:
            config = get_config_dict()
        
        with open(CONFIG_FILE, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)
        return True
    except Exception as e:
        print(f"Error guardando config: {e}")
        return False

def actualizar_access_token(nuevo_token):
    """Actualiza el access token de Facebook"""
    global ACCESS_TOKEN
    ACCESS_TOKEN = nuevo_token
    return save_config_data()

def actualizar_catalog_id(nuevo_id):
    """Actualiza el catalog ID de Facebook"""
    global CATALOG_ID
    CATALOG_ID = nuevo_id
    return save_config_data()

def actualizar_droppers_credentials(email, password):
    """Actualiza credenciales de Droppers"""
    global DROPPERS_EMAIL, DROPPERS_PASSWORD
    DROPPERS_EMAIL = email
    DROPPERS_PASSWORD = password
    return save_config_data()

def actualizar_cloudinary_config(cloud_name, api_key, api_secret):
    """Actualiza configuración de Cloudinary"""
    global CLOUDINARY_CONFIG
    CLOUDINARY_CONFIG['cloud_name'] = cloud_name
    CLOUDINARY_CONFIG['api_key'] = api_key
    CLOUDINARY_CONFIG['api_secret'] = api_secret
    return save_config_data()

def actualizar_sheets_ids(catalogo_id, facebook_id):
    """Actualiza IDs de Google Sheets"""
    global SPREADSHEET_ID_CATALOGO, SPREADSHEET_ID_FACEBOOK
    SPREADSHEET_ID_CATALOGO = catalogo_id
    SPREADSHEET_ID_FACEBOOK = facebook_id
    return save_config_data()

def actualizar_datos_negocio(dominio, whatsapp):
    """Actualiza datos de negocio"""
    global TU_DOMINIO, TU_WHATSAPP
    TU_DOMINIO = dominio
    TU_WHATSAPP = whatsapp
    return save_config_data()

def reset_estadisticas():
    """Resetea las estadísticas globales"""
    global ESTADISTICAS
    ESTADISTICAS = {
        'productos_nuevos': 0,
        'productos_actualizados': 0,
        'productos_agotados': 0,
        'productos_sin_cambios': 0,
        'imagenes_cache': 0,
        'imagenes_nuevas': 0,
        'imagenes_fallidas': 0,
        'skus_scrapeados': 0,
        'skus_omitidos': 0,
        'precios_actualizados': 0
    }

def get_estadisticas():
    """Retorna copia de las estadísticas actuales"""
    return ESTADISTICAS.copy()

# ==================== VALIDACIÓN ====================

def validar_configuracion():
    """Valida que la configuración esté completa"""
    errores = []
    
    if not DROPPERS_EMAIL or not DROPPERS_PASSWORD:
        errores.append("Credenciales de Droppers incompletas")
    
    if not ACCESS_TOKEN or len(ACCESS_TOKEN) < 50:
        errores.append("Access Token de Facebook inválido")
    
    if not CATALOG_ID:
        errores.append("Catalog ID no configurado")
    
    if not CLOUDINARY_CONFIG.get('cloud_name'):
        errores.append("Configuración de Cloudinary incompleta")
    
    if not SPREADSHEET_ID_CATALOGO or not SPREADSHEET_ID_FACEBOOK:
        errores.append("IDs de Google Sheets incompletos")
    
    return len(errores) == 0, errores

# Cargar configuración al importar
load_config()
