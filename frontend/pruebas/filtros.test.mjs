import test from 'node:test'
import assert from 'node:assert/strict'
import {filtrarFilas} from '../src/lib/filtros.js'
const r=[{id_pedido:11,estado:'pendiente',cliente:'Ana'},{id_pedido:12,estado:'confirmado',cliente:'Luis'},{id_pedido:13,estado:'pendiente',cliente:'Luna'}]
test('busqueda global',()=>assert.equal(filtrarFilas(r,'luna','','contiene','').length,1))
test('filtra por estado exacto',()=>assert.equal(filtrarFilas(r,'','estado','igual','pendiente').length,2))
test('comparacion numerica',()=>assert.deepEqual(filtrarFilas(r,'','id_pedido','mayor','12').map(x=>x.id_pedido),[12,13]))
test('inicia por',()=>assert.equal(filtrarFilas(r,'','cliente','empieza','lu').length,2))
test('campos desconocidos dan cero coincidencias',()=>assert.equal(filtrarFilas(r,'','no_existe','igual','valor').length,0))
import {filtrarFilasAvanzado,inferirTipoCampo,numero,reglaNueva} from '../src/lib/filtros.js'
const inventario=[
 {id_producto:1,precio_lista:1200,id_sede:1,estado:'activo',fecha:'2026-11-01',nota:null, disponible:true},
 {id_producto:2,precio_lista:2500,id_sede:2,estado:'activo',fecha:'2026-11-15',nota:'Oferta', disponible:false},
 {id_producto:3,precio_lista:4100,id_sede:1,estado:'inactivo',fecha:'2026-12-02',nota:'', disponible:true},
 {id_producto:4,precio_lista:10000,id_sede:3,estado:'inactivo',fecha:'2026-12-05',nota:'Remate', disponible:false},
]
const regla=(columna,operador,valor,valor2='')=>({id:columna+operador,columna,operador,valor,valor2})
test('dos condiciones Y: precio y sede',()=>{
 const f=filtrarFilasAvanzado(inventario,'',[regla('precio_lista','entre','1000','5000'),regla('id_sede','igual','1')])
 assert.deepEqual(f.map(x=>x.id_producto),[1,3])
})
test('dos condiciones O: estados',()=>{
 const f=filtrarFilasAvanzado(inventario,'',[regla('estado','igual','activo'),regla('id_sede','igual','3')],'alguna')
 assert.deepEqual(f.map(x=>x.id_producto),[1,2,4])
})
test('intervalo numérico excluye registros fuera',()=>{
 assert.deepEqual(filtrarFilasAvanzado(inventario,'',[regla('precio_lista','fuera','1200','4100')]).map(x=>x.id_producto),[4])
})
test('filtrado de fecha inclusivo',()=>{
 const f=filtrarFilasAvanzado(inventario,'',[regla('fecha','entre','2026-11-15','2026-12-02')]);assert.deepEqual(f.map(x=>x.id_producto),[2,3])
})
test('negación de texto',()=>{
 assert.deepEqual(filtrarFilasAvanzado(inventario,'',[regla('estado','no_contiene','act')]),[])
})
test('campos vacíos incluyen null y texto vacío',()=>{
 assert.deepEqual(filtrarFilasAvanzado(inventario,'',[regla('nota','vacio','')]).map(x=>x.id_producto),[1,3])
})
test('listas de selección separadas por coma',()=>{
 assert.deepEqual(filtrarFilasAvanzado(inventario,'',[regla('estado','en','activo, inactivo')]).length,4)
})
test('inferencias de números, fechas y booleanos',()=>{
 assert.equal(inferirTipoCampo('precio_lista',inventario),'numero')
 assert.equal(inferirTipoCampo('fecha',inventario),'fecha')
 assert.equal(inferirTipoCampo('disponible',inventario),'booleano')
})
test('números con separadores colombianos',()=>{
 assert.equal(numero('1.234,50'),1234.5)
 assert.equal(numero('$ 2.450,00 COP'),2450)
})
test('filtros y búsqueda global se combinan',()=>{
 assert.equal(filtrarFilasAvanzado(inventario,'oferta',[regla('estado','igual','activo')]).length,1)
})
test('regla nueva tiene identificador y forma',()=>{
 const r=reglaNueva('estado');assert.equal(r.columna,'estado');assert.equal(r.valor2,'')
})
