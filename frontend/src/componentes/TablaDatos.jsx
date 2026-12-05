import React,{useCallback,useEffect,useMemo,useRef,useState} from 'react'
import {Search,Download,FileSearch,ChevronLeft,ChevronRight,Eye,SlidersHorizontal,X,ArrowUpRight,RotateCcw} from 'lucide-react'
import {api,tituloCampo,descargarCSV} from '../lib/api'
import {accionesPermitidas} from '../lib/accionesRegistro'
import {filtrarFilasAvanzado} from '../lib/filtros'
import FiltrosAvanzados from './FiltrosAvanzados'
const texto=v=>v==null?'':typeof v==='object'?JSON.stringify(v):String(v)
const dinero=new Intl.NumberFormat('es-CO',{maximumFractionDigits:2})
function celda(v,col){if(v==null)return <span className="muted">—</span>
 if(col==='estado')return <span className={'state-tag '+(/activ|confirm|complet/.test(String(v).toLowerCase())?'ok':/pend|parcial/.test(String(v).toLowerCase())?'warn':'')}>{texto(v)}</span>
 if(typeof v==='number'&&/precio|valor|costo|total|saldo|pagado/i.test(col))return dinero.format(v)
 const s=texto(v);return <span title={s}>{s.length>73?s.slice(0,72)+'…':s}</span>}
function Detalle({fila,servicio,recurso,menu,esAdminGlobal,onCerrar,onAccion}){
 const ref=useRef(null),[lineas,setLineas]=useState(null),[cargandoLineas,setCargandoLineas]=useState(false),[errorLineas,setErrorLineas]=useState('')
 const detalleId=({ 'ventas/pedidos':'id_pedido','compras/ordenes':'id_orden_compra','compras/recepciones':'id_recepcion','inventarios/transferencias':'id_transferencia'})[`${servicio}/${recurso}`]
 useEffect(()=>{let vivo=true;if(!detalleId||!fila?.[detalleId])return
   setCargandoLineas(true);const q=servicio==='ventas'?`?id_sede=${encodeURIComponent(fila.id_sede)}`:''
   api(`/api/detalle/${servicio}/${recurso}/${encodeURIComponent(fila[detalleId])}${q}`).then(r=>{if(vivo)setLineas(Array.isArray(r)?r:[])}).catch(e=>{if(vivo)setErrorLineas(e.message)}).finally(()=>{if(vivo)setCargandoLineas(false)})
   return()=>{vivo=false}
 },[detalleId,fila,servicio,recurso])

 useEffect(()=>{ref.current?.focus();const esc=e=>{if(e.key==='Escape')onCerrar()};window.addEventListener('keydown',esc);return()=>window.removeEventListener('keydown',esc)},[onCerrar])
 const acciones=accionesPermitidas(servicio,recurso,fila,menu,esAdminGlobal)
 return <div className="record-overlay" onMouseDown={e=>{if(e.target===e.currentTarget)onCerrar()}}>
  <aside className="record-drawer" role="dialog" aria-modal="true" aria-label="Detalle del registro" ref={ref} tabIndex={-1}>
   <div className="record-drawer-head"><div><span className="eyebrow">FICHA DE REGISTRO</span><h2>{tituloCampo(recurso)}</h2><p>Comprueba los valores antes de iniciar una operación.</p></div><button className="icon-btn" onClick={onCerrar} aria-label="Cerrar ficha"><X size={20}/></button></div>
   <div className="record-drawer-body"><div className="record-details">{Object.entries(fila||{}).map(([k,v])=><div key={k}><span>{tituloCampo(k)}</span><strong>{texto(v)||'—'}</strong></div>)}</div>
    {detalleId&&<div className="record-subdetails"><h3>Detalle de la operación</h3>{cargandoLineas?<p>Consultando líneas del documento…</p>:errorLineas?<p className="muted">{errorLineas}</p>:lineas?.length?<div className="record-lines">{lineas.map((r,i)=><div key={i}>{Object.entries(r).filter(([k])=>k!=='id_sede').map(([k,v])=><span key={k}><small>{tituloCampo(k)}</small><strong>{texto(v)}</strong></span>)}</div>)}</div>:<p className="muted">No hay líneas asociadas a este registro.</p>}</div>}
    <div className="record-next"><h3>Acciones disponibles</h3><p>Solo aparecen operaciones autorizadas para tu perfil.</p>
    {acciones.length?acciones.map((a,i)=><button className="record-action" key={i} onClick={()=>{onAccion(a);onCerrar()}}><span>{a.titulo}</span><ArrowUpRight size={17}/></button>):<div className="record-readonly">Este registro está disponible para consulta. Tu perfil no tiene una operación de escritura asociada.</div>}
    </div></div>
   <div className="record-drawer-foot"><button className="btn light" onClick={onCerrar}>Volver a resultados</button></div>
  </aside></div>
}
export default function TablaDatos({filas=[],nombre='consulta',cargando=false,servicio='',recurso='',menu=[],esAdminGlobal=false,usuario='',onAccion}){
 const [busqueda,setBusqueda]=useState(''),[pagina,setPagina]=useState(0),[porPagina,setPorPagina]=useState(12),[detalle,setDetalle]=useState(null),[selected,setSelected]=useState(null),[panelFiltros,setPanelFiltros]=useState(false)
 const claveFiltros=`empresa_v5_filtros_${usuario}_${servicio}_${recurso}`
 const [filtros,setFiltros]=useState(()=>{try {const x=JSON.parse(localStorage.getItem(claveFiltros)||'null');return x&&Array.isArray(x.reglas)?x:{modo:'todas',reglas:[]}}catch{return {modo:'todas',reglas:[]}}})
 const aplicarFiltros=next=>{setFiltros(next);try{localStorage.setItem(claveFiltros,JSON.stringify(next))}catch{}}
 const top=useRef(null),bottom=useRef(null),table=useRef(null),[ancho,setAncho]=useState(0),[largo,setLargo]=useState(false)
 const cols=filas[0]?Object.keys(filas[0]):[]
 const filtradas=useMemo(()=>filtrarFilasAvanzado(filas,busqueda,filtros.reglas,filtros.modo),[filas,busqueda,filtros])
 const filtrosActivos=filtros.reglas.filter(r=>r.columna&&(r.valor!==''||['vacio','no_vacio'].includes(r.operador))).length
 const total=Math.max(1,Math.ceil(filtradas.length/porPagina)),actual=Math.min(pagina,total-1)
 const visibles=filtradas.slice(actual*porPagina,(actual+1)*porPagina)
 const sincronizar=useCallback(origen=>{const a=origen==='arriba'?top.current:bottom.current,b=origen==='arriba'?bottom.current:top.current;if(a&&b&&Math.abs(a.scrollLeft-b.scrollLeft)>1)b.scrollLeft=a.scrollLeft},[])
 useEffect(()=>{const medir=()=>{if(table.current&&bottom.current){setAncho(table.current.scrollWidth);setLargo(table.current.scrollWidth>bottom.current.clientWidth+3)}};medir();const ro=typeof ResizeObserver!=='undefined'?new ResizeObserver(medir):null;if(ro){if(table.current)ro.observe(table.current);if(bottom.current)ro.observe(bottom.current)}window.addEventListener('resize',medir);return()=>{ro?.disconnect();window.removeEventListener('resize',medir)}},[filas,filtradas,porPagina])
 useEffect(()=>{setPagina(0);setSelected(null)},[filas,busqueda,filtros,porPagina])
 return <div className="data-section smart-table"><div className="table-toolbar"><div><h3>Resultados</h3><span className="muted small">{cargando?'Consultando Neon…':`${filtradas.length} de ${filas.length} registros cargados · ${cols.length} columnas`}</span></div><div className="table-actions"><button className="btn ghost" disabled={!filtradas.length} onClick={()=>descargarCSV(filtradas,nombre)}><Download size={16}/> Exportar CSV</button></div></div>
 <div className="smart-filters compact-filters"><label className="search-box"><Search size={16}/><input aria-label="Buscar en resultados" placeholder="Buscar en resultados cargados…" value={busqueda} onChange={e=>setBusqueda(e.target.value)}/></label><button type="button" className={'btn light filter-trigger '+(filtrosActivos?'has-filters':'')} onClick={()=>setPanelFiltros(true)}><SlidersHorizontal size={16}/> Filtrar {filtrosActivos>0&&<span className="filter-count">{filtrosActivos}</span>}</button>{(filtrosActivos>0||busqueda)&&<button className="btn ghost" onClick={()=>{setBusqueda('');aplicarFiltros({modo:'todas',reglas:[]})}}><RotateCcw size={15}/> Limpiar</button>}</div>
 {filtrosActivos>0&&<div className="filter-active-summary"><span>{filtrosActivos} {filtrosActivos===1?'condición activa':'condiciones activas'}</span><span>·</span><span>{filtros.modo==='alguna'?'Coincide con alguna':'Coincide con todas'}</span><button type="button" onClick={()=>setPanelFiltros(true)}>Editar filtros</button></div>}
 <div className="table-hint"><SlidersHorizontal size={14}/> Haz doble clic en un registro o pulsa «Ver» para abrir su ficha. {largo?'Desplaza la barra superior para ver más columnas.':''}<span>Filtros sobre los resultados cargados (máximo 100 por consulta).</span></div>
 <div className={'table-scroll-top '+(!largo?'is-compact':'')} ref={top} onScroll={()=>sincronizar('arriba')} aria-label="Desplazamiento horizontal superior de la tabla"><div style={{width:ancho||'100%',height:1}}/></div>
 <div className="table-scroll" ref={bottom} onScroll={()=>sincronizar('abajo')}><table ref={table}><thead><tr><th className="record-col">Ficha</th>{cols.map(c=><th key={c}>{tituloCampo(c)}</th>)}</tr></thead><tbody>{visibles.length?visibles.map((f,i)=>{const index=actual*porPagina+i;return <tr key={index} tabIndex={0} className={'inspectable-row '+(selected===index?'row-selected':'')} onClick={()=>setSelected(index)} onDoubleClick={()=>setDetalle(f)} onKeyDown={e=>{if(e.key==='Enter'){e.preventDefault();setDetalle(f)}}}><td className="record-col"><button type="button" className="row-view" aria-label={`Ver registro ${index+1}`} onClick={e=>{e.stopPropagation();setSelected(index);setDetalle(f)}}><Eye size={16}/><span>Ver</span></button></td>{cols.map(c=><td key={c}>{celda(f?.[c],c)}</td>)}</tr>}) : <tr><td colSpan={Math.max(cols.length+1,1)}><div className="table-empty"><FileSearch size={30}/>{cargando?'Consultando información…':filas.length?'No hay coincidencias.':'Ejecuta una consulta para ver los registros.'}</div></td></tr>}</tbody></table></div>
 <div className="table-pagination"><span>Filas {filtradas.length?actual*porPagina+1:0}–{Math.min((actual+1)*porPagina,filtradas.length)} · {filtradas.length} resultado(s)</span><div><label>Mostrar <select aria-label="Resultados por página" value={porPagina} onChange={e=>setPorPagina(Number(e.target.value))}>{[12,25,50].map(n=><option key={n}>{n}</option>)}</select></label><button aria-label="Anterior" disabled={actual===0} onClick={()=>setPagina(x=>Math.max(0,x-1))}><ChevronLeft size={18}/></button><strong>{actual+1} / {total}</strong><button aria-label="Siguiente" disabled={actual===total-1} onClick={()=>setPagina(x=>Math.min(total-1,x+1))}><ChevronRight size={18}/></button></div></div>
 <FiltrosAvanzados abierto={panelFiltros} onCerrar={()=>setPanelFiltros(false)} columnas={cols} filas={filas} filtros={filtros} onAplicar={aplicarFiltros}/>
 {detalle&&<Detalle fila={detalle} servicio={servicio} recurso={recurso} menu={menu} esAdminGlobal={esAdminGlobal} onCerrar={()=>setDetalle(null)} onAccion={onAccion||(()=>{})}/>}
 </div>
}
