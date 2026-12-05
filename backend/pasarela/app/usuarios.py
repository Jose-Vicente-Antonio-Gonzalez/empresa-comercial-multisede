"""Administración web de usuarios sobre la BD Identidad; no crea roles PostgreSQL."""
from __future__ import annotations
import os
from typing import Literal
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from app.autenticacion import crear_hash, conectar_identidad
from app.permisos import es_administrador_global, puede_administrar

router=APIRouter(prefix='/api/administracion',tags=['Administración de usuarios'])

class CuentaNueva(BaseModel):
    nombre_usuario:str=Field(min_length=3,max_length=60,pattern=r'^[a-zA-Z0-9_]+$')
    clave:str=Field(min_length=6,max_length=128)
    rol:Literal['administrador','administrador_lector','gerencia','compras','inventario','vendedor','auditor']
    id_sede:int=Field(ge=1,le=4)
    id_empleado:int|None=Field(default=None,gt=0)
    nombre_completo:str|None=Field(default=None,max_length=120)
    num_documento:str|None=Field(default=None,max_length=30)
    cargo:str|None=Field(default=None,max_length=70)
    correo:str|None=None

class CambiarEstado(BaseModel):
    estado:Literal['activo','inactivo']

class CambiarRol(BaseModel):
    rol:Literal['administrador','administrador_lector','gerencia','compras','inventario','vendedor','auditor']

class CambiarClave(BaseModel):
    clave:str=Field(min_length=6,max_length=128)


def _clave_admisible(clave:str)->None:
    if os.getenv('ENTORNO','local')=='publico':
        if len(clave)<14 or clave=='Demo2026!':
            raise HTTPException(422,'En el sitio publicado, usa una contraseña de 14 caracteres o más, distinta de la clave demo.')

# La dependencia es inyectada en main para evitar dependencias circulares.
usuario_actual=None
exigir_csrf=None

def configurar_dependencias(obtener_usuario,validar_csrf):
    global usuario_actual,exigir_csrf
    usuario_actual=obtener_usuario
    exigir_csrf=validar_csrf

def _admin(u):
    if not puede_administrar(u):raise HTTPException(403,'El acceso de solo lectura no permite gestionar cuentas.')

def lista_cuentas(u):
    if not es_administrador_global(u):raise HTTPException(403,'Tu perfil no puede consultar las cuentas.')
    with conectar_identidad() as c:
        with c.cursor() as q:
            q.execute('''SELECT u.id_usuario,u.id_empleado,u.nombre_usuario,u.rol,u.estado,
                         e.nombre_completo,e.id_sede,e.cargo,e.correo
                         FROM identidad.usuarios u JOIN identidad.empleados e USING(id_empleado)
                         ORDER BY u.id_usuario''')
            return q.fetchall()

def registrar_cuenta(u,datos:CuentaNueva):
    _admin(u)
    _clave_admisible(datos.clave)
    if datos.rol!='administrador' and datos.nombre_usuario.startswith('admin_sede_'):
        raise HTTPException(422,'El usuario admin_sede_N debe tener perfil administrador.')
    if datos.nombre_usuario.startswith('admin_sede_') and datos.nombre_usuario != f'admin_sede_{datos.id_sede}':
        raise HTTPException(422,'El administrador de sede debe coincidir con su sede.')
    if datos.id_empleado is None and (not datos.nombre_completo or not datos.num_documento or not datos.cargo):
        raise HTTPException(422,'Indica nombre, documento y cargo para crear al empleado.')
    try:
        with conectar_identidad() as c:
            with c.cursor() as q:
                if datos.id_empleado is None:
                    q.execute('''INSERT INTO identidad.empleados(id_sede,num_documento,nombre_completo,cargo,correo,estado)
                                 VALUES (%s,%s,%s,%s,%s,'activo') RETURNING id_empleado''',
                              (datos.id_sede,datos.num_documento,datos.nombre_completo,datos.cargo,(datos.correo.strip() or None) if datos.correo else None))
                    id_empleado=q.fetchone()['id_empleado']
                else:
                    q.execute('SELECT id_empleado,id_sede,estado FROM identidad.empleados WHERE id_empleado=%s',
                              (datos.id_empleado,))
                    e=q.fetchone()
                    if not e or e['estado']!='activo' or e['id_sede']!=datos.id_sede:
                        raise HTTPException(422,'El empleado no existe, está inactivo o pertenece a otra sede.')
                    id_empleado=datos.id_empleado
                q.execute('''INSERT INTO identidad.usuarios(id_empleado,nombre_usuario,password_hash,rol,estado)
                             VALUES (%s,%s,%s,%s,'activo')
                             RETURNING id_usuario,nombre_usuario,rol,estado''',
                          (id_empleado,datos.nombre_usuario,crear_hash(datos.clave),datos.rol))
                return q.fetchone()
    except HTTPException:raise
    except Exception as exc:
        if getattr(exc,'sqlstate',None)=='23505':raise HTTPException(409,'Documento, usuario o empleado ya registrado.') from exc
        raise

def modificar_estado(u,uid,datos):
    _admin(u)
    if uid==u['id_usuario'] and datos.estado!='activo':raise HTTPException(409,'No puedes desactivar tu propia sesión.')
    with conectar_identidad() as c:
        with c.cursor() as q:
            q.execute('UPDATE identidad.usuarios SET estado=%s WHERE id_usuario=%s RETURNING id_usuario,nombre_usuario,rol,estado',(datos.estado,uid))
            x=q.fetchone()
            if not x:raise HTTPException(404,'Cuenta no encontrada.')
            return x

def modificar_rol(u,uid,datos):
    _admin(u)
    if uid==u['id_usuario'] and datos.rol!='administrador':raise HTTPException(409,'No puedes retirar tu propio rol de administración.')
    with conectar_identidad() as c:
        with c.cursor() as q:
            q.execute('SELECT nombre_usuario FROM identidad.usuarios WHERE id_usuario=%s',(uid,));x=q.fetchone()
            if not x:raise HTTPException(404,'Cuenta no encontrada.')
            if x['nombre_usuario'].startswith('admin_sede_') and datos.rol!='administrador':
                raise HTTPException(422,'Las cuentas admin_sede_N requieren rol administrador.')
            q.execute('UPDATE identidad.usuarios SET rol=%s WHERE id_usuario=%s RETURNING id_usuario,nombre_usuario,rol,estado',(datos.rol,uid))
            return q.fetchone()

def modificar_clave(u,uid,datos):
    _admin(u)
    _clave_admisible(datos.clave)
    with conectar_identidad() as c:
        with c.cursor() as q:
            q.execute('UPDATE identidad.usuarios SET password_hash=%s WHERE id_usuario=%s RETURNING id_usuario',
                      (crear_hash(datos.clave),uid))
            if not q.fetchone():raise HTTPException(404,'Cuenta no encontrada.')
    return {'actualizado':True}
