import React,{useMemo,useState} from 'react'
import {FlaskConical,RotateCcw,CheckCircle2,AlertTriangle,ShieldCheck,ServerOff} from 'lucide-react'
import {escogerCaso,resolverCantidad} from '../lib/escenarios'

export default function Simulacion({paso}){
 const caso=useMemo(()=>escogerCaso(paso),[paso])
 const [cantidad,setCantidad]=useState(''),[eleccion,setEleccion]=useState(null),[resultado,setResultado]=useState(null)
 React.useEffect(()=>{setCantidad('');setEleccion(null);setResultado(null)},[paso])
 if(!caso)return null
 const esNumerica=['pago','recepcion','stock'].includes(caso.tipo)
 const opciones=caso.tipo==='incidente'?['Detengo todas las bases y borro registros','Compruebo Compras; continúo con los módulos independientes y aviso del incidente','Simulo caídas reales de Neon para practicar']:caso.respuestas
 const correcta=caso.tipo==='incidente'?1:caso.correcta
 function probar(){
  if(esNumerica){setResultado(resolverCantidad(caso,cantidad));return}
  if(caso.tipo==='cuenta'){setResultado({ok:true,mensaje:'Cuenta ficticia preparada. Un usuario nuevo todavía necesitaría autorización real para ingresar; no se ha creado ninguno.'});return}
  setResultado({ok:eleccion===correcta,mensaje:eleccion===correcta?(caso.explicacion||'El resto de módulos puede permanecer disponible si no depende del servicio afectado. No se ha desconectado ninguno.'):'Revisa la decisión: no se deben falsificar registros ni alterar servicios para demostrar una eventualidad.'})
 }
 return <section className="practice-lab" aria-label="Ejercicio seguro sin cambios de base de datos"><div className="practice-title"><span className="practice-icon"><FlaskConical size={19}/></span><div><strong>Prueba este caso</strong><small>Laboratorio ficticio. No modifica Neon ni envía operaciones a ninguna API.</small></div></div><h4>{caso.titulo}</h4><p>{caso.pregunta}</p>
 {caso.tipo==='pago'&&<div className="practice-data"><span>Pedido #9021</span><span>Total $250.000</span><span>Abonado $115.000</span><strong>Pendiente $135.000</strong></div>}
 {caso.tipo==='recepcion'&&<div className="practice-data"><span>Orden #701</span><span>Solicitadas 20</span><span>Recibidas 12</span><strong>Pendientes 8</strong></div>}
 {caso.tipo==='stock'&&<div className="practice-data"><span>{caso.producto}</span><span>Existencia 5</span><strong>Mínimo 10</strong></div>}
 {esNumerica&&<label className="practice-number"><span>{caso.tipo==='pago'?'Valor del abono ficticio':'Cantidad de unidades'}</span><input type="number" min={caso.tipo==='stock'?'0':'0.01'} step={caso.tipo==='pago'?'0.01':'1'} value={cantidad} onChange={e=>{setCantidad(e.target.value);setResultado(null)}} placeholder="Escribe una cantidad"/></label>}
 {caso.tipo==='cuenta'&&<div className="practice-data"><span>Empleado ficticio: Ana Prueba</span><span>Rol: Vendedor</span><strong>Sede Norte</strong></div>}
 {opciones&&<div className="practice-options">{opciones.map((op,i)=><button type="button" key={i} className={eleccion===i?'chosen':''} onClick={()=>{setEleccion(i);setResultado(null)}}>{String.fromCharCode(65+i)}. {op}</button>)}</div>}
 <div className="practice-actions"><button type="button" className="btn primary" disabled={opciones&&eleccion==null} onClick={probar}><ShieldCheck size={16}/> Comprobar respuesta</button><button type="button" className="btn ghost" onClick={()=>{setCantidad('');setEleccion(null);setResultado(null)}}><RotateCcw size={15}/> Reiniciar</button></div>
 {resultado&&<div className={'practice-result '+(resultado.ok?'passed':'failed')} role="status">{resultado.ok?<CheckCircle2 size={18}/>:<AlertTriangle size={18}/>}<span>{resultado.mensaje}</span></div>}
 {caso.tipo==='incidente'&&<div className="practice-incident"><ServerOff size={16}/> Simulación de caída: Compras aparece no disponible aquí únicamente; el backend y las seis bases siguen funcionando.</div>}
 </section>
}
