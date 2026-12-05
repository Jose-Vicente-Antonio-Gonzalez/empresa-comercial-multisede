"""API de Catálogo y Terceros, conectada a bd_catalogo."""
from decimal import Decimal
from pathlib import Path
from typing import Any

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Query, status
from fastapi.responses import FileResponse

from app.db import get_connection
from app.modelos import (
    AlmacenActualizar,
    AlmacenNuevo,
    CategoriaActualizar,
    CategoriaNueva,
    ClienteActualizar,
    ClienteNuevo,
    Producto,
    ProductoActualizar,
    ProductoNuevo,
    ProveedorActualizar,
    ProveedorNuevo,
    ProveedorProductoAsociacion,
    SedeActualizar,
    SedeNueva,
)
from app.seguridad import verificar_api_key

app = FastAPI(
    title='Empresa Comercial | Catálogo y Terceros',
    description=(
        'API de consulta, inserción y actualización en '
        '**bd_catalogo**, alojada en Neon. '
        'Panel de gestión: **[/panel](/panel)**. '
        'Las rutas `/api/catalogo/*` requieren una clave de acceso X-API-Key.'
    ),
    version='0.3.0',
)


def _traducir_error_pg(exc: Exception, mensaje_23505: str, mensaje_23503: str) -> None:
    sqlstate = getattr(exc, 'sqlstate', None)
    if sqlstate == '23505':
        raise HTTPException(status_code=409, detail=mensaje_23505) from exc
    if sqlstate == '23503':
        raise HTTPException(status_code=422, detail=mensaje_23503) from exc


@app.get('/', tags=['Inicio'])
def inicio():
    return {
        'servicio': 'catalogo',
        'version': '0.3.0',
        'documentacion': '/docs',
        'panel_en_espanol': '/panel',
        'verificacion_conexion': '/salud/bd',
    }


@app.get('/panel', include_in_schema=False)
def panel():
    """La interfaz de uso diario está centralizada en React."""
    from fastapi.responses import RedirectResponse
    import os
    return RedirectResponse(os.getenv('PORTAL_PUBLIC_URL','http://127.0.0.1:8010'))


@app.get('/salud', tags=['Estado'], summary='Comprobar que FastAPI está encendido')
def salud():
    return {'estado': 'ok', 'servicio': 'catalogo'}


@app.get('/salud/bd', tags=['Estado'], summary='Comprobar conexión real con Neon')
def salud_bd(conexion: Any = Depends(get_connection)):
    with conexion.cursor() as cursor:
        cursor.execute('SELECT current_database() AS base')
        base = cursor.fetchone()['base']
        if base != 'bd_catalogo':
            raise HTTPException(status_code=503, detail='DATABASE_URL apunta a otra base, no a bd_catalogo.')
        cursor.execute('SELECT COUNT(*) AS productos FROM catalogo.productos')
        cantidad = cursor.fetchone()['productos']
    return {'conexion': 'ok', 'base': base, 'productos': cantidad}


router = APIRouter(
    prefix='/api/catalogo',
    tags=['Catálogo y terceros'],
    dependencies=[Depends(verificar_api_key)],
)


# --- SEDES ---
@router.get('/sedes', summary='Consultar las sedes de la empresa')
def consultar_sedes(conexion: Any = Depends(get_connection)):
    with conexion.cursor() as cursor:
        cursor.execute("""
            SELECT id_sede, nombre, ciudad, direccion, tipo_sede, estado
            FROM catalogo.sedes
            ORDER BY id_sede
        """)
        return cursor.fetchall()


@router.post('/sedes', status_code=status.HTTP_201_CREATED, summary='Registrar una sede nueva')
def registrar_sede(nueva: SedeNueva, conexion: Any = Depends(get_connection)):
    with conexion.cursor() as cursor:
        try:
            cursor.execute("""
                INSERT INTO catalogo.sedes (nombre, ciudad, direccion, tipo_sede, estado)
                VALUES (%s, %s, %s, %s, %s)
                RETURNING id_sede, nombre, ciudad, direccion, tipo_sede, estado
            """, (nueva.nombre, nueva.ciudad, nueva.direccion, nueva.tipo_sede, nueva.estado))
            return cursor.fetchone()
        except Exception as exc:
            _traducir_error_pg(exc, 'Ya existe una sede con ese nombre.', 'Dato inválido en sede.')
            raise


@router.put('/sedes/{id_sede}', summary='Actualizar una sede existente')
def actualizar_sede(id_sede: int, cambios: SedeActualizar, conexion: Any = Depends(get_connection)):
    campos = cambios.model_dump(exclude_none=True)
    if not campos:
        raise HTTPException(status_code=400, detail='No enviaste campos para actualizar.')
    sets = [f'{k} = %s' for k in campos]
    valores = list(campos.values()) + [id_sede]
    with conexion.cursor() as cursor:
        try:
            cursor.execute(f"""
                UPDATE catalogo.sedes
                SET {', '.join(sets)}
                WHERE id_sede = %s
                RETURNING id_sede, nombre, ciudad, direccion, tipo_sede, estado
            """, valores)
            fila = cursor.fetchone()
        except Exception as exc:
            _traducir_error_pg(exc, 'Ya existe otra sede con ese nombre.', 'Dato inválido en sede.')
            raise
    if fila is None:
        raise HTTPException(status_code=404, detail='No existe una sede con ese identificador.')
    return fila


# --- ALMACENES ---
@router.get('/almacenes', summary='Consultar almacenes asociados a sedes')
def consultar_almacenes(id_sede: int | None = Query(default=None, gt=0), conexion: Any = Depends(get_connection)):
    with conexion.cursor() as cursor:
        cursor.execute("""
            SELECT a.id_almacen, a.id_sede, s.nombre AS sede, a.nombre, a.tipo_almacen, a.estado
            FROM catalogo.almacenes AS a
            JOIN catalogo.sedes AS s ON s.id_sede = a.id_sede
            WHERE (%s::integer IS NULL OR a.id_sede = %s)
            ORDER BY a.id_almacen
        """, (id_sede, id_sede))
        return cursor.fetchall()


@router.post('/almacenes', status_code=status.HTTP_201_CREATED, summary='Registrar un almacén asociado a una sede')
def registrar_almacen(nuevo: AlmacenNuevo, conexion: Any = Depends(get_connection)):
    with conexion.cursor() as cursor:
        try:
            cursor.execute("""
                INSERT INTO catalogo.almacenes (id_sede, nombre, tipo_almacen, estado)
                VALUES (%s, %s, %s, %s)
                RETURNING id_almacen, id_sede, nombre, tipo_almacen, estado
            """, (nuevo.id_sede, nuevo.nombre, nuevo.tipo_almacen, nuevo.estado))
            return cursor.fetchone()
        except Exception as exc:
            _traducir_error_pg(
                exc,
                'Ya existe un almacén con ese nombre en la sede indicada.',
                'La sede indicada (id_sede) no existe en catalogo.sedes.',
            )
            raise


@router.put('/almacenes/{id_almacen}', summary='Actualizar un almacén existente')
def actualizar_almacen(id_almacen: int, cambios: AlmacenActualizar, conexion: Any = Depends(get_connection)):
    campos = cambios.model_dump(exclude_none=True)
    if not campos:
        raise HTTPException(status_code=400, detail='No enviaste campos para actualizar.')
    sets = [f'{k} = %s' for k in campos]
    valores = list(campos.values()) + [id_almacen]
    with conexion.cursor() as cursor:
        try:
            cursor.execute(f"""
                UPDATE catalogo.almacenes
                SET {', '.join(sets)}
                WHERE id_almacen = %s
                RETURNING id_almacen, id_sede, nombre, tipo_almacen, estado
            """, valores)
            fila = cursor.fetchone()
        except Exception as exc:
            _traducir_error_pg(
                exc,
                'Ya existe un almacén con ese nombre en esa sede.',
                'La sede indicada (id_sede) no existe en catalogo.sedes.',
            )
            raise
    if fila is None:
        raise HTTPException(status_code=404, detail='No existe un almacén con ese identificador.')
    return fila


# --- CATEGORÍAS ---
@router.get('/categorias', summary='Consultar categorías')
def consultar_categorias(conexion: Any = Depends(get_connection)):
    with conexion.cursor() as cursor:
        cursor.execute("""
            SELECT id_categoria, nombre, descripcion, estado
            FROM catalogo.categorias
            ORDER BY id_categoria
        """)
        return cursor.fetchall()


@router.post('/categorias', status_code=status.HTTP_201_CREATED, summary='Registrar una categoría nueva')
def registrar_categoria(nueva: CategoriaNueva, conexion: Any = Depends(get_connection)):
    with conexion.cursor() as cursor:
        try:
            cursor.execute("""
                INSERT INTO catalogo.categorias (nombre, descripcion, estado)
                VALUES (%s, %s, %s)
                RETURNING id_categoria, nombre, descripcion, estado
            """, (nueva.nombre, nueva.descripcion, nueva.estado))
            return cursor.fetchone()
        except Exception as exc:
            _traducir_error_pg(exc, 'Ya existe una categoría con ese nombre.', 'Dato inválido en categoría.')
            raise


@router.put('/categorias/{id_categoria}', summary='Actualizar una categoría existente')
def actualizar_categoria(id_categoria: int, cambios: CategoriaActualizar, conexion: Any = Depends(get_connection)):
    campos = cambios.model_dump(exclude_none=True)
    if not campos:
        raise HTTPException(status_code=400, detail='No enviaste campos para actualizar.')
    sets = [f'{k} = %s' for k in campos]
    valores = list(campos.values()) + [id_categoria]
    with conexion.cursor() as cursor:
        try:
            cursor.execute(f"""
                UPDATE catalogo.categorias
                SET {', '.join(sets)}
                WHERE id_categoria = %s
                RETURNING id_categoria, nombre, descripcion, estado
            """, valores)
            fila = cursor.fetchone()
        except Exception as exc:
            _traducir_error_pg(exc, 'Ya existe otra categoría con ese nombre.', 'Dato inválido en categoría.')
            raise
    if fila is None:
        raise HTTPException(status_code=404, detail='No existe una categoría con ese identificador.')
    return fila


# --- PROVEEDORES ---
@router.get('/proveedores', summary='Consultar proveedores')
def consultar_proveedores(conexion: Any = Depends(get_connection)):
    with conexion.cursor() as cursor:
        cursor.execute("""
            SELECT id_proveedor, identificacion, razon_social, ciudad, correo, telefono, estado
            FROM catalogo.proveedores
            ORDER BY id_proveedor
        """)
        return cursor.fetchall()


@router.post('/proveedores', status_code=status.HTTP_201_CREATED, summary='Registrar un proveedor nuevo')
def registrar_proveedor(nuevo: ProveedorNuevo, conexion: Any = Depends(get_connection)):
    with conexion.cursor() as cursor:
        try:
            cursor.execute("""
                INSERT INTO catalogo.proveedores (identificacion, razon_social, ciudad, correo, telefono, estado)
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING id_proveedor, identificacion, razon_social, ciudad, correo, telefono, estado
            """, (
                nuevo.identificacion,
                nuevo.razon_social,
                nuevo.ciudad,
                nuevo.correo,
                nuevo.telefono,
                nuevo.estado,
            ))
            return cursor.fetchone()
        except Exception as exc:
            _traducir_error_pg(exc, 'Ya existe un proveedor con esa identificación.', 'Dato inválido en proveedor.')
            raise


@router.put('/proveedores/{id_proveedor}', summary='Actualizar un proveedor existente')
def actualizar_proveedor(id_proveedor: int, cambios: ProveedorActualizar, conexion: Any = Depends(get_connection)):
    campos = cambios.model_dump(exclude_none=True)
    if not campos:
        raise HTTPException(status_code=400, detail='No enviaste campos para actualizar.')
    sets = [f'{k} = %s' for k in campos]
    valores = list(campos.values()) + [id_proveedor]
    with conexion.cursor() as cursor:
        try:
            cursor.execute(f"""
                UPDATE catalogo.proveedores
                SET {', '.join(sets)}
                WHERE id_proveedor = %s
                RETURNING id_proveedor, identificacion, razon_social, ciudad, correo, telefono, estado
            """, valores)
            fila = cursor.fetchone()
        except Exception as exc:
            _traducir_error_pg(exc, 'Ya existe otro proveedor con esa identificación.', 'Dato inválido en proveedor.')
            raise
    if fila is None:
        raise HTTPException(status_code=404, detail='No existe un proveedor con ese identificador.')
    return fila


# --- PRODUCTOS Y ASOCIACIÓN PROVEEDOR ---
@router.get('/productos', response_model=list[Producto], summary='Buscar productos por nombre o SKU')
def consultar_productos(
    busqueda: str = Query(default='', max_length=100, description='Nombre o SKU (ejemplo: SKU-0001)'),
    limite: int = Query(default=5000, ge=1, le=10000, description='Máximo de productos a consultar'),
    pagina: int = Query(default=1, ge=1, le=10000, description='Número de la página de resultados, empezando en 1'),
    conexion: Any = Depends(get_connection),
):
    patron = '%' + busqueda.strip() + '%'
    desplazamiento = (pagina - 1) * limite
    with conexion.cursor() as cursor:
        cursor.execute("""
            SELECT p.id_producto, p.sku, p.nombre, p.id_categoria,
                   c.nombre AS categoria, p.unidad_medida,
                   p.precio_lista, p.estado
            FROM catalogo.productos AS p
            JOIN catalogo.categorias AS c ON c.id_categoria = p.id_categoria
            WHERE p.nombre ILIKE %s OR p.sku ILIKE %s
            ORDER BY p.id_producto
            LIMIT %s OFFSET %s
        """, (patron, patron, limite, desplazamiento))
        return cursor.fetchall()


@router.get('/productos/{id_producto}', response_model=Producto, summary='Buscar un producto por su identificador')
def consultar_producto(id_producto: int, conexion: Any = Depends(get_connection)):
    with conexion.cursor() as cursor:
        cursor.execute("""
            SELECT p.id_producto, p.sku, p.nombre, p.id_categoria,
                   c.nombre AS categoria, p.unidad_medida,
                   p.precio_lista, p.estado
            FROM catalogo.productos AS p
            JOIN catalogo.categorias AS c ON c.id_categoria = p.id_categoria
            WHERE p.id_producto = %s
        """, (id_producto,))
        producto = cursor.fetchone()
    if producto is None:
        raise HTTPException(status_code=404, detail='No existe ningún producto con ese identificador.')
    return producto


@router.get('/productos/{id_producto}/proveedores', summary='Consultar proveedores asociados a un producto')
def consultar_proveedores_producto(id_producto: int, conexion: Any = Depends(get_connection)):
    with conexion.cursor() as cursor:
        cursor.execute("""
            SELECT pp.id_producto, pp.id_proveedor, pr.identificacion, pr.razon_social,
                   pp.costo_referencia, pp.plazo_entrega_dias
            FROM catalogo.producto_proveedor AS pp
            JOIN catalogo.proveedores AS pr ON pr.id_proveedor = pp.id_proveedor
            WHERE pp.id_producto = %s
            ORDER BY pp.id_proveedor
        """, (id_producto,))
        return cursor.fetchall()


@router.post('/productos', status_code=status.HTTP_201_CREATED, summary='Registrar un producto nuevo (y opcionalmente asociar proveedor)')
def registrar_producto(nuevo: ProductoNuevo, conexion: Any = Depends(get_connection)):
    with conexion.cursor() as cursor:
        try:
            cursor.execute("""
                INSERT INTO catalogo.productos
                    (sku, nombre, id_categoria, unidad_medida, precio_lista, estado)
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING id_producto, sku, nombre, id_categoria, unidad_medida, precio_lista, estado
            """, (
                nuevo.sku.upper(), nuevo.nombre, nuevo.id_categoria,
                nuevo.unidad_medida, nuevo.precio_lista, nuevo.estado,
            ))
            creado = cursor.fetchone()
            asociacion = None
            if nuevo.id_proveedor is not None:
                costo = nuevo.costo_referencia if nuevo.costo_referencia is not None else (nuevo.precio_lista * Decimal('0.65')).quantize(Decimal('0.01'))
                plazo = nuevo.plazo_entrega_dias if nuevo.plazo_entrega_dias is not None else 5
                cursor.execute("""
                    INSERT INTO catalogo.producto_proveedor
                        (id_producto, id_proveedor, costo_referencia, plazo_entrega_dias)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (id_producto, id_proveedor) DO UPDATE
                    SET costo_referencia = EXCLUDED.costo_referencia,
                        plazo_entrega_dias = EXCLUDED.plazo_entrega_dias
                    RETURNING id_producto, id_proveedor, costo_referencia, plazo_entrega_dias
                """, (creado['id_producto'], nuevo.id_proveedor, costo, plazo))
                asociacion = cursor.fetchone()
        except Exception as exc:
            _traducir_error_pg(
                exc,
                'El código SKU ya está registrado.',
                'La categoría o el proveedor indicado no existen.',
            )
            raise
    return {'producto': creado, 'proveedor_asociado': asociacion}


@router.put('/productos/{id_producto}', summary='Actualizar un producto existente y/o su relación con proveedor')
def actualizar_producto(id_producto: int, cambios: ProductoActualizar, conexion: Any = Depends(get_connection)):
    datos_prod = cambios.model_dump(
        include={'sku', 'nombre', 'id_categoria', 'unidad_medida', 'precio_lista', 'estado'},
        exclude_none=True,
    )
    if 'sku' in datos_prod:
        datos_prod['sku'] = datos_prod['sku'].upper()

    with conexion.cursor() as cursor:
        try:
            if datos_prod:
                sets = [f'{k} = %s' for k in datos_prod]
                valores = list(datos_prod.values()) + [id_producto]
                cursor.execute(f"""
                    UPDATE catalogo.productos
                    SET {', '.join(sets)}
                    WHERE id_producto = %s
                    RETURNING id_producto, sku, nombre, id_categoria, unidad_medida, precio_lista, estado
                """, valores)
                fila_prod = cursor.fetchone()
                if fila_prod is None:
                    raise HTTPException(status_code=404, detail='No existe ningún producto con ese identificador.')
            else:
                cursor.execute("""
                    SELECT id_producto, sku, nombre, id_categoria, unidad_medida, precio_lista, estado
                    FROM catalogo.productos
                    WHERE id_producto = %s
                """, (id_producto,))
                fila_prod = cursor.fetchone()
                if fila_prod is None:
                    raise HTTPException(status_code=404, detail='No existe ningún producto con ese identificador.')

            asociacion = None
            if cambios.id_proveedor is not None:
                costo = cambios.costo_referencia if cambios.costo_referencia is not None else (fila_prod['precio_lista'] * Decimal('0.65')).quantize(Decimal('0.01'))
                plazo = cambios.plazo_entrega_dias if cambios.plazo_entrega_dias is not None else 5
                cursor.execute("""
                    INSERT INTO catalogo.producto_proveedor
                        (id_producto, id_proveedor, costo_referencia, plazo_entrega_dias)
                    VALUES (%s, %s, %s, %s)
                    ON CONFLICT (id_producto, id_proveedor) DO UPDATE
                    SET costo_referencia = EXCLUDED.costo_referencia,
                        plazo_entrega_dias = EXCLUDED.plazo_entrega_dias
                    RETURNING id_producto, id_proveedor, costo_referencia, plazo_entrega_dias
                """, (id_producto, cambios.id_proveedor, costo, plazo))
                asociacion = cursor.fetchone()
        except HTTPException:
            raise
        except Exception as exc:
            _traducir_error_pg(
                exc,
                'El código SKU ya está registrado en otro producto.',
                'La categoría o el proveedor indicado no existen.',
            )
            raise
    return {'producto': fila_prod, 'proveedor_asociado': asociacion}


@router.post('/productos/{id_producto}/proveedores', status_code=status.HTTP_201_CREATED, summary='Asociar o actualizar un proveedor a un producto')
def asociar_proveedor_producto(
    id_producto: int,
    asoc: ProveedorProductoAsociacion,
    conexion: Any = Depends(get_connection),
):
    with conexion.cursor() as cursor:
        cursor.execute('SELECT 1 FROM catalogo.productos WHERE id_producto = %s', (id_producto,))
        if cursor.fetchone() is None:
            raise HTTPException(status_code=404, detail='No existe ningún producto con ese identificador.')
        try:
            cursor.execute("""
                INSERT INTO catalogo.producto_proveedor
                    (id_producto, id_proveedor, costo_referencia, plazo_entrega_dias)
                VALUES (%s, %s, %s, %s)
                ON CONFLICT (id_producto, id_proveedor) DO UPDATE
                SET costo_referencia = EXCLUDED.costo_referencia,
                    plazo_entrega_dias = EXCLUDED.plazo_entrega_dias
                RETURNING id_producto, id_proveedor, costo_referencia, plazo_entrega_dias
            """, (id_producto, asoc.id_proveedor, asoc.costo_referencia, asoc.plazo_entrega_dias))
            return cursor.fetchone()
        except Exception as exc:
            _traducir_error_pg(exc, 'Conflicto en relación producto-proveedor.', 'El proveedor indicado no existe.')
            raise


# --- CLIENTES ---
@router.get('/clientes', summary='Consultar clientes')
def consultar_clientes(
    busqueda: str = Query(default='', max_length=120),
    limite: int = Query(default=5000, ge=1, le=10000),
    conexion: Any = Depends(get_connection),
):
    patron = '%' + busqueda.strip() + '%'
    with conexion.cursor() as cursor:
        cursor.execute("""
            SELECT id_cliente, tipo_documento, num_documento, nombre_completo, correo, telefono, estado
            FROM catalogo.clientes
            WHERE nombre_completo ILIKE %s OR num_documento ILIKE %s
            ORDER BY id_cliente
            LIMIT %s
        """, (patron, patron, limite))
        return cursor.fetchall()


@router.post('/clientes', status_code=status.HTTP_201_CREATED, summary='Registrar un cliente nuevo')
def registrar_cliente(nuevo: ClienteNuevo, conexion: Any = Depends(get_connection)):
    with conexion.cursor() as cursor:
        try:
            cursor.execute("""
                INSERT INTO catalogo.clientes
                    (tipo_documento, num_documento, nombre_completo, correo, telefono, estado)
                VALUES (%s, %s, %s, %s, %s, %s)
                RETURNING id_cliente, tipo_documento, num_documento, nombre_completo, correo, telefono, estado
            """, (
                nuevo.tipo_documento.upper(),
                nuevo.num_documento,
                nuevo.nombre_completo,
                nuevo.correo,
                nuevo.telefono,
                nuevo.estado,
            ))
            return cursor.fetchone()
        except Exception as exc:
            _traducir_error_pg(
                exc,
                'Ya existe un cliente registrado con ese tipo y número de documento.',
                'Dato inválido en cliente.',
            )
            raise


@router.put('/clientes/{id_cliente}', summary='Actualizar un cliente existente')
def actualizar_cliente(id_cliente: int, cambios: ClienteActualizar, conexion: Any = Depends(get_connection)):
    campos = cambios.model_dump(exclude_none=True)
    if not campos:
        raise HTTPException(status_code=400, detail='No enviaste campos para actualizar.')
    if 'tipo_documento' in campos:
        campos['tipo_documento'] = campos['tipo_documento'].upper()
    sets = [f'{k} = %s' for k in campos]
    valores = list(campos.values()) + [id_cliente]
    with conexion.cursor() as cursor:
        try:
            cursor.execute(f"""
                UPDATE catalogo.clientes
                SET {', '.join(sets)}
                WHERE id_cliente = %s
                RETURNING id_cliente, tipo_documento, num_documento, nombre_completo, correo, telefono, estado
            """, valores)
            fila = cursor.fetchone()
        except Exception as exc:
            _traducir_error_pg(
                exc,
                'Ya existe otro cliente con ese tipo y número de documento.',
                'Dato inválido en cliente.',
            )
            raise
    if fila is None:
        raise HTTPException(status_code=404, detail='No existe un cliente con ese identificador.')
    return fila


app.include_router(router)


