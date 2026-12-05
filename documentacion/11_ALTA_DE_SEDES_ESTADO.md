# Nuevas sedes: alcance real y ampliación pendiente

La versión actual tiene **seis bases Neon** y dos conjuntos operacionalmente particionados con particiones LIST para los identificadores de sede 1, 2, 3 y 4: `inventarios.inventarios` y `ventas.pedidos_venta`.

**Qué hace la nueva interfaz:** el administrador general utiliza Usuarios y sedes > Preparar sede. La Pasarela crea un registro `catalogo.sedes` con estado `inactiva` y un registro `catalogo.almacenes` con estado `inactivo`. Los dos registros se crean mediante la API de Catálogo. Si falla la segunda operación, la Pasarela informa que la sede ya fue creada y no oculta el estado parcial.

**Qué NO hace todavía:** crear particiones PostgreSQL adicionales, vistas de vendedor, roles SQL, permisos de lectura y escritura por nueva sede, ni ajustar los filtros fijos 1–4 de los servicios actuales. Por eso no debes intentar vender ni actualizar inventarios de la sede nueva todavía.

Para habilitar una quinta sede en una siguiente fase se requiere:

1. Decidir su `id_sede` definitivo en Catálogo y comprobar almacenes.
2. Agregar particiones físicas `inventarios.inventarios_sede_N` y `ventas.pedidos_sede_N` bajo sus tablas padre.
3. Crear las tres vistas `ventas.vendedor_pedidos_sede_N`, `vendedor_detalles_sede_N` y `vendedor_pagos_sede_N` con restricción por sede y `CHECK OPTION` cuando corresponda.
4. Crear y conceder permisos para el rol del vendedor de la sede, y revisar el acceso de la cuenta técnica.
5. Reemplazar la lógica de cuatro sedes fijas en `ventas/app/main.py` por un mecanismo validado contra un registro activo y sus vistas previamente provisionadas.
6. Revisar las consultas de Reportes que asumen cuatro sedes y probar el consolidado sin duplicaciones.
7. Solo entonces activar sede y almacén en Catálogo, registrar empleados y habilitar operaciones.

No se ha automatizado este aprovisionamiento porque necesita operaciones de DDL y privilegios elevados sobre **dos bases diferentes**. Implementar una falsa «creación completa» desde el formulario sin estas garantías haría fallar las ventas y podría dejar datos incoherentes. Esta limitación está documentada para la siguiente versión.
