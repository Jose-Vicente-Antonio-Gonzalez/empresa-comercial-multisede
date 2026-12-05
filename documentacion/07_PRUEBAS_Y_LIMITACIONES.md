# 07 — Pruebas, calidad y limitaciones

## Pruebas que sí se ejecutaron durante la creación de esta versión

- Sintaxis Python de `backend/`, `ejecutar.py`: compilación sin errores.
- Sintaxis de los archivos `.js` y `.jsx` con analizador TypeScript: sin errores de sintaxis.
- **15 pruebas automatizadas nuevas de la Pasarela:** sesión correcta/incorrecta, no autenticado, 403 del vendedor en módulo ajeno, limitación a sede, CSRF, Gerencia lectura, Auditoría y administración, recorrido guiado. Las respuestas SQL y HTTP internas se simularon.
- Se conservaron archivos de tests de los seis servicios originales, pero **no equivale** a haberlos ejecutado contra tu Neon actual.

## Pruebas que debes ejecutar localmente

| Prueba | Herramienta | Resultado esperado |
|---|---|---|
| Diagnóstico de Neon | `py ejecutar.py --diagnostico` | 6/6 conexiones |
| API de acceso | `http://127.0.0.1:8010/salud` | `estado: ok` |
| Frontend React | `http://127.0.0.1:8010` | Login profesional |
| Inicio de sesión administrador | `admin` | Menú completo y administración de cuentas |
| Inicio de sesión gerente | `gerencia` | Consultas sin escrituras |
| Vendedor Norte | `vendedor_norte` | Solo sede 1 en Ventas |
| Prueba negativa sede | Vendedor intenta sede 2 | HTTP 403 |
| Crear cuenta nueva | Administrador → Usuarios | Empleado y cuenta creados en Identidad |
| Reportes | Gerencia → Reporte corporativo | Lectura `dblink` de fuentes externas |
| Alta de pedido y pago | Vendedor | Registros conservados en `bd_ventas` |
| Recorrido guiado | Diez escenas | Guía, acciones autorizadas e incidente simulado |
| Prueba remota | URL de Render en otra red | Login y consultas vía HTTPS |

## Limitaciones por declarar en la presentación

1. El código frontend está creado, pero el **build completo `npm run build` no pudo ejecutarse en el entorno de elaboración**, sin acceso al registro de npm. Debe probarse desde tu computador y corregir lo que haga falta.
2. No se dispone de acceso a tu cuenta Neon en esta sesión; ninguna operación se ejecutó remotamente. La conexión y los flujos de SQL deben verificarse al iniciar localmente.
3. El **usuario demostrativo** utiliza una clave compartida. No sirve para una publicación real sin cambiar contraseñas y revisar accesos técnicos.
4. El despliegue propuesto ejecuta 7 procesos en un solo contenedor: separación lógica de procesos, no alta disponibilidad independiente.
5. Las cuentas creadas desde el portal son usuarios de negocio (`identidad.usuarios`), no roles SQL PostgreSQL. Las pruebas de roles PostgreSQL exigidas por el profesor son un conjunto aparte.
6. No se simulan caídas reales de bases ni hay conciliación completa y automática de compras/inventario/ventas.
7. La API conserva rutas V4 sin frontend para todas las operaciones de actualización; las pantallas React abarcan las operaciones principales del caso de uso.
8. La tabla `identidad.auditoria_accesos` del sistema académico no equivale a un sistema de logs de seguridad de producción.
9. El alcance de transferencias entre sedes de los datos V4 y las reglas del documento académico debe revisarse antes de declararlo completamente resuelto.

## Interpretación de estados HTTP

- `200/201`: consulta o registro exitosos.
- `401`: credencial web incorrecta, vencimiento de sesión o cuenta inactiva.
- `403`: perfil o sede no autorizados, o faltó token CSRF.
- `409`: conflicto, por ejemplo usuario repetido.
- `422`: dato incompleto o inválido según modelo.
- `503`: base o microservicio no disponible; revisar `logs/` y credenciales.

No marques una prueba como ejecutada si solo existe un script o una simulación; registra la evidencia real en el momento de la demostración.
