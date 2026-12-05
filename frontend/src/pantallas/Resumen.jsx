import React from 'react'
import {ArrowUpRight,ArrowRight,BookOpen,Boxes,ShoppingCart,Warehouse,ReceiptText,ChartNoAxesCombined,UsersRound,ShieldCheck} from 'lucide-react'
const iconos={catalogo:Boxes,identidad:UsersRound,compras:ShoppingCart,inventarios:Warehouse,ventas:ReceiptText,reportes:ChartNoAxesCombined}
const prioridades={
 vendedor:{nombre:'Atender clientes y cobrar pedidos',descripcion:'Consulta los pedidos de tu sede, registra ventas y cobra saldos sin buscar números manualmente.',modulo:'ventas',recurso:'pagos',tipo:'registros'},
 compras:{nombre:'Coordinar el abastecimiento',descripcion:'Revisa órdenes y registra las recepciones de productos de tu proveedor.',modulo:'compras',recurso:'ordenes',tipo:'consultas'},
 inventario:{nombre:'Revisar existencias y faltantes',descripcion:'Compara el inventario disponible con el mínimo necesario en cada almacén.',modulo:'inventarios',recurso:'alertas',tipo:'consultas'},
 administrador_lector:{nombre:'Consultar toda la empresa sin modificar datos',descripcion:'Accede a todos los modulos y al directorio de usuarios con permisos de solo lectura.',modulo:'usuarios',recurso:null,tipo:'consultas'},
 gerencia:{nombre:'Entender lo que ocurre en la empresa',descripcion:'Consulta los indicadores consolidados, sin alterar los registros operativos.',modulo:'reportes',recurso:'vista_reporte_corporativo',tipo:'consultas'},
 auditor:{nombre:'Revisar movimientos y controles',descripcion:'Inspecciona los registros permitidos y comprueba la trazabilidad del sistema.',modulo:'identidad',recurso:'auditoria',tipo:'consultas'},
 administrador:{nombre:'Organizar la operación',descripcion:'Gestiona usuarios, sedes y permisos; después consulta los módulos que necesites.',modulo:'usuarios',recurso:null,tipo:'consultas'},
}
export default function Resumen({usuario,ir}){
 const p=usuario.rol==='administrador'&&!usuario.es_admin_global?{nombre:'Tu sede, bajo control',descripcion:'Supervisa existencias y pedidos de la sede que administras.',modulo:'inventarios',recurso:'existencias',tipo:'consultas'}:(prioridades[usuario.rol]||prioridades.vendedor)
 const accion=usuario.es_admin_global?'usuarios':(usuario.menu.some(m=>m.id===p.modulo)?p.modulo:usuario.menu[0]?.id||'recorrido')
 const destino=accion===p.modulo?{tipo:p.tipo,recurso:p.recurso}:null
 const fecha=new Intl.DateTimeFormat('es-CO',{day:'numeric',month:'long',year:'numeric'}).format(new Date())
 return <div className="screen-content focus-screen"><div className="page-heading"><div><div className="eyebrow">TU ESPACIO / {fecha.toUpperCase()}</div><h1>Hola, {usuario.nombre.split(' ')[0]}.</h1><p>Organizamos el sistema alrededor de lo que necesitas hacer hoy.</p></div><div className="profile-pill"><ShieldCheck size={16}/>{usuario.rol_visible}{usuario.sede_limitada?' · Sede '+usuario.sede_limitada:''}</div></div>
 <section className="focus-hero"><div><span className="focus-overline">PRIMERA TAREA SUGERIDA</span><h2>{p.nombre}</h2><p>{p.descripcion}</p><div className="focus-actions"><button className="btn primary" onClick={()=>ir(accion,destino)}>Empezar tarea <ArrowRight size={17}/></button><button className="btn light" onClick={()=>ir('recorrido')}>Ver mi tutorial <BookOpen size={16}/></button></div></div><div className="focus-watermark">EC<span>OPERACIONES</span></div></section>
 <div className="section-title focus-title"><div><span className="eyebrow">ACCESOS A TU ÁREA</span><h2>Herramientas disponibles</h2><p>Solo aparecen las funcionalidades habilitadas para tu usuario.</p></div><span>{usuario.menu.length} módulos</span></div>
 <div className="focus-modules">{usuario.menu.map(m=>{const Icon=iconos[m.id]||Boxes;return <button key={m.id} className="focus-module" onClick={()=>ir(m.id)}><span className="focus-module-icon"><Icon size={20}/></span><span className="focus-module-info"><strong>{m.nombre}</strong><small>{m.descripcion}</small></span><ArrowUpRight size={19}/></button>})}</div>
 <div className="focus-note"><BookOpen size={20}/><div><strong>¿Es tu primera vez en este puesto?</strong><p>Elige un tutorial y sigue el caso paso a paso. Ningún tutorial modifica la base sin tu confirmación.</p></div><button className="btn light" onClick={()=>ir('recorrido')}>Aprender <ArrowRight size={16}/></button></div></div>
}
