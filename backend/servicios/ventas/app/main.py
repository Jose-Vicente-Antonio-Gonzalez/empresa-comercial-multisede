"""Ventas y Pagos: consulta y registra pedidos, detalles, pagos y devoluciones.

Pago y pedido SI tienen FK local (id_sede, id_pedido). Para mostrar
separación de servicios, el inventario NO se descuenta automáticamente.
"""
from pathlib import Path
from typing import Any
from decimal import Decimal
from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, status
from fastapi.responses import FileResponse
from app.db import aplicar_rol_sede, get_connection, restaurar_rol
from app.seguridad import verificar_api_key
from app.modelos import PagoNuevo, DevolucionNueva, PedidoNuevo, LineaPedidoNueva

app = FastAPI(
    title='Empresa Comercial | Ventas y Pagos',
    description='Microservicio de bd_ventas: pedidos por sede, renglones, pagos y devoluciones. Abre **/panel**.',
    version='0.4.0',
)

VISTAS_PEDIDOS = {
    1: 'ventas.vendedor_pedidos_sede_1',
    2: 'ventas.vendedor_pedidos_sede_2',
    3: 'ventas.vendedor_pedidos_sede_3',
    4: 'ventas.vendedor_pedidos_sede_4',
}
VISTAS_DETALLES = {
    1: 'ventas.vendedor_detalles_sede_1',
    2: 'ventas.vendedor_detalles_sede_2',
    3: 'ventas.vendedor_detalles_sede_3',
    4: 'ventas.vendedor_detalles_sede_4',
}
VISTAS_PAGOS = {
    1: 'ventas.vendedor_pagos_sede_1',
    2: 'ventas.vendedor_pagos_sede_2',
    3: 'ventas.vendedor_pagos_sede_3',
    4: 'ventas.vendedor_pagos_sede_4',
}


def _resolver_sede_vendedor(
    vendedor_sede_1: bool = False,
    vendedor_sede_2: bool = False,
    vendedor_sede_3: bool = False,
    vendedor_sede_4: bool = False,
    vendedor_sede: int | None = None,
) -> int | None:
    activas = [
        sede
        for sede, flag in (
            (1, vendedor_sede_1),
            (2, vendedor_sede_2),
            (3, vendedor_sede_3),
            (4, vendedor_sede_4),
        )
        if flag
    ]
    if len(activas) > 1:
        raise HTTPException(status_code=400, detail='Selecciona solo una sede de vendedor a la vez.')
    if activas:
        return activas[0]
    return vendedor_sede


@app.get('/', tags=['Introducción'])
def inicio():
    return {'servicio': 'ventas', 'panel': '/panel', 'conexion_neon': '/salud/bd'}


@app.get('/panel', include_in_schema=False)
def panel():
    """La interfaz de uso diario está centralizada en React."""
    from fastapi.responses import RedirectResponse
    import os
    return RedirectResponse(os.getenv('PORTAL_PUBLIC_URL','http://127.0.0.1:8010'))


@app.get('/salud', tags=['Estado'], summary='Comprobar API')
def salud():
    return {'estado': 'ok', 'servicio': 'ventas'}


@app.get('/salud/bd', tags=['Estado'], summary='Comprobar bd_ventas y pedidos')
def salud_bd(conexion: Any = Depends(get_connection)):
    with conexion.cursor() as cur:
        cur.execute('SELECT current_database() AS base')
        bd = cur.fetchone()['base']
        if bd != 'bd_ventas':
            raise HTTPException(503, 'Se esperaba bd_ventas.')
        cur.execute('SELECT COUNT(*) AS pedidos FROM ventas.pedidos_venta')
        total = cur.fetchone()['pedidos']
    return {'conexion': 'ok', 'base': bd, 'pedidos': total}


router = APIRouter(prefix='/api/ventas', tags=['Ventas, pagos y devoluciones'], dependencies=[Depends(verificar_api_key)])


@router.get('/sede/{id_sede}/resumen', summary='Ver toda la información de la sede (pedidos, detalles y pagos)')
def resumen_sede(
    id_sede: int,
    limite_pedidos: int = Query(5000, ge=1, le=10000),
    limite_pagos: int = Query(5000, ge=1, le=10000),
    vendedor_sede: int | None = Query(None, ge=1, le=4),
    vendedor_sede_1: bool = Query(False),
    vendedor_sede_2: bool = Query(False),
    vendedor_sede_3: bool = Query(False),
    vendedor_sede_4: bool = Query(False),
    conexion: Any = Depends(get_connection),
):
    if id_sede not in (1, 2, 3, 4):
        raise HTTPException(400, 'La sede debe estar entre 1 y 4.')

    sede_vendedor = _resolver_sede_vendedor(
        vendedor_sede_1, vendedor_sede_2, vendedor_sede_3, vendedor_sede_4, vendedor_sede
    )
    if sede_vendedor is not None and sede_vendedor != id_sede:
        raise HTTPException(
            403,
            f'El vendedor de sede {sede_vendedor} no puede consultar la información de la sede {id_sede}.',
        )

    sede_objetivo = sede_vendedor if sede_vendedor is not None else id_sede
    rol_activo = aplicar_rol_sede(conexion, sede_vendedor)
    try:
        with conexion.cursor() as cur:
            if sede_vendedor is not None:
                v_ped = VISTAS_PEDIDOS[sede_objetivo]
                v_det = VISTAS_DETALLES[sede_objetivo]
                v_pag = VISTAS_PAGOS[sede_objetivo]

                cur.execute(
                    f"""SELECT id_sede,id_pedido,id_almacen,id_cliente,id_empleado,fecha_pedido,estado
                        FROM {v_ped}
                        ORDER BY id_pedido DESC LIMIT %s""",
                    (limite_pedidos,),
                )
                pedidos_sede = cur.fetchall()

                cur.execute(
                    f"""SELECT id_sede,id_pedido,id_producto,cantidad,precio_unitario,
                               cantidad*precio_unitario AS subtotal
                        FROM {v_det}
                        ORDER BY id_pedido DESC, id_producto ASC""",
                )
                detalles_sede = cur.fetchall()

                cur.execute(
                    f"""SELECT id_pago,id_sede,id_pedido,fecha_pago,valor,medio_pago,estado
                        FROM {v_pag}
                        ORDER BY id_pago DESC LIMIT %s""",
                    (limite_pagos,),
                )
                pagos_sede = cur.fetchall()
            else:
                cur.execute(
                    """SELECT id_sede,id_pedido,id_almacen,id_cliente,id_empleado,fecha_pedido,estado
                       FROM ventas.pedidos_venta
                       WHERE id_sede=%s
                       ORDER BY id_pedido DESC LIMIT %s""",
                    (sede_objetivo, limite_pedidos),
                )
                pedidos_sede = cur.fetchall()

                cur.execute(
                    """SELECT id_sede,id_pedido,id_producto,cantidad,precio_unitario,
                              cantidad*precio_unitario AS subtotal
                       FROM ventas.detalle_pedido
                       WHERE id_sede=%s
                       ORDER BY id_pedido DESC, id_producto ASC""",
                    (sede_objetivo,),
                )
                detalles_sede = cur.fetchall()

                cur.execute(
                    """SELECT id_pago,id_sede,id_pedido,fecha_pago,valor,medio_pago,estado
                       FROM ventas.pagos
                       WHERE id_sede=%s
                       ORDER BY id_pago DESC LIMIT %s""",
                    (sede_objetivo, limite_pagos),
                )
                pagos_sede = cur.fetchall()

            return {
                'id_sede': sede_objetivo,
                'rol_aplicado': rol_activo or (f'vista_sede_{sede_vendedor}' if sede_vendedor else 'cuenta_aplicacion'),
                'pedidos': pedidos_sede,
                'detalles': detalles_sede,
                'pagos': pagos_sede,
            }
    finally:
        restaurar_rol(conexion, rol_activo)


@router.get('/pedidos', summary='Listar pedidos por sede')
def pedidos(
    id_sede: int | None = Query(None, ge=1, le=4),
    limite: int = Query(5000, ge=1, le=10000),
    vendedor_sede: int | None = Query(None, ge=1, le=4),
    vendedor_sede_1: bool = Query(False),
    vendedor_sede_2: bool = Query(False),
    vendedor_sede_3: bool = Query(False),
    vendedor_sede_4: bool = Query(False),
    conexion: Any = Depends(get_connection),
):
    sede_vendedor = _resolver_sede_vendedor(
        vendedor_sede_1, vendedor_sede_2, vendedor_sede_3, vendedor_sede_4, vendedor_sede
    )
    rol_activo = aplicar_rol_sede(conexion, sede_vendedor)
    try:
        with conexion.cursor() as cur:
            if sede_vendedor is not None:
                if id_sede is not None and id_sede != sede_vendedor:
                    raise HTTPException(403, f'El vendedor de sede {sede_vendedor} solo puede consultar pedidos de su sede.')
                vista_pedidos = VISTAS_PEDIDOS[sede_vendedor]
                cur.execute(
                    f"""SELECT id_sede,id_pedido,id_almacen,id_cliente,id_empleado,fecha_pedido,estado
                        FROM {vista_pedidos}
                        ORDER BY id_pedido DESC LIMIT %s""",
                    (limite,),
                )
                return cur.fetchall()

            cur.execute(
                """SELECT id_sede,id_pedido,id_almacen,id_cliente,id_empleado,fecha_pedido,estado
                   FROM ventas.pedidos_venta
                   WHERE (%s::integer IS NULL OR id_sede=%s)
                   ORDER BY id_pedido DESC LIMIT %s""",
                (id_sede, id_sede, limite),
            )
            return cur.fetchall()
    finally:
        restaurar_rol(conexion, rol_activo)


@router.post('/pedidos', status_code=status.HTTP_201_CREATED, summary='Registrar pedido con sus detalles (vendedor de sede o global)')
def registrar_pedido(nuevo: PedidoNuevo, conexion: Any = Depends(get_connection)):
    sede_vendedor = nuevo.vendedor_sede
    if sede_vendedor is not None and nuevo.id_sede != sede_vendedor:
        raise HTTPException(
            403,
            f'El vendedor de sede {sede_vendedor} solo puede registrar pedidos para la sede {sede_vendedor}.',
        )

    rol_activo = aplicar_rol_sede(conexion, sede_vendedor)
    try:
        with conexion.cursor() as cur:
            if sede_vendedor is not None:
                vista_ped = VISTAS_PEDIDOS[sede_vendedor]
                vista_det = VISTAS_DETALLES[sede_vendedor]
                cur.execute(
                    f"""INSERT INTO {vista_ped}
                        (id_sede,id_almacen,id_cliente,id_empleado,fecha_pedido,estado)
                        VALUES (%s,%s,%s,%s,CURRENT_DATE,%s)
                        RETURNING id_sede,id_pedido,id_almacen,id_cliente,id_empleado,fecha_pedido,estado""",
                    (nuevo.id_sede, nuevo.id_almacen, nuevo.id_cliente, nuevo.id_empleado, nuevo.estado),
                )
                pedido_creado = cur.fetchone()
                detalles_creados = []
                for d in nuevo.detalles:
                    cur.execute(
                        f"""INSERT INTO {vista_det}
                            (id_sede,id_pedido,id_producto,cantidad,precio_unitario)
                            VALUES (%s,%s,%s,%s,%s)
                            RETURNING id_sede,id_pedido,id_producto,cantidad,precio_unitario,
                                      cantidad*precio_unitario AS subtotal""",
                        (pedido_creado['id_sede'], pedido_creado['id_pedido'], d.id_producto, d.cantidad, d.precio_unitario),
                    )
                    detalles_creados.append(cur.fetchone())
            else:
                cur.execute(
                    """INSERT INTO ventas.pedidos_venta
                       (id_sede,id_almacen,id_cliente,id_empleado,fecha_pedido,estado)
                       VALUES (%s,%s,%s,%s,CURRENT_DATE,%s)
                       RETURNING id_sede,id_pedido,id_almacen,id_cliente,id_empleado,fecha_pedido,estado""",
                    (nuevo.id_sede, nuevo.id_almacen, nuevo.id_cliente, nuevo.id_empleado, nuevo.estado),
                )
                pedido_creado = cur.fetchone()
                detalles_creados = []
                for d in nuevo.detalles:
                    cur.execute(
                        """INSERT INTO ventas.detalle_pedido
                           (id_sede,id_pedido,id_producto,cantidad,precio_unitario)
                           VALUES (%s,%s,%s,%s,%s)
                           RETURNING id_sede,id_pedido,id_producto,cantidad,precio_unitario,
                                     cantidad*precio_unitario AS subtotal""",
                        (pedido_creado['id_sede'], pedido_creado['id_pedido'], d.id_producto, d.cantidad, d.precio_unitario),
                    )
                    detalles_creados.append(cur.fetchone())

            return {
                'rol_aplicado': rol_activo or (f'vista_sede_{sede_vendedor}' if sede_vendedor else 'cuenta_aplicacion'),
                'pedido': pedido_creado,
                'detalles': detalles_creados,
            }
    finally:
        restaurar_rol(conexion, rol_activo)


@router.get('/pedidos/{id_sede}/{id_pedido}/detalle', summary='Ver productos vendidos del pedido')
def detalle(
    id_sede: int,
    id_pedido: int,
    vendedor_sede: int | None = Query(None, ge=1, le=4),
    vendedor_sede_1: bool = Query(False),
    vendedor_sede_2: bool = Query(False),
    vendedor_sede_3: bool = Query(False),
    vendedor_sede_4: bool = Query(False),
    conexion: Any = Depends(get_connection),
):
    sede_vendedor = _resolver_sede_vendedor(
        vendedor_sede_1, vendedor_sede_2, vendedor_sede_3, vendedor_sede_4, vendedor_sede
    )
    rol_activo = aplicar_rol_sede(conexion, sede_vendedor)
    try:
        with conexion.cursor() as cur:
            if sede_vendedor is not None:
                if id_sede != sede_vendedor:
                    raise HTTPException(403, f'El vendedor de sede {sede_vendedor} solo puede consultar detalles de su sede.')
                vista_detalles = VISTAS_DETALLES[sede_vendedor]
                cur.execute(
                    f"""SELECT id_sede,id_pedido,id_producto,cantidad,precio_unitario,
                               cantidad*precio_unitario AS subtotal
                        FROM {vista_detalles} WHERE id_pedido=%s
                        ORDER BY id_producto""",
                    (id_pedido,),
                )
                return cur.fetchall()

            cur.execute(
                """SELECT id_sede,id_pedido,id_producto,cantidad,precio_unitario,
                      cantidad*precio_unitario AS subtotal
                   FROM ventas.detalle_pedido WHERE id_sede=%s AND id_pedido=%s
                   ORDER BY id_producto""",
                (id_sede, id_pedido),
            )
            return cur.fetchall()
    finally:
        restaurar_rol(conexion, rol_activo)


@router.post(
    '/pedidos/{id_sede}/{id_pedido}/detalle',
    status_code=status.HTTP_201_CREATED,
    summary='Agregar un detalle de producto a un pedido existente (vendedor de sede o global)',
)
def registrar_detalle_pedido(
    id_sede: int,
    id_pedido: int,
    linea: LineaPedidoNueva,
    vendedor_sede: int | None = Query(None, ge=1, le=4),
    vendedor_sede_1: bool = Query(False),
    vendedor_sede_2: bool = Query(False),
    vendedor_sede_3: bool = Query(False),
    vendedor_sede_4: bool = Query(False),
    conexion: Any = Depends(get_connection),
):
    if id_sede not in (1, 2, 3, 4):
        raise HTTPException(400, 'La sede debe estar entre 1 y 4.')

    sede_vendedor = _resolver_sede_vendedor(
        vendedor_sede_1, vendedor_sede_2, vendedor_sede_3, vendedor_sede_4, vendedor_sede
    )
    if sede_vendedor is not None and id_sede != sede_vendedor:
        raise HTTPException(
            403,
            f'El vendedor de sede {sede_vendedor} solo puede registrar detalles en pedidos de su sede.',
        )

    rol_activo = aplicar_rol_sede(conexion, sede_vendedor)
    try:
        with conexion.cursor() as cur:
            if sede_vendedor is not None:
                vista_ped = VISTAS_PEDIDOS[sede_vendedor]
                vista_det = VISTAS_DETALLES[sede_vendedor]

                cur.execute(f'SELECT estado FROM {vista_ped} WHERE id_pedido=%s', (id_pedido,))
                pedido = cur.fetchone()
                if pedido is None:
                    raise HTTPException(404, f'No existe el pedido {id_pedido} en la sede {sede_vendedor}.')
                if pedido['estado'] == 'cancelado':
                    raise HTTPException(409, 'No se pueden agregar detalles a un pedido cancelado.')

                cur.execute(
                    f'SELECT 1 FROM {vista_det} WHERE id_pedido=%s AND id_producto=%s',
                    (id_pedido, linea.id_producto),
                )
                if cur.fetchone() is not None:
                    raise HTTPException(409, f'El producto {linea.id_producto} ya existe en este pedido.')

                cur.execute(
                    f"""INSERT INTO {vista_det}
                        (id_sede,id_pedido,id_producto,cantidad,precio_unitario)
                        VALUES (%s,%s,%s,%s,%s)
                        RETURNING id_sede,id_pedido,id_producto,cantidad,precio_unitario,
                                  cantidad*precio_unitario AS subtotal""",
                    (id_sede, id_pedido, linea.id_producto, linea.cantidad, linea.precio_unitario),
                )
                return cur.fetchone()

            cur.execute(
                'SELECT estado FROM ventas.pedidos_venta WHERE id_sede=%s AND id_pedido=%s',
                (id_sede, id_pedido),
            )
            pedido = cur.fetchone()
            if pedido is None:
                raise HTTPException(404, f'No existe el pedido {id_pedido} en la sede {id_sede}.')
            if pedido['estado'] == 'cancelado':
                raise HTTPException(409, 'No se pueden agregar detalles a un pedido cancelado.')

            cur.execute(
                'SELECT 1 FROM ventas.detalle_pedido WHERE id_sede=%s AND id_pedido=%s AND id_producto=%s',
                (id_sede, id_pedido, linea.id_producto),
            )
            if cur.fetchone() is not None:
                raise HTTPException(409, f'El producto {linea.id_producto} ya existe en este pedido.')

            cur.execute(
                """INSERT INTO ventas.detalle_pedido
                   (id_sede,id_pedido,id_producto,cantidad,precio_unitario)
                   VALUES (%s,%s,%s,%s,%s)
                   RETURNING id_sede,id_pedido,id_producto,cantidad,precio_unitario,
                             cantidad*precio_unitario AS subtotal""",
                (id_sede, id_pedido, linea.id_producto, linea.cantidad, linea.precio_unitario),
            )
            return cur.fetchone()
    finally:
        restaurar_rol(conexion, rol_activo)


@router.get('/pedidos-con-saldo', summary='Pedidos pendientes de recaudo para seleccionar un pago')
def pedidos_con_saldo(
    id_sede: int | None = Query(None, ge=1, le=4),
    vendedor_sede: int | None = Query(None, ge=1, le=4),
    limite: int = Query(100, ge=1, le=200),
    conexion: Any = Depends(get_connection),
):
    """Un pago parte de un pedido real con saldo, no de IDs escritos de memoria.

    Un vendedor consulta UNICAMENTE sus tres vistas por sede, elegidas por
    una lista blanca fija. Se agregan detalles y pagos por separado para evitar
    multiplicar importes en las relaciones 1:N.
    """
    if vendedor_sede is not None and id_sede is not None and id_sede != vendedor_sede:
        raise HTTPException(403, 'No puedes consultar pedidos con saldo de otra sede.')
    tabla_pedidos = VISTAS_PEDIDOS[vendedor_sede] if vendedor_sede else 'ventas.pedidos_venta'
    tabla_detalles = VISTAS_DETALLES[vendedor_sede] if vendedor_sede else 'ventas.detalle_pedido'
    tabla_pagos = VISTAS_PAGOS[vendedor_sede] if vendedor_sede else 'ventas.pagos'
    sede_aplicada = vendedor_sede if vendedor_sede is not None else id_sede
    with conexion.cursor() as cur:
        cur.execute(f"""
            WITH detalle AS (
                SELECT id_sede, id_pedido, SUM(cantidad * precio_unitario) AS total
                FROM {tabla_detalles}
                GROUP BY id_sede, id_pedido
            ),
            recaudo AS (
                SELECT id_sede, id_pedido,
                       SUM(valor) FILTER (WHERE estado = 'confirmado') AS pagado
                FROM {tabla_pagos}
                GROUP BY id_sede, id_pedido
            )
            SELECT p.id_sede, p.id_pedido, p.id_cliente, p.fecha_pedido,
                   p.estado, d.total,
                   COALESCE(r.pagado, 0) AS pagado,
                   (d.total - COALESCE(r.pagado, 0)) AS saldo
            FROM {tabla_pedidos} p
            JOIN detalle d USING (id_sede, id_pedido)
            LEFT JOIN recaudo r USING (id_sede, id_pedido)
            WHERE p.estado <> 'cancelado'
              AND (%s::integer IS NULL OR p.id_sede = %s)
              AND d.total > COALESCE(r.pagado, 0)
            ORDER BY p.fecha_pedido DESC, p.id_pedido DESC
            LIMIT %s
        """, (sede_aplicada, sede_aplicada, limite))
        return cur.fetchall()


@router.get('/pagos', summary='Consultar pagos confirmados y pendientes')
def pagos(
    limite: int = Query(5000, ge=1, le=10000),
    vendedor_sede: int | None = Query(None, ge=1, le=4),
    vendedor_sede_1: bool = Query(False),
    vendedor_sede_2: bool = Query(False),
    vendedor_sede_3: bool = Query(False),
    vendedor_sede_4: bool = Query(False),
    conexion: Any = Depends(get_connection),
):
    sede_vendedor = _resolver_sede_vendedor(
        vendedor_sede_1, vendedor_sede_2, vendedor_sede_3, vendedor_sede_4, vendedor_sede
    )
    rol_activo = aplicar_rol_sede(conexion, sede_vendedor)
    try:
        with conexion.cursor() as cur:
            if sede_vendedor is not None:
                vista_pagos = VISTAS_PAGOS[sede_vendedor]
                cur.execute(
                    f"""SELECT id_pago,id_sede,id_pedido,fecha_pago,valor,medio_pago,estado
                        FROM {vista_pagos} ORDER BY id_pago DESC LIMIT %s""",
                    (limite,),
                )
                return cur.fetchall()

            cur.execute(
                """SELECT id_pago,id_sede,id_pedido,fecha_pago,valor,medio_pago,estado
                   FROM ventas.pagos ORDER BY id_pago DESC LIMIT %s""",
                (limite,),
            )
            return cur.fetchall()
    finally:
        restaurar_rol(conexion, rol_activo)


@router.get('/devoluciones', summary='Consultar devoluciones de pedidos')
def devoluciones(
    limite: int = Query(5000, ge=1, le=10000),
    vendedor_sede: int | None = Query(None, ge=1, le=4),
    vendedor_sede_1: bool = Query(False),
    vendedor_sede_2: bool = Query(False),
    vendedor_sede_3: bool = Query(False),
    vendedor_sede_4: bool = Query(False),
    conexion: Any = Depends(get_connection),
):
    sede_vendedor = _resolver_sede_vendedor(
        vendedor_sede_1, vendedor_sede_2, vendedor_sede_3, vendedor_sede_4, vendedor_sede
    )
    if sede_vendedor is not None:
        raise HTTPException(
            403,
            f'El rol rol_vendedor_sede_{sede_vendedor} no tiene permisos sobre devoluciones en la base de datos.',
        )
    with conexion.cursor() as cur:
        cur.execute(
            """SELECT id_devolucion,id_sede,id_pedido,fecha_solicitud,motivo,estado
               FROM ventas.devoluciones ORDER BY id_devolucion DESC LIMIT %s""",
            (limite,),
        )
        return cur.fetchall()


@router.post('/pagos', status_code=status.HTTP_201_CREATED, summary='Registrar un pago: se valida pedido y saldo')
def registrar_pago(nuevo: PagoNuevo, conexion: Any = Depends(get_connection)):
    sede_vendedor = nuevo.vendedor_sede
    if sede_vendedor is not None and nuevo.id_sede != sede_vendedor:
        raise HTTPException(403, f'El vendedor de sede {sede_vendedor} solo puede registrar pagos en su sede.')

    tabla_pedidos = VISTAS_PEDIDOS[sede_vendedor] if sede_vendedor else 'ventas.pedidos_venta'
    tabla_detalles = VISTAS_DETALLES[sede_vendedor] if sede_vendedor else 'ventas.detalle_pedido'
    tabla_pagos = VISTAS_PAGOS[sede_vendedor] if sede_vendedor else 'ventas.pagos'
    with conexion.cursor() as cur:
        cur.execute(
            f"""SELECT estado FROM {tabla_pedidos}
               WHERE id_sede=%s AND id_pedido=%s FOR UPDATE""",
            (nuevo.id_sede, nuevo.id_pedido),
        )
        pedido = cur.fetchone()
        if pedido is None:
            raise HTTPException(404, 'No existe un pedido con esa sede y número.')
        if pedido['estado'] == 'cancelado':
            raise HTTPException(409, 'No se puede abonar un pedido cancelado.')
        cur.execute(
            f"""SELECT COALESCE(SUM(cantidad*precio_unitario),0) AS total
               FROM {tabla_detalles} WHERE id_sede=%s AND id_pedido=%s""",
            (nuevo.id_sede, nuevo.id_pedido),
        )
        total = Decimal(str(cur.fetchone()['total']))
        cur.execute(
            f"""SELECT COALESCE(SUM(valor),0) AS pagado
               FROM {tabla_pagos} WHERE id_sede=%s AND id_pedido=%s AND estado='confirmado' """,
            (nuevo.id_sede, nuevo.id_pedido),
        )
        pagado = Decimal(str(cur.fetchone()['pagado']))
        if total <= 0:
            raise HTTPException(409, 'El pedido no tiene detalles con importe positivo.')
        if nuevo.estado == 'confirmado' and pagado + nuevo.valor > total:
            raise HTTPException(409, f'El pago confirmado excede el saldo disponible ({total-pagado}).')

    if sede_vendedor is not None:
        vista_pagos = VISTAS_PAGOS[sede_vendedor]
        rol_activo = aplicar_rol_sede(conexion, sede_vendedor)
        try:
            with conexion.cursor() as cur:
                cur.execute(
                    f"""INSERT INTO {vista_pagos}
                        (id_sede,id_pedido,fecha_pago,valor,medio_pago,estado)
                        VALUES(%s,%s,CURRENT_DATE,%s,%s,%s)
                        RETURNING id_pago,id_sede,id_pedido,fecha_pago,valor,medio_pago,estado""",
                    (nuevo.id_sede, nuevo.id_pedido, nuevo.valor, nuevo.medio_pago, nuevo.estado),
                )
                return cur.fetchone()
        finally:
            restaurar_rol(conexion, rol_activo)

    with conexion.cursor() as cur:
        cur.execute(
            """INSERT INTO ventas.pagos
               (id_sede,id_pedido,fecha_pago,valor,medio_pago,estado)
               VALUES(%s,%s,CURRENT_DATE,%s,%s,%s)
               RETURNING id_pago,id_sede,id_pedido,fecha_pago,valor,medio_pago,estado""",
            (nuevo.id_sede, nuevo.id_pedido, nuevo.valor, nuevo.medio_pago, nuevo.estado),
        )
        return cur.fetchone()


@router.post(
    '/devoluciones',
    status_code=status.HTTP_201_CREATED,
    summary='Registrar una devolución con productos realmente vendidos',
)
def registrar_devolucion(nueva: DevolucionNueva, conexion: Any = Depends(get_connection)):
    if nueva.vendedor_sede is not None:
        raise HTTPException(
            403,
            f'El rol rol_vendedor_sede_{nueva.vendedor_sede} no tiene permisos para registrar devoluciones.',
        )

    with conexion.cursor() as cur:
        cur.execute(
            """SELECT estado FROM ventas.pedidos_venta
               WHERE id_sede=%s AND id_pedido=%s FOR UPDATE""",
            (nueva.id_sede, nueva.id_pedido),
        )
        pedido = cur.fetchone()
        if pedido is None:
            raise HTTPException(404, 'No existe el pedido en esa sede.')
        if pedido['estado'] not in ('completado', 'confirmado'):
            raise HTTPException(409, 'Solo se aceptan devoluciones de pedidos confirmados o completados.')
        cur.execute(
            """SELECT id_devolucion FROM ventas.devoluciones
               WHERE id_sede=%s AND id_pedido=%s""",
            (nueva.id_sede, nueva.id_pedido),
        )
        if cur.fetchone() is not None:
            raise HTTPException(409, 'Ya existe una devolución para este pedido.')
        cur.execute(
            """SELECT id_producto,cantidad FROM ventas.detalle_pedido
               WHERE id_sede=%s AND id_pedido=%s""",
            (nueva.id_sede, nueva.id_pedido),
        )
        vendidos = {int(f['id_producto']): int(f['cantidad']) for f in cur.fetchall()}
        for d in nueva.detalles:
            if d.id_producto not in vendidos:
                raise HTTPException(422, f'El producto {d.id_producto} no pertenece al pedido.')
            if d.cantidad > vendidos[d.id_producto]:
                raise HTTPException(
                    409,
                    f'No pueden devolverse más de {vendidos[d.id_producto]} unidades del producto {d.id_producto}.',
                )
        cur.execute(
            """INSERT INTO ventas.devoluciones
               (id_sede,id_pedido,fecha_solicitud,motivo,estado)
               VALUES(%s,%s,CURRENT_DATE,%s,'solicitada') RETURNING id_devolucion""",
            (nueva.id_sede, nueva.id_pedido, nueva.motivo.strip()),
        )
        id_dev = cur.fetchone()['id_devolucion']
        for d in nueva.detalles:
            cur.execute(
                """INSERT INTO ventas.detalle_devolucion
                   (id_devolucion,id_sede,id_pedido,id_producto,cantidad,condicion_producto)
                   VALUES (%s,%s,%s,%s,%s,%s)""",
                (id_dev, nueva.id_sede, nueva.id_pedido, d.id_producto, d.cantidad, d.condicion_producto),
            )
    return {
        'id_devolucion': id_dev,
        'id_sede': nueva.id_sede,
        'id_pedido': nueva.id_pedido,
        'detalles_registrados': len(nueva.detalles),
    }


app.include_router(router)

