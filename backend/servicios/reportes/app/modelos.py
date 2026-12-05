"""Reportes no recibe formularios de escritura: solo lee las vistas y consultas analíticas."""
from typing import Literal
from pydantic import BaseModel, Field

VISTAS = {
    'vista_inventario_por_sede': 'Inventario por sede y producto',
    'vista_alertas_reabastecimiento': 'Alertas de reabastecimiento',
    'vista_productos_sin_inventario': 'Productos sin registro en una sede',
    'vista_ventas_mensuales_por_sede': 'Ventas mensuales por sede',
    'vista_pedidos_pendientes': 'Pedidos pendientes',
    'vista_saldos_pendientes': 'Saldos pendientes',
    'vista_compras_pendientes': 'Compras pendientes de recibir',
    'vista_transferencias_en_transito': 'Transferencias en tránsito',
    'vista_devoluciones_por_producto': 'Devoluciones por producto',
    'vista_reporte_corporativo': 'Consolidado corporativo',
}

NombreVista = Literal[
    'vista_inventario_por_sede',
    'vista_alertas_reabastecimiento',
    'vista_productos_sin_inventario',
    'vista_ventas_mensuales_por_sede',
    'vista_pedidos_pendientes',
    'vista_saldos_pendientes',
    'vista_compras_pendientes',
    'vista_transferencias_en_transito',
    'vista_devoluciones_por_producto',
    'vista_reporte_corporativo',
]

CONSULTAS_PREDEFINIDAS: dict[str, dict[str, str]] = {
    'Q01': {
        'titulo': 'Q01 · Inventario por producto y sede',
        'descripcion': 'Inventario por producto y sede con valorización estimada',
        'sql': """
            SELECT sede, almacen, producto, categoria, existencia_actual, stock_minimo, valorizacion_estimada
            FROM reportes.vista_inventario_por_sede
            ORDER BY sede, producto
        """,
    },
    'Q02': {
        'titulo': 'Q02 · Alertas de reabastecimiento',
        'descripcion': 'Productos con existencia cero o inferior al stock mínimo',
        'sql': """
            SELECT sede, almacen, producto, existencia_actual, stock_minimo, unidades_faltantes
            FROM reportes.vista_alertas_reabastecimiento
            ORDER BY unidades_faltantes DESC, sede, producto
        """,
    },
    'Q03': {
        'titulo': 'Q03 · Productos activos sin inventario en una sede',
        'descripcion': 'Productos activos sin registro en el inventario de una sede',
        'sql': """
            SELECT sede, sku, producto
            FROM reportes.vista_productos_sin_inventario
            ORDER BY sede, sku
        """,
    },
    'Q04': {
        'titulo': 'Q04 · Top 5 productos más vendidos por sede y mes',
        'descripcion': 'Cinco productos más vendidos por sede y mes con ROW_NUMBER()',
        'sql': """
            WITH unidades AS (
                SELECT v.id_sede, DATE_TRUNC('month', v.fecha_pedido)::DATE AS mes, d.id_producto,
                       SUM(d.cantidad) AS unidades_vendidas
                FROM fuentes.ventas_pedidos_venta v
                JOIN fuentes.ventas_detalle_pedido d USING (id_sede, id_pedido)
                WHERE v.estado IN ('confirmado', 'completado')
                GROUP BY v.id_sede, DATE_TRUNC('month', v.fecha_pedido)::DATE, d.id_producto
            ), ordenados AS (
                SELECT u.*, ROW_NUMBER() OVER (
                    PARTITION BY u.id_sede, u.mes ORDER BY u.unidades_vendidas DESC, u.id_producto
                ) AS puesto
                FROM unidades u
            )
            SELECT s.nombre AS sede, o.mes, p.nombre AS producto, o.unidades_vendidas, o.puesto
            FROM ordenados o
            JOIN fuentes.catalogo_sedes s ON s.id_sede = o.id_sede
            JOIN fuentes.catalogo_productos p ON p.id_producto = o.id_producto
            WHERE o.puesto <= 5
            ORDER BY s.nombre, o.mes, o.puesto
        """,
    },
    'Q05': {
        'titulo': 'Q05 · Ventas mensuales y variación vs mes anterior',
        'descripcion': 'Ventas mensuales por sede y variación porcentual con LAG()',
        'sql': """
            WITH historial AS (
                SELECT v.*, LAG(v.total_ventas) OVER (PARTITION BY v.id_sede ORDER BY v.mes) AS anterior
                FROM reportes.vista_ventas_mensuales_por_sede v
            )
            SELECT sede, mes, total_ventas, anterior,
                   ROUND(100 * (total_ventas - anterior) / NULLIF(anterior, 0), 2) AS variacion_pct
            FROM historial
            ORDER BY sede, mes
        """,
    },
    'Q06': {
        'titulo': 'Q06 · Clientes con compras en 2 o más sedes',
        'descripcion': 'Clientes con compras confirmadas en dos o más sedes (HAVING)',
        'sql': """
            SELECT c.id_cliente, c.nombre_completo, COUNT(DISTINCT v.id_sede) AS sedes_visitadas,
                   STRING_AGG(DISTINCT s.nombre, ', ' ORDER BY s.nombre) AS nombres_sedes,
                   SUM(d.cantidad * d.precio_unitario)::NUMERIC(16,2) AS total_comprado
            FROM fuentes.ventas_pedidos_venta v
            JOIN fuentes.ventas_detalle_pedido d USING (id_sede, id_pedido)
            JOIN fuentes.catalogo_clientes c ON c.id_cliente = v.id_cliente
            JOIN fuentes.catalogo_sedes s ON s.id_sede = v.id_sede
            WHERE v.estado IN ('confirmado', 'completado')
            GROUP BY c.id_cliente, c.nombre_completo
            HAVING COUNT(DISTINCT v.id_sede) >= 2
            ORDER BY sedes_visitadas DESC, total_comprado DESC
        """,
    },
    'Q07': {
        'titulo': 'Q07 · Saldos pendientes de pedidos',
        'descripcion': 'Saldo real separando detalle y pagos confirmados',
        'sql': """
            SELECT id_sede, id_pedido, cliente, estado, valor_total, pagos_confirmados, saldo_pendiente
            FROM reportes.vista_saldos_pendientes
            WHERE saldo_pendiente > 0
            ORDER BY saldo_pendiente DESC
        """,
    },
    'Q08': {
        'titulo': 'Q08 · Pedidos con 3 o más productos diferentes',
        'descripcion': 'Pedidos con tres o más productos distintos',
        'sql': """
            SELECT v.id_sede, v.id_pedido, COUNT(DISTINCT d.id_producto) AS productos_diferentes,
                   SUM(d.cantidad) AS unidades,
                   SUM(d.cantidad * d.precio_unitario)::NUMERIC(16,2) AS importe
            FROM fuentes.ventas_pedidos_venta v
            JOIN fuentes.ventas_detalle_pedido d USING (id_sede, id_pedido)
            GROUP BY v.id_sede, v.id_pedido
            HAVING COUNT(DISTINCT d.id_producto) >= 3
            ORDER BY productos_diferentes DESC, v.id_sede, v.id_pedido
        """,
    },
    'Q09': {
        'titulo': 'Q09 · Pedidos pendientes antiguos (> 30 días)',
        'descripcion': 'Pedidos pendientes con más de 30 días de antigüedad',
        'sql': """
            SELECT sede, id_pedido, cliente, fecha_pedido, dias_pendiente, total_pedido
            FROM reportes.vista_pedidos_pendientes
            WHERE dias_pendiente > 30
            ORDER BY dias_pendiente DESC
        """,
    },
    'Q10': {
        'titulo': 'Q10 · Demanda pendiente superior a existencia en almacén',
        'descripcion': 'Pedidos pendientes cuya cantidad supera la existencia disponible',
        'sql': """
            SELECT v.id_sede, v.id_pedido, d.id_producto, p.nombre AS producto,
                   d.cantidad AS solicitado, COALESCE(i.existencia_actual, 0) AS disponible,
                   d.cantidad - COALESCE(i.existencia_actual, 0) AS faltante
            FROM fuentes.ventas_pedidos_venta v
            JOIN fuentes.ventas_detalle_pedido d USING (id_sede, id_pedido)
            JOIN fuentes.catalogo_productos p ON p.id_producto = d.id_producto
            LEFT JOIN fuentes.inventarios_inventarios i
              ON i.id_sede = v.id_sede AND i.id_almacen = v.id_almacen AND i.id_producto = d.id_producto
            WHERE v.estado = 'pendiente' AND d.cantidad > COALESCE(i.existencia_actual, 0)
            ORDER BY faltante DESC
        """,
    },
    'Q11': {
        'titulo': 'Q11 · Cumplimiento de proveedores',
        'descripcion': 'Órdenes completas en plazo y retraso promedio en días',
        'sql': """
            WITH solicitado AS (
                SELECT id_orden_compra, SUM(cantidad_solicitada) AS unidades_pedidas
                FROM fuentes.compras_detalle_orden_compra
                GROUP BY id_orden_compra
            ), recibido AS (
                SELECT r.id_orden_compra, SUM(dr.cantidad_recibida) AS unidades_recibidas,
                       MAX(r.fecha_recepcion) AS ultima_recepcion
                FROM fuentes.compras_recepciones_compra r
                JOIN fuentes.compras_detalle_recepcion dr
                  ON dr.id_recepcion = r.id_recepcion AND dr.id_orden_compra = r.id_orden_compra
                WHERE r.estado = 'confirmada'
                GROUP BY r.id_orden_compra
            )
            SELECT pr.razon_social AS proveedor, COUNT(*) AS total_ordenes,
                   COUNT(*) FILTER (
                       WHERE COALESCE(r.unidades_recibidas, 0) >= s.unidades_pedidas
                         AND r.ultima_recepcion <= oc.fecha_estimada
                   ) AS completas_en_plazo,
                   ROUND(AVG(GREATEST(r.ultima_recepcion - oc.fecha_estimada, 0)) FILTER (
                       WHERE COALESCE(r.unidades_recibidas, 0) >= s.unidades_pedidas
                   ), 2) AS retraso_promedio_dias
            FROM fuentes.compras_ordenes_compra oc
            JOIN fuentes.catalogo_proveedores pr ON pr.id_proveedor = oc.id_proveedor
            JOIN solicitado s USING (id_orden_compra)
            LEFT JOIN recibido r USING (id_orden_compra)
            WHERE oc.estado <> 'cancelada'
            GROUP BY pr.id_proveedor, pr.razon_social
            ORDER BY proveedor
        """,
    },
    'Q12': {
        'titulo': 'Q12 · Órdenes con cantidades pendientes de recibir',
        'descripcion': 'Compras solicitadas menos cantidades recibidas confirmadas',
        'sql': """
            SELECT id_orden_compra, proveedor, producto, cantidad_solicitada, cantidad_recibida, cantidad_pendiente
            FROM reportes.vista_compras_pendientes
            ORDER BY id_orden_compra, producto
        """,
    },
    'Q13': {
        'titulo': 'Q13 · Transferencias despachadas en tránsito',
        'descripcion': 'Transferencias en estado despachada sin fecha de recepción',
        'sql': """
            SELECT id_transferencia, sede_origen, sede_destino, producto,
                   cantidad_enviada, fecha_despacho, dias_en_transito
            FROM reportes.vista_transferencias_en_transito
            ORDER BY dias_en_transito DESC, id_transferencia
        """,
    },
    'Q14': {
        'titulo': 'Q14 · Diferencias físicas en transferencias recibidas',
        'descripcion': 'Comparación entre cantidad enviada y recibida en transferencias recibidas',
        'sql': """
            SELECT t.id_transferencia, p.nombre AS producto,
                   d.cantidad_enviada, d.cantidad_recibida,
                   d.cantidad_enviada - d.cantidad_recibida AS unidades_diferencia
            FROM fuentes.inventarios_transferencias t
            JOIN fuentes.inventarios_detalle_transferencia d USING (id_transferencia)
            JOIN fuentes.catalogo_productos p ON p.id_producto = d.id_producto
            WHERE t.estado = 'recibida' AND d.cantidad_enviada <> d.cantidad_recibida
            ORDER BY t.id_transferencia, producto
        """,
    },
    'Q15': {
        'titulo': 'Q15 · Posibles redistribuciones entre sedes',
        'descripcion': 'Sedes con excedente frente a sedes con déficit por producto',
        'sql': """
            WITH por_sede AS (
                SELECT id_sede, id_producto, SUM(existencia_actual) AS existencia,
                       SUM(stock_minimo) AS minimo
                FROM fuentes.inventarios_inventarios
                GROUP BY id_sede, id_producto
            )
            SELECT so.nombre AS sede_origen, sd.nombre AS sede_destino, p.nombre AS producto,
                   a.existencia - a.minimo AS excedente, b.minimo - b.existencia AS faltante,
                   LEAST(a.existencia - a.minimo, b.minimo - b.existencia) AS cantidad_sugerida
            FROM por_sede a
            JOIN por_sede b ON a.id_producto = b.id_producto AND a.id_sede <> b.id_sede
            JOIN fuentes.catalogo_sedes so ON so.id_sede = a.id_sede
            JOIN fuentes.catalogo_sedes sd ON sd.id_sede = b.id_sede
            JOIN fuentes.catalogo_productos p ON p.id_producto = a.id_producto
            WHERE a.existencia > a.minimo AND b.existencia < b.minimo
            ORDER BY cantidad_sugerida DESC, producto
        """,
    },
    'Q16': {
        'titulo': 'Q16 · Stock positivo sin ventas en los últimos 90 días',
        'descripcion': 'Productos activos con existencia > 0 sin ventas confirmadas en 90 días',
        'sql': """
            SELECT DISTINCT p.id_producto, p.nombre AS producto
            FROM fuentes.catalogo_productos p
            JOIN fuentes.inventarios_inventarios i ON i.id_producto = p.id_producto
            WHERE p.estado = 'activo' AND i.existencia_actual > 0
              AND NOT EXISTS (
                  SELECT 1
                  FROM fuentes.ventas_pedidos_venta v
                  JOIN fuentes.ventas_detalle_pedido d USING (id_sede, id_pedido)
                  WHERE d.id_producto = p.id_producto
                    AND v.estado IN ('confirmado', 'completado')
                    AND v.fecha_pedido >= CURRENT_DATE - 90
              )
            ORDER BY producto
        """,
    },
    'Q17': {
        'titulo': 'Q17 · Devoluciones y porcentaje vs ventas por mes',
        'descripcion': 'Unidades vendidas frente a devueltas por mes, producto y categoría',
        'sql': """
            WITH vendidos AS (
                SELECT DATE_TRUNC('month', v.fecha_pedido)::DATE AS mes, d.id_producto,
                       SUM(d.cantidad) AS unidades_vendidas
                FROM fuentes.ventas_pedidos_venta v
                JOIN fuentes.ventas_detalle_pedido d USING (id_sede, id_pedido)
                WHERE v.estado IN ('confirmado', 'completado')
                GROUP BY DATE_TRUNC('month', v.fecha_pedido)::DATE, d.id_producto
            ), devueltos AS (
                SELECT mes, id_producto, unidades_devueltas
                FROM reportes.vista_devoluciones_por_producto
            )
            SELECT COALESCE(v.mes, d.mes) AS mes, p.nombre AS producto, c.nombre AS categoria,
                   COALESCE(v.unidades_vendidas, 0) AS unidades_vendidas,
                   COALESCE(d.unidades_devueltas, 0) AS unidades_devueltas,
                   ROUND(100.0 * COALESCE(d.unidades_devueltas, 0) / NULLIF(v.unidades_vendidas, 0), 2)
                     AS porcentaje_devolucion
            FROM vendidos v
            FULL JOIN devueltos d ON v.mes = d.mes AND v.id_producto = d.id_producto
            JOIN fuentes.catalogo_productos p ON p.id_producto = COALESCE(v.id_producto, d.id_producto)
            JOIN fuentes.catalogo_categorias c ON c.id_categoria = p.id_categoria
            ORDER BY mes, producto
        """,
    },
    'Q18': {
        'titulo': 'Q18 · Comparación de surtido entre sedes 1 y 2',
        'descripcion': 'Productos exclusivos de sede 1 vs compartidos con sede 2',
        'sql': """
            WITH solo_sede_1 AS (
                SELECT id_producto FROM fuentes.inventarios_inventarios WHERE id_sede = 1
                EXCEPT
                SELECT id_producto FROM fuentes.inventarios_inventarios WHERE id_sede = 2
            ), ambas AS (
                SELECT id_producto FROM fuentes.inventarios_inventarios WHERE id_sede = 1
                INTERSECT
                SELECT id_producto FROM fuentes.inventarios_inventarios WHERE id_sede = 2
            ), comparacion AS (
                SELECT 'solo_sede_1' AS tipo, id_producto FROM solo_sede_1
                UNION ALL
                SELECT 'en_ambas', id_producto FROM ambas
            )
            SELECT c.tipo, p.nombre AS producto, p.sku
            FROM comparacion c
            JOIN fuentes.catalogo_productos p ON p.id_producto = c.id_producto
            ORDER BY tipo, sku
        """,
    },
    'Q19': {
        'titulo': 'Q19 · Ranking de ventas por empleado y sede',
        'descripcion': 'Ranking de empleados por sede con RANK()',
        'sql': """
            WITH por_empleado AS (
                SELECT v.id_sede, v.id_empleado,
                       SUM(d.cantidad * d.precio_unitario)::NUMERIC(16,2) AS total_vendido
                FROM fuentes.ventas_pedidos_venta v
                JOIN fuentes.ventas_detalle_pedido d USING (id_sede, id_pedido)
                WHERE v.estado IN ('confirmado', 'completado')
                GROUP BY v.id_sede, v.id_empleado
            )
            SELECT s.nombre AS sede, e.nombre_completo AS empleado, p.total_vendido,
                   RANK() OVER (PARTITION BY p.id_sede ORDER BY p.total_vendido DESC) AS puesto
            FROM por_empleado p
            JOIN fuentes.identidad_empleados e ON e.id_empleado = p.id_empleado
            JOIN fuentes.catalogo_sedes s ON s.id_sede = p.id_sede
            ORDER BY sede, puesto
        """,
    },
    'Q20': {
        'titulo': 'Q20 · Consolidado corporativo por sede',
        'descripcion': 'Consolidado de inventarios, ventas, compras y transferencias por sede',
        'sql': """
            SELECT *
            FROM reportes.vista_reporte_corporativo
            ORDER BY id_sede
        """,
    },
}


class ConsultaPersonalizada(BaseModel):
    sql: str = Field(min_length=8, max_length=4000, description='Consulta SELECT/WITH de solo lectura sobre esquemas reportes o fuentes')
    max_filas: int = Field(default=5000, ge=1, le=10000, description='Máximo total de filas a recuperar en el resultado completo')