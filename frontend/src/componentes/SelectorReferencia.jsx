import React,{useEffect,useMemo,useRef,useState} from 'react'
import {Search, X, CheckCircle2, PackageSearch, Filter} from 'lucide-react'
import {tituloCampo,api} from '../lib/api'

const texto = v => v == null ? '' : String(v)
const moneda = v => new Intl.NumberFormat('es-CO',{style:'currency',currency:'COP',maximumFractionDigits:0}).format(Number(v||0))

// Solo permite elegir entre referencias que la Pasarela ya autorizo y entrego.
// El backend siempre debe validar nuevamente el identificador elegido.
export default function SelectorReferencia({etiqueta,idCampo,idValor,opciones=[],valor,onChange,bloqueado=false,relacionada=''}) {
 const [abierto,setAbierto]=useState(false),[buscar,setBuscar]=useState(''),[estado,setEstado]=useState(''),[categoria,setCategoria]=useState(''),[minimo,setMinimo]=useState(''),[maximo,setMaximo]=useState(''),[remotas,setRemotas]=useState([]),[buscandoRemoto,setBuscandoRemoto]=useState(false)
 const buscarRef=useRef(null)
 const esProducto=idCampo==='id_producto'
 const todas=useMemo(()=>{const mapa=new Map();[...opciones,...remotas].forEach(x=>mapa.set(String(x[idValor]),x));return [...mapa.values()]},[opciones,remotas,idValor])
 const elegido=todas.find(x=>String(x[idValor])===String(valor))
 const descripcion=x=> esProducto?`${x.sku||'SKU —'} · ${x.nombre||'Producto'}`:texto(x.nombre_completo||x.razon_social||x.nombre||x.descripcion||`Registro #${x[idValor]}`)
 const categorias=useMemo(()=>[...new Set(todas.map(x=>texto(x.id_categoria)).filter(Boolean))].sort(),[todas])
 const estados=useMemo(()=>[...new Set(todas.map(x=>texto(x.estado)).filter(Boolean))].sort(),[todas])
 const filtradas=useMemo(()=>todas.filter(x=>{
   if(buscar && !Object.values(x).some(v=>texto(v).toLowerCase().includes(buscar.trim().toLowerCase())))return false
   if(estado&&texto(x.estado)!==estado)return false
   if(categoria&&texto(x.id_categoria)!==categoria)return false
   if(esProducto && minimo!=='' && Number(x.precio_lista)<Number(minimo))return false
   if(esProducto && maximo!=='' && Number(x.precio_lista)>Number(maximo))return false
   return true
 }),[todas,buscar,estado,categoria,minimo,maximo,esProducto])
 function cerrar(){setAbierto(false)}
 useEffect(()=>{if(!abierto||!esProducto||buscar.trim().length<2){setRemotas([]);setBuscandoRemoto(false);return}
  let vivo=true;setBuscandoRemoto(true)
  const t=setTimeout(()=>{api(`/api/datos/catalogo/productos?limite=100&busqueda=${encodeURIComponent(buscar.trim())}`).then(r=>{if(vivo)setRemotas(Array.isArray(r)?r:[])}).catch(()=>{if(vivo)setRemotas([])}).finally(()=>{if(vivo)setBuscandoRemoto(false)})},300)
  return()=>{vivo=false;clearTimeout(t)}
 },[abierto,esProducto,buscar])
 function abrir(){if(bloqueado)return;setBuscar('');setRemotas([]);setEstado('');setCategoria('');setMinimo('');setMaximo('');setAbierto(true)}
 useEffect(()=>{if(!abierto)return;buscarRef.current?.focus();const esc=e=>{if(e.key==='Escape')cerrar()};window.addEventListener('keydown',esc);return()=>window.removeEventListener('keydown',esc)},[abierto])
 return <>
  <div className="reference-field"><div className="reference-selected"><span className="reference-name">{elegido?descripcion(elegido):valor?`${etiqueta} #${valor}`:`Sin ${etiqueta.toLowerCase()} seleccionado`}</span>{esProducto&&elegido&&<small>{moneda(elegido.precio_lista)} · {elegido.estado||'sin estado'}</small>}</div><button className="btn light reference-open" type="button" disabled={bloqueado||(!opciones.length&&!esProducto)} onClick={abrir}><Search size={15}/> Buscar</button></div>
  {!opciones.length&&!bloqueado&&<small className="reference-warning">No se cargaron opciones del catálogo. Verifica la conexión o permisos.</small>}
  {abierto&&<div className="record-overlay" onMouseDown={e=>{if(e.currentTarget===e.target)cerrar()}}><aside role="dialog" aria-modal="true" aria-label={`Seleccionar ${etiqueta.toLowerCase()}`} className="record-drawer picker-drawer"><div className="record-drawer-head"><div><span className="eyebrow">SELECCIÓN ASISTIDA</span><h2>{esProducto?'Buscar productos':`Seleccionar ${etiqueta.toLowerCase()}`}</h2><p>Elige un registro del catálogo. No tienes que recordar su número.</p></div><button className="icon-btn" onClick={cerrar} aria-label="Cerrar selector"><X size={20}/></button></div>
   <div className="record-drawer-body picker-body"><label className="search-box picker-search"><Search size={16}/><input ref={buscarRef} aria-label="Buscar referencia" value={buscar} onChange={e=>setBuscar(e.target.value)} placeholder="Nombre, identificador, referencia…"/></label>
   <div className="picker-filters"><Filter size={15}/>{estados.length>0&&<select aria-label="Filtrar estado" value={estado} onChange={e=>setEstado(e.target.value)}><option value="">Todos los estados</option>{estados.map(e=><option key={e}>{e}</option>)}</select>}{esProducto&&categorias.length>0&&<select aria-label="Filtrar categoría" value={categoria} onChange={e=>setCategoria(e.target.value)}><option value="">Todas las categorías</option>{categorias.map(c=><option key={c} value={c}>Categoría #{c}</option>)}</select>}{esProducto&&<><input aria-label="Precio mínimo" type="number" min="0" placeholder="Precio mínimo" value={minimo} onChange={e=>setMinimo(e.target.value)}/><input aria-label="Precio máximo" type="number" min="0" placeholder="Precio máximo" value={maximo} onChange={e=>setMaximo(e.target.value)}/></>}</div>
   <p className="picker-result-count">{filtradas.length} coincidencia(s) {buscandoRemoto?'· Consultando Catálogo…':''}</p><div className="picker-list">{filtradas.map(x=><button type="button" key={x[idValor]} className="picker-choice" onClick={()=>{onChange(x[idValor],x);cerrar()}}><span className="picker-choice-icon">{String(x[idValor])===String(valor)?<CheckCircle2 size={18}/>:<PackageSearch size={18}/>}</span><span className="picker-choice-label"><strong>{descripcion(x)}</strong><small>Identificador #{x[idValor]}{x.id_sede?` · Sede ${x.id_sede}`:''}{x.estado?` · ${x.estado}`:''}</small></span>{esProducto&&<b>{moneda(x.precio_lista)}</b>}</button>)}{!filtradas.length&&<div className="picker-empty">No hay coincidencias entre las referencias cargadas. Cambia los filtros.</div>}</div>
   <p className="filter-help">En productos, buscar por nombre o SKU también consulta Catálogo en el servidor. Los filtros de precio, categoría y estado se aplican a los resultados visibles; cada consulta devuelve hasta 100 referencias.</p></div><div className="record-drawer-foot"><button className="btn light" type="button" onClick={cerrar}>Volver sin seleccionar</button></div></aside></div>}
 </>
}
