import React from 'react'
import {LayoutDashboard,Boxes,UsersRound,ShoppingCart,Warehouse,ReceiptText,ChartNoAxesCombined,BookOpen,Activity,LogOut,X,HelpCircle} from 'lucide-react'
const iconos={catalogo:Boxes,identidad:UsersRound,compras:ShoppingCart,inventarios:Warehouse,ventas:ReceiptText,reportes:ChartNoAxesCombined}
export default function Navegacion({usuario,pagina,cambiar,salir,movil,ocultar}){
 const modulos=[{id:'inicio',nombre:'Mi espacio',Icon:LayoutDashboard},...usuario.menu.map(m=>({id:m.id,nombre:m.nombre,Icon:iconos[m.id]||Boxes}))]
 const apoyo=[{id:'recorrido',nombre:'Aprender con un caso',Icon:BookOpen},{id:'ayuda',nombre:'Ayuda',Icon:HelpCircle}]
 const administracion=[...(usuario.es_admin_global?[{id:'usuarios',nombre:'Usuarios y sedes',Icon:UsersRound},{id:'sistema',nombre:'Estado técnico',Icon:Activity}]:[])]
 const iniciales=usuario.nombre.split(' ').slice(0,2).map(s=>s[0]).join('').toUpperCase()
 function item(l){return <button key={l.id} onClick={()=>{cambiar(l.id);ocultar()}} className={'nav-link '+(pagina===l.id?'selected':'')} aria-current={pagina===l.id?'page':undefined}><l.Icon size={17}/><span>{l.nombre}</span></button>}
 return <><div className={'sidebar-overlay '+(movil?'shown':'')} onClick={ocultar}/><aside className={'sidebar new-sidebar '+(movil?'open':'')}>
  <div className="sidebar-brand"><div className="brand-mark"><Boxes size={20}/></div><div><strong>Empresa Comercial</strong><small>Plataforma de gestión</small></div><button className="sidebar-close" onClick={ocultar}><X size={18}/></button></div>
  <div className="nav-scroll"><div className="nav-group"><div className="nav-heading">TU TRABAJO</div>{modulos.map(item)}</div><div className="nav-group"><div className="nav-heading">APRENDIZAJE</div>{apoyo.map(item)}</div>{!!administracion.length&&<div className="nav-group"><div className="nav-heading">CONFIGURACIÓN</div>{administracion.map(item)}</div>}</div>
  <div className="sidebar-foot"><div className="user-card"><div className="user-avatar">{iniciales}</div><div><strong>{usuario.nombre}</strong><small>{usuario.rol_visible}{usuario.sede_limitada?' · Sede '+usuario.sede_limitada:''}</small></div></div><button className="logout-link" onClick={salir}><LogOut size={17}/> Cerrar sesión</button></div>
 </aside></>
}
