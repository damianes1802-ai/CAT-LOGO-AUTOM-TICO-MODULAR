#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
FACEBOOK_VALIDATOR.PY - Validación y gestión de tokens
=======================================================
Verificación y actualización de tokens de Facebook
"""

import requests
import json
import os
from datetime import datetime


def verificar_token_facebook(token):
    """Verifica si un token de Facebook es válido"""
    try:
        url = "https://graph.facebook.com/v21.0/me"
        params = {"access_token": token}
        response = requests.get(url, params=params, timeout=10)
        
        if response.status_code == 200:
            print("   ✅ Token VÁLIDO")
            
            # Información del token
            debug_url = "https://graph.facebook.com/v21.0/debug_token"
            debug_params = {
                "input_token": token,
                "access_token": token
            }
            debug_response = requests.get(debug_url, params=debug_params, timeout=10)
            
            if debug_response.status_code == 200:
                data = debug_response.json().get('data', {})
                expires_at = data.get('expires_at', 0)
                
                if expires_at > 0:
                    expiry_date = datetime.fromtimestamp(expires_at)
                    print(f"   📅 Expira: {expiry_date.strftime('%Y-%m-%d %H:%M:%S')}")
                else:
                    print("   ♾️  Token de larga duración")
                
                app_id = data.get('app_id', 'N/D')
                print(f"   🔑 App ID: {app_id}")
            
            return True
        else:
            error_data = response.json()
            print("   ❌ Token INVÁLIDO")
            print(f"   Error: {error_data.get('error', {}).get('message', 'Desconocido')}")
            return False
            
    except Exception as e:
        print(f"   ❌ Error verificando token: {e}")
        return False


def actualizar_token_facebook(nuevo_token):
    """Actualiza el Access Token en todos los archivos"""
    print("="*70)
    print("🔑 ACTUALIZACIÓN DE ACCESS TOKEN")
    print("="*70)
    print()
    
    if len(nuevo_token) < 50:
        print("❌ Token inválido (muy corto)")
        return False
    
    print("🔍 Verificando token...")
    if not verificar_token_facebook(nuevo_token):
        print("\n⚠️  El token no parece válido")
        respuesta = input("¿Continuar de todas formas? (s/n): ").strip().lower()
        if respuesta != 's':
            print("❌ Operación cancelada")
            return False
    
    # Actualizar config.json
    print("\n💾 Actualizando archivos...")
    config_file = "config.json"
    
    config_data = {}
    if os.path.exists(config_file):
        try:
            with open(config_file, 'r') as f:
                config_data = json.load(f)
        except:
            pass
    
    config_data['access_token'] = nuevo_token
    config_data['updated_at'] = datetime.now().isoformat()
    
    try:
        with open(config_file, 'w') as f:
            json.dump(config_data, f, indent=2, ensure_ascii=False)
        print("   ✅ config.json actualizado")
    except Exception as e:
        print(f"   ❌ Error: {e}")
        return False
    
    # Actualizar .env
    env_file = ".env"
    if os.path.exists(env_file):
        try:
            with open(env_file, 'r') as f:
                lines = f.readlines()
            
            updated = False
            for i, line in enumerate(lines):
                if line.startswith('FB_ACCESS_TOKEN='):
                    lines[i] = f'FB_ACCESS_TOKEN={nuevo_token}\n'
                    updated = True
                    break
            
            if not updated:
                lines.append(f'\nFB_ACCESS_TOKEN={nuevo_token}\n')
            
            with open(env_file, 'w') as f:
                f.writelines(lines)
            
            print("   ✅ .env actualizado")
        except Exception as e:
            print(f"   ⚠️  Error actualizando .env: {e}")
    else:
        try:
            with open(env_file, 'w') as f:
                f.write(f'FB_ACCESS_TOKEN={nuevo_token}\n')
            print("   ✅ .env creado")
        except:
            pass
    
    print()
    print("="*70)
    print("✅ ACTUALIZACIÓN COMPLETADA")
    print("="*70)
    print()
    print("📋 SIGUIENTES PASOS:")
    print("   1. Reinicia el script principal")
    print("   2. Prueba la sincronización")
    print()
    
    return True