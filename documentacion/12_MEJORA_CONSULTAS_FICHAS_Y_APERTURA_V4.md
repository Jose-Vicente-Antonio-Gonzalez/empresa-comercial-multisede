# V4 — fichas contextuales, formularios guiados y apertura de sedes

Este archivo documenta **solo** los cambios de V4. La version que ya funciona en Neon conserva las seis bases y sus permisos.

## 1. Consultar, abrir ficha y actuar

1. Abre un modulo que tu rol tenga autorizado, por ejemplo **Ventas → Pedidos**.
2. Pulsa **Consultar datos**. La consulta carga como maximo **100 registros**; los filtros trabajan exclusivamente sobre ese lote, NO sobre toda la base.
3. Usa la busqueda general o combina **columna, condicion y valor**. Puedes filtrar por estado, por un numero exacto o por rango numerico.
4. Si la tabla es ancha, desplaza la **barra horizontal superior**. La inferior se sincroniza.
5. Haz doble clic sobre una fila, pulsa **Ver** o utiliza Enter sobre una fila enfocada. Se abre la ficha de detalles.
6. Algunos registros (pedido, orden, recepcion, transferencia) permiten consultar lineas asociadas mediante una API de detalle segura.
7. En **Acciones disponibles**, selecciona una operacion. El modulo y sus campos se precargan **solo si tu rol tiene permiso para ejecutarla**. El usuario debe revisar y confirmar antes de guardar en Neon.

### Ejemplos por rol

- **Vendedor Norte**: Ventas → Pedidos → consultar → doble clic → **Registrar pago de este pedido**. Se abre el formulario de pagos, con pedido y sede preseleccionados. Solo se puede cobrar si el pedido tiene saldo y pertenece a su sede.
- **Compras**: Compras → Ordenes → abrir ficha → **Registrar recepcion de esta orden**. El asistente consulta las cantidades aun pendientes y carga las lineas antes del guardado.
- **Inventarios**: Existencias → abrir una fila → **Actualizar este inventario**. Precarga sede, almacen y producto; recuerda que el valor representa existencia **absoluta**, no incremento automatico.
- **Catalogo**: Abrir un producto, cliente o proveedor ofrece destinos relacionados, si el rol puede registrar la operacion. No se duplican productos ni clientes por abrir la ficha.
- **Auditoria / Gerencia**: Detalles en lectura. Las fichas no ofrecen botones de escritura si el rol no los tiene.

**Restricciones**: la Pasarela comprueba la autorizacion al abrir detalle y al registrar; el frontend nunca confiere permisos. El cliente tampoco puede decidir por si solo una sede de vendedor. El detalle de transferencias se niega a perfiles restringidos por sede cuya consulta carece de un filtro seguro en origen.

## 2. Aprender haciendo, por perfil

Desde el menu **Aprender haciendo**, el tutorial recomendado coincide con el rol actual. Estan disponibles los recorridos general, vendedor, compras, inventario, gerencia, auditor, administrador general y administrador de sede. Los capitulos permiten saltar, reanudar por usuario y consultar "Que pasa si ocurre un problema". 

Los escenarios son **didacticos**; no simulan una caida real de Neon ni registran movimientos sin confirmacion.

## 3. Apertura guiada

Desde Administracion → Preparar sede, hay **cuatro etapas**:

1. **Preparar sede**: genera una sede y almacen inicial **INACTIVOS** en Catalogo.
2. **Inventario inicial**: selecciona referencias reales de Catalogo y sus cantidades recomendadas; exporta CSV del plan. **No inserta existencias** en una sede inactiva.
3. **Operacion de ventas**: presenta el pedido base sugerido y el listado verificable de pasos tecnicos pendientes.
4. **Apertura**: el nuevo diagnostico servidor comprueba sede y almacen, y marca particiones, permisos, reportes y pruebas como **pendientes**. El boton de activacion permanece bloqueado.

Los planes de stock se guardan **en localStorage de ese navegador**, no en Neon. No son una orden de compras ni un inventario efectivo. No se deben utilizar como respaldo institucional. Para activar una sede superior a 4 hay que ampliar las tablas particionadas de Inventarios y Ventas, vistas, roles y reportes en Neon, y probar la operacion completa. **V4 no ejecuta esa migracion ni declara la sede operativa.**

## 4. API añadida

- `GET /api/detalle/{servicio}/{recurso}/{identificador}`: solo admite **ventas/pedidos, compras/ordenes, compras/recepciones, inventarios/transferencias**. En Ventas requiere `?id_sede=...`, valida rol y sede. No acepta paths arbitrarios.
- `GET /api/administracion/sedes/{id_sede}/preflight`: solo administrador global; diagnostico informativo y no destructivo.

Los endpoints nuevos aparecen en `http://127.0.0.1:8010/api/docs` dentro de **Consulta** y **Administracion**.

## 5. Pruebas

- `py ejecutar.py --pruebas` ejecuta suites de backend y ahora tambien las pruebas de logica JS (requiere Node.js).
- `npm.cmd run build` en `frontend/` confirma que Vite compila la interfaz.
- Prueba navegacion real en Chrome/Edge: vendedor sede 1, vendedor sede 2, compras, inventarios, gerente y admin; verifica filtros, doble clic, precarga, validacion y mensajes de error.
- Una suite automatizada de API **no sustituye** la comprobacion visual ni pruebas con la base Neon conectada.
