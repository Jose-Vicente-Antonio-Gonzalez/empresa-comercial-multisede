import React,{useState,useEffect} from 'react'
import {Plus,Trash2,Save,Info,Loader2,CheckCircle2,Wallet,PackageCheck} from 'lucide-react'
import {api} from '../lib/api'
import SelectorReferencia from './SelectorReferencia'

const campo=(id,etiqueta,tipo='text',valor='',opciones=null)=>({id,etiqueta,tipo,valor,opciones})
const sel=(id,etiqueta,opciones)=>campo(id,etiqueta,'select',opciones[0],opciones)
const n=(id,etiqueta,valor='')=>campo(id,etiqueta,'number',valor)
const f=(id,etiqueta,valor=new Date().toISOString().slice(0,10))=>campo(id,etiqueta,'date',valor)
const esquemas={
 'catalogo/productos':[campo('sku','SKU único'),campo('nombre','Nombre del producto'),n('id_categoria','Categoría'),campo('unidad_medida','Unidad','text','unidad'),n('precio_lista','Precio de lista'),sel('estado','Estado',['activo','inactivo'])],
 'catalogo/categorias':[campo('nombre','Nombre'),campo('descripcion','Descripción'),sel('estado','Estado',['activa','inactiva'])],
 'catalogo/proveedores':[campo('identificacion','Documento / NIT'),campo('razon_social','Razón social'),campo('ciudad','Ciudad','text','Bogotá'),campo('correo','Correo'),campo('telefono','Teléfono')],
 'catalogo/clientes':[sel('tipo_documento','Tipo documento',['CC','CE','NIT','PAS']),campo('num_documento','Documento'),campo('nombre_completo','Nombre completo'),campo('correo','Correo'),campo('telefono','Teléfono')],
 'catalogo/almacenes':[n('id_sede','Sede'),campo('nombre','Nombre del almacén'),sel('tipo_almacen','Tipo',['venta','bodega','distribucion'])],
 'compras/ordenes':[n('id_proveedor','Proveedor'),n('id_almacen_destino','Almacén destino'),n('id_empleado','Empleado responsable'),f('fecha_orden','Fecha de orden'),f('fecha_estimada','Fecha estimada'),{id:'detalles',etiqueta:'Productos de la orden',tipo:'filas',campos:[n('id_producto','Producto'),n('cantidad_solicitada','Cantidad'),n('costo_unitario','Costo unitario')]}],
 'compras/recepciones':[n('id_orden_compra','Orden por recibir'),f('fecha_recepcion','Fecha de recepción'),{id:'detalles',etiqueta:'Productos recibidos',tipo:'filas',campos:[n('id_producto','Producto'),n('cantidad_recibida','Cantidad recibida')]}],
 'inventarios/existencias':[n('id_sede','Sede'),n('id_almacen','Almacén'),n('id_producto','Producto'),n('existencia_actual','Existencias finales'),n('stock_minimo','Stock mínimo')],
 'inventarios/transferencias':[n('id_sede_origen','Sede origen'),n('id_almacen_origen','Almacén origen'),n('id_sede_destino','Sede destino'),n('id_almacen_destino','Almacén destino'),f('fecha_solicitud','Fecha de solicitud'),sel('estado','Estado',['solicitada','despachada','cancelada']),{id:'detalles',etiqueta:'Productos a trasladar',tipo:'filas',campos:[n('id_producto','Producto'),n('cantidad_enviada','Unidades')]}],
 'ventas/pedidos':[n('id_sede','Sede'),n('id_almacen','Almacén'),n('id_cliente','Cliente'),n('id_empleado','Empleado'),sel('estado','Estado',['pendiente','confirmado','completado']),{id:'detalles',etiqueta:'Productos del pedido',tipo:'filas',campos:[n('id_producto','Producto'),n('cantidad','Cantidad'),n('precio_unitario','Precio unitario')]}],
 'ventas/pagos':[n('id_sede','Sede'),n('id_pedido','Pedido'),n('valor','Valor del abono'),sel('medio_pago','Medio de pago',['transferencia','efectivo','tarjeta','pse']),sel('estado','Estado',['confirmado','pendiente'])],
 'ventas/devoluciones':[n('id_sede','Sede'),n('id_pedido','Pedido'),campo('motivo','Motivo'),{id:'detalles',etiqueta:'Productos devueltos',tipo:'filas',campos:[n('id_producto','Producto'),n('cantidad','Cantidad'),sel('condicion_producto','Condición',['bueno','danado','defectuoso'])]}],
 'identidad/empleados':[n('id_sede','Sede'),campo('num_documento','Documento'),campo('nombre_completo','Nombre completo'),campo('cargo','Cargo'),campo('correo','Correo')],
 'identidad/auditoria':[campo('accion','Acción'),campo('objeto_consultado','Objeto consultado')],
}
const fuentes={
 id_sede:['sedes','id_sede',x=>x.nombre],id_sede_origen:['sedes','id_sede',x=>x.nombre],id_sede_destino:['sedes','id_sede',x=>x.nombre],
 id_almacen:['almacenes','id_almacen',x=>`${x.nombre} · Sede ${x.id_sede}`],id_almacen_origen:['almacenes','id_almacen',x=>`${x.nombre} · Sede ${x.id_sede}`],id_almacen_destino:['almacenes','id_almacen',x=>`${x.nombre} · Sede ${x.id_sede}`],
 id_cliente:['clientes','id_cliente',x=>x.nombre_completo],id_proveedor:['proveedores','id_proveedor',x=>x.razon_social],
 id_producto:['productos','id_producto',x=>`${x.sku} · ${x.nombre}`],id_categoria:['categorias','id_categoria',x=>x.nombre],
}
const dinero=v=>new Intl.NumberFormat('es-CO',{style:'currency',currency:'COP',maximumFractionDigits:0}).format(Number(v||0))
const convertir=(v,t)=>t==='number'?(v===''?null:Number(v)):v

export default function Formularios({modulo,recurso,sede,idEmpleado,alGuardar,cargando,datosIniciales={}}){
 const definicion=esquemas[`${modulo}/${recurso}`]||[]
 const esPago=modulo==='ventas'&&recurso==='pagos',esRecepcion=modulo==='compras'&&recurso==='recepciones',esDevolucion=modulo==='ventas'&&recurso==='devoluciones'
 const inicial=()=>Object.fromEntries(definicion.map(d=>{const def=d.tipo==='filas'?[Object.fromEntries(d.campos.map(x=>[x.id,x.valor]))]:d.id==='id_sede'&&sede?sede:d.id==='id_empleado'&&idEmpleado?idEmpleado:d.valor;return [d.id,Object.prototype.hasOwnProperty.call(datosIniciales,d.id)?datosIniciales[d.id]:def]}))
 const [datos,setDatos]=useState(inicial),[opciones,setOpciones]=useState({}),[pendientes,setPendientes]=useState([]),[ordenes,setOrdenes]=useState([]),[pedidosDevolucion,setPedidosDevolucion]=useState([]),[cargandoAyudas,setCargandoAyudas]=useState(false),[aviso,setAviso]=useState('')
 useEffect(()=>{setDatos(inicial());setAviso('');setPendientes([]);setOrdenes([]);setPedidosDevolucion([]);setOpciones({})},[modulo,recurso,sede,idEmpleado,datosIniciales])
 useEffect(()=>{
  let activo=true;const campos=[...definicion.flatMap(d=>d.tipo==='filas'?d.campos:[d])]
  const recursos=[...new Set([...campos.filter(d=>fuentes[d.id]).map(d=>fuentes[d.id][0]),...(esPago?['clientes']:[])])]
  if(esPago||esRecepcion||recursos.length){setCargandoAyudas(true);setAviso('')}
  Promise.all([
   ...recursos.map(async recursoFuente=>{try{const d=await api(`/api/datos/catalogo/${recursoFuente}?limite=100`);return [recursoFuente,Array.isArray(d)?d:[]]}catch{return [recursoFuente,[]]}}),
   ...(esPago?[api('/api/asistentes/ventas/pedidos-con-saldo').then(d=>['pendientes',d])]:[]),
   ...(esDevolucion?[api('/api/datos/ventas/pedidos?limite=100').then(d=>['pedidosDevolucion',d])]:[]),
   ...(esRecepcion?[api('/api/datos/compras/ordenes?limite=100').then(d=>['ordenes',d])]:[])
  ]).then(datosFuente=>{if(!activo)return;const result=Object.fromEntries(datosFuente);setOpciones(result);setPendientes(Array.isArray(result.pendientes)?result.pendientes:[]);setOrdenes((result.ordenes||[]).filter(x=>['pendiente','parcial'].includes(x.estado)));setPedidosDevolucion((result.pedidosDevolucion||[]).filter(x=>['confirmado','completado'].includes(x.estado)))})
  .catch(e=>{if(activo)setAviso('No fue posible cargar las sugerencias: '+e.message)})
  .finally(()=>{if(activo)setCargandoAyudas(false)})
  return ()=>{activo=false}
 },[modulo,recurso,sede,esDevolucion])
 const actualizar=(id,v)=>setDatos(x=>({...x,[id]:v}))
 const editarFila=(id,i,k,v)=>setDatos(x=>({...x,[id]:x[id].map((l,j)=>{if(j!==i)return l;const nuevo={...l,[k]:v};if(k==='id_producto'&&modulo==='ventas'&&recurso==='pedidos') {const p=(opciones.productos||[]).find(z=>String(z.id_producto)===String(v));if(p&&(!l.precio_unitario||Number(l.precio_unitario)===0))nuevo.precio_unitario=p.precio_lista}return nuevo})}))
 const sumarFila=d=>setDatos(x=>({...x,[d.id]:[...x[d.id],Object.fromEntries(d.campos.map(c=>[c.id,c.valor]))]}))
 const quitarFila=(d,i)=>setDatos(x=>({...x,[d.id]:x[d.id].filter((_,j)=>j!==i)}))
 useEffect(()=>{if(!esRecepcion||!datosIniciales?.id_orden_compra)return;let activo=true;const id=Number(datosIniciales.id_orden_compra);api(`/api/asistentes/compras/ordenes/${id}/pendientes`).then(lineas=>{if(activo)setDatos(x=>({...x,id_orden_compra:id,detalles:lineas.map(r=>({id_producto:Number(r.id_producto),cantidad_recibida:Number(r.cantidad_pendiente)}))}))}).catch(e=>{if(activo)setAviso(e.message)});return()=>{activo=false}},[esRecepcion,datosIniciales])
 useEffect(()=>{if(!esPago||!pendientes.length||datos.valor!=='')return;const elegido=pendientes.find(p=>Number(p.id_pedido)===Number(datos.id_pedido)&&Number(p.id_sede)===Number(datos.id_sede));if(elegido)setDatos(x=>({...x,valor:Number(elegido.saldo).toFixed(2)}))},[esPago,pendientes,datos.id_pedido,datos.id_sede,datos.valor])
 // La devolución usa el DETALLE REAL del pedido, no un producto escrito a mano.
 useEffect(()=>{if(!esDevolucion||!datosIniciales?.id_pedido||!datosIniciales?.id_sede)return;let activo=true;const {id_sede,id_pedido}=datosIniciales;
  api(`/api/detalle/ventas/pedidos/${id_pedido}?id_sede=${id_sede}`).then(lineas=>{if(activo)setDatos(x=>({...x,id_sede:Number(id_sede),id_pedido:Number(id_pedido),detalles:lineas.map(r=>({id_producto:Number(r.id_producto),cantidad:Number(r.cantidad),condicion_producto:'bueno'}))}))}).catch(e=>{if(activo)setAviso('No se pudieron precargar los productos vendidos: '+e.message)});return()=>{activo=false}
 },[esDevolucion,datosIniciales])
 async function elegirPedidoDevolucion(valor){
  if(!valor){setDatos(x=>({...x,id_sede:'',id_pedido:'',detalles:[]}));return}
  const [idSede,idPedido]=valor.split(':').map(Number)
  setCargandoAyudas(true)
  try{const lineas=await api(`/api/detalle/ventas/pedidos/${idPedido}?id_sede=${idSede}`)
   setDatos(x=>({...x,id_sede:idSede,id_pedido:idPedido,detalles:lineas.map(r=>({id_producto:Number(r.id_producto),cantidad:Number(r.cantidad),condicion_producto:'bueno'}))}))
   setAviso(lineas.length?'Se cargaron los productos vendidos. Reduce las cantidades si la devolución es parcial.':'El pedido seleccionado no tiene líneas disponibles.')
  }catch(e){setAviso(e.message)}finally{setCargandoAyudas(false)}
 }
 const seleccionado=pendientes.find(p=>Number(p.id_pedido)===Number(datos.id_pedido)&&Number(p.id_sede)===Number(datos.id_sede))
 async function elegirOrden(id){
  actualizar('id_orden_compra',id)
  if(!id)return
  try{const lineas=await api(`/api/asistentes/compras/ordenes/${id}/pendientes`)
   setDatos(x=>({...x,id_orden_compra:Number(id),detalles:lineas.map(r=>({id_producto:Number(r.id_producto),cantidad_recibida:Number(r.cantidad_pendiente)}))}))
   setAviso(lineas.length?'Se cargaron los productos pendientes. Puedes reducir las cantidades si la entrega fue parcial.':'Esta orden no tiene unidades pendientes.')
  }catch(e){setAviso('No se pudieron consultar los productos de la orden: '+e.message)}
 }
 function elegirPedido(valor){const [idSede,idPedido]=valor.split(':').map(Number);const p=pendientes.find(x=>Number(x.id_sede)===idSede&&Number(x.id_pedido)===idPedido)
  if(p)setDatos(x=>({...x,id_sede:p.id_sede,id_pedido:p.id_pedido,valor:Number(p.saldo).toFixed(2)}))}
 function campoVisual(d,valor,onChange,key){
  const fuente=fuentes[d.id],lista=fuente?(opciones[fuente[0]]||[]):[]
  const filtrado=lista.filter(x=>{
   if(['id_almacen','id_almacen_origen','id_almacen_destino'].includes(d.id)){
    const valorSede=datos[d.id==='id_almacen_origen'?'id_sede_origen':d.id==='id_almacen_destino'?'id_sede_destino':'id_sede']
    return !valorSede||Number(x.id_sede)===Number(valorSede)
   }
   return true
  })
  const bloqueado=(d.id==='id_sede'&&sede!=null)||(d.id==='id_empleado'&&idEmpleado&&(modulo==='ventas'||modulo==='compras'))
  if(d.tipo==='select')return <select required value={valor??''} onChange={e=>onChange(e.target.value)}>{d.opciones.map(o=><option key={o} value={o}>{o}</option>)}</select>
  if(fuente&&d.tipo==='number'){
   if(['id_producto','id_cliente','id_proveedor','id_categoria'].includes(d.id))return <SelectorReferencia etiqueta={d.etiqueta} idCampo={d.id} idValor={fuente[1]} opciones={filtrado} valor={valor} onChange={(v,obj)=>{if(obj&&d.id==='id_producto')setOpciones(actual=>({...actual,productos:[...(actual.productos||[]).filter(p=>String(p.id_producto)!==String(v)),obj]}));onChange(v)}} bloqueado={bloqueado}/>
   if(filtrado.length)return <select required disabled={bloqueado} value={valor??''} onChange={e=>onChange(e.target.value)}><option value="">Selecciona {d.etiqueta.toLowerCase()}</option>{filtrado.map(x=><option key={x[fuente[1]]} value={x[fuente[1]]}>{fuente[2](x)} · #{x[fuente[1]]}</option>)}</select>
  }
  return <input type={d.tipo} min={d.tipo==='number'?0:undefined} step={d.tipo==='number'?'any':undefined} required={!['correo','telefono'].includes(d.id)} disabled={bloqueado} value={valor??''} onChange={e=>onChange(e.target.value)}/>
 }
 async function enviar(e){e.preventDefault()
  if(definicion.some(d=>d.tipo==='filas'&&datos[d.id]?.some(r=>!Number(r.id_producto)))){setAviso('Selecciona los productos de la lista antes de confirmar.');return}
  if(esPago){if(!seleccionado){setAviso('Selecciona un pedido con saldo de la lista.');return}if(datos.estado==='confirmado'&&Number(datos.valor)>Number(seleccionado.saldo)){setAviso('El abono supera el saldo disponible.');return}}
  if(esDevolucion&&(!datos.id_pedido||!datos.id_sede||!datos.detalles?.length||datos.detalles.some(d=>!d.id_producto||Number(d.cantidad)<=0))){setAviso('Elige un pedido y sus productos realmente vendidos.');return}
  if(esRecepcion&&(!datos.detalles?.length||datos.detalles.some(d=>Number(d.cantidad_recibida)<=0))){setAviso('Selecciona una orden con productos pendientes y verifica sus cantidades.');return}
  if(!window.confirm('¿Confirmas que deseas registrar esta operación en Neon?'))return
  const body={};for(const d of definicion){if(d.tipo==='filas')body[d.id]=datos[d.id].map(row=>Object.fromEntries(d.campos.map(c=>[c.id,convertir(row[c.id],c.tipo)])));
   else if(datos[d.id]!==''&&datos[d.id]!==null)body[d.id]=convertir(datos[d.id],d.tipo)}
  await alGuardar(body)
 }
 if(!definicion.length)return <div className="empty-inline">No existe un formulario para esta operación.</div>
 return <form onSubmit={enviar} className="form-fields assisted-form">
  <div className="assisted-heading"><CheckCircle2 size={19}/><span><strong>Formulario asistido</strong><small>Selecciona referencias existentes. El servidor validará la operación antes de guardarla.</small></span></div>
  {cargandoAyudas&&<div className="assisted-loading"><Loader2 className="spin" size={16}/> Consultando opciones disponibles…</div>}
  {esPago&&<div className="assisted-focus"><span className="assisted-icon"><Wallet size={23}/></span><div><label className="form-field"><span>Pedido con saldo pendiente</span><select required value={seleccionado?`${seleccionado.id_sede}:${seleccionado.id_pedido}`:''} onChange={e=>elegirPedido(e.target.value)}><option value="">Selecciona un pedido existente…</option>{seleccionado&&!pendientes.some(p=>String(p.id_pedido)===String(datos.id_pedido)&&String(p.id_sede)===String(datos.id_sede))&&<option value={`${datos.id_sede}:${datos.id_pedido}`}>Pedido #{datos.id_pedido} · Sede {datos.id_sede}</option>}{pendientes.map(p=><option key={`${p.id_sede}:${p.id_pedido}`} value={`${p.id_sede}:${p.id_pedido}`}>Pedido #{p.id_pedido} · Sede {p.id_sede} · {(opciones.clientes||[]).find(c=>Number(c.id_cliente)===Number(p.id_cliente))?.nombre_completo||`Cliente #${p.id_cliente}`} · Saldo {dinero(p.saldo)}</option>)}</select></label>{seleccionado&&<p className="assisted-summary">Total {dinero(seleccionado.total)} · Abonado {dinero(seleccionado.pagado)} · <strong>Pendiente {dinero(seleccionado.saldo)}</strong></p>}{!cargandoAyudas&&!pendientes.length&&<p className="assisted-empty">No hay pedidos con saldo disponibles para tu perfil. No se puede registrar un pago sin seleccionar un pedido.</p>}</div></div>}
  {esDevolucion&&<div className="assisted-focus"><span className="assisted-icon"><PackageCheck size={22}/></span><div><label className="form-field"><span>Pedido confirmado o completado</span><select required value={datos.id_sede&&datos.id_pedido?`${datos.id_sede}:${datos.id_pedido}`:''} onChange={e=>elegirPedidoDevolucion(e.target.value)}><option value="">Selecciona el pedido que se devuelve…</option>{datos.id_pedido&&datos.id_sede&&!pedidosDevolucion.some(p=>String(p.id_pedido)===String(datos.id_pedido)&&String(p.id_sede)===String(datos.id_sede))&&<option value={`${datos.id_sede}:${datos.id_pedido}`}>Pedido #{datos.id_pedido} · Sede {datos.id_sede} · precargado</option>}{pedidosDevolucion.map(p=><option key={`${p.id_sede}:${p.id_pedido}`} value={`${p.id_sede}:${p.id_pedido}`}>Pedido #{p.id_pedido} · Sede {p.id_sede} · Cliente #{p.id_cliente} · {p.estado}</option>)}</select></label><p className="assisted-summary">El sistema traerá los productos y las cantidades vendidas para que no tengas que buscarlos.</p></div></div>}
  {esRecepcion&&<div className="assisted-focus"><span className="assisted-icon"><PackageCheck size={22}/></span><div><label className="form-field"><span>Orden de compra pendiente</span><select required value={datos.id_orden_compra||''} onChange={e=>elegirOrden(e.target.value)}><option value="">Selecciona una orden existente…</option>{datos.id_orden_compra&&!ordenes.some(o=>String(o.id_orden_compra)===String(datos.id_orden_compra))&&<option value={datos.id_orden_compra}>Orden #{datos.id_orden_compra} · precargada</option>}{ordenes.map(o=><option key={o.id_orden_compra} value={o.id_orden_compra}>Orden #{o.id_orden_compra} · Proveedor {o.id_proveedor} · {o.estado}</option>)}</select></label><p className="assisted-summary">Al elegir una orden cargaremos sus productos pendientes para que confirmes la cantidad recibida.</p></div></div>}
  {definicion.map(d=>{
   if((esPago&&['id_sede','id_pedido'].includes(d.id))||(esRecepcion&&d.id==='id_orden_compra')||(esDevolucion&&['id_sede','id_pedido'].includes(d.id)))return null
   if(d.tipo!=='filas')return <label className="form-field" key={d.id}><span>{d.etiqueta}</span>{campoVisual(d,datos[d.id],v=>actualizar(d.id,v),d.id)}</label>
   return <div className="form-lines" key={d.id}><div className="form-lines-head"><h4>{d.etiqueta}</h4><button type="button" className="btn light" disabled={esDevolucion} onClick={()=>sumarFila(d)}><Plus size={16}/> Añadir producto</button></div>{datos[d.id]?.map((fila,i)=><div key={i} className="form-line"><span className="row-number">{i+1}</span>{d.campos.map(c=><label key={c.id}><small>{c.etiqueta}</small>{esDevolucion&&c.id==='id_producto'?<input readOnly value={(opciones.productos||[]).find(p=>String(p.id_producto)===String(fila.id_producto))?.nombre||`Producto #${fila.id_producto}`} aria-label="Producto vendido"/>:campoVisual(c,fila[c.id],v=>editarFila(d.id,i,c.id,v),`${i}-${c.id}`)}</label>)}<button type="button" className="icon-btn remove" aria-label="Quitar línea" disabled={esDevolucion||datos[d.id]?.length===1} onClick={()=>quitarFila(d,i)}><Trash2 size={17}/></button></div>)}</div>
  })}
  {aviso&&<div className="form-guide"><Info size={17}/>{aviso}</div>}
  <div className="form-footer"><span>{esPago?'El saldo se valida nuevamente en Ventas.':esRecepcion?'Una recepción no puede superar lo pendiente.':'La información se validará antes de guardar.'}</span><button className="btn primary" disabled={cargando||cargandoAyudas||(esPago&&!seleccionado)}><Save size={17}/>{cargando?'Guardando…':'Confirmar operación'}</button></div>
 </form>
}
