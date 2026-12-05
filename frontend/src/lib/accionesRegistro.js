// Acciones contextuales de un registro. El menú del servidor sigue siendo
// la autoridad: esta lista solo presenta destinos ya autorizados.
const accion=(servicio,recurso,titulo,datos)=>({servicio,recurso,titulo,datos})
export function accionesParaRegistro(servicio,recurso,fila){
 const x=fila||{}
 const sede=x.id_sede, pedido=x.id_pedido, orden=x.id_orden_compra
 const inventario={id_sede:sede,id_almacen:x.id_almacen,id_producto:x.id_producto,
   existencia_actual:x.existencia_actual,stock_minimo:x.stock_minimo}
 const mapa={
  'ventas/pedidos':[
   ...(!['cancelado'].includes(x.estado)?[accion('ventas','pagos','Registrar pago de este pedido',{id_sede:sede,id_pedido:pedido})]:[]),
   ...(['confirmado','completado'].includes(x.estado||'')?[accion('ventas','devoluciones','Registrar devolución',{id_sede:sede,id_pedido:pedido})]:[])],
  'ventas/pagos':[accion('ventas','pagos','Nuevo abono al mismo pedido',{id_sede:sede,id_pedido:pedido})],
  'ventas/devoluciones':[],
  'compras/ordenes':[accion('compras','recepciones','Registrar recepción de esta orden',{id_orden_compra:orden})],
  'compras/recepciones':[accion('compras','recepciones','Registrar otra entrega de esta orden',{id_orden_compra:orden})],
  'inventarios/existencias':[accion('inventarios','existencias','Actualizar este inventario',inventario)],
  'inventarios/alertas':[
   accion('inventarios','existencias','Revisar / actualizar stock',inventario),
   accion('compras','ordenes','Preparar orden de reposición',{id_almacen_destino:x.id_almacen,detalles:[{id_producto:x.id_producto,cantidad_solicitada:1}]})],
  'catalogo/productos':[
   accion('inventarios','existencias','Registrar existencia de producto',{id_producto:x.id_producto}),
   accion('compras','ordenes','Añadir producto a una orden',{detalles:[{id_producto:x.id_producto,cantidad_solicitada:1}]}),
   accion('ventas','pedidos','Incluir producto en pedido',{detalles:[{id_producto:x.id_producto,cantidad:1,precio_unitario:x.precio_lista}]})],
  'identidad/usuarios':[accion('usuarios','usuarios','Abrir administración de cuentas',{})],
  'identidad/empleados':[accion('usuarios','usuarios','Gestionar cuentas de empleados',{})],
  'catalogo/sedes':[accion('usuarios','sedes','Abrir preparación de sedes',{})],
  'catalogo/proveedores':[accion('compras','ordenes','Crear orden a este proveedor',{id_proveedor:x.id_proveedor})],
  'catalogo/clientes':[accion('ventas','pedidos','Crear pedido para este cliente',{id_cliente:x.id_cliente})],
  'catalogo/almacenes':[
   accion('inventarios','existencias','Registrar existencia aquí',{id_sede:sede,id_almacen:x.id_almacen}),
   accion('ventas','pedidos','Crear pedido desde este almacén',{id_sede:sede,id_almacen:x.id_almacen}),
   accion('compras','ordenes','Abastecer este almacén',{id_almacen_destino:x.id_almacen})]
 }
 return (mapa[`${servicio}/${recurso}`]||[]).filter(a=>{
  // No sugerir una operación cuyo identificador indispensable sea desconocido.
  if(a.recurso==='pagos'||a.recurso==='devoluciones')return sede!=null&&pedido!=null
  if(a.recurso==='recepciones')return orden!=null
  return true
 })
}
export function accionesPermitidas(servicio,recurso,fila,menu=[],esAdminGlobal=false){
 return accionesParaRegistro(servicio,recurso,fila).filter(a=>a.servicio==='usuarios'?esAdminGlobal:menu.some(m=>m.id===a.servicio&&Object.prototype.hasOwnProperty.call(m.registros||{},a.recurso)))
}
