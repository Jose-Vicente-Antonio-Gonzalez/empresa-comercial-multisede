"""Compras y Abastecimiento: cabecera y detalle se guardan en UNA transacción.

Los IDs de catálogo/identidad son referencias EXTERNAS (no FK entre bases).
En esta etapa se documentan y deben verificarse con los otros servicios;
la API didáctica no garantiza integridad global entre bases diferentes.
"""
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, status
from fastapi.responses import FileResponse

from app.comunicacion import validar_referencias
from app.db import get_connection
from app.modelos import OrdenCompraNueva, RecepcionNueva
from app.seguridad import verificar_api_key

app = FastAPI(
    title='Empresa Comercial | Compras y Abastecimiento',
    description='Microservicio de bd_compras: órdenes, detalles y recepciones. Abre **/panel** para la práctica.',
    version='0.4.0',
)


@app.get('/', tags=['Introducción'])
def inicio():
    return {'servicio': 'compras', 'panel': '/panel', 'conexion_neon': '/salud/bd'}


@app.get('/panel', include_in_schema=False)
def panel():
    """La interfaz de uso diario está centralizada en React."""
    from fastapi.responses import RedirectResponse
    import os
    return RedirectResponse(os.getenv('PORTAL_PUBLIC_URL','http://127.0.0.1:8010'))


@app.get('/salud', tags=['Estado'], summary='Comprobar API')
def salud():
    return {'estado': 'ok', 'servicio': 'compras'}


@app.get('/salud/bd', tags=['Estado'], summary='Comprobar bd_compras y número de órdenes')
def salud_bd(conexion: Any = Depends(get_connection)):
    with conexion.cursor() as cur:
        cur.execute('SELECT current_database() AS base')
        bd = cur.fetchone()['base']
        if bd != 'bd_compras':
            raise HTTPException(503, 'Base equivocada en DATABASE_URL.')
        cur.execute('SELECT COUNT(*) AS ordenes FROM compras.ordenes_compra')
        conteo = cur.fetchone()['ordenes']
    return {'conexion': 'ok', 'base': bd, 'ordenes': conteo}


router = APIRouter(
    prefix='/api/compras',
    tags=['Compras y recepciones'],
    dependencies=[Depends(verificar_api_key)],
)


@router.get('/ordenes', summary='Consultar órdenes de compra y su estado')
def ordenes(limite: int = Query(5000, ge=1, le=10000), conexion: Any = Depends(get_connection)):
    with conexion.cursor() as cur:
        cur.execute("""
            SELECT id_orden_compra, id_proveedor, id_almacen_destino, id_empleado,
                   fecha_orden, fecha_estimada, estado
            FROM compras.ordenes_compra
            ORDER BY id_orden_compra DESC
            LIMIT %s
        """, (limite,))
        return cur.fetchall()


@router.get('/ordenes/{id_orden_compra}/detalle', summary='Ver productos de una orden')
def detalles(id_orden_compra: int, conexion: Any = Depends(get_connection)):
    with conexion.cursor() as cur:
        cur.execute("""
            SELECT id_orden_compra, id_producto, cantidad_solicitada, costo_unitario,
                   cantidad_solicitada * costo_unitario AS subtotal
            FROM compras.detalle_orden_compra
            WHERE id_orden_compra = %s
            ORDER BY id_producto
        """, (id_orden_compra,))
        return cur.fetchall()


@router.get('/ordenes/{id_orden_compra}/pendientes', summary='Productos y unidades pendientes de una orden')
def productos_pendientes(id_orden_compra:int, conexion: Any = Depends(get_connection)):
    """Cálculo por detalle y recepciones confirmadas; no duplica unidades."""
    with conexion.cursor() as cur:
        cur.execute("""
            SELECT d.id_orden_compra, d.id_producto, d.cantidad_solicitada,
                   d.costo_unitario,
                   COALESCE(r.recibido,0) AS cantidad_recibida,
                   GREATEST(d.cantidad_solicitada - COALESCE(r.recibido,0),0) AS cantidad_pendiente
            FROM compras.detalle_orden_compra d
            LEFT JOIN (
                SELECT dr.id_orden_compra, dr.id_producto,
                       SUM(dr.cantidad_recibida) AS recibido
                FROM compras.detalle_recepcion dr
                JOIN compras.recepciones_compra rc
                  ON rc.id_recepcion=dr.id_recepcion AND rc.id_orden_compra=dr.id_orden_compra
                WHERE rc.estado='confirmada'
                GROUP BY dr.id_orden_compra,dr.id_producto
            ) r USING (id_orden_compra,id_producto)
            WHERE d.id_orden_compra=%s
              AND d.cantidad_solicitada > COALESCE(r.recibido,0)
            ORDER BY d.id_producto
        """, (id_orden_compra,))
        return cur.fetchall()


@router.get('/recepciones', summary='Consultar recepciones parciales y totales')
def recepciones(limite: int = Query(5000, ge=1, le=10000), conexion: Any = Depends(get_connection)):
    with conexion.cursor() as cur:
        cur.execute("""
            SELECT r.id_recepcion, r.id_orden_compra, r.fecha_recepcion, r.estado,
                   COALESCE(SUM(d.cantidad_recibida), 0) AS unidades_recibidas
            FROM compras.recepciones_compra r
            LEFT JOIN compras.detalle_recepcion d
              ON d.id_recepcion = r.id_recepcion AND d.id_orden_compra = r.id_orden_compra
            GROUP BY r.id_recepcion, r.id_orden_compra, r.fecha_recepcion, r.estado
            ORDER BY r.id_recepcion DESC
            LIMIT %s
        """, (limite,))
        return cur.fetchall()


@router.get('/recepciones/{id_recepcion}/detalle', summary='Ver detalle de productos recibidos en una recepción')
def detalle_recepcion(id_recepcion: int, conexion: Any = Depends(get_connection)):
    with conexion.cursor() as cur:
        cur.execute("""
            SELECT dr.id_recepcion, dr.id_orden_compra, dr.id_producto, dr.cantidad_recibida,
                   doc.cantidad_solicitada, doc.costo_unitario
            FROM compras.detalle_recepcion dr
            JOIN compras.detalle_orden_compra doc
              ON doc.id_orden_compra = dr.id_orden_compra AND doc.id_producto = dr.id_producto
            WHERE dr.id_recepcion = %s
            ORDER BY dr.id_producto
        """, (id_recepcion,))
        return cur.fetchall()


@router.post('/ordenes', status_code=status.HTTP_201_CREATED, summary='Crear orden y detalles con una transacción')
def crear_orden(nueva: OrdenCompraNueva, conexion: Any = Depends(get_connection)):
    validar_referencias(nueva.id_proveedor, nueva.id_empleado, [d.id_producto for d in nueva.detalles])
    with conexion.cursor() as cur:
        try:
            cur.execute("""
                INSERT INTO compras.ordenes_compra
                    (id_proveedor, id_almacen_destino, id_empleado, fecha_orden, fecha_estimada, estado)
                VALUES (%s, %s, %s, %s, %s, 'pendiente')
                RETURNING id_orden_compra, id_proveedor, id_almacen_destino, id_empleado,
                          fecha_orden, fecha_estimada, estado
            """, (
                nueva.id_proveedor,
                nueva.id_almacen_destino,
                nueva.id_empleado,
                nueva.fecha_orden,
                nueva.fecha_estimada,
            ))
            orden = cur.fetchone()
            lineas_insertadas = []
            for linea in nueva.detalles:
                cur.execute("""
                    INSERT INTO compras.detalle_orden_compra
                        (id_orden_compra, id_producto, cantidad_solicitada, costo_unitario)
                    VALUES (%s, %s, %s, %s)
                    RETURNING id_orden_compra, id_producto, cantidad_solicitada, costo_unitario
                """, (
                    orden['id_orden_compra'],
                    linea.id_producto,
                    linea.cantidad_solicitada,
                    linea.costo_unitario,
                ))
                lineas_insertadas.append(cur.fetchone())
        except Exception as exc:
            if getattr(exc, 'sqlstate', None) == '23505':
                raise HTTPException(409, 'Producto repetido en la orden.') from exc
            if getattr(exc, 'sqlstate', None) == '23514':
                raise HTTPException(422, 'Cantidades, costos o fechas incumplen las reglas.') from exc
            raise
    return {
        'id_orden_compra': orden['id_orden_compra'],
        'estado': orden['estado'],
        'lineas_registradas': len(lineas_insertadas),
        'detalles': lineas_insertadas,
        'aviso': 'IDs de proveedores, almacenes y empleados son referencias a otras bases. Verificarlos antes del registro.',
    }


@router.post(
    '/recepciones',
    status_code=status.HTTP_201_CREATED,
    summary='Registrar una recepción con su detalle para una orden existente',
)
def registrar_recepcion(nueva: RecepcionNueva, conexion: Any = Depends(get_connection)):
    with conexion.cursor() as cur:
        cur.execute("""
            SELECT fecha_orden, estado
            FROM compras.ordenes_compra
            WHERE id_orden_compra = %s
            FOR UPDATE
        """, (nueva.id_orden_compra,))
        orden = cur.fetchone()
        if orden is None:
            raise HTTPException(404, 'La orden de compra no existe.')
        if orden['estado'] == 'cancelada':
            raise HTTPException(409, 'No se puede recibir una orden cancelada.')
        if nueva.fecha_recepcion < orden['fecha_orden']:
            raise HTTPException(422, 'La recepción no puede ser anterior a la orden.')

        cur.execute("""
            SELECT id_producto, cantidad_solicitada
            FROM compras.detalle_orden_compra
            WHERE id_orden_compra = %s
        """, (nueva.id_orden_compra,))
        pedidos = {int(f['id_producto']): int(f['cantidad_solicitada']) for f in cur.fetchall()}
        if not pedidos:
            raise HTTPException(422, 'La orden de compra no tiene líneas en detalle_orden_compra.')

        cur.execute("""
            SELECT dr.id_producto, SUM(dr.cantidad_recibida) AS recibido
            FROM compras.detalle_recepcion dr
            JOIN compras.recepciones_compra r
              ON r.id_recepcion = dr.id_recepcion AND r.id_orden_compra = dr.id_orden_compra
            WHERE r.id_orden_compra = %s AND r.estado = 'confirmada'
            GROUP BY dr.id_producto
        """, (nueva.id_orden_compra,))
        recibidos = {int(f['id_producto']): int(f['recibido']) for f in cur.fetchall()}

        for linea in nueva.detalles:
            if linea.id_producto not in pedidos:
                raise HTTPException(422, f'El producto {linea.id_producto} no pertenece a esta orden.')
            faltante = pedidos[linea.id_producto] - recibidos.get(linea.id_producto, 0)
            if linea.cantidad_recibida > faltante:
                raise HTTPException(409, f'El producto {linea.id_producto} solo admite {faltante} unidades adicionales.')

        cur.execute("""
            INSERT INTO compras.recepciones_compra
                (id_orden_compra, fecha_recepcion, estado)
            VALUES (%s, %s, 'confirmada')
            RETURNING id_recepcion, id_orden_compra, fecha_recepcion, estado
        """, (nueva.id_orden_compra, nueva.fecha_recepcion))
        cabecera_rec = cur.fetchone()
        id_rec = cabecera_rec['id_recepcion']

        detalles_insertados = []
        for linea in nueva.detalles:
            cur.execute("""
                INSERT INTO compras.detalle_recepcion
                    (id_recepcion, id_orden_compra, id_producto, cantidad_recibida)
                VALUES (%s, %s, %s, %s)
                RETURNING id_recepcion, id_orden_compra, id_producto, cantidad_recibida
            """, (id_rec, nueva.id_orden_compra, linea.id_producto, linea.cantidad_recibida))
            detalles_insertados.append(cur.fetchone())

        saldo = {k: v - recibidos.get(k, 0) for k, v in pedidos.items()}
        for linea in nueva.detalles:
            saldo[linea.id_producto] -= linea.cantidad_recibida
        nuevo_estado = 'recibida' if all(v == 0 for v in saldo.values()) else 'parcial'

        cur.execute(
            'UPDATE compras.ordenes_compra SET estado = %s WHERE id_orden_compra = %s',
            (nuevo_estado, nueva.id_orden_compra),
        )

    return {
        'id_recepcion': id_rec,
        'id_orden_compra': nueva.id_orden_compra,
        'fecha_recepcion': str(cabecera_rec['fecha_recepcion']),
        'estado_recepcion': cabecera_rec['estado'],
        'detalles_registrados': len(detalles_insertados),
        'detalles': detalles_insertados,
        'estado_orden': nuevo_estado,
    }


app.include_router(router)


