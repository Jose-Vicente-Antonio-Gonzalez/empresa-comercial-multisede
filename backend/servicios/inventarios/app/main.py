"""Inventarios y Transferencias.

Muestra fragmentación horizontal real y permite registrar existencias y transferencias
con su detalle en una transacción, además de avanzar o cancelar su ciclo de vida.
"""
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, status
from fastapi.responses import FileResponse

from app.comunicacion import validar_referencias
from app.db import get_connection
from app.modelos import ExistenciaNueva, TransferenciaActualizacion, TransferenciaNueva
from app.seguridad import verificar_api_key

app = FastAPI(
    title='Empresa Comercial | Inventarios y Transferencias',
    description='Datos propios de bd_inventarios y cuatro particiones físicas por sede. Abre **/panel**.',
    version='0.5.1',
)


@app.get('/', tags=['Introducción'])
def inicio():
    return {'servicio': 'inventarios', 'panel': '/panel', 'conexion_neon': '/salud/bd'}


@app.get('/panel', include_in_schema=False)
def panel():
    """La interfaz de uso diario está centralizada en React."""
    from fastapi.responses import RedirectResponse
    import os
    return RedirectResponse(os.getenv('PORTAL_PUBLIC_URL','http://127.0.0.1:8010'))


@app.get('/salud', tags=['Estado'], summary='Comprobar API')
def salud():
    return {'estado': 'ok', 'servicio': 'inventarios'}


@app.get('/salud/bd', tags=['Estado'], summary='Comprobar base y registros físicos')
def salud_bd(conexion: Any = Depends(get_connection)):
    with conexion.cursor() as cur:
        cur.execute('SELECT current_database() AS base')
        bd = cur.fetchone()['base']
        if bd != 'bd_inventarios':
            raise HTTPException(503, 'La URL no apunta a bd_inventarios.')
        cur.execute('SELECT COUNT(*) AS registros FROM inventarios.inventarios')
        conteo = cur.fetchone()['registros']
    return {'conexion': 'ok', 'base': bd, 'registros': conteo}


router = APIRouter(
    prefix='/api/inventarios',
    tags=['Inventarios y movimientos'],
    dependencies=[Depends(verificar_api_key)],
)


@router.get('/existencias', summary='Consultar existencias por sede y producto')
def existencias(
    id_sede: int | None = Query(None, ge=1, le=4),
    id_producto: int | None = Query(None, gt=0),
    limite: int = Query(5000, ge=1, le=10000),
    conexion: Any = Depends(get_connection),
):
    with conexion.cursor() as cur:
        cur.execute("""
            SELECT id_sede, id_almacen, id_producto, existencia_actual, stock_minimo, fecha_actualizacion
            FROM inventarios.inventarios
            WHERE (%s::integer IS NULL OR id_sede = %s)
              AND (%s::integer IS NULL OR id_producto = %s)
            ORDER BY id_sede, id_almacen, id_producto
            LIMIT %s
        """, (id_sede, id_sede, id_producto, id_producto, limite))
        return cur.fetchall()


@router.get('/alertas', summary='Productos por debajo del stock mínimo')
def alertas(limite: int = Query(5000, ge=1, le=10000), conexion: Any = Depends(get_connection)):
    with conexion.cursor() as cur:
        cur.execute("""
            SELECT id_sede, id_almacen, id_producto, existencia_actual, stock_minimo,
                   GREATEST(stock_minimo - existencia_actual, 0) AS unidades_faltantes
            FROM inventarios.inventarios
            WHERE existencia_actual < stock_minimo
            ORDER BY unidades_faltantes DESC, id_sede, id_producto
            LIMIT %s
        """, (limite,))
        return cur.fetchall()


@router.get('/fragmentos', summary='Demostrar particiones físicas con tableoid')
def fragmentos(conexion: Any = Depends(get_connection)):
    with conexion.cursor() as cur:
        cur.execute("""
            SELECT id_sede, tableoid::regclass::text AS particion_fisica,
                   COUNT(*) AS filas
            FROM inventarios.inventarios
            GROUP BY id_sede, tableoid
            ORDER BY id_sede
        """)
        return cur.fetchall()


@router.get('/transferencias', summary='Consultar transferencias de almacenes')
def transferencias(limite: int = Query(5000, ge=1, le=10000), conexion: Any = Depends(get_connection)):
    with conexion.cursor() as cur:
        cur.execute("""
            SELECT id_transferencia, id_almacen_origen, id_almacen_destino,
                   fecha_solicitud, fecha_despacho, fecha_recepcion, estado
            FROM inventarios.transferencias
            ORDER BY id_transferencia DESC
            LIMIT %s
        """, (limite,))
        return cur.fetchall()


@router.get('/transferencias/{id_transferencia}/detalle', summary='Consultar detalle de una transferencia')
def detalle_transferencia(id_transferencia: int, conexion: Any = Depends(get_connection)):
    with conexion.cursor() as cur:
        cur.execute("""
            SELECT id_transferencia, id_producto, cantidad_enviada, cantidad_recibida
            FROM inventarios.detalle_transferencia
            WHERE id_transferencia = %s
            ORDER BY id_producto
        """, (id_transferencia,))
        return cur.fetchall()


@router.post('/existencias', status_code=status.HTTP_200_OK, summary='Registrar o actualizar existencia absoluta de un producto')
def guardar_existencia(nueva: ExistenciaNueva, conexion: Any = Depends(get_connection)):
    validar_referencias(nueva.id_sede, nueva.id_producto)
    with conexion.cursor() as cur:
        try:
            cur.execute("""
                INSERT INTO inventarios.inventarios
                    (id_sede, id_almacen, id_producto, existencia_actual, stock_minimo, fecha_actualizacion)
                VALUES (%s, %s, %s, %s, %s, CURRENT_TIMESTAMP)
                ON CONFLICT (id_sede, id_almacen, id_producto)
                DO UPDATE SET existencia_actual = EXCLUDED.existencia_actual,
                              stock_minimo = EXCLUDED.stock_minimo,
                              fecha_actualizacion = CURRENT_TIMESTAMP
                RETURNING id_sede, id_almacen, id_producto, existencia_actual, stock_minimo
            """, (
                nueva.id_sede,
                nueva.id_almacen,
                nueva.id_producto,
                nueva.existencia_actual,
                nueva.stock_minimo,
            ))
            registro = cur.fetchone()
        except Exception as exc:
            if getattr(exc, 'sqlstate', None) == '23514':
                raise HTTPException(422, 'La sede debe estar particionada y las cantidades deben ser no negativas.') from exc
            raise
    return {
        'registro': registro,
        'aviso': 'Esta existencia se guardó en Inventarios, no en Catálogo. Verifica producto y almacén en Catálogo.',
    }


@router.post('/transferencias', status_code=status.HTTP_201_CREATED, summary='Crear transferencia y su detalle en una transacción')
def crear_transferencia(nueva: TransferenciaNueva, conexion: Any = Depends(get_connection)):
    validar_referencias(nueva.id_sede_origen, [d.id_producto for d in nueva.detalles][0])
    for linea in nueva.detalles[1:]:
        validar_referencias(nueva.id_sede_origen, linea.id_producto)
    if nueva.id_sede_destino != nueva.id_sede_origen:
        validar_referencias(nueva.id_sede_destino, nueva.detalles[0].id_producto)

    with conexion.cursor() as cur:
        try:
            cur.execute("""
                INSERT INTO inventarios.transferencias
                    (id_almacen_origen, id_almacen_destino, fecha_solicitud, fecha_despacho, fecha_recepcion, estado)
                VALUES (%s, %s, %s, %s, NULL, %s)
                RETURNING id_transferencia, id_almacen_origen, id_almacen_destino,
                          fecha_solicitud, fecha_despacho, fecha_recepcion, estado
            """, (
                nueva.id_almacen_origen,
                nueva.id_almacen_destino,
                nueva.fecha_solicitud,
                nueva.fecha_despacho,
                nueva.estado,
            ))
            cabecera = cur.fetchone()
            id_transf = cabecera['id_transferencia']

            detalles_insertados = []
            for linea in nueva.detalles:
                cur.execute("""
                    INSERT INTO inventarios.detalle_transferencia
                        (id_transferencia, id_producto, cantidad_enviada, cantidad_recibida)
                    VALUES (%s, %s, %s, 0)
                    RETURNING id_transferencia, id_producto, cantidad_enviada, cantidad_recibida
                """, (id_transf, linea.id_producto, linea.cantidad_enviada))
                detalles_insertados.append(cur.fetchone())

        except HTTPException:
            raise
        except Exception as exc:
            if getattr(exc, 'sqlstate', None) == '23505':
                raise HTTPException(409, 'Producto repetido en el detalle de la transferencia.') from exc
            if getattr(exc, 'sqlstate', None) == '23514':
                raise HTTPException(422, 'Fechas, estados o cantidades incumplen las reglas de la tabla.') from exc
            raise

    return {
        'id_transferencia': id_transf,
        'estado': cabecera['estado'],
        'fecha_solicitud': str(cabecera['fecha_solicitud']),
        'fecha_despacho': str(cabecera['fecha_despacho']) if cabecera['fecha_despacho'] else None,
        'fecha_recepcion': None,
        'lineas_registradas': len(detalles_insertados),
        'detalles': detalles_insertados,
    }


@router.patch('/transferencias/{id_transferencia}', summary='Actualizar estado, fecha de despacho, fecha de recepción y cantidad recibida')
def actualizar_transferencia(
    id_transferencia: int,
    cambios: TransferenciaActualizacion,
    conexion: Any = Depends(get_connection),
):
    with conexion.cursor() as cur:
        cur.execute("""
            SELECT id_transferencia, id_almacen_origen, id_almacen_destino,
                   fecha_solicitud, fecha_despacho, fecha_recepcion, estado
            FROM inventarios.transferencias
            WHERE id_transferencia = %s
            FOR UPDATE
        """, (id_transferencia,))
        actual = cur.fetchone()
        if actual is None:
            raise HTTPException(404, 'La transferencia no existe.')

        estado_actual = actual['estado']
        nuevo_estado = cambios.estado

        if estado_actual == 'recibida':
            raise HTTPException(409, 'La transferencia ya está recibida y no puede modificarse.')
        if estado_actual == 'cancelada' and nuevo_estado != 'cancelada':
            raise HTTPException(409, 'Una transferencia cancelada no puede reactivarse.')

        if nuevo_estado == 'cancelada' and estado_actual not in ('solicitada', 'cancelada'):
            raise HTTPException(409, 'Solo se puede cancelar una transferencia en estado solicitada.')

        if nuevo_estado == 'despachada' and estado_actual not in ('solicitada', 'despachada'):
            raise HTTPException(409, 'Solo puede pasar a despachada desde solicitada.')

        if nuevo_estado == 'recibida' and estado_actual not in ('despachada', 'solicitada', 'recibida'):
            raise HTTPException(409, 'Transición de estado no permitida.')

        fecha_sol = actual['fecha_solicitud']
        fecha_desp = cambios.fecha_despacho if cambios.fecha_despacho is not None else actual['fecha_despacho']
        fecha_rec = cambios.fecha_recepcion if cambios.fecha_recepcion is not None else actual['fecha_recepcion']

        if nuevo_estado == 'despachada':
            if fecha_desp is None:
                raise HTTPException(422, 'Debes indicar fecha_despacho para marcar como despachada.')
            fecha_rec = None
        elif nuevo_estado == 'recibida':
            if fecha_rec is None:
                raise HTTPException(422, 'Debes indicar fecha_recepcion para marcar como recibida.')
            if fecha_desp is None:
                fecha_desp = fecha_sol
        elif nuevo_estado == 'cancelada':
            fecha_desp = None
            fecha_rec = None

        if fecha_desp is not None and fecha_desp < fecha_sol:
            raise HTTPException(422, 'La fecha de despacho no puede ser anterior a la fecha de solicitud.')
        if fecha_rec is not None:
            base_fecha = fecha_desp if fecha_desp is not None else fecha_sol
            if fecha_rec < base_fecha:
                raise HTTPException(422, 'La fecha de recepción no puede ser anterior a despacho o solicitud.')

        cur.execute("""
            SELECT id_producto, cantidad_enviada, cantidad_recibida
            FROM inventarios.detalle_transferencia
            WHERE id_transferencia = %s
            ORDER BY id_producto
        """, (id_transferencia,))
        lineas_db = cur.fetchall()
        if not lineas_db:
            raise HTTPException(422, 'La transferencia no tiene líneas en detalle_transferencia.')

        cantidades_rec_map = {int(f['id_producto']): int(f['cantidad_recibida']) for f in lineas_db}
        cantidades_env_map = {int(f['id_producto']): int(f['cantidad_enviada']) for f in lineas_db}

        if cambios.detalles_recepcion:
            for item in cambios.detalles_recepcion:
                if item.id_producto not in cantidades_env_map:
                    raise HTTPException(422, f'El producto {item.id_producto} no pertenece a esta transferencia.')
                if item.cantidad_recibida > cantidades_env_map[item.id_producto]:
                    raise HTTPException(
                        422,
                        f'Cantidad recibida ({item.cantidad_recibida}) supera cantidad_enviada ({cantidades_env_map[item.id_producto]}) para producto {item.id_producto}.',
                    )
                cantidades_rec_map[item.id_producto] = item.cantidad_recibida
        elif nuevo_estado == 'recibida':
            for prod_id, env in cantidades_env_map.items():
                if cantidades_rec_map[prod_id] == 0:
                    cantidades_rec_map[prod_id] = env

        try:
            cur.execute("""
                UPDATE inventarios.transferencias
                SET fecha_despacho = %s,
                    fecha_recepcion = %s,
                    estado = %s
                WHERE id_transferencia = %s
                RETURNING id_transferencia, id_almacen_origen, id_almacen_destino,
                          fecha_solicitud, fecha_despacho, fecha_recepcion, estado
            """, (fecha_desp, fecha_rec, nuevo_estado, id_transferencia))
            cabecera_actualizada = cur.fetchone()

            detalles_actualizados = []
            for prod_id in sorted(cantidades_env_map.keys()):
                nueva_cant_rec = cantidades_rec_map[prod_id]
                cur.execute("""
                    UPDATE inventarios.detalle_transferencia
                    SET cantidad_recibida = %s
                    WHERE id_transferencia = %s AND id_producto = %s
                    RETURNING id_transferencia, id_producto, cantidad_enviada, cantidad_recibida
                """, (nueva_cant_rec, id_transferencia, prod_id))
                detalles_actualizados.append(cur.fetchone())

            if nuevo_estado == 'recibida' and cambios.ajustar_existencias:
                if cambios.id_sede_origen is None or cambios.id_sede_destino is None:
                    raise HTTPException(
                        422,
                        'Indica id_sede_origen e id_sede_destino para ajustar existencias al marcar como recibida.',
                    )
                for prod_id, unidades_rec in cantidades_rec_map.items():
                    if unidades_rec <= 0:
                        continue
                    cur.execute("""
                        SELECT existencia_actual
                        FROM inventarios.inventarios
                        WHERE id_sede = %s AND id_almacen = %s AND id_producto = %s
                        FOR UPDATE
                    """, (cambios.id_sede_origen, actual['id_almacen_origen'], prod_id))
                    fila_orig = cur.fetchone()
                    if fila_orig is None or int(fila_orig['existencia_actual']) < unidades_rec:
                        raise HTTPException(
                            409,
                            f'Existencia insuficiente en almacén origen para el producto {prod_id}.',
                        )
                    cur.execute("""
                        UPDATE inventarios.inventarios
                        SET existencia_actual = existencia_actual - %s,
                            fecha_actualizacion = CURRENT_TIMESTAMP
                        WHERE id_sede = %s AND id_almacen = %s AND id_producto = %s
                    """, (unidades_rec, cambios.id_sede_origen, actual['id_almacen_origen'], prod_id))

                    cur.execute("""
                        INSERT INTO inventarios.inventarios
                            (id_sede, id_almacen, id_producto, existencia_actual, stock_minimo, fecha_actualizacion)
                        VALUES (%s, %s, %s, %s, 5, CURRENT_TIMESTAMP)
                        ON CONFLICT (id_sede, id_almacen, id_producto)
                        DO UPDATE SET existencia_actual = inventarios.inventarios.existencia_actual + EXCLUDED.existencia_actual,
                                      fecha_actualizacion = CURRENT_TIMESTAMP
                    """, (cambios.id_sede_destino, actual['id_almacen_destino'], prod_id, unidades_rec))

        except HTTPException:
            raise
        except Exception as exc:
            if getattr(exc, 'sqlstate', None) == '23514':
                raise HTTPException(422, 'Las fechas, estados o cantidades incumplen las restricciones de la tabla.') from exc
            raise

    return {
        'id_transferencia': cabecera_actualizada['id_transferencia'],
        'estado': cabecera_actualizada['estado'],
        'fecha_solicitud': str(cabecera_actualizada['fecha_solicitud']),
        'fecha_despacho': str(cabecera_actualizada['fecha_despacho']) if cabecera_actualizada['fecha_despacho'] else None,
        'fecha_recepcion': str(cabecera_actualizada['fecha_recepcion']) if cabecera_actualizada['fecha_recepcion'] else None,
        'detalles': detalles_actualizados,
    }


app.include_router(router)


