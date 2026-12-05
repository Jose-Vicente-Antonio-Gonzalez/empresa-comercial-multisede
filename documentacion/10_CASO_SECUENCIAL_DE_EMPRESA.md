# Caso operativo: de un faltante a una venta y su recaudo

**Objetivo:** enseñar cómo se relacionan los seis microservicios a una persona sin experiencia previa. Las acciones se realizan desde la aplicación y se confirman una a una. Ningún tutorial escribe datos automáticamente.

## Escenario de aprendizaje

La empresa tiene varias sedes de venta y un centro de distribución. La sede Norte detecta que un producto está bajo su stock mínimo. Compras tramita una reposición, Inventarios revisa la llegada y luego un cliente realiza una compra con un abono parcial. Gerencia y Auditoría verifican el resultado; Administración explica el funcionamiento de los perfiles.

Para demostrarlo utiliza **productos, clientes, pedidos y órdenes reales que aparezcan en las listas de tu Neon**. No es necesario usar identificadores predefinidos ni inventar un pedido que no existe. Si registras nuevas operaciones, anota los identificadores devueltos por el aplicativo para referirte a ellos después.

## Secuencia general del caso

| Etapa | Cuenta de prueba | Módulo | Acción | ¿Qué comprobar? |
|---|---|---|---|---|
| 1 | `gerencia` | Reportes > Reporte corporativo | Revisar sedes y totales | Gerencia consulta pero no escribe |
| 2 | `inventarios` | Inventarios > Alertas | Detectar un faltante | `existencia_actual` inferior a `stock_minimo` |
| 3 | `compras` | Compras > Órdenes | Registrar o consultar una orden para reponer | Proveedor, destino, cantidades y costos históricos |
| 4 | `compras` | Compras > Recepciones | Elegir la orden; recibir parcialmente | Producto debe pertenecer a la orden y no exceder lo pendiente |
| 5 | `inventarios` | Inventarios > Existencias | Validar y registrar la existencia final | La cantidad queda en el almacén de la sede correcta |
| 6 | `vendedor_norte` | Ventas > Pedidos | Registrar una venta local | Solo se opera desde la sede del vendedor |
| 7 | `vendedor_norte` | Ventas > Pagos | Elegir un pedido con saldo, registrar un abono | Sede, pedido y saldo aparecen sin escribir IDs |
| 8 | `vendedor_sur` | Ventas > Pagos | Examinar el selector de pedidos | No se ofrecen pedidos de Norte |
| 9 | `auditor` | Identidad y Reportes | Consultar auditoría y verificar prohibiciones | No existe acceso para crear productos o registrar pagos |
| 10 | `admin` | Usuarios | Ver quién puede realizar cada operación | Perfil determina los módulos; no cambia las cuentas SQL |
| 11 | `admin` | Tutorial > Incidente | Representar caída hipotética de Compras | No desconecta ningún servicio ni base |

## Un recorrido narrado desde cada rol

**Vendedor:** «Acabo de incorporarme a la sede Norte. Consulto los pedidos que me corresponden. Un cliente quiere comprar, así que registro los productos y sus precios. Luego necesita pagar un saldo: abro Pagos, elijo un pedido pendiente de la lista y registro el abono. Como estoy asignado a Norte, no puedo operar pedidos de la sede Sur».

**Compras:** «El equipo de Inventarios me avisa que falta mercancía. Creo una orden, elijo proveedor, almacén y artículos. Cuando llega la primera entrega, selecciono la orden y el sistema presenta los productos pendientes; registro únicamente las unidades recibidas. Si intento registrar una cantidad superior a la pendiente, la API lo rechaza».

**Inventarios:** «Compruebo la alerta de existencias, verifico el almacén correspondiente y registro un ajuste después de contar físicamente los productos. Como este prototipo conserva microservicios independientes, el ingreso de una recepción no actualiza por sí solo el inventario».

**Gerencia:** «Necesito comprender qué está ocurriendo sin cambiar los registros. Veo los reportes consolidados y los saldos pendientes. No tengo botones para emitir órdenes ni registrar pagos».

**Auditor:** «Comparo los reportes con el registro de auditoría. Puedo consultar lo autorizado, pero no modificar productos o pagos».

**Administrador:** «Me corresponde administrar las cuentas web y sus roles. Si abrimos una sede nueva, primero la preparo como inactiva. Para activarla se deben ampliar las particiones y los permisos operativos. En la exposición puedo mostrar una caída de Compras con una simulación visual, claramente diferenciada de una prueba real de infraestructura».

## Variantes y eventualidades que puedes explicar

| Si ocurre… | Qué ve el usuario | Quién actúa / Qué hacer |
|---|---|---|
| No hay pedidos pendientes | Selector de pagos sin opciones | Vendedor consulta pedidos o registra una venta antes de cobrar |
| Se intenta pagar más que el saldo | Mensaje de validación | Vendedor corrige el importe; backend comprueba nuevamente |
| Recepción de producto que no está en la orden | Rechazo de validación | Compras revisa el detalle de la orden |
| Recepción mayor que las unidades solicitadas pendientes | Rechazo por saldo de unidades | Compras registra solo unidades recibidas válidas |
| Un vendedor intenta ingresar a otra sede | No recibe esos pedidos | Administrador comprueba asignación de empleado; no se cambia desde el navegador |
| La vista corporativa tarda en cargar | Espera o aviso de servicio | Se revisa Neon y la disponibilidad del microservicio Reportes |
| Se pierde la conexión a Compras | Error de servicio (en una caída real) | Revisar `/salud`, logs y conexión; no asumir automáticamente caída de los demás módulos |
| Se crea una sede 5 | Alta preliminar inactiva | Administrador solicita ampliación de particiones, vistas y permisos |

## Cómo usar el recorrido interactivo

1. Inicia sesión con un perfil, por ejemplo `vendedor_norte`.
2. Abre **Aprender con un caso**. Se seleccionará automáticamente el tutorial de ese puesto.
3. Lee la situación y pulsa el botón del módulo; realiza la acción en el sistema real solo cuando corresponda.
4. Regresa al tutorial, marca el paso como completado y avanza.
5. Para seguir el caso **General**, selecciona «Caso completo de la empresa». El tutorial indicará cuándo debes cerrar sesión e ingresar con otro perfil.
6. Los pasos quedan almacenados en el navegador por usuario y ruta, no en las tablas de Neon.

**Nota de alcance:** las pruebas de autorización realizadas en el backend son una evidencia distinta del relato de la demo. No afirmes que la simulación visual de la caída de Compras demuestra tolerancia real a fallos.
