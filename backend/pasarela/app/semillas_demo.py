"""Cuentas locales de demostración. No ejecuta DROP ni cambia tablas."""
from app.autenticacion import conectar_identidad,crear_hash
CLAVE='Demo2026!'
# Los tres IDs con auditorías históricas (5, 11, 17) conservan perfil auditor.
PERSONAS=[
 (1,'vendedor_norte','vendedor',1,'Pedidos y pagos sede 1'),
 (2,'vendedor_sur','vendedor',2,'Pedidos y pagos sede 2'),
 (3,'vendedor_centro','vendedor',3,'Pedidos y pagos sede 3'),
 (4,'vendedor_cedis','vendedor',4,'Pedidos y pagos sede 4'),
 (5,'auditor','auditor',1,'Auditoría y consultas autorizadas'),
 (6,'admin','administrador',2,'Gestión general de cuentas y módulos'),
 (7,'gerencia','gerencia',3,'Reportes y lectura de información'),
 (8,'inventarios','inventario',4,'Existencias y transferencias'),
 (9,'compras','compras',1,'Órdenes y recepciones'),
 (11,'auditor_segundo','auditor',3,'Auditoría autorizada'),
 (17,'auditor_tercero','auditor',1,'Auditoría autorizada'),
]

def preparar():
 print('ATENCIÓN: esta operación modifica cuentas de prueba de bd_identidad (no PostgreSQL LOGIN).')
 print('Respaldar primero o trabajar en una rama Neon de prácticas.')
 if input('Escribe APLICAR-DEMO para continuar: ').strip()!='APLICAR-DEMO':
  print('Cancelado.');return 1
 try:
  with conectar_identidad() as conn:
   with conn.cursor() as cur:
    for uid,username,rol,sede,_ in PERSONAS:
     cur.execute('''SELECT e.id_sede FROM identidad.usuarios u
                    JOIN identidad.empleados e USING(id_empleado)
                    WHERE u.id_usuario=%s''',(uid,))
     e=cur.fetchone()
     if not e or e['id_sede']!=sede:raise ValueError(f'El usuario ID {uid} no tiene la sede esperada. Se cancela.')
     cur.execute('''UPDATE identidad.usuarios
                    SET nombre_usuario=%s,rol=%s,password_hash=%s,estado='activo'
                    WHERE id_usuario=%s''',(username,rol,crear_hash(CLAVE),uid))
    for sede in (1,2,3,4):
     usuario=f'admin_sede_{sede}'
     cur.execute('SELECT id_usuario FROM identidad.usuarios WHERE nombre_usuario=%s',(usuario,))
     existe=cur.fetchone()
     if existe:
      cur.execute('''UPDATE identidad.usuarios SET rol='administrador',estado='activo',password_hash=%s
                     WHERE id_usuario=%s''',(crear_hash(CLAVE),existe['id_usuario']))
     else:
      cur.execute('''INSERT INTO identidad.empleados(id_sede,num_documento,nombre_completo,cargo,estado)
                     VALUES (%s,%s,%s,'Administrador de sede','activo') RETURNING id_empleado''',
                 (sede,f'DEMO-ADMIN-SEDE-{sede}',f'Administrador de sede {sede}'))
      eid=cur.fetchone()['id_empleado']
      cur.execute('''INSERT INTO identidad.usuarios(id_empleado,nombre_usuario,password_hash,rol,estado)
                     VALUES(%s,%s,%s,'administrador','activo')''',(eid,usuario,crear_hash(CLAVE)))
  print('Usuarios de demostración preparados. Clave común:',CLAVE)
  print('Lista y permisos: documentacion/02_ROLES_Y_CREDENCIALES.md')
  return 0
 except Exception as exc:
  print('Error; se revierten todos los cambios:',exc);return 2
