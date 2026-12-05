let token = ''
export function setToken(valor) {token = valor || ''}
export async function api(ruta,{method='GET',body,...opciones}={}) {
  let respuesta
  try {
    respuesta=await fetch(ruta,{method,credentials:'same-origin',headers:{...(body!==undefined?{'Content-Type':'application/json'}:{}),
      ...(method!=='GET'?{'X-CSRF-Token':token}:{}),...opciones.headers},...(body!==undefined?{body:JSON.stringify(body)}:{}),...opciones})
  }catch{throw new Error('No se puede conectar con la aplicación. Comprueba que siga encendida.')}
  const data=await respuesta.json().catch(()=>({detail:'Respuesta del servidor no válida.'}))
  if(!respuesta.ok){
    const d=data?.detail
    throw Object.assign(new Error(typeof d==='string'?d:JSON.stringify(d||data)),{status:respuesta.status})
  }
  return data
}
export const formatoNumero=n=>new Intl.NumberFormat('es-CO').format(n)
export const tituloCampo=c=>({id_sede:'Sede',id_producto:'Producto',id_usuario:'Usuario',id_orden_compra:'Orden',id_pedido:'Pedido',sku:'SKU',nombre_completo:'Nombre completo',precio_lista:'Precio de lista',existencia_actual:'Existencias',stock_minimo:'Stock mínimo',fecha_orden:'Fecha de orden',fecha_recepcion:'Fecha de recepción',cantidad_solicitada:'Cantidad solicitada',cantidad_recibida:'Cantidad recibida',medio_pago:'Medio de pago',id_empleado:'Empleado'}[c]||c.replaceAll('_',' ').replace(/^./,x=>x.toUpperCase()))
export function descargarCSV(filas,nombre){if(!filas.length)return;const cols=Object.keys(filas[0]);const esc=v=>'"'+String(v??'').replaceAll('"','""')+'"';const datos=[cols.join(';'),...filas.map(r=>cols.map(k=>esc(r[k])).join(';'))].join('\r\n');const blob=new Blob(['\ufeff'+datos],{type:'text/csv;charset=utf-8'});const url=URL.createObjectURL(blob);const a=document.createElement('a');a.href=url;a.download=nombre+'.csv';a.click();URL.revokeObjectURL(url)}
