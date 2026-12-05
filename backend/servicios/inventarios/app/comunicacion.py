"""Comprueba referencias de inventario a través de la API de Catálogo."""
import json, os
from urllib.request import Request,urlopen
from urllib.error import HTTPError, URLError
from fastapi import HTTPException


def tiempo_espera():
    try:
        return min(120.0, max(5.0, float(os.getenv('SERVICIO_HTTP_TIMEOUT', '8'))))
    except ValueError:
        return 8.0


def obtener_json(ruta):
    base=os.getenv('CATALOGO_API_URL','http://127.0.0.1:8001').rstrip('/')
    clave=os.getenv('CATALOGO_API_KEY') or os.getenv('API_ACCESS_KEY')
    if not clave:raise HTTPException(503,'Falta la clave de acceso de Catálogo.')
    try:
        with urlopen(Request(base+ruta,headers={'X-API-Key':clave}),timeout=tiempo_espera()) as r:
            return json.loads(r.read().decode('utf8'))
    except HTTPError as exc:
        if exc.code==404:raise HTTPException(422,'Ese producto no existe en Catálogo.') from exc
        raise HTTPException(503,'Catálogo rechazó la consulta; revisa la clave de API.') from exc
    except (URLError,TimeoutError,ValueError) as exc:
        raise HTTPException(503,'No pude consultar Catálogo. Asegúrate de tener el puerto 8001 encendido.') from exc


def validar_referencias(id_sede,id_producto):
    sede=obtener_json('/api/catalogo/sedes')
    if not any(s['id_sede']==id_sede and s['estado']=='activa' for s in sede):
        raise HTTPException(422,'La sede no existe o no está activa en Catálogo.')
    producto=obtener_json(f'/api/catalogo/productos/{id_producto}')
    if producto.get('estado')!='activo':
        raise HTTPException(422,'El producto existe, pero no está activo en Catálogo.')
