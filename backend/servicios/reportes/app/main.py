"""Reportes Corporativos: solamente SELECT sobre 10 vistas de bd_reportes y consultas analíticas.

Las vistas consultan otras bases a través del dblink ya instalado en Neon.
Este microservicio es estrictamente de solo lectura.
"""
from pathlib import Path
import re
from typing import Any

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, status
from fastapi.responses import FileResponse

from app.db import get_connection
from app.modelos import CONSULTAS_PREDEFINIDAS, VISTAS, ConsultaPersonalizada
from app.seguridad import verificar_api_key

app = FastAPI(
    title='Empresa Comercial | Reportes Corporativos',
    description='API de solo lectura sobre bd_reportes y sus vistas dblink. Abre **/panel**.',
    version='0.5.0',
)


@app.get('/', tags=['Introducción'])
def inicio():
    return {'servicio': 'reportes', 'panel': '/panel', 'conexion_neon': '/salud/bd'}


@app.get('/panel', include_in_schema=False)
def panel():
    """La interfaz de uso diario está centralizada en React."""
    from fastapi.responses import RedirectResponse
    import os
    return RedirectResponse(os.getenv('PORTAL_PUBLIC_URL','http://127.0.0.1:8010'))


@app.get('/salud', tags=['Estado'], summary='Comprobar API')
def salud():
    return {'estado': 'ok', 'servicio': 'reportes'}


@app.get('/salud/bd', tags=['Estado'], summary='Comprobar bd_reportes y sus vistas')
def salud_bd(conexion: Any = Depends(get_connection)):
    with conexion.cursor() as cur:
        cur.execute('SELECT current_database() AS base')
        bd = cur.fetchone()['base']
        if bd != 'bd_reportes':
            raise HTTPException(503, 'La URL no apunta a bd_reportes.')
        cur.execute("""SELECT COUNT(*) AS vistas FROM information_schema.views
                       WHERE table_schema = 'reportes'""")
        total = cur.fetchone()['vistas']
    return {'conexion': 'ok', 'base': bd, 'vistas': total}


router = APIRouter(prefix='/api/reportes', tags=['Informes corporativos'], dependencies=[Depends(verificar_api_key)])


@router.get('/vistas', summary='Consultar catálogo de diez vistas disponibles')
def vistas():
    return [{'nombre': n, 'descripcion': d} for n, d in VISTAS.items()]


@router.get('/vista/{nombre_vista}', summary='Ejecutar UNA de las diez vistas oficiales')
def consultar_vista(
    nombre_vista: str,
    limite: int = Query(5000, ge=1, le=10000),
    conexion: Any = Depends(get_connection),
):
    if nombre_vista not in VISTAS:
        raise HTTPException(404, 'La vista no forma parte del catálogo autorizado.')
    sentencia = 'SELECT * FROM reportes.' + nombre_vista + ' LIMIT %s'
    with conexion.cursor() as cur:
        cur.execute('SET LOCAL statement_timeout = 25000')
        cur.execute(sentencia, (limite,))
        return cur.fetchall()


@router.get('/consultas-predefinidas', summary='Listar consultas analíticas predefinidas (Q01-Q20)')
def listar_consultas_predefinidas():
    return [
        {'codigo': codigo, 'titulo': info['titulo'], 'descripcion': info['descripcion']}
        for codigo, info in CONSULTAS_PREDEFINIDAS.items()
    ]


@router.get('/consultas-predefinidas/{codigo}', summary='Ejecutar una consulta analítica predefinida (Q01-Q20)')
def ejecutar_consulta_predefinida(
    codigo: str,
    limite: int = Query(5000, ge=1, le=10000),
    conexion: Any = Depends(get_connection),
):
    clave = codigo.upper()
    if clave not in CONSULTAS_PREDEFINIDAS:
        raise HTTPException(404, 'Código de consulta predefinida no encontrado.')
    sql_base = CONSULTAS_PREDEFINIDAS[clave]['sql'].strip().rstrip(';')
    sql_envuelta = f'SELECT * FROM ({sql_base}) AS consulta_predefinida LIMIT %s'
    with conexion.cursor() as cur:
        cur.execute('SET LOCAL statement_timeout = 25000')
        cur.execute(sql_envuelta, (limite,))
        return cur.fetchall()


def _validar_consulta_solo_lectura(sql_raw: str) -> str:
    limpio = sql_raw.strip()
    sin_punto_coma = limpio[:-1].strip() if limpio.endswith(';') else limpio
    if ';' in sin_punto_coma:
        raise HTTPException(400, 'Solo se permite una sentencia de consulta por ejecución.')

    sin_comentarios = re.sub(r'--.*?$', '', sin_punto_coma, flags=re.MULTILINE)
    sin_comentarios = re.sub(r'/\*.*?\*/', '', sin_comentarios, flags=re.DOTALL).strip()
    if not sin_comentarios:
        raise HTTPException(400, 'La consulta SQL no puede estar vacía.')

    if not re.match(r'^(SELECT|WITH)\\b', sin_comentarios, flags=re.IGNORECASE):
        raise HTTPException(400, 'Solo se permiten consultas de lectura que inicien con SELECT o WITH.')

    palabras_prohibidas = (
        r'\\b(INSERT|UPDATE|DELETE|DROP|ALTER|TRUNCATE|CREATE|GRANT|REVOKE|COPY|VACUUM|ANALYZE|'
        r'REFRESH|CALL|DO|EXECUTE|MERGE|INTO|pg_sleep|dblink_exec)\\b'
    )
    if re.search(palabras_prohibidas, sin_comentarios, flags=re.IGNORECASE):
        raise HTTPException(400, 'La consulta contiene palabras clave o funciones no permitidas en Reportes.')

    return sin_punto_coma


@router.post('/consultas', status_code=status.HTTP_200_OK, summary='Ejecutar consulta analítica de solo lectura')
def ejecutar_consulta(payload: ConsultaPersonalizada, conexion: Any = Depends(get_connection)):
    sql_validada = _validar_consulta_solo_lectura(payload.sql)
    sql_envuelta = f'SELECT * FROM ({sql_validada}) AS consulta_usuario LIMIT %s'
    with conexion.cursor() as cur:
        try:
            cur.execute('SET LOCAL statement_timeout = 25000')
            cur.execute(sql_envuelta, (payload.max_filas,))
            return cur.fetchall()
        except HTTPException:
            raise
        except Exception as exc:
            raise HTTPException(400, f'Error al ejecutar la consulta: {exc}') from exc


app.include_router(router)


