"""Configuración única, inyectada desde la raíz por el lanzador."""
import os
from pathlib import Path
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[3]
load_dotenv(ROOT / '.env', override=False)
SERVICIOS = ('catalogo','identidad','compras','inventarios','ventas','reportes')
PUERTOS = {'catalogo':8001,'identidad':8002,'compras':8003,'inventarios':8004,'ventas':8005,'reportes':8006}

def url_servicio(nombre: str) -> str:
    return os.getenv(f'URL_{nombre.upper()}', f'http://127.0.0.1:{PUERTOS[nombre]}').rstrip('/')

def clave_servicio(nombre: str) -> str:
    return os.getenv(f'CLAVE_{nombre.upper()}', '').strip()

def demo_habilitado() -> bool:
    return os.getenv('MODO_DEMO', '0') == '1' and os.getenv('ENTORNO','local') == 'local'
