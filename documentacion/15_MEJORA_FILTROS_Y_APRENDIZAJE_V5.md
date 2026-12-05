# V5 · Filtros, formularios asistidos y aprendizaje por puesto

## Interfaz de consulta

Se eliminan los filtros permanentes de la barra. Se añade «Filtrar» para abrir un panel con varias condiciones, unidas por Y/O y guardadas por usuario y consulta. Operadores: contiene, no contiene, igual, distinto, comienza, termina, alguno de una lista, vacío, no vacío; en números incluye `>`, `>=`, `<`, `<=`, entre y fuera de intervalo; en fechas incluye antes, después e intervalo. Se mantienen la búsqueda libre, la barra horizontal superior, los CSV y las fichas de doble clic.

El backend entrega un máximo de 100 registros por consulta. Este cliente **NO ejecuta filtros SQL sobre todas las filas**; solamente aplica los filtros sobre lo que se ha consultado. El objetivo de esta versión es facilitar el uso, no alterar la autorización ni la arquitectura de seis bases.

## Formularios y precargas

- Catálogo / Productos, Clientes, Categorías y Proveedores: selección por ficha lateral. En productos, búsqueda por nombre o SKU también realiza una consulta remota al Catálogo, limitada a 100 coincidencias. Se pueden filtrar precio mínimo/máximo, categoría y estado de la lista cargada.
- Pedidos: al seleccionar un producto se sugiere el precio de lista cuando el precio unitario estaba vacío. El precio final sigue siendo verificable/editable antes de guardar.
- Pagos: conserva el selector real de pedidos con saldo, la precarga desde la ficha del pedido y la validación de saldo en backend. La lista se limita a 100 pedidos por consulta, como en V4.
- Devoluciones: ahora, cuando la inicia un perfil autorizado desde la ficha de pedido, consulta `GET /api/detalle/ventas/pedidos/{id_pedido}?id_sede=...` y genera las líneas con `id_producto`, cantidad vendida y condición inicial `bueno`; no permite inventar productos ajenos al pedido desde el formulario. Antes de enviar la devolución se comprueba que hay un pedido y cantidades positivas. La base conserva la unicidad de devolución por pedido y las reglas de negocio que ya tenía.
- Compras / Recepciones: conserva precarga de orden y cantidades pendientes. La opción de la ficha de recepción indica claramente «Registrar otra entrega de esta orden», no «Ver orden relacionada».

No se añadieron operaciones de edición masiva, anulación o correcciones automáticas sobre la base. Cada acción existente se sigue validando y sujeta a permisos reales.

## Centro de aprendizaje

La Pasarela filtra `/api/recorrido`: **solo administración general recibe `general`**, así como el resto de rutas para exposición transversal. El vendedor, compras, inventarios, auditoría, gerencia y coordinador de sede solo reciben su ruta propia. No se limita únicamente por CSS; la información general tampoco viaja al navegador del perfil restringido.

Los laboratorios interactivos permiten probar decisiones y cantidades sobre datos ficticios de pagos, recepciones e inventario, y situaciones sobre permisos, hallazgos de auditoría y caídas simuladas de un servicio. Nunca se ejecuta `/api/operaciones/*` para los ejercicios. «Ir al módulo» sí abre el aplicativo real: es el momento de **consultar y observar**, no de iniciar una escritura de demostración automáticamente.

## Seguridad y límites

- Vendedores limitados a su sede por la Pasarela y por las vistas apropiadas de Ventas; el buscador de productos no habilita permisos extra.
- Login, CSRF y sesiones permanecen intactos.
- No se modificaron las seis bases, esquemas, roles, SQL ni cadenas de conexión.
- Las pruebas de Python se ejecutan con dobles (mocks) y las pruebas JS usan la lógica pura. Falta la comprobación de interacción real con el navegador de quien instaló el sistema.
- La nueva sede sigue inactiva hasta que se implementen realmente particiones, vistas y permisos.
