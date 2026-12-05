"""Matriz explícita de acceso que se verifica en el backend."""
from fastapi import HTTPException

MODULOS = {
 'catalogo': {'nombre':'Catálogo y terceros','descripcion':'Productos, sedes, almacenes, clientes y proveedores',
    'consultas': {'productos':'Productos','categorias':'Categorías','proveedores':'Proveedores','clientes':'Clientes','sedes':'Sedes','almacenes':'Almacenes'},
    'registros': {'productos':'Nuevo producto','categorias':'Nueva categoría','proveedores':'Nuevo proveedor','clientes':'Nuevo cliente','almacenes':'Nuevo almacén'}},
 'identidad': {'nombre':'Identidad y accesos','descripcion':'Empleados, usuarios y registro de auditoría',
    'consultas': {'empleados':'Empleados','usuarios':'Usuarios','auditoria':'Auditoría'},
    'registros': {'empleados':'Nuevo empleado','auditoria':'Registrar auditoría'}},
 'compras': {'nombre':'Compras y abastecimiento','descripcion':'Órdenes y recepciones de mercancía',
    'consultas': {'ordenes':'Órdenes de compra','recepciones':'Recepciones'},
    'registros': {'ordenes':'Nueva orden','recepciones':'Registrar recepción'}},
 'inventarios': {'nombre':'Inventarios y transferencias','descripcion':'Existencias, alertas, movimientos y fragmentación',
    'consultas': {'existencias':'Existencias','alertas':'Reabastecimiento','transferencias':'Transferencias','fragmentos':'Fragmentos por sede'},
    'registros': {'existencias':'Actualizar stock','transferencias':'Nueva transferencia'}},
 'ventas': {'nombre':'Ventas y pagos','descripcion':'Pedidos, abonos y devoluciones',
    'consultas': {'pedidos':'Pedidos','pagos':'Pagos','devoluciones':'Devoluciones'},
    'registros': {'pedidos':'Nuevo pedido','pagos':'Registrar pago','devoluciones':'Registrar devolución'}},
 'reportes': {'nombre':'Reportes corporativos','descripcion':'Indicadores y diez vistas SQL consolidadas',
    'consultas': {s:nom for s,nom in [
     ('vista_inventario_por_sede','Inventario por sede'),('vista_alertas_reabastecimiento','Alertas de reabastecimiento'),
     ('vista_productos_sin_inventario','Productos sin inventario'),('vista_ventas_mensuales_por_sede','Ventas mensuales'),
     ('vista_pedidos_pendientes','Pedidos pendientes'),('vista_saldos_pendientes','Saldos pendientes'),
     ('vista_compras_pendientes','Compras pendientes'),('vista_transferencias_en_transito','Transferencias en tránsito'),
     ('vista_devoluciones_por_producto','Devoluciones por producto'),('vista_reporte_corporativo','Reporte corporativo')]},
    'registros': {}},
}
NOMBRES = {'administrador':'Administrador general','administrador_lector':'Administrador (solo lectura)','gerencia':'Gerencia','compras':'Responsable de compras',
           'inventario':'Responsable de inventarios','vendedor':'Vendedor de sede','auditor':'Auditor'}
LECTURA = {
 'administrador':set(MODULOS),'administrador_lector':set(MODULOS),'gerencia':{'catalogo','compras','inventarios','ventas','reportes'},
 'compras':{'catalogo','compras','inventarios'},'inventario':{'catalogo','compras','inventarios'},
 'vendedor':{'catalogo','ventas','inventarios'},'auditor':{'catalogo','identidad','compras','inventarios','ventas','reportes'}
}
ESCRITURA = {'administrador':{'catalogo','identidad','compras','inventarios','ventas'},
 'administrador_lector':set(),
 'gerencia':set(),'compras':{'compras'},'inventario':{'inventarios'},'vendedor':{'ventas'},'auditor':{'identidad'}}

def es_administrador_global(user:dict) -> bool:
 """Permite VER toda la administracion. No habilita escrituras."""
 return user['rol'] in {'administrador','administrador_lector'} and not str(user['nombre_usuario']).startswith('admin_sede_')

def puede_administrar(user:dict) -> bool:
 """Exclusivo para operaciones administrativas que modifican datos."""
 return user['rol']=='administrador' and not str(user['nombre_usuario']).startswith('admin_sede_')

def sede_restringida(user:dict) -> int|None:
 if user['rol']=='vendedor' or str(user['nombre_usuario']).startswith('admin_sede_'):
  return int(user['id_sede'])
 return None

def puede_leer(user:dict, servicio:str,recurso:str) -> bool:
 if servicio not in MODULOS or recurso not in MODULOS[servicio]['consultas']:return False
 if servicio not in LECTURA.get(user['rol'],set()):return False
 if str(user['nombre_usuario']).startswith('admin_sede_') and servicio in {'identidad','compras','reportes'}:return False
 if user['rol']=='vendedor':
  if servicio=='catalogo' and recurso not in {'productos','clientes','sedes','almacenes'}:return False
  if servicio=='inventarios' and recurso not in {'existencias','alertas'}:return False
  if servicio=='ventas' and recurso not in {'pedidos','pagos'}:return False
 if user['rol']=='auditor' and servicio=='identidad' and recurso=='usuarios':return False
 return True

def puede_escribir(user:dict,servicio:str,recurso:str) -> bool:
 if servicio not in MODULOS or recurso not in MODULOS[servicio]['registros']:return False
 if servicio not in ESCRITURA.get(user['rol'],set()):return False
 if str(user['nombre_usuario']).startswith('admin_sede_'):
  return servicio in {'inventarios','ventas'} and recurso not in {'devoluciones'}
 if user['rol']=='vendedor':return servicio=='ventas' and recurso in {'pedidos','pagos'}
 if user['rol']=='auditor':return servicio=='identidad' and recurso=='auditoria'
 return True

def exigir_sede(user:dict,servicio:str,datos:dict):
 sede=sede_restringida(user)
 if sede is None:return
 if servicio in {'ventas','inventarios'}:
  try: id_sede = int(datos.get('id_sede',-1))
  except (ValueError,TypeError):raise HTTPException(422,'Indica una sede válida.')
  if id_sede!=sede:
   raise HTTPException(403,f'Acceso restringido a la sede {sede}.')

def menu(user:dict):
 out=[]
 for key,m in MODULOS.items():
  consultas={r:n for r,n in m['consultas'].items() if puede_leer(user,key,r)}
  if not consultas:continue
  out.append({'id':key,'nombre':m['nombre'],'descripcion':m['descripcion'],'consultas':consultas,
              'registros':{r:n for r,n in m['registros'].items() if puede_escribir(user,key,r)}})
 return out

def matriz_roles():
 filas=[]
 for role,nombre in NOMBRES.items():
  ejemplo={'rol':role,'id_sede':1,'nombre_usuario':'usuario'}
  filas.append({'rol':role,'nombre':nombre,'consulta':[MODULOS[m]['nombre'] for m in MODULOS if m in LECTURA[role]],
                'registra':[MODULOS[m]['nombre'] for m in ESCRITURA[role]]})
 filas.append({'rol':'administrador_sede','nombre':'Administrador de sede','consulta':['Catálogo','Inventarios','Ventas'],
               'registra':['Inventarios','Ventas (su sede)']})
 return filas
