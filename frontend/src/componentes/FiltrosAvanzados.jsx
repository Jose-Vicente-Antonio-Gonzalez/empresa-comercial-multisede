import React, {useEffect, useMemo, useRef, useState} from 'react'
import {X, Plus, Trash2, SlidersHorizontal, Check, RotateCcw} from 'lucide-react'
import {tituloCampo} from '../lib/api'
import {inferirTipoCampo, operadoresPorTipo, reglaNueva, requiereSegundoValor, sinValor} from '../lib/filtros'

const texto = v => v == null ? '' : String(v)
export default function FiltrosAvanzados({abierto, onCerrar, columnas=[], filas=[], filtros, onAplicar}) {
 const [borrador,setBorrador]=useState(filtros)
 const ref=useRef(null)
 useEffect(()=>{if(abierto){setBorrador({modo:filtros.modo||'todas',reglas:([...(filtros.reglas||[])]).map(r=>({...r}))});ref.current?.focus()}},[abierto, filtros])
 useEffect(()=>{if(!abierto)return;const escape=e=>{if(e.key==='Escape')onCerrar()};window.addEventListener('keydown',escape);return()=>window.removeEventListener('keydown',escape)},[abierto,onCerrar])
 const tipos=useMemo(()=>Object.fromEntries(columnas.map(c=>[c,inferirTipoCampo(c,filas)])),[columnas,filas])
 const editar=(id,cambio)=>setBorrador(x=>({...x,reglas:x.reglas.map(r=>r.id===id?{...r,...cambio}:r)}))
 if(!abierto)return null
 const guardar=()=>{onAplicar(borrador);onCerrar()}
 return <div className="record-overlay filter-overlay" onMouseDown={e=>{if(e.target===e.currentTarget)onCerrar()}}>
  <aside ref={ref} tabIndex={-1} role="dialog" aria-modal="true" aria-labelledby="titulo-filtros" className="record-drawer filter-drawer">
   <div className="record-drawer-head"><div><span className="eyebrow">CONSULTA / CONFIGURACIÓN</span><h2 id="titulo-filtros">Filtros avanzados</h2><p>Combina varias condiciones. Permanecerán guardadas para esta consulta en tu navegador.</p></div><button className="icon-btn" type="button" aria-label="Cerrar filtros" onClick={onCerrar}><X size={20}/></button></div>
   <div className="record-drawer-body filter-body">
    <div className="filter-mode"><div><strong>Combinar condiciones</strong><span>¿Cómo deben coincidir los registros?</span></div><select aria-label="Modo de combinación" value={borrador.modo} onChange={e=>setBorrador(x=>({...x,modo:e.target.value}))}><option value="todas">Cumplir todas (Y)</option><option value="alguna">Cumplir alguna (O)</option></select></div>
    <div className="filter-rules">{borrador.reglas.map((regla,i)=>{const tipo=tipos[regla.columna]||'texto';const ops=operadoresPorTipo[tipo]||operadoresPorTipo.texto;const sin=sinValor(regla.operador);const doble=requiereSegundoValor(regla.operador);const opts=['lista','booleano'].includes(tipo)&&regla.columna?[...new Set(filas.map(f=>texto(f[regla.columna])).filter(Boolean))].sort():[]
     const inputTipo=tipo==='fecha'?'date':tipo==='numero'?'number':'text'
     const valorInput=(valor,which)=>opts.length&&regla.operador!=='en'?<select aria-label={which==='valor'?'Valor de filtro':'Valor final'} value={valor??''} onChange={e=>editar(regla.id,{[which]:e.target.value})}><option value="">Seleccionar…</option>{opts.map(v=><option key={v} value={v}>{v}</option>)}</select>:<input type={inputTipo} step={tipo==='numero'?'any':undefined} aria-label={which==='valor'?'Valor de filtro':'Valor final'} placeholder={regla.operador==='en'?'Separar opciones con coma':'Valor'} value={valor??''} onChange={e=>editar(regla.id,{[which]:e.target.value})}/>
     return <div className="filter-rule" key={regla.id}><div className="filter-rule-title"><span>Condición {i+1}</span><button type="button" className="icon-btn remove" aria-label={`Eliminar filtro ${i+1}`} onClick={()=>setBorrador(x=>({...x,reglas:x.reglas.filter(r=>r.id!==regla.id)}))}><Trash2 size={16}/></button></div><label><span>Columna</span><select aria-label={`Columna del filtro ${i+1}`} value={regla.columna} onChange={e=>editar(regla.id,{columna:e.target.value,operador:'igual',valor:'',valor2:''})}><option value="">Seleccionar columna</option>{columnas.map(c=><option value={c} key={c}>{tituloCampo(c)}</option>)}</select></label><label><span>Condición</span><select aria-label={`Operador del filtro ${i+1}`} value={ops.some(x=>x[0]===regla.operador)?regla.operador:'igual'} onChange={e=>editar(regla.id,{operador:e.target.value,valor:'',valor2:''})}>{ops.map(([value,texto])=><option key={value} value={value}>{texto}</option>)}</select></label>{!sin&&<div className={doble?'filter-range':'filter-single'}><label><span>{doble?'Desde':'Valor'}</span>{valorInput(regla.valor,'valor')}</label>{doble&&<label><span>Hasta</span>{valorInput(regla.valor2,'valor2')}</label>}</div>}</div>
    })}</div>
    <button type="button" className="btn light filter-add" disabled={!columnas.length} onClick={()=>setBorrador(x=>({...x,reglas:[...x.reglas,{...reglaNueva(columnas[0]||''),operador:'igual'}]}))}><Plus size={17}/> Agregar condición</button>
    <p className="filter-help"><SlidersHorizontal size={15}/> Se filtran las filas ya cargadas (máximo 100). Las condiciones no cambian los permisos de usuario ni consultan automáticamente toda la base.</p>
   </div>
   <div className="record-drawer-foot filter-foot"><button className="btn light" type="button" onClick={()=>setBorrador({modo:'todas',reglas:[]})}><RotateCcw size={15}/> Quitar condiciones</button><button type="button" className="btn primary" onClick={guardar}><Check size={17}/> Aplicar filtros</button></div>
  </aside>
 </div>
}
