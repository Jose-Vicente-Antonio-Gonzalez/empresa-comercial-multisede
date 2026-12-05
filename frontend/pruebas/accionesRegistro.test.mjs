import test from 'node:test'
import assert from 'node:assert/strict'
import {accionesPermitidas,accionesParaRegistro} from '../src/lib/accionesRegistro.js'
const menus=[{id:'ventas',registros:{pedidos:'Nuevo pedido',pagos:'Registrar pago'}},{id:'compras',registros:{ordenes:'Nueva orden',recepciones:'Recepción'}}]
test('pedido de vendedor ofrece solo pago, sin devolución',()=>{
 const ops=accionesPermitidas('ventas','pedidos',{id_sede:1,id_pedido:23},menus)
 assert.deepEqual(ops.map(x=>x.recurso),['pagos'])
 assert.deepEqual(ops[0].datos,{id_sede:1,id_pedido:23})
})
test('pedido de compras precarga el identificador de orden',()=>{
 const ops=accionesPermitidas('compras','ordenes',{id_orden_compra:44},menus)
 assert.equal(ops[0].datos.id_orden_compra,44)
})
test('reportes no presentan operaciones de escritura',()=>{
 assert.deepEqual(accionesParaRegistro('reportes','vista_saldos_pendientes',{id_pedido:2}),[])
})
test('catalogo productos solo muestra acciones habilitadas',()=>{
 const ops=accionesPermitidas('catalogo','productos',{id_producto:9,precio_lista:3500},menus)
 assert.deepEqual(ops.map(x=>x.servicio),['compras','ventas'])
})
test('un pedido sin id de sede no genera accion de pago',()=>{
 assert.deepEqual(accionesParaRegistro('ventas','pedidos',{id_pedido:9}),[])
})

test('identidad solo permite abrir gestion de cuentas al admin global',()=>{
 assert.equal(accionesPermitidas('identidad','usuarios',{id_usuario:4},menus).length,0)
 assert.equal(accionesPermitidas('identidad','usuarios',{id_usuario:4},menus,true)[0].servicio,'usuarios')
})
