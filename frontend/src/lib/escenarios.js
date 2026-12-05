// Laboratorio local. Solo datos ficticios: NUNCA llama a /api ni persiste en Neon.
export const casos={
 'Cobra un pedido existente':{tipo:'pago',titulo:'Abono a una factura ficticia',sede:1,pedido:9021,total:250000,pagado:115000,pregunta:'El cliente quiere abonar a un pedido de prueba. ¿Qué cantidad registrarías?'},
 'Registra la entrega':{tipo:'recepcion',titulo:'Entrega parcial de proveedor',orden:701,solicitado:20,recibido:12,pregunta:'El proveedor llega con una parte del pedido. ¿Cuántas unidades recibes?'},
 'Actualiza stock':{tipo:'stock',titulo:'Diferencia de inventario',producto:'SKU-LAB-14',actual:5,minimo:10,pregunta:'Después del conteo físico, indica la existencia final de esta referencia ficticia.'},
 'Simular incidente':{tipo:'incidente',titulo:'Compras temporalmente no disponible',pregunta:'¿Qué servicio puede seguir consultándose aunque Compras se encuentre inactivo?'
 },
 'Incidente simulado: Compras no responde':{tipo:'incidente',titulo:'Microservicio de Compras fuera de línea',pregunta:'¿Cómo respondes sin alterar el entorno real?'
 },
 'Asignar un acceso':{tipo:'cuenta',titulo:'Alta simulada de empleado',pregunta:'Prueba qué menú resultaría de asignar un rol y una sede a una cuenta ficticia.'},
}
const escenariosRol={
 vendedor:{titulo:'Pedido de otra sede',pregunta:'Estás en la sede Norte y aparece una solicitud sobre un pedido de la sede Sur. ¿Qué haces?',respuestas:['Intento registrar el pago con el número de la otra sede','Solicito atención al responsable de la sede Sur','Cambio la sede manualmente para probar'],correcta:1,explicacion:'Tu rol opera solo en su sede. No se debe modificar el ID para eludir permisos.'},
 compras:{titulo:'Orden incompleta',pregunta:'Una entrega no coincide con la cantidad esperada. ¿Qué harías?',respuestas:['Confirmo toda la orden','Registro solo las cantidades recibidas','Duplico el pedido de compras'],correcta:1,explicacion:'Una recepción parcial conserva el saldo pendiente de la orden.'},
 inventario:{titulo:'Alerta de mínimo',pregunta:'El stock está por debajo del mínimo. ¿Qué acción corresponde?',respuestas:['Revisar existencias y comunicar el faltante a Compras','Crear una venta ficticia para subir el stock','Ignorar el aviso'],correcta:0,explicacion:'La alerta requiere verificación y abastecimiento; no crea órdenes por sí sola.'},
 gerencia:{titulo:'Cartera pendiente',pregunta:'Observas un saldo pendiente aparentemente desactualizado. ¿Qué harías?',respuestas:['Modificar el valor de la venta','Actualizar la consulta y solicitar validación a Ventas','Eliminar el pago previo'],correcta:1,explicacion:'Gerencia consulta y coordina; no corrige pagos directamente.'},
 auditor:{titulo:'Operación sospechosa',pregunta:'Un registro de auditoría no coincide con lo esperado. ¿Cómo procedes?',respuestas:['Editar el registro para que cuadre','Desactivar toda la base','Contrastar usuario, fecha y objeto; documentar la observación'],correcta:2,explicacion:'La auditoría conserva la evidencia original. Un hallazgo se documenta, no se reescribe.'},
 administrador:{titulo:'Preparar nueva sede',pregunta:'Una sede nueva ya aparece en Catálogo, pero Ventas no tiene partición. ¿Puedes activarla?',respuestas:['No; falta preparar particiones, vistas y permisos','Sí, porque tiene almacén','Sí, si cambio el estado en Catálogo'],correcta:0,explicacion:'La creación preliminar no equivale a apertura operacional.'},
 administrador_sede:{titulo:'Alcance de la sede',pregunta:'¿Un administrador de sede puede modificar usuarios globales?',respuestas:['Sí, por tener rol administrador','No, debe intervenir administración general','Sí, cambiando la URL de la API'],correcta:1,explicacion:'La administración central de usuarios requiere permisos globales.'}
}
export function escogerCaso(paso){
 if(!paso)return null
 const propio=casos[paso.titulo]
 if(propio)return propio
 return {tipo:'decisiones',...escenariosRol[paso.actor]||escenariosRol.administrador}
}
export function resolverCantidad(caso,valor){
 const n=Number(valor)
 if(!Number.isFinite(n)|| (caso.tipo==='stock'?n<0:n<=0) || (caso.tipo!=='pago'&&!Number.isInteger(n)))return {ok:false,mensaje:caso.tipo==='stock'?'Indica una existencia no negativa y entera.':'Introduce un importe o una cantidad válida.'}
 if(caso.tipo==='pago'){
   const saldo=caso.total-caso.pagado
   if(n>saldo)return {ok:false,mensaje:`El pago supera el saldo pendiente de $${saldo.toLocaleString('es-CO')}. Debes corregirlo.`}
   return {ok:true,mensaje:`Abono validado. Saldo simulado restante: $${(saldo-n).toLocaleString('es-CO')}. En Neon no cambió ningún pedido.`}
 }
 if(caso.tipo==='recepcion'){
  const pendiente=caso.solicitado-caso.recibido
  if(n>pendiente)return {ok:false,mensaje:`La orden solo tiene ${pendiente} unidades pendientes. No se puede recibir más.`}
  return {ok:true,mensaje:`Recepción parcial aceptable. Quedarían ${pendiente-n} unidades por recibir. No se guardó nada.`}
 }
 if(caso.tipo==='stock')return {ok:true,mensaje:`Nueva existencia simulada: ${n}. ${n<caso.minimo?'Continúa la alerta de reabastecimiento.':'Cumple el mínimo de inventario.'} No cambia Neon.`}
 return {ok:false,mensaje:'Tipo de operación desconocido.'}
}
