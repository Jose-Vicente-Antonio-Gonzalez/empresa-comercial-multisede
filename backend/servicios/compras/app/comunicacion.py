"""Valida proveedores, productos y empleados consultando otras API por HTTP."""
import json, os
from urllib.request import Request,urlopen
from urllib.error import HTTPError, URLError
from fastapi import HTTPException


def tiempo_espera():
    try:
        return min(120.0, max(5.0, float(os.getenv('SERVICIO_HTTP_TIMEOUT', '8'))))
    except ValueError:
        return 8.0


def obtener_json(base, ruta, clave):
    url=base.rstrip('/')+ruta
    if not clave:
        raise HTTPException(503,'Falta la clave de la API del otro microservicio.')
    try:
        with urlopen(Request(url, headers={'X-API-Key':clave}),timeout=tiempo_espera()) as respuesta:
            return json.loads(respuesta.read().decode('utf8'))
    except HTTPError as exc:
        if exc.code==404:raise HTTPException(422,'ID externo inexistente según el microservicio de origen.') from exc
        raise HTTPException(503,'El microservicio externo respondió con error o clave inválida.') from exc
    except (URLError,TimeoutError,ValueError) as exc:
        raise HTTPException(503,'No se pudo comunicar con otro microservicio. Enciende todas las API antes de registrar.') from exc


def validar_referencias(id_proveedor,id_empleado,productos):
    cat=os.getenv('CATALOGO_API_URL','http://127.0.0.1:8001')
    ide=os.getenv('IDENTIDAD_API_URL','http://127.0.0.1:8002')
    cat_clave=os.getenv('CATALOGO_API_KEY') or os.getenv('API_ACCESS_KEY')
    ide_clave=os.getenv('IDENTIDAD_API_KEY') or os.getenv('API_ACCESS_KEY')
    proveedores=obtener_json(cat,'/api/catalogo/proveedores',cat_clave)
    if not any(int(x['id_proveedor'])==id_proveedor for x in proveedores):
        raise HTTPException(422,'Proveedor no encontrado en Catálogo.')
    empleado=obtener_json(ide,f'/api/identidad/empleados/{id_empleado}',ide_clave)
    if empleado.get('estado')!='activo':
        raise HTTPException(422,'El empleado debe estar activo en Identidad.')
    for id_producto in productos:
        producto=obtener_json(cat,f'/api/catalogo/productos/{id_producto}',cat_clave)
        if producto.get('estado')!='activo':
            raise HTTPException(422,f'El producto {id_producto} no está activo en Catálogo.')
