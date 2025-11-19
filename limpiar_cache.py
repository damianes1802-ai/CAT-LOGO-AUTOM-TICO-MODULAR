#!/usr/bin/env python3
import os

archivos_cache = [
    'sync_checkpoint.json',
    'skus_cache.json',
    'droppers_session.pkl',
    'url_cache_persistent.json'
]

print("🧹 Limpiando archivos de caché...\n")

for archivo in archivos_cache:
    if os.path.exists(archivo):
        os.remove(archivo)
        print(f"✅ Eliminado: {archivo}")
    else:
        print(f"⚠️  No existe: {archivo}")

print("\n✅ Limpieza completada")
print("Ahora ejecuta: python main.py")