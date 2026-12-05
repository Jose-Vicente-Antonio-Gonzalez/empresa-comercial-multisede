"""Cliente HTTP de los seis microservicios; no expone API keys al navegador."""
import logging
import httpx
from fastapi import HTTPException
from app.configuracion import url_servicio,clave_servicio
logger=logging.getLogger(__name__)

async def llamar(servicio:str,ruta:str,metodo:str='GET',params=None,datos=None,auditor=False):
 clave=clave_servicio(servicio)
 if not clave:raise HTTPException(503,f'Falta configurar CLAVE_{servicio.upper()}.')
 headers={'X-API-Key':clave}
 if auditor:
  from os import getenv
  headers['X-Auditor-Key']=getenv('CLAVE_AUDITOR','')
 try:
  async with httpx.AsyncClient(timeout=28,follow_redirects=False) as client:
   res=await client.request(metodo,url_servicio(servicio)+ruta,params=params,json=datos,headers=headers)
  try: body=res.json()
  except ValueError:raise HTTPException(502,f'{servicio} devolvió un contenido inesperado.')
  if res.status_code>=400:
   raise HTTPException(res.status_code, body.get('detail','Error del servicio') if isinstance(body,dict) else 'Error del servicio')
  return body
 except httpx.RequestError:
  logger.warning('Servicio no disponible: %s',servicio)
  raise HTTPException(503,f'El servicio {servicio} no está disponible; los demás módulos siguen operando.')

async def salud_servicio(servicio:str):
 try:
  async with httpx.AsyncClient(timeout=3) as client:
   r=await client.get(url_servicio(servicio)+'/salud')
  return {'servicio':servicio,'estado':'activo' if r.status_code==200 else 'error'}
 except httpx.RequestError:return {'servicio':servicio,'estado':'sin_conexion'}
