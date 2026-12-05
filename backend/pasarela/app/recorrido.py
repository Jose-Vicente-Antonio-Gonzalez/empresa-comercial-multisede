"""Guías de rol y un caso interdepartamental. No ejecutan operaciones ni simulan BD real."""

def escena(titulo,actor,problema,accion,esperado,modulo=None,recurso=None,modo='consulta'):
    return {'titulo':titulo,'actor':actor,'problema':problema,'accion':accion,
            'esperado':esperado,'modulo':modulo,'recurso':recurso,
            'vista':'registros' if modo=='escritura' else 'consultas',
            'tipo':modo}

ESCENAS=[
 escena('La operación empieza con un panorama','gerencia',
  'La gerencia necesita conocer el comportamiento de cada sede.',
  'Ingresa con gerencia y consulta el consolidado corporativo. Identifica la sede con menor disponibilidad.',
  'Un reporte de solo lectura reúne información de distintas bases.', 'reportes','vista_reporte_corporativo'),
 escena('Encontramos un producto por reponer','inventario',
  'Hay unidades por debajo del stock mínimo en un almacén.',
  'Entra con inventarios, abre Alertas y anota la sede, el producto y el faltante.',
  'La alerta debe indicar cantidades; no modifica inventario por sí sola.','inventarios','alertas'),
 escena('Compras decide abastecer','compras',
  'Un proveedor puede reponer el producto.',
  'Entra con compras y registra una orden. Verifica el almacén destino y los productos.',
  'Una orden queda pendiente y conserva los costos históricos de sus detalles.','compras','ordenes','escritura'),
 escena('La mercancía llega parcialmente','compras',
  'El proveedor entrega menos unidades que las solicitadas.',
  'Selecciona la orden existente y registra solo las unidades efectivamente recibidas.',
  'La orden pasa a parcial si faltan unidades; la FK impide registrar productos ajenos.',
  'compras','recepciones','escritura'),
 escena('Inventario se ajusta con una verificación','inventario',
  'La recepción debe reflejarse en las existencias.',
  'Consulta el stock del producto y registra la cantidad final observada en el almacén.',
  'Este prototipo no sincroniza inventario automáticamente con Compras. El ajuste es explícito.',
  'inventarios','existencias','escritura'),
 escena('El vendedor registra un pedido','vendedor',
  'Un cliente llega a la sede y solicita mercancía.',
  'Ingresa con vendedor_norte, selecciona el almacén, cliente y productos y registra el pedido.',
  'La Pasarela limita la operación a su sede; Ventas conserva los precios del pedido.',
  'ventas','pedidos','escritura'),
 escena('El cliente abona un saldo','vendedor',
  'Queda un importe por pagar en el pedido.',
  'Selecciona en el formulario un pedido con saldo. El sistema completa sede y número, y propone el saldo.',
  'Los pagos confirmados descuentan el saldo disponible. Un abono superior se rechaza.',
  'ventas','pagos','escritura'),
 escena('Probamos la separación de sedes','vendedor',
  'Un vendedor intenta operar sobre un pedido de otra sede.',
  'Comprueba los pedidos que aparecen en su selector. El servidor solo devuelve los de su sede.',
  'Ningún identificador suministrado manualmente debe evadir la autorización.',
  'ventas','pedidos','permisos'),
 escena('Auditoría observa el caso','auditor',
  'Se necesita explicar quién puede modificar los datos.',
  'Entra como auditor: consulta su registro autorizado y compara qué acciones no aparecen en el menú.',
  'Auditor no puede crear productos ni registrar pagos.',
  'identidad','auditoria','permisos'),
 escena('El administrador organiza usuarios','administrador',
  'Se incorpora una persona al equipo.',
  'Como admin, abre Usuarios y prepara un acceso de prueba con rol y sede.',
  'La cuenta web no es una cuenta PostgreSQL y su rol determina el menú.',
  None,None,'escritura'),
 escena('Incidente simulado: Compras no responde','administrador',
  'Imagina que el microservicio Compras no está disponible.',
  'Activa solo la simulación de interfaz y explica qué módulos seguirían disponibles.',
  'La simulación no desconecta Neon ni representa una prueba real de tolerancia a fallos.',
  None,None,'simulacion'),
]

RUTAS=[
 {'id':'general','titulo':'Caso completo de la empresa','perfil':'todos','resumen':'Una historia conectada desde el faltante hasta el pago y la auditoría. Cambia de usuario cuando el paso lo indique.','pasos':ESCENAS},
 {'id':'vendedor','titulo':'Mi primer turno de ventas','perfil':'vendedor','resumen':'Consultar pedidos, registrar una venta, cobrar saldos y respetar tu sede.','pasos':[
  escena('Conoce tu sede','vendedor','Eres vendedor y acabas de iniciar sesión.','Revisa tu sede en el perfil. Abre Ventas y consulta los pedidos de tu sede.','No aparecen pedidos de otra sede.','ventas','pedidos'),
  escena('Prepara un pedido','vendedor','Un cliente quiere comprar un producto.','Abre Registrar pedido, comprueba el almacén y selecciona el cliente y el producto.','La sede y el empleado se asignan conforme a tu sesión.','ventas','pedidos','escritura'),
  escena('Cobra un pedido existente','vendedor','El cliente paga una parte del saldo.','Abre Registrar pago y elige un pedido con saldo en la lista. Puedes registrar un abono parcial.','La sede y el pedido se rellenan automáticamente; el saldo no puede ser negativo.','ventas','pagos','escritura'),
  escena('Comprueba tus límites','vendedor','¿Podrías cobrar un pedido de otra sede?','Verifica que el selector no ofrezca pedidos de otras sedes.','El backend refuerza la restricción independientemente del menú.','ventas','pagos','permisos'),
 ]},
 {'id':'inventario','titulo':'Controlar el inventario','perfil':'inventario','resumen':'Detectar faltantes, revisar existencias y registrar actualizaciones de stock.','pasos':[
  escena('Lee las alertas','inventario','Una referencia está por debajo del mínimo.','Consulta las alertas por almacén.','Identificas producto, stock y diferencia.','inventarios','alertas'),
  escena('Verifica existencias','inventario','Antes de actualizar, comprueba el saldo registrado.','Consulta Existencias y ubica sede, almacén y producto.','El registro corresponde a la ubicación correcta.','inventarios','existencias'),
  escena('Actualiza stock','inventario','Recibiste mercancía y confirmaste cantidades.','Registra la existencia final.','El servidor rechaza cantidades negativas.','inventarios','existencias','escritura'),
 ]},
 {'id':'compras','titulo':'Abastecer una sede','perfil':'compras','resumen':'Crear órdenes y registrar entregas parciales sin duplicar cantidades.','pasos':[
  escena('Consulta órdenes','compras','Una sede requiere más mercancía.','Revisa las órdenes existentes antes de crear otra.','Evitas confundir pedidos con órdenes de compra.','compras','ordenes'),
  escena('Solicita al proveedor','compras','Debes pedir productos a un proveedor.','Registra la orden con el almacén destino y los detalles.','Se conserva el costo unitario de la compra.','compras','ordenes','escritura'),
  escena('Registra la entrega','compras','Llega una entrega parcial.','Selecciona la orden y registra solo las unidades recibidas.','No puedes superar la cantidad pendiente de cada producto.','compras','recepciones','escritura'),
 ]},
 {'id':'gerencia','titulo':'Leer la operación corporativa','perfil':'gerencia','resumen':'Consultar las sedes e interpretar sus indicadores sin alterar datos.','pasos':[
  escena('Vista corporativa','gerencia','Necesitas una visión general.','Abre el reporte corporativo.','Se agregan datos de las distintas bases.','reportes','vista_reporte_corporativo'),
  escena('Saldos pendientes','gerencia','Te preocupa la cartera.','Consulta saldos pendientes.','Ves importes por cobrar, no el acceso a registrar pagos.','reportes','vista_saldos_pendientes'),
  escena('Permisos de consulta','gerencia','¿Por qué no puedes modificar una compra?','Revisa tus módulos: Gerencia tiene lectura.','La autorización de escritura se deniega en el servidor.',None,None,'permisos'),
 ]},
 {'id':'auditor','titulo':'Auditar sin modificar','perfil':'auditor','resumen':'Consultar registros, interpretar controles y comprobar permisos.','pasos':[
  escena('Revisa auditoría','auditor','Necesitas revisar una acción registrada.','Abre Identidad > Auditoría.','Solo aparecen consultas autorizadas.','identidad','auditoria'),
  escena('Compara con Reportes','auditor','Contrasta la operación con los resultados agregados.','Consulta saldos o transferencias en Reportes.','La fuente consolidada es de solo lectura.','reportes','vista_saldos_pendientes'),
  escena('Comprueba restricción','auditor','No debes crear productos.','Consulta tu menú y verifica la ausencia del formulario de escritura de Catálogo.','Las rutas protegidas devuelven acceso denegado si se solicitan directamente.',None,None,'permisos'),
 ]},
 {'id':'administrador','titulo':'Administrar la plataforma','perfil':'administrador','resumen':'Gestionar usuarios, sedes preliminares y estado de servicios.','pasos':[
  escena('Asignar un acceso','administrador','Se incorpora un empleado.','Abre Usuarios y asigna un rol y sede.','La cuenta se almacena en Identidad y el rol determina sus acciones.',None,None,'escritura'),
  escena('Preparar una sede','administrador','La empresa plantea una nueva ubicación.','Abre Usuarios > Preparar sede. Crea una sede INACTIVA con un almacén INACTIVO.','La sede no queda operativa hasta crear particiones y vistas en Ventas e Inventarios.',None,None,'escritura'),
  escena('Comprobar servicios','administrador','Quieren saber si todos los componentes están disponibles.','Consulta Estado del sistema y distingue salud HTTP de conectividad real con la base.','Un fallo aislado debe investigarse sin asumir que las demás bases cayeron.',None,None,'consulta'),
  escena('Simular incidente','administrador','Compras deja de responder (ejemplo).','Activa la simulación visual; no desconecta ningún servicio.','Sirve como explicación conceptual, no como prueba de estrés.',None,None,'simulacion'),
 ]},
]
RUTAS.append({'id':'administrador_sede','titulo':'Coordinación de mi sede','perfil':'administrador_sede',
 'resumen':'Supervisa solo tu sede: existencias, pedidos y límites de autorización.',
 'pasos':[
  escena('Consulta tu sede','administrador_sede','Administras una ubicación, no toda la empresa.',
   'Consulta el inventario asignado a tu sede.','No aparecen registros de otras sedes.','inventarios','existencias'),
  escena('Revisa pedidos','administrador_sede','Necesitas identificar los pedidos locales.',
   'Consulta Ventas y sus pedidos.','El servidor mantiene el filtro de sede.','ventas','pedidos'),
  escena('Comprueba tus permisos','administrador_sede','¿Puedes crear usuarios de toda la empresa?',
   'Revisa la navegación: Gestión de usuarios y sedes es exclusiva del administrador general.',
   'El backend deniega esa operación aunque se intente llamar por URL.',None,None,'permisos'),
 ]})


# Eventualidades didácticas por escenario; muestran decisiones sin ejecutar consultas peligrosas.
EVENTUALIDADES={
 'Cobra un pedido existente':('El cliente paga menos de lo que debe.', 'Registra un abono parcial. El pedido seguirá apareciendo entre los pendientes hasta completar el saldo.'),
 'Comprueba tus límites':('Un vendedor intenta pagar un pedido de otra sede.', 'La Pasarela rechaza la operación; no modifiques el ID de sede para evitar controles.'),
 'Prepara un pedido':('El cliente cambia la cantidad o el producto antes de confirmar.', 'Edita las líneas del formulario antes de registrar; una venta creada no se debe duplicar para corregirla.'),
 'Registra la entrega':('El proveedor entregó solo una parte.', 'Reduce la cantidad recibida. La orden permanece parcialmente pendiente, sin exceder lo solicitado.'),
 'Solicita al proveedor':('El proveedor seleccionado no tiene el producto.', 'Revisa Catálogo y la disponibilidad comercial; no crees una recepción sin orden válida.'),
 'Actualiza stock':('La cantidad física no coincide con el sistema.', 'Verifica almacén y producto; documenta la novedad antes de ajustar la existencia absoluta.'),
 'Lee las alertas':('Una referencia ya estaba por debajo del mínimo.', 'Identifica la referencia y comunica el faltante a Compras. La alerta por sí sola no realiza pedidos.'),
 'Saldos pendientes':('La cifra que ve Gerencia no coincide con un cobro reciente.', 'Actualiza la consulta; si el pago no aparece, solicita verificación a Ventas y Auditoría.'),
 'Revisa auditoría':('Encuentras una acción que requiere aclaración.', 'Contrasta el usuario, la fecha y el objeto; deja registro de la observación sin alterar datos originales.'),
 'Asignar un acceso':('Una persona cambia de sede o de funciones.', 'Edita su perfil desde Administración, cierra la sesión anterior y comprueba el nuevo menú con esa cuenta.'),
 'Preparar una sede':('Se creó la sede, pero no tiene partición en Ventas.', 'Permanece inactiva. Completa las etapas del asistente y las migraciones necesarias antes de una apertura.'),
}
for ruta in RUTAS:
    for paso in ruta['pasos']:
        if paso['titulo'] in EVENTUALIDADES:
            paso['eventualidad'],paso['respuesta']=EVENTUALIDADES[paso['titulo']]
