// Filtros visuales sobre el lote recibido. La autorizacion SQL y la paginacion
// siguen siendo responsabilidad de los servicios. Ningun filtro cambia permisos.
const texto = v => v == null ? '' : typeof v === 'object' ? JSON.stringify(v) : String(v)
const limpio = v => texto(v).trim().toLocaleLowerCase('es')
const vacio = v => v == null || texto(v).trim() === ''

export function numero(v) {
  if (typeof v === 'number') return Number.isFinite(v) ? v : NaN
  let s = texto(v).trim().replace(/\s|\$|COP/gi, '')
  if (!s) return NaN
  // Permite 1.234,50 / 1,234.50 / 1234.50 / 1234.
  if (/^-?\d{1,3}(\.\d{3})+(,\d+)?$/.test(s)) s = s.replaceAll('.', '').replace(',', '.')
  else if (/^-?\d{1,3}(,\d{3})+(\.\d+)?$/.test(s)) s = s.replaceAll(',', '')
  else if (s.includes(',') && !s.includes('.')) s = s.replace(',', '.')
  const n = Number(s)
  return Number.isFinite(n) ? n : NaN
}

const fecha = v => {
  const s = texto(v).trim().slice(0, 10)
  if (!/^\d{4}-\d{2}-\d{2}$/.test(s)) return NaN
  const n = Date.parse(s + 'T00:00:00Z')
  return Number.isFinite(n) && new Date(n).toISOString().slice(0, 10) === s ? n : NaN
}

export function inferirTipoCampo(campo, filas = []) {
  const muestra = filas.map(f => f?.[campo]).filter(v => !vacio(v)).slice(0, 30)
  if (/fecha|_at$|_desde$|_hasta$/.test(campo) && (!muestra.length || muestra.some(v => Number.isFinite(fecha(v))))) return 'fecha'
  if (muestra.length && muestra.every(v => typeof v === 'boolean')) return 'booleano'
  if (muestra.length && muestra.every(v => typeof v === 'number' || (!Number.isNaN(numero(v)) && !/[a-z]/i.test(texto(v))))) return 'numero'
  if (muestra.length && muestra.every(v => Number.isFinite(fecha(v)))) return 'fecha'
  if (campo === 'estado' || campo.startsWith('tipo_') || campo === 'medio_pago' || campo === 'condicion_producto') return 'lista'
  return 'texto'
}

export const operadoresPorTipo = {
  texto: [['contiene', 'Contiene'], ['no_contiene', 'No contiene'], ['igual', 'Es igual a'], ['distinto', 'Es diferente de'], ['empieza', 'Empieza por'], ['termina', 'Termina en'], ['en', 'Coincide con alguno de…'], ['vacio', 'Está vacío'], ['no_vacio', 'No está vacío']],
  numero: [['igual', 'Es igual a'], ['distinto', 'Es diferente de'], ['mayor', 'Mayor o igual que'], ['superior', 'Mayor que'], ['menor', 'Menor o igual que'], ['inferior', 'Menor que'], ['entre', 'Entre dos valores'], ['fuera', 'Fuera del intervalo'], ['vacio', 'Está vacío'], ['no_vacio', 'No está vacío']],
  fecha: [['igual', 'En esta fecha'], ['antes', 'Antes de'], ['despues', 'Después de'], ['entre', 'Entre fechas'], ['vacio', 'Está vacío'], ['no_vacio', 'No está vacío']],
  lista: [['igual', 'Es igual a'], ['distinto', 'Es diferente de'], ['en', 'Es alguno de…'], ['contiene', 'Contiene'], ['no_contiene', 'No contiene'], ['vacio', 'Está vacío'], ['no_vacio', 'No está vacío']],
  booleano: [['igual', 'Es igual a'], ['distinto', 'Es diferente de'], ['vacio', 'Está vacío'], ['no_vacio', 'No está vacío']]
}
export const requiereSegundoValor = op => op === 'entre' || op === 'fuera'
export const sinValor = op => op === 'vacio' || op === 'no_vacio'
export function reglaNueva(columna = '') { return { id: `${Date.now()}_${Math.random().toString(16).slice(2)}`, columna, operador: 'contiene', valor: '', valor2: '' } }

export function evaluarRegla(fila, regla, filas = []) {
  if (!regla?.columna || !regla?.operador || !Object.prototype.hasOwnProperty.call(fila || {}, regla.columna)) return false
  const original = fila[regla.columna], op = regla.operador, v = regla.valor
  if (op === 'vacio') return vacio(original)
  if (op === 'no_vacio') return !vacio(original)
  if (vacio(v)) return true // Una condicion que se esta editando no oculta resultados.
  const tipo = inferirTipoCampo(regla.columna, filas)
  if (tipo === 'numero') {
    const n = numero(original), a = numero(v), b = numero(regla.valor2)
    if (Number.isNaN(n) || Number.isNaN(a)) return false
    if (op === 'entre' || op === 'fuera') {
      if (Number.isNaN(b)) return true
      const dentro = n >= Math.min(a, b) && n <= Math.max(a, b)
      return op === 'entre' ? dentro : !dentro
    }
    if (op === 'mayor') return n >= a
    if (op === 'superior') return n > a
    if (op === 'menor') return n <= a
    if (op === 'inferior') return n < a
    if (op === 'igual') return n === a
    if (op === 'distinto') return n !== a
  }
  if (tipo === 'fecha') {
    const n = fecha(original), a = fecha(v), b = fecha(regla.valor2)
    if (Number.isNaN(n) || Number.isNaN(a)) return false
    if (op === 'antes') return n < a
    if (op === 'despues') return n > a
    if (op === 'entre') return Number.isNaN(b) ? true : n >= Math.min(a, b) && n <= Math.max(a, b)
    if (op === 'igual') return n === a
    if (op === 'distinto') return n !== a
  }
  const s = limpio(original), q = limpio(v)
  if (op === 'igual') return s === q
  if (op === 'distinto') return s !== q
  if (op === 'empieza') return s.startsWith(q)
  if (op === 'termina') return s.endsWith(q)
  if (op === 'no_contiene') return !s.includes(q)
  if (op === 'en') return q.split(/[,;\n]/).map(x => x.trim()).filter(Boolean).includes(s)
  return s.includes(q)
}

export function filtrarFilasAvanzado(filas = [], global = '', reglas = [], modo = 'todas') {
  const q = limpio(global)
  const activas = reglas.filter(r => r && r.columna && (sinValor(r.operador) || !vacio(r.valor)))
  return filas.filter(f => {
    if (q && !Object.values(f || {}).some(v => limpio(v).includes(q))) return false
    if (!activas.length) return true
    const aciertos = activas.map(r => evaluarRegla(f, r, filas))
    return modo === 'alguna' ? aciertos.some(Boolean) : aciertos.every(Boolean)
  })
}

// API V4 conservada para que los tests y otras pantallas sigan funcionando.
export function filtrarFilas(filas, global = '', columna = '', operador = 'contiene', valor = '') {
  return filtrarFilasAvanzado(filas, global, columna ? [{ columna, operador, valor }] : [])
}
