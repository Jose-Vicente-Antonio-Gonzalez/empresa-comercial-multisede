import test from 'node:test'
import assert from 'node:assert/strict'
import {escogerCaso,resolverCantidad} from '../src/lib/escenarios.js'
test('práctica de pago admite parcial y no guarda nada',()=>{
 const c=escogerCaso({titulo:'Cobra un pedido existente',actor:'vendedor'})
 assert.equal(c.tipo,'pago')
 assert.equal(resolverCantidad(c,120000).ok,true)
 assert.equal(resolverCantidad(c,136000).ok,false)
 assert.equal(resolverCantidad(c,-1).ok,false)
})
test('práctica de recepción rechaza exceso',()=>{
 const c=escogerCaso({titulo:'Registra la entrega',actor:'compras'})
 assert.equal(resolverCantidad(c,8).ok,true)
 assert.equal(resolverCantidad(c,9).ok,false)
 assert.equal(resolverCantidad(c,2.5).ok,false)
})
test('práctica de stock acepta cero',()=>{
 const c=escogerCaso({titulo:'Actualiza stock',actor:'inventario'})
 assert.equal(resolverCantidad(c,0).ok,true)
 assert.equal(resolverCantidad(c,-1).ok,false)
 assert.match(resolverCantidad(c,3).mensaje,/alerta/)
})
test('cada rol dispone de incidente propio',()=>{
 for (const actor of ['vendedor','compras','inventario','gerencia','auditor','administrador','administrador_sede']){
  const c=escogerCaso({titulo:'Paso no específico',actor})
  assert.equal(c.tipo,'decisiones')
  assert.equal(c.respuestas.length,3)
 }
})
test('simulación de caída es ficticia',()=>{
 const c=escogerCaso({titulo:'Simular incidente',actor:'administrador'})
 assert.equal(c.tipo,'incidente')
})
