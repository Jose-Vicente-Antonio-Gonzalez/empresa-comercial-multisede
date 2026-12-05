"""Identidad y Accesos: dueño de empleados, usuarios y auditoría.

GET de empleados y perfiles NO incluye password_hash: la tabla usuarios
es un modelo académico, no un sistema de login de empleados operativo.
"""
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, status
from fastapi.responses import FileResponse

from app.db import get_auditor_connection, get_connection
from app.modelos import (
    EmpleadoNuevo,
    EstadoEmpleadoActualizacion,
    EstadoUsuarioActualizacion,
    EventoAuditoriaNuevo,
    UsuarioNuevo,
)
from app.seguridad import verificar_api_key, verificar_auditor_key

app = FastAPI(
    title='Empresa Comercial | Identidad y Accesos',
    description='Servicio de identidad: empleados, usuarios y auditoría. El acceso web se gestiona desde la Pasarela central.',
    version='0.5.0',
)


@app.get('/', tags=['Introducción'], summary='Ver el propósito del microservicio')
def inicio():
    return {'servicio': 'identidad', 'panel': '/panel', 'conexion_neon': '/salud/bd', 'documentacion': '/docs'}


@app.get('/panel', include_in_schema=False)
def panel():
    """La interfaz de uso diario está centralizada en React."""
    from fastapi.responses import RedirectResponse
    import os
    return RedirectResponse(os.getenv('PORTAL_PUBLIC_URL','http://127.0.0.1:8010'))


@app.get('/salud', tags=['Estado'], summary='Comprobar que la API está encendida')
def salud():
    return {'estado': 'ok', 'servicio': 'identidad'}


@app.get('/salud/bd', tags=['Estado'], summary='Comprobar conexión con bd_identidad')
def salud_bd(conexion: Any = Depends(get_connection)):
    with conexion.cursor() as cur:
        cur.execute('SELECT current_database() AS base')
        base = cur.fetchone()['base']
        if base != 'bd_identidad':
            raise HTTPException(503, 'La URL está apuntando a otra base de datos.')
        cur.execute('SELECT COUNT(*) AS empleados FROM identidad.empleados')
        empleados = cur.fetchone()['empleados']
    return {'conexion': 'ok', 'base': base, 'empleados': empleados}


router = APIRouter(prefix='/api/identidad', tags=['Identidad y auditoría'], dependencies=[Depends(verificar_api_key)])


@router.get('/empleados', summary='Listar empleados, sin credenciales')
def empleados(id_sede: int | None = Query(None, ge=1, le=4), limite: int = Query(5000, ge=1, le=10000), conexion: Any = Depends(get_connection)):
    with conexion.cursor() as cur:
        cur.execute("""SELECT id_empleado, id_sede, num_documento, nombre_completo, cargo, correo, estado
                       FROM identidad.empleados
                       WHERE (%s::integer IS NULL OR id_sede = %s)
                       ORDER BY id_empleado LIMIT %s""", (id_sede, id_sede, limite))
        return cur.fetchall()


@router.get('/empleados/{id_empleado}', summary='Buscar empleado por ID para otros microservicios')
def empleado_por_id(id_empleado: int, conexion: Any = Depends(get_connection)):
    with conexion.cursor() as cur:
        cur.execute('SELECT id_empleado, id_sede, num_documento, nombre_completo, cargo, correo, estado FROM identidad.empleados WHERE id_empleado = %s', (id_empleado,))
        fila = cur.fetchone()
    if fila is None:
        raise HTTPException(404, 'Empleado no encontrado.')
    return fila


@router.post('/empleados', status_code=status.HTTP_201_CREATED, summary='Registrar nuevo empleado')
def registrar_empleado(nuevo: EmpleadoNuevo, conexion: Any = Depends(get_connection)):
    with conexion.cursor() as cur:
        try:
            cur.execute("""INSERT INTO identidad.empleados
                           (id_sede, num_documento, nombre_completo, cargo, correo, estado)
                           VALUES (%s, %s, %s, %s, %s, %s)
                           RETURNING id_empleado, id_sede, num_documento, nombre_completo, cargo, correo, estado""",
                        (nuevo.id_sede, nuevo.num_documento, nuevo.nombre_completo, nuevo.cargo, nuevo.correo, nuevo.estado))
            return cur.fetchone()
        except Exception as exc:
            sqlstate = getattr(exc, 'sqlstate', None)
            if sqlstate == '23505':
                raise HTTPException(409, 'Ya existe un empleado con ese número de documento o correo.') from exc
            if sqlstate == '23514':
                raise HTTPException(422, 'El estado del empleado incumple la restricción permitida.') from exc
            raise


@router.patch('/empleados/{id_empleado}/estado', summary='Actualizar estado de un empleado de forma independiente')
def actualizar_estado_empleado(
    id_empleado: int,
    cambios: EstadoEmpleadoActualizacion,
    conexion: Any = Depends(get_connection),
):
    with conexion.cursor() as cur:
        try:
            cur.execute("""UPDATE identidad.empleados
                           SET estado = %s
                           WHERE id_empleado = %s
                           RETURNING id_empleado, id_sede, num_documento, nombre_completo, cargo, correo, estado""",
                        (cambios.estado, id_empleado))
            fila = cur.fetchone()
        except Exception as exc:
            if getattr(exc, 'sqlstate', None) == '23514':
                raise HTTPException(422, 'El estado del empleado incumple la restricción permitida.') from exc
            raise
    if fila is None:
        raise HTTPException(404, 'Empleado no encontrado.')
    return fila


@router.get('/usuarios', summary='Consultar usuarios (sin contraseñas)')
def usuarios(limite: int = Query(5000, ge=1, le=10000), conexion: Any = Depends(get_connection)):
    with conexion.cursor() as cur:
        cur.execute("""SELECT id_usuario, id_empleado, nombre_usuario, rol, estado, fecha_creacion
                       FROM identidad.usuarios ORDER BY id_usuario LIMIT %s""", (limite,))
        return cur.fetchall()


@router.post('/usuarios', status_code=status.HTTP_201_CREATED, summary='Registrar nuevo usuario asociado a un empleado')
def registrar_usuario(nuevo: UsuarioNuevo, conexion: Any = Depends(get_connection)):
    with conexion.cursor() as cur:
        cur.execute('SELECT id_empleado, estado FROM identidad.empleados WHERE id_empleado = %s', (nuevo.id_empleado,))
        emp = cur.fetchone()
        if emp is None:
            raise HTTPException(422, 'El empleado indicado no existe en identidad.empleados.')
        if emp['estado'] != 'activo':
            raise HTTPException(409, 'No se puede crear un usuario para un empleado inactivo.')
        try:
            cur.execute("""INSERT INTO identidad.usuarios
                           (id_empleado, nombre_usuario, password_hash, rol, estado)
                           VALUES (%s, %s, %s, %s, %s)
                           RETURNING id_usuario, id_empleado, nombre_usuario, rol, estado, fecha_creacion""",
                        (nuevo.id_empleado, nuevo.nombre_usuario, nuevo.password_hash, nuevo.rol, nuevo.estado))
            return cur.fetchone()
        except Exception as exc:
            sqlstate = getattr(exc, 'sqlstate', None)
            if sqlstate == '23505':
                raise HTTPException(409, 'Ese nombre de usuario ya existe o el empleado ya tiene un usuario asignado.') from exc
            if sqlstate == '23503':
                raise HTTPException(422, 'El empleado indicado no existe en identidad.empleados.') from exc
            if sqlstate == '23514':
                raise HTTPException(422, 'El rol o estado incumple las restricciones de identidad.usuarios.') from exc
            raise


@router.patch('/usuarios/{id_usuario}/estado', summary='Actualizar estado de un usuario de forma independiente')
def actualizar_estado_usuario(
    id_usuario: int,
    cambios: EstadoUsuarioActualizacion,
    conexion: Any = Depends(get_connection),
):
    with conexion.cursor() as cur:
        try:
            cur.execute("""UPDATE identidad.usuarios
                           SET estado = %s
                           WHERE id_usuario = %s
                           RETURNING id_usuario, id_empleado, nombre_usuario, rol, estado, fecha_creacion""",
                        (cambios.estado, id_usuario))
            fila = cur.fetchone()
        except Exception as exc:
            if getattr(exc, 'sqlstate', None) == '23514':
                raise HTTPException(422, 'El estado del usuario incumple la restricción permitida.') from exc
            raise
    if fila is None:
        raise HTTPException(404, 'Usuario no encontrado.')
    return fila


@router.get('/auditoria', summary='Mostrar el historial de accesos registrados')
def auditoria(limite: int = Query(5000, ge=1, le=10000), conexion: Any = Depends(get_connection)):
    with conexion.cursor() as cur:
        cur.execute("""SELECT id_auditoria, id_usuario, fecha_hora, accion, objeto_consultado
                       FROM identidad.auditoria_accesos ORDER BY id_auditoria DESC LIMIT %s""", (limite,))
        return cur.fetchall()


@router.post('/auditoria', status_code=status.HTTP_201_CREATED, summary='Registrar evento de auditoría')
def registrar_auditoria(nuevo: EventoAuditoriaNuevo,
                        _autorizado: Any = Depends(verificar_auditor_key),
                        conexion: Any = Depends(get_auditor_connection)):
    with conexion.cursor() as cur:
        cur.execute("""SELECT rol, estado FROM identidad.v_usuarios_publicos
                       WHERE id_usuario = %s""", (nuevo.id_usuario,))
        perfil = cur.fetchone()
        if perfil is None:
            raise HTTPException(422, 'El usuario indicado no existe en bd_identidad.')
        if perfil['rol'] != 'auditor' or perfil['estado'] != 'activo':
            raise HTTPException(403, 'Solo puede atribuirse este registro a un usuario auditor activo.')
        try:
            cur.execute("""INSERT INTO identidad.auditoria_accesos (id_usuario, accion, objeto_consultado)
                           VALUES (%s, %s, %s)
                           RETURNING id_auditoria, id_usuario, fecha_hora, accion, objeto_consultado""",
                        (nuevo.id_usuario, nuevo.accion.strip(), nuevo.objeto_consultado.strip()))
            return cur.fetchone()
        except Exception as exc:
            if getattr(exc, 'sqlstate', None) == '23503':
                raise HTTPException(422, 'Ese usuario no existe en bd_identidad.') from exc
            raise


app.include_router(router)


