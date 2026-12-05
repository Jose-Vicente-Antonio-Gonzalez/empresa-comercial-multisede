import React,{useEffect,useState} from 'react'
import {Menu,Search,Bell,ChevronRight,LogOut,ShieldCheck,Database,CheckCircle2,AlertCircle,Boxes} from 'lucide-react'
import {api,setToken} from './lib/api'
import InicioSesion from './componentes/InicioSesion'
import Navegacion from './componentes/Navegacion'
import Resumen from './pantallas/Resumen'
import Modulo from './pantallas/Modulo'
import Administracion from './pantallas/Administracion'
import Recorrido from './pantallas/Recorrido'
import Sistema from './pantallas/Sistema'
import Ayuda from './pantallas/Ayuda'

export default function App(){
 const [sesion,setSesion]=useState(null),[cargando,setCargando]=useState(true),[inicioCargando,setInicioCargando]=useState(false)
 const [pagina,setPagina]=useState('inicio'),[recursoInicial,setRecursoInicial]=useState(null),[movil,setMovil]=useState(false)
 const [demo,setDemo]=useState(false),[toast,setToast]=useState(null)
 useEffect(()=>{api('/api/configuracion-publica').then(d=>setDemo(Boolean(d.demo))).catch(()=>{});
   api('/api/sesion/actual').then(u=>{setSesion(u);setToken(u.csrf)}).catch(()=>setSesion(null)).finally(()=>setCargando(false))},[])
 function notificar(mensaje,error=false){setToast({mensaje,error,id:Date.now()});setTimeout(()=>setToast(x=>x?.mensaje===mensaje?null:x),4500)}
 async function entrar(usuario,clave){setInicioCargando(true);try{await api('/api/sesion/iniciar',{method:'POST',body:{usuario,clave}});const u=await api('/api/sesion/actual');setSesion(u);setToken(u.csrf);setPagina('inicio');notificar('Bienvenido a Empresa Comercial.')}finally{setInicioCargando(false)}}
 async function salir(){try{await api('/api/sesion/cerrar',{method:'POST'})}catch{}setToken('');setSesion(null);setPagina('inicio')}
 function ir(id,recurso){const esModulo=sesion?.menu.some(m=>m.id===id);const especiales=['inicio','recorrido','roles','ayuda','sistema',...(sesion?.es_admin_global?['usuarios']:[])];
  if(!esModulo&&!especiales.includes(id)){notificar('Tu perfil no tiene acceso a ese módulo. Cambia de usuario para continuar.',true);return}
  setPagina(id);setRecursoInicial(recurso||null);setMovil(false);window.scrollTo({top:0,behavior:'smooth'})}
 if(cargando)return <div className="loading-app"><span className="brand-mark"><Boxes size={25}/></span><p>Preparando Empresa Comercial…</p></div>
 if(!sesion)return <InicioSesion onLogin={entrar} cargando={inicioCargando} demo={demo}/>
 const modulo=sesion.menu.find(m=>m.id===pagina)
 const nombrePagina=modulo?.nombre||({inicio:'Resumen general',usuarios:'Administración de usuarios',recorrido:'Aprender con un caso',sistema:'Estado del sistema',roles:'Perfiles y permisos',ayuda:'Centro de ayuda'}[pagina]||'Resumen')
 return <div className="app-shell"><Navegacion usuario={sesion} pagina={pagina} cambiar={ir} salir={salir} movil={movil} ocultar={()=>setMovil(false)}/><div className="main-area"><header className="app-topbar"><div className="topbar-left"><button className="icon-btn mobile-menu" onClick={()=>setMovil(!movil)} aria-label="Abrir menú"><Menu size={21}/></button><div className="breadcrumb">Empresa Comercial <ChevronRight size={15}/><strong>{nombrePagina}</strong></div></div><div className="topbar-right"><span className="topbar-online">Sesión activa</span><div className="topbar-user"><span className="topbar-user-avatar">{sesion.nombre.split(' ').slice(0,2).map(x=>x[0]).join('').toUpperCase()}</span><span><b>{sesion.nombre}</b><small>{sesion.rol_visible}</small></span></div></div></header>
  <main className="main-scroll">{pagina==='inicio'?<Resumen usuario={sesion} ir={ir}/>:modulo?<Modulo key={modulo.id} usuario={sesion} modulo={modulo} registroInicial={recursoInicial} notificar={notificar} ir={ir}/>:pagina==='usuarios'?<Administracion notificar={notificar} registroInicial={recursoInicial} soloLectura={sesion.solo_lectura||false}/>:pagina==='recorrido'?<Recorrido usuario={sesion} ir={ir} notificar={notificar} onSalir={salir}/>:pagina==='sistema'?<Sistema notificar={notificar}/>:<Ayuda pagina={pagina} ir={ir}/>}</main>
  <footer className="app-footer"><span>Empresa Comercial · Plataforma multisede</span><span>Acceso según tu perfil</span></footer></div>
  {toast&&<div key={toast.id} className={'toast '+(toast.error?'error':'ok')} role="status">{toast.error?<AlertCircle size={19}/>:<CheckCircle2 size={19}/>}<span>{toast.mensaje}</span><button onClick={()=>setToast(null)}>×</button></div>}
 </div>
}
