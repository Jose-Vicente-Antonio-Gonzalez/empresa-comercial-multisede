# 03 — Arquitectura y recorrido de una solicitud

## Arquitectura lógica

```mermaid
flowchart TB
  A[Persona: navegador] -->|HTTPS, sesión| B[React + Pasarela FastAPI]
  B -->|Credenciales web| I[Identidad]
  B -->|HTTP con API key interna| C[Catálogo]
  B -->|HTTP con API key interna| CO[Compras]
  B -->|HTTP con API key interna| IN[Inventarios]
  B -->|HTTP con API key interna| VE[Ventas]
  B -->|HTTP con API key interna| R[Reportes]
  C --> BC[(bd_catalogo)]
  I --> BI[(bd_identidad)]
  CO --> BCO[(bd_compras)]
  IN --> BIN[(bd_inventarios)]
  VE --> BVE[(bd_ventas)]
  R --> BR[(bd_reportes)]
  BR -. dblink, solo lectura .-> BC
  BR -. dblink .-> BCO
  BR -. dblink .-> BIN
  BR -. dblink .-> BVE
  BR -. dblink .-> BI
  IN -. valida producto .-> C
  CO -. valida proveedores/empleados .-> C
  CO -. valida empleado .-> I
```

Cada servicio FastAPI se ejecuta como **proceso HTTP propio** y solo maneja su base de datos. La Pasarela gestiona la sesión web y representa un punto de entrada único para la interfaz.

## Dónde está cada cosa

| Necesidad | Ruta |
|---|---|
| Pantalla login, menú y estilos | `frontend/src/componentes`, `frontend/src/pantallas`, `frontend/src/styles.css` |
| Rutas del frontend | `frontend/src/App.jsx` |
| Login y sesiones | `backend/pasarela/app/main.py`, `autenticacion.py` |
| Permisos por rol, sede y módulo | `backend/pasarela/app/permisos.py` |
| CRUD de cuentas web | `backend/pasarela/app/usuarios.py` |
| Llamadas HTTP a servicios | `backend/pasarela/app/comunicacion.py` |
| Código de consultas SQL por servicio | `backend/servicios/<nombre>/app/main.py` |
| Conexión PostgreSQL y SQL | `backend/servicios/<nombre>/app/db.py` |
| Contraseñas técnicas de las seis bases | `.env` **solo local** |
| Instalación nueva de Neon | `database/sql_neon/` |
| Agregaciones y migraciones adicionales | `database/ajustes_post_instalacion/` |

## Ejemplo 1: Vendedor Norte consulta sus pedidos

1. Introduce `vendedor_norte` y contraseña en React.
2. React envía `POST /api/sesion/iniciar` a Pasarela.
3. Pasarela consulta usuario, empleado, rol y sede en `bd_identidad`.
4. Responde con cookie de sesión HTTP-only, sin enviar contraseñas técnicas al navegador.
5. React pide el menú. El servidor muestra Catálogo, Inventarios limitados y Ventas; no Compras ni usuarios.
6. El vendedor pulsa **Ventas → Pedidos**.
7. React solicita `GET /api/datos/ventas/pedidos` a Pasarela.
8. Pasarela confirma rol `vendedor`, fuerza `vendedor_sede=1` y llama internamente a `http://127.0.0.1:8005/api/ventas/pedidos`.
9. Ventas consulta `ventas.vendedor_pedidos_sede_1` en Neon, no toda la tabla de pedidos.
10. El JSON vuelve a Pasarela y React lo presenta en una tabla.

**La corrección de V4:** se evita un `SET ROLE` indebido con la cuenta técnica `usr_ventas_app`. Las pruebas del rol real PostgreSQL deben ejecutarse aparte. Se preservan las vistas por sede y su `WITH CHECK OPTION`.

## Ejemplo 2: Usuario crea un pedido

1. La UI presenta el formulario **Nuevo pedido**, visible solo para perfiles autorizados.
2. Antes de transmitir se confirma la operación.
3. El backend valida sesión, CSRF, rol y sede, y establece el empleado de la sesión cuando corresponde.
4. Ventas inserta pedido y detalles en una transacción en `bd_ventas`.
5. Si alguna restricción falla se devuelve un error claro; si pasa, se informa el identificador del pedido.

**Importante:** registrar un producto en Catálogo no incrementa existencias. La recepción de una compra tampoco concilia automáticamente todos los movimientos; el recorrido demostrativo propone el paso explícito de actualizar Inventarios.

## React, FastAPI y Java Spring Boot

- **React/Vite** se encarga de la interfaz profesional, diseño responsivo y formularios; **no conecta a PostgreSQL**.
- **FastAPI** conserva lógica, validación y SQL. Las seis API tienen Swagger propio en `/docs`; la pasarela en `/api/docs`.
- **Spring Boot** se incorpora como **piloto opcional** en `extensiones/spring-boot-catalogo`, con dos rutas que consumen por HTTP a Catálogo. No complica el arranque normal ni reemplaza los servicios que ya están funcionando.
- Para un despliegue verdaderamente independiente se pueden publicar seis servicios internos y un frontend/pasarela separados; **la primera versión Docker los agrupa en un solo contenedor** para simplificar la demostración.

## Despliegue y tolerancia a fallos

Una caída de Compras puede permitir que funcionen Catálogo y Ventas, **salvo operaciones que dependen de Compras**. La Pasarela muestra el servicio que no responde. La sección de incidente del recorrido es **una simulación visual**, sin desconectar Neon. Un despliegue monolítico de procesos en un contenedor NO garantiza tolerancia a fallos de infraestructura compartida.
