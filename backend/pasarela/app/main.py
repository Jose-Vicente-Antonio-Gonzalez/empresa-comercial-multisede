"""Pasarela HTTP: identidad, autorización, seis API internas y React compilado."""
from __future__ import annotations
import asyncio
import base64
import binascii
import hashlib
import logging
import os
import secrets
import time
from collections import defaultdict
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Request, Response, Depends
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from app.autenticacion import buscar_usuario, crear_sesion, leer_sesion, verificar_hash, conectar_identidad
from app.configuracion import ROOT, SERVICIOS, demo_habilitado
from app.comunicacion import llamar, salud_servicio
from app.permisos import menu, puede_leer, puede_escribir, sede_restringida, exigir_sede, NOMBRES, matriz_roles, es_administrador_global, puede_administrar
from app.recorrido import ESCENAS, RUTAS
from app import usuarios as administracion

@asynccontextmanager
async def ciclo_de_vida(app):
    comprobar_usuarios_publicos()
    yield

app=FastAPI(title='Empresa Comercial | API de acceso central',version='2.0.0',docs_url='/api/docs',openapi_url='/api/openapi.json',lifespan=ciclo_de_vida)
intentos: dict[str,list[float]] = defaultdict(list)
logger=logging.getLogger(__name__)

class Credenciales(BaseModel):
    usuario:str=Field(min_length=3,max_length=60)
    clave:str=Field(min_length=6,max_length=128)

@app.middleware('http')
async def seguridad_basica(request:Request,call_next):
    resp=await call_next(request)
    resp.headers.update({'X-Content-Type-Options':'nosniff','X-Frame-Options':'DENY',
      'Referrer-Policy':'same-origin','Permissions-Policy':'geolocation=(), microphone=(), camera=()'})
    if request.url.path.startswith('/api/'):
        resp.headers['Cache-Control']='no-store'
    return resp

def comprobar_usuarios_publicos():
    """El modo publico de acceso unico falla si queda alguna cuenta con la clave demo.

    Esto se comprueba al iniciar el proceso, antes de que Render lo marque como listo.
    """
    if os.getenv('ENTORNO','local') != 'publico' or os.getenv('PORTAL_ACCESO_DIRECTO','0') != '1':
        return
    with conectar_identidad() as conn:
        with conn.cursor() as cur:
            cur.execute('''SELECT u.nombre_usuario,u.password_hash
                       FROM identidad.usuarios u
                       JOIN identidad.empleados e ON e.id_empleado=u.id_empleado
                       WHERE u.estado='activo' AND e.estado='activo' ''')
            cuentas=cur.fetchall()
    if not cuentas:
        raise RuntimeError('Acceso unico no disponible: Identidad no tiene cuentas activas.')
    demo=[u['nombre_usuario'] for u in cuentas if verificar_hash('Demo2026!',u['password_hash'])]
    if demo:
        raise RuntimeError('Acceso unico BLOQUEADO: aun hay '+str(len(demo))+
                           ' cuentas activas con la clave demostrativa. Rota las credenciales antes de publicar.')

@app.middleware('http')
async def proteger_vista_previa(request:Request,call_next):
    """Acceso adicional en cloud; obligatorio si se publican cuentas de DEMO."""
    if os.getenv('ENTORNO','local')!='publico' or request.url.path=='/salud':
        return await call_next(request)
    if os.getenv('PORTAL_ACCESO_DIRECTO','0') == '1':
        return await call_next(request)
    clave=os.getenv('PORTAL_PREVIEW_PASSWORD','')
    if not clave:
        return Response('Falta PORTAL_PREVIEW_PASSWORD para proteger la vista remota.',status_code=503)
    auth=request.headers.get('Authorization','')
    try:
        if not auth.startswith('Basic '):raise ValueError('Sin Basic')
        user,pwd=base64.b64decode(auth[6:],validate=True).decode('utf-8').split(':',1)
        permitido=secrets.compare_digest(user,'preview') and secrets.compare_digest(pwd,clave)
    except (UnicodeDecodeError,ValueError,binascii.Error):
        permitido=False
    if not permitido:
        return Response('Acceso de vista previa requerido.',status_code=401,
            headers={'WWW-Authenticate':'Basic realm="Empresa Comercial - Vista previa", charset="UTF-8"'})
    return await call_next(request)


@app.get('/salud',tags=['Estado'])
def salud():return {'estado':'ok','servicio':'pasarela','microservicios':6}

@app.get('/api/configuracion-publica',tags=['Estado'])
def configuracion_publica():
    return {'demo':demo_habilitado(),'version':'2.0'}

@app.post('/api/sesion/iniciar',tags=['Sesión'])
def iniciar(datos:Credenciales,request:Request,response:Response):
    origen=request.client.host if request.client else 'sin-ip'
    ahora=time.monotonic()
    intentos[origen]=[x for x in intentos[origen] if ahora-x < 60]
    if len(intentos[origen])>=12:raise HTTPException(429,'Demasiados intentos. Intenta más tarde.')
    intentos[origen].append(ahora)
    try:u=buscar_usuario(username=datos.usuario.strip())
    except Exception:
        logger.exception('Identidad no está disponible')
        raise HTTPException(503,'Identidad no está disponible; revisa la conexión a Neon.')
    if not u or u['estado']!='activo' or u['estado_empleado']!='activo' or not verificar_hash(datos.clave,u['password_hash']):
        raise HTTPException(401,'Usuario o contraseña incorrectos.')
    intentos.pop(origen,None)
    csrf=secrets.token_urlsafe(24)
    response.set_cookie('empresa_sesion',crear_sesion({'uid':int(u['id_usuario']),'csrf':csrf,
                       'pwf':hashlib.sha256(u['password_hash'].encode()).hexdigest()[:20]}),
          httponly=True,secure=os.getenv('ENTORNO','local')=='publico',samesite='lax',max_age=28800,path='/')
    return {'autenticado':True,'usuario':u['nombre_usuario']}

def usuario_actual(request:Request)->dict:
    sesion=leer_sesion(request.cookies.get('empresa_sesion'))
    if not sesion or not isinstance(sesion.get('uid'),int):raise HTTPException(401,'Inicia sesión para continuar.')
    try:u=buscar_usuario(user_id=sesion['uid'])
    except Exception:raise HTTPException(503,'No se puede validar la sesión en Identidad.')
    if not u or u['estado']!='activo' or u['estado_empleado']!='activo':
        raise HTTPException(401,'La cuenta ya no está activa.')
    # Un cambio de contrasena invalida sesiones anteriores sin esperar a que caduquen.
    pwf=hashlib.sha256(u['password_hash'].encode()).hexdigest()[:20]
    if not secrets.compare_digest(str(sesion.get('pwf','')),pwf):
        raise HTTPException(401,'La contrasena fue actualizada. Inicia sesion nuevamente.')
    u['csrf']=sesion.get('csrf')
    return u

def validar_csrf(request:Request,user:dict):
    if not secrets.compare_digest(request.headers.get('X-CSRF-Token',''),str(user.get('csrf') or '')):
        raise HTTPException(403,'Token de formulario inválido. Recarga la sesión.')

@app.get('/api/sesion/actual',tags=['Sesión'])
def perfil(u:dict=Depends(usuario_actual)):
    return {'usuario':u['nombre_usuario'],'nombre':u['nombre_completo'],'rol':u['rol'],
      'rol_visible':('Administrador de sede' if str(u['nombre_usuario']).startswith('admin_sede_') else NOMBRES.get(u['rol'],u['rol'])),
      'sede':u['id_sede'],'sede_limitada':sede_restringida(u),'id_empleado':u['id_empleado'],
      'es_admin_global':es_administrador_global(u),'solo_lectura':u['rol']=='administrador_lector','csrf':u['csrf'],'menu':menu(u),'modo_demo':demo_habilitado()}

@app.post('/api/sesion/cerrar',tags=['Sesión'])
def cerrar(request:Request,response:Response,u:dict=Depends(usuario_actual)):
    validar_csrf(request,u)
    response.delete_cookie('empresa_sesion',path='/')
    return {'cerrada':True}

@app.get('/api/roles',tags=['Usuarios'])
def roles(u:dict=Depends(usuario_actual)):return matriz_roles()

@app.get('/api/datos/{servicio}/{recurso}',tags=['Consulta'])
async def datos(servicio:str,recurso:str,request:Request,u:dict=Depends(usuario_actual)):
    if not puede_leer(u,servicio,recurso):raise HTTPException(403,'Tu perfil no tiene permiso para esta consulta.')
    params={k:v for k,v in request.query_params.items() if k in {'limite','pagina','busqueda','id_sede','id_producto'}}
    try:params['limite']=str(min(max(int(params.get('limite','50')),1),100))
    except ValueError:params['limite']='50'
    sede=sede_restringida(u)
    if sede is not None:
        if servicio=='ventas':params['vendedor_sede']=str(sede)
        if servicio in {'inventarios','identidad'}:params['id_sede']=str(sede)
    ruta=('/api/reportes/vista/'+recurso if servicio=='reportes' else f'/api/{servicio}/{recurso}')
    salida=await llamar(servicio,ruta,params=params)
    if sede is not None and isinstance(salida,list):
        # Solo la consulta pública de catálogo no se limita por producto.
        if servicio=='catalogo' and recurso in {'sedes','almacenes'}:
            salida=[x for x in salida if x.get('id_sede')==sede]
        if servicio in {'inventarios','ventas'}:
            salida=[x for x in salida if x.get('id_sede')==sede]
    return salida

@app.get('/api/detalle/{servicio}/{recurso}/{identificador}',tags=['Consulta'])
async def detalle_registro(servicio:str,recurso:str,identificador:int,request:Request,u:dict=Depends(usuario_actual)):
    """Detalle de registros permitidos; no acepta rutas arbitrarias del cliente."""
    rutas={('ventas','pedidos'):lambda i,s:f'/api/ventas/pedidos/{s}/{i}/detalle',
           ('compras','ordenes'):lambda i,s:f'/api/compras/ordenes/{i}/detalle',
           ('compras','recepciones'):lambda i,s:f'/api/compras/recepciones/{i}/detalle',
           ('inventarios','transferencias'):lambda i,s:f'/api/inventarios/transferencias/{i}/detalle'}
    if (servicio,recurso) not in rutas or not puede_leer(u,servicio,recurso):
        raise HTTPException(403,'No hay detalle autorizado para este recurso.')
    if identificador<=0:raise HTTPException(422,'Identificador inválido.')
    sede=sede_restringida(u)
    if (servicio,recurso)==('inventarios','transferencias') and sede is not None:
        raise HTTPException(403,'El detalle de transferencias no está disponible para perfiles restringidos por sede.')
    try:sede_ped=int(request.query_params.get('id_sede','0'))
    except ValueError:raise HTTPException(422,'Sede inválida.')
    if servicio=='ventas':
        if sede_ped<=0:raise HTTPException(422,'Indica la sede del pedido.')
        if sede is not None and sede_ped!=sede:raise HTTPException(403,'No puedes consultar pedidos de otra sede.')
    params={'vendedor_sede':str(sede)} if sede is not None and servicio=='ventas' else None
    return await llamar(servicio,rutas[(servicio,recurso)](identificador,sede_ped),params=params)


@app.get('/api/asistentes/ventas/pedidos-con-saldo',tags=['Asistentes'])
async def asistente_pedidos_con_saldo(u:dict=Depends(usuario_actual)):
    """Ofrece pedidos seleccionables sin permitir que el navegador elija otra sede."""
    if not puede_leer(u,'ventas','pedidos') or not puede_escribir(u,'ventas','pagos'):
        raise HTTPException(403,'Tu perfil no puede registrar pagos.')
    params={'limite':'100'}
    sede=sede_restringida(u)
    if sede is not None:params['vendedor_sede']=str(sede)
    return await llamar('ventas','/api/ventas/pedidos-con-saldo',params=params)


@app.post('/api/operaciones/{servicio}/{recurso}',tags=['Registro'])
async def registrar(servicio:str,recurso:str,request:Request,u:dict=Depends(usuario_actual)):
    if not puede_escribir(u,servicio,recurso):raise HTTPException(403,'Tu perfil no puede registrar esa operación.')
    validar_csrf(request,u)
    try:body=await request.json()
    except Exception:raise HTTPException(422,'El cuerpo debe ser JSON.')
    if not isinstance(body,dict):raise HTTPException(422,'El cuerpo debe ser un objeto.')
    exigir_sede(u,servicio,body)
    sede=sede_restringida(u)
    if sede is not None and servicio=='ventas':
        body['vendedor_sede']=sede
        if recurso=='pedidos':body['id_empleado']=u['id_empleado']
    if servicio=='compras' and u['rol']=='compras' and recurso=='ordenes':
        body['id_empleado']=u['id_empleado']
    if servicio=='identidad' and recurso=='auditoria':
        if u['rol']!='auditor' and not es_administrador_global(u):raise HTTPException(403,'Auditoría: perfil no autorizado.')
        body['id_usuario']=u['id_usuario']
    return await llamar(servicio,f'/api/{servicio}/{recurso}',metodo='POST',datos=body,
                       auditor=(servicio=='identidad' and recurso=='auditoria'))

@app.get('/api/sistema/estado',tags=['Estado'])
async def estado_sistema(u:dict=Depends(usuario_actual)):
    return {'servicios':await asyncio.gather(*(salud_servicio(s) for s in SERVICIOS)),'neon':'remoto'}

@app.get('/api/recorrido',tags=['Ayuda'])
def recorrido(u:dict=Depends(usuario_actual)):
    # El caso transversal expone responsabilidades de varios departamentos:
    # solo el administrador principal puede verlo. Cada perfil ve su guia.
    admin=es_administrador_global(u)
    rol='administrador_sede' if u['rol']=='administrador' and not admin else u['rol']
    rutas=RUTAS if admin else [r for r in RUTAS if r['perfil']==rol]
    return {'titulo':'Aprender haciendo','pasos':ESCENAS if admin else [], 'rutas':rutas,
      'simulacion':'Escenarios de aprendizaje sin escrituras ni desconexion de Neon.'}

@app.get('/api/demo',tags=['Ayuda'])
def demo_publico(u:dict=Depends(usuario_actual)):
    return {'habilitado':demo_habilitado(),'clave_compartida':False}

@app.get('/api/asistentes/compras/ordenes/{id_orden_compra}/pendientes',tags=['Asistentes'])
async def asistente_recepcion(id_orden_compra:int,u:dict=Depends(usuario_actual)):
    if not puede_escribir(u,'compras','recepciones'):
        raise HTTPException(403,'Tu perfil no tiene permiso para recepciones.')
    if id_orden_compra<=0:raise HTTPException(422,'Orden inválida.')
    return await llamar('compras',f'/api/compras/ordenes/{id_orden_compra}/pendientes')


class AltaSedePreparacion(BaseModel):
    nombre:str=Field(min_length=3,max_length=80)
    ciudad:str=Field(min_length=2,max_length=70)
    direccion:str=Field(min_length=4,max_length=150)
    tipo_sede:str=Field(default='venta',pattern='^(venta|distribucion)$')
    almacen:str=Field(min_length=3,max_length=80)


@app.post('/api/administracion/sedes/preparar',tags=['Administración'])
async def preparar_sede(datos:AltaSedePreparacion,request:Request,u:dict=Depends(usuario_actual)):
    """Alta preliminar SIN particionar otros servicios; nunca activa una sede incompleta."""
    if not puede_administrar(u):
        raise HTTPException(403,'Solo un administrador con escritura puede preparar sedes nuevas.')
    validar_csrf(request,u)
    sede=await llamar('catalogo','/api/catalogo/sedes',metodo='POST',datos={
        'nombre':datos.nombre.strip(),'ciudad':datos.ciudad.strip(),
        'direccion':datos.direccion.strip(),'tipo_sede':datos.tipo_sede,'estado':'inactiva'})
    try:
        almacen=await llamar('catalogo','/api/catalogo/almacenes',metodo='POST',datos={
            'id_sede':sede['id_sede'],'nombre':datos.almacen.strip(),
            'tipo_almacen':'distribucion' if datos.tipo_sede=='distribucion' else 'venta',
            'estado':'inactivo'})
    except HTTPException as exc:
        # No hay una transacción distribuida: informar claramente el estado parcial.
        raise HTTPException(409,detail={
            'mensaje':'La sede quedó INACTIVA en Catálogo, pero no se creó el almacén.',
            'id_sede':sede['id_sede'], 'accion':'Revisa el almacén desde Catálogo antes de reintentar.',
            'causa':str(exc.detail)}) from exc
    return {'sede':sede,'almacen':almacen,'estado':'preparacion',
            'aviso':'Sede y almacén INACTIVOS. No pueden operar en Inventarios ni Ventas '
                    'hasta crear particiones, vistas y permisos para la sede nueva.'}


@app.get('/api/administracion/sedes/{id_sede}/preflight',tags=['Administración'])
async def validar_sede_preliminar(id_sede:int,u:dict=Depends(usuario_actual)):
    '''Diagnostico de alta sin cambios ni declaraciones falsas de apertura.'''
    if not es_administrador_global(u):
        raise HTTPException(403,'Solo administración general puede revisar aperturas.')
    if id_sede<=0:raise HTTPException(422,'Sede inválida.')
    sedes=await llamar('catalogo','/api/catalogo/sedes')
    sede=next((s for s in sedes if s.get('id_sede')==id_sede),None)
    if not sede:raise HTTPException(404,'Sede no encontrada en Catálogo.')
    almacenes=await llamar('catalogo','/api/catalogo/almacenes',params={'id_sede':str(id_sede)})
    es_preliminar=sede.get('estado')=='inactiva'
    controles=[
      {'nombre':'Sede registrada','estado':'preparado' if es_preliminar else 'revisar',
       'detalle':f'Catálogo: sede #{id_sede}, estado {sede.get("estado")}. Se espera inactiva durante la preparación.'},
      {'nombre':'Almacén inicial','estado':'preparado' if almacenes and all(a.get('estado')=='inactivo' for a in almacenes) else 'revisar',
       'detalle':f'{len(almacenes)} almacén(es) asociado(s). Se espera al menos uno, inactivo.'},
      {'nombre':'Inventarios: particiones y stock','estado':'pendiente',
       'detalle':'No se generan particiones ni existencias en una sede nueva desde este asistente.'},
      {'nombre':'Ventas: particiones, vistas y permisos','estado':'pendiente',
       'detalle':'El esquema actual requiere ampliar las particiones y vistas de las sedes 1–4.'},
      {'nombre':'Reportes y pruebas integrales','estado':'pendiente',
       'detalle':'Se necesita actualizar reportes y probar con cuentas de la nueva sede antes de activar.'},
    ]
    return {'id_sede':id_sede,'operativa':False,'controles':controles,
            'aviso':'Diagnóstico de planificación; no autoriza la apertura de la sede.'}


@app.get('/api/administracion/usuarios',tags=['Administración'])
def lista_usuarios(u:dict=Depends(usuario_actual)):
    return administracion.lista_cuentas(u)

@app.post('/api/administracion/usuarios',tags=['Administración'])
def crear_usuario(datos:administracion.CuentaNueva,request:Request,u:dict=Depends(usuario_actual)):
    validar_csrf(request,u)
    return administracion.registrar_cuenta(u,datos)

@app.patch('/api/administracion/usuarios/{id_usuario}/estado',tags=['Administración'])
def estado_usuario(id_usuario:int,datos:administracion.CambiarEstado,request:Request,u:dict=Depends(usuario_actual)):
    validar_csrf(request,u)
    return administracion.modificar_estado(u,id_usuario,datos)

@app.patch('/api/administracion/usuarios/{id_usuario}/rol',tags=['Administración'])
def rol_usuario(id_usuario:int,datos:administracion.CambiarRol,request:Request,u:dict=Depends(usuario_actual)):
    validar_csrf(request,u)
    return administracion.modificar_rol(u,id_usuario,datos)

@app.patch('/api/administracion/usuarios/{id_usuario}/clave',tags=['Administración'])
def clave_usuario(id_usuario:int,datos:administracion.CambiarClave,request:Request,u:dict=Depends(usuario_actual)):
    validar_csrf(request,u)
    return administracion.modificar_clave(u,id_usuario,datos)

# La interfaz compilada se entrega desde el mismo origen: sesiones sin CORS.
FRONTEND = ROOT/'frontend'/'dist'
if (FRONTEND/'assets').is_dir():
    app.mount('/assets', StaticFiles(directory=FRONTEND/'assets'), name='recursos_frontend')

@app.get('/',include_in_schema=False)
def portada():
    page=FRONTEND/'index.html'
    if not page.exists():return {'instalacion':'Compila frontend con npm run build en frontend/','api':'/api/docs'}
    return FileResponse(page,headers={'Cache-Control':'no-cache'})

@app.get('/{recurso:path}',include_in_schema=False)
def aplicacion(recurso:str):
    if recurso.startswith(('api/','salud','assets/')):raise HTTPException(404,'Ruta no encontrada.')
    page=FRONTEND/'index.html'
    if not page.exists():raise HTTPException(503,'Frontend no compilado.')
    return FileResponse(page,headers={'Cache-Control':'no-cache'})
