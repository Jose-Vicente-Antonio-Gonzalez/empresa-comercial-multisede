# Actualización de experiencia de usuario y flujos asistidos

**Aplicación:** Empresa Comercial · React + FastAPI + seis bases Neon.

## Objetivo
Simplificar el espacio de trabajo de cada perfil sin alterar los modelos de datos ni los usuarios existentes.

## Qué cambia

1. **Inicio enfocado:** desaparecen los indicadores decorativos y se muestra una tarea principal según el perfil, seguida de sus módulos autorizados.
2. **Menú más corto:** «Mi espacio», los módulos permitidos y «Aprender con un caso». Estado técnico y administración solo aparecen en el menú del administrador general.
3. **Guías por rol:** rutas de vendedor, Compras, Inventarios, Gerencia, Auditoría, Administración general, Coordinación de sede y un caso transversal. El paso se marca como completado manualmente y se conserva por usuario en el navegador.
4. **Pagos asistidos:** nuevo endpoint `GET /api/asistentes/ventas/pedidos-con-saldo`; muestra pedidos con saldo y sus importes. El backend de Ventas usa las vistas por sede para vendedores y agrega pagos y detalles por separado para evitar duplicaciones.
5. **Recepciones asistidas:** nuevo endpoint `GET /api/asistentes/compras/ordenes/{id}/pendientes` que calcula unidades pendientes a partir de las recepciones confirmadas. Al seleccionar la orden se cargan sus productos. La persona puede reducir las unidades para una entrega parcial.
6. **Selectores de referencias:** en otros formularios se muestran nombres de productos, almacenes, proveedores, sedes o clientes cuando la cuenta está autorizada para consultarlos. Si no está disponible una lista, se conserva el campo tradicional para no interrumpir el trabajo.
7. **Alta preliminar de sedes:** el administrador general puede crear, desde la interfaz, sede y almacén **inactivos**. No quedan operativos hasta realizar la ampliación de particiones, vistas, permisos y reportes.
8. **Administración sin prompts improvisados:** cambios de contraseña y rol en un diálogo de la propia interfaz.
9. **Backend:** endpoints de asistentes dentro de Ventas, Compras y Pasarela. No se añaden nuevas dependencias Python ni tablas.

## Cambios en archivos

- `frontend/src/styles.css`
- `frontend/src/App.jsx`
- `frontend/src/componentes/{Navegacion,Formularios,InicioSesion}.jsx`
- `frontend/src/pantallas/{Resumen,Recorrido,Modulo,Administracion}.jsx`
- `backend/pasarela/app/{main,recorrido}.py`
- `backend/servicios/{ventas,compras}/app/main.py`
- `pruebas/test_pasarela_permisos.py` y pruebas específicas de Ventas y Compras.

**No se modifica:** `.env`, `ejecutar.py`, los SQL de instalación, contraseñas, seis bases de Neon, configuraciones de despliegue o dependencias.

## Uso local

1. Detener con `Ctrl+C` la ejecución anterior.
2. Copiar el contenido de este parche **sobre la raíz** del proyecto, conservando las mismas rutas.
3. Ejecutar `py ejecutar.py --pruebas` (no escribe en Neon).
4. Ejecutar `py ejecutar.py`: detecta el cambio en `frontend/src/` y vuelve a compilar React automáticamente.
5. Abrir `http://127.0.0.1:8010` y comprobar primero administrador, vendedor_norte y compras.

## Pruebas sugeridas con datos reales

- Vendedor Norte: Ventas > Registrar pago. El selector debe ofrecer únicamente pedidos de su sede con saldo > 0.
- Vendedor Sur: el mismo selector debe ofrecer un conjunto propio. No deben aparecer pedidos de Norte.
- Compras: elegir una orden pendiente y verificar que cargan los productos aún por recibir.
- Administrador general: Usuarios y sedes > Preparar sede. **Solo si quieres modificar Catálogo**, crear una sede de prueba y comprobar que queda inactiva. No uses este formulario en una base que no quieras modificar.
- Aprender con un caso: elegir el tutorial propio, avanzar, marcar pasos, volver al inicio; los tutoriales no escriben en Neon.

## Alcance y limitaciones

- La navegación y los selectores sí tienen autorización en Pasarela; ocultar enlaces por sí solo no se considera seguridad.
- El número de sedes **operativas** sigue siendo cuatro: el código actual de Ventas utiliza vistas y privilegios de vendedor para las sedes 1 a 4, y las particiones de Ventas e Inventarios están definidas para esas cuatro sedes. La nueva creación de sedes es deliberadamente preliminar.
- La guía simula un incidente solo visualmente: **no prueba** caída de servicios ni desconecta Neon.
- No se automatizó la conciliación de inventarios tras una compra ni el descuento automático tras la venta. Esos flujos siguen siendo explícitos.
- Las pruebas locales automatizadas usan bases simuladas; validar la interfaz compilada y la conexión a las bases reales en tu equipo sigue siendo necesario.
