import React, {useEffect, useMemo, useState} from 'react'
import {BookOpen, ArrowLeft, ArrowRight, CheckCircle2, Circle, AlertTriangle, Play, LockKeyhole, UserRoundCheck, Compass, RotateCcw, ChevronRight, ShieldCheck} from 'lucide-react'
import {api} from '../lib/api'
import Simulacion from '../componentes/Simulacion'

const rolNombre={todos:'Todos los roles',vendedor:'Vendedor',compras:'Compras',inventario:'Inventarios',gerencia:'Gerencia',auditor:'Auditor',administrador:'Administrador',administrador_sede:'Coordinador de sede'}
const nombreModulo={catalogo:'Catálogo',ventas:'Ventas',compras:'Compras',inventarios:'Inventarios',reportes:'Reportes',identidad:'Identidad'}
export default function Recorrido({usuario,ir,notificar,onSalir}){
 const [rutas,setRutas]=useState([])
 const [rutaId,setRutaId]=useState('')
 const [indice,setIndice]=useState(0)
 const [completados,setCompletados]=useState([])
 useEffect(()=>{api('/api/recorrido').then(d=>setRutas(d.rutas||[])).catch(e=>notificar(e.message,true))},[])
 const perfilReal=usuario.rol==='administrador'&&!usuario.es_admin_global?'administrador_sede':usuario.rol
 useEffect(()=>{
  if(!rutas.length)return
  const propia=rutas.find(x=>x.perfil===perfilReal && (usuario.es_admin_global||x.perfil!=='administrador'))
  const primera=propia?.id||(usuario.es_admin_global?'general':rutas[0]?.id)
  setRutaId(primera)
 },[rutas,perfilReal,usuario.es_admin_global])
 const ruta=rutas.find(x=>x.id===rutaId),pasos=ruta?.pasos||[],paso=pasos[indice]
 const storageKey=`empresa_tutorial_${usuario.usuario}_${rutaId}`
 useEffect(()=>{
  if(!rutaId)return
  try{setCompletados(JSON.parse(localStorage.getItem(storageKey)||'[]'))}catch{setCompletados([])}
  setIndice(0)
 },[storageKey])
 function elegirRuta(id){setRutaId(id)}
 function cambiar(i){setIndice(Math.max(0,Math.min(i,pasos.length-1)))}
 function completar(){const next=completados.includes(indice)?completados.filter(i=>i!==indice):[...completados,indice];setCompletados(next);localStorage.setItem(storageKey,JSON.stringify(next))}
 function reiniciar(){setIndice(0);setCompletados([]);localStorage.removeItem(storageKey)}
 const puedeAbrir=paso?.modulo&&usuario.menu.some(m=>m.id===paso.modulo && (paso.vista==='registros' ? m.registros[paso.recurso] : m.consultas[paso.recurso]))
 const puedeActuar=paso?.actor===perfilReal || (paso?.actor==='administrador'&&usuario.es_admin_global)
 const disponibles=useMemo(()=>rutas.filter(r=>usuario.es_admin_global||r.perfil===perfilReal),[rutas,perfilReal,usuario.es_admin_global])
 const otras=[] // El servidor ya limita las rutas al rol. No mostrar otros puestos.
 return <div className="screen-content learning-screen">
  <div className="page-heading learning-heading"><div><span className="eyebrow">CENTRO DE APRENDIZAJE / GUÍAS POR PUESTO</span><h1>Aprender haciendo.</h1><p>Practica con un caso de tu puesto. Los ejercicios no guardan operaciones en la base de datos.</p></div><div className="learning-tag"><BookOpen size={17}/> Tutorial interactivo · Sin cambios automáticos</div></div>
  <section className="learning-chooser" aria-label="Selecciona un recorrido">
   <div className="learning-chooser-top"><div><strong>Elige tu recorrido</strong><span>Recomendados para tu perfil</span></div></div>
   <div className="learning-route-list">{disponibles.map(r=><button key={r.id} className={'learning-route '+(rutaId===r.id?'active':'')} onClick={()=>elegirRuta(r.id)}><span>{r.id==='general'?<Compass size={20}/>:<UserRoundCheck size={20}/>}</span><strong>{r.titulo}</strong><small>{r.pasos.length} pasos</small></button>)}</div>

  </section>
  {ruta&&<div className="learning-layout"><aside className="learning-outline"><div className="learning-outline-heading"><span>LA RUTA</span><strong>{ruta.titulo}</strong><small>{ruta.resumen}</small></div><div className="learning-progress"><span>{completados.length} de {pasos.length} completados</span><div><i style={{width:`${pasos.length?100*completados.length/pasos.length:0}%`}}/></div></div><div className="learning-outline-list">{pasos.map((s,i)=><button key={i} className={'learning-outline-step '+(i===indice?'active':'')} onClick={()=>cambiar(i)}><span>{completados.includes(i)?<CheckCircle2 size={17}/>:String(i+1).padStart(2,'0')}</span><div><strong>{s.titulo}</strong><small>{rolNombre[s.actor]||s.actor}</small></div></button>)}</div></aside>
   <article className="learning-article"><div className="learning-kicker"><span>CAPÍTULO {String(indice+1).padStart(2,'0')} <ChevronRight size={13}/> {String(pasos.length).padStart(2,'0')}</span><span>{rolNombre[paso?.actor]||paso?.actor}</span></div>
    <h2>{paso?.titulo}</h2><p className="learning-lead">{paso?.problema}</p>
    <div className="learning-section"><small>01 / CONTEXTO</small><p>Estás trabajando como <strong>{rolNombre[paso.actor]||paso.actor}</strong>. Antes de actuar, identifica qué información necesitas y qué datos puedes modificar.</p></div>
    <div className="learning-section"><small>02 / TU SIGUIENTE ACCIÓN</small><p>{paso.accion}</p>
     {puedeAbrir?<button className="btn primary" onClick={()=>ir(paso.modulo,{tipo:paso.vista,recurso:paso.recurso})}>Ir a {nombreModulo[paso.modulo]||paso.modulo} <ArrowRight size={17}/></button>:paso.modulo?<div className="learning-restricted"><LockKeyhole size={17}/><span>Este módulo no está habilitado para tu sesión. Para practicarlo, entra con el perfil <strong>{rolNombre[paso.actor]||paso.actor}</strong>.</span><button className="btn light" onClick={onSalir}>Cambiar usuario</button></div>:paso.actor==='administrador'&&usuario.es_admin_global?<button className="btn primary" onClick={()=>ir(paso.tipo==='consulta'?'sistema':'usuarios')}>Abrir administración <ArrowRight size={17}/></button>:paso.actor==='administrador'?<div className="learning-restricted"><LockKeyhole size={17}/> La administración solo está disponible para el administrador general. <button className="btn light" onClick={onSalir}>Cambiar usuario</button></div>:null}

    </div>
    <Simulacion paso={paso}/>
    <div className="learning-section learning-observe"><small>03 / QUÉ DEBES COMPROBAR</small><p>{paso.esperado}</p><span>La guía no modifica datos. Los formularios reales solicitan confirmación por separado.</span></div>
    {paso?.eventualidad&&<details className="learning-situation"><summary>¿Qué harías si ocurre un problema?</summary><p>{paso.eventualidad}</p><strong>Cómo responder</strong><p>{paso.respuesta}</p></details>}
    <div className="learning-bottom"><button className="btn light" onClick={()=>cambiar(indice-1)} disabled={indice===0}><ArrowLeft size={16}/> Anterior</button><button className={'learning-check '+(completados.includes(indice)?'checked':'')} onClick={completar}>{completados.includes(indice)?<CheckCircle2 size={17}/>:<Circle size={17}/>} {completados.includes(indice)?'Paso completado':'Marcar como realizado'}</button><button className="btn primary" onClick={()=>cambiar(indice+1)} disabled={indice===pasos.length-1}>Siguiente <ArrowRight size={16}/></button></div>
    {completados.length===pasos.length&&<div className="learning-finished"><ShieldCheck size={19}/> Recorrido completado. <button onClick={reiniciar}>Repetir recorrido <RotateCcw size={14}/></button></div>}
   </article>
  </div>}
 </div>
}
