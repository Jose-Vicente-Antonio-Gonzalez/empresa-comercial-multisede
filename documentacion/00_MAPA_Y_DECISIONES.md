# 00 — Mapa de decisiones y depuración

## Qué se conserva de V4

- Las seis bases de datos independientes en Neon: `bd_catalogo`, `bd_identidad`, `bd_compras`, `bd_inventarios`, `bd_ventas`, `bd_reportes`.
- Los seis servicios Python con sus rutas, modelos y pruebas de V4, salvo las correcciones de vendedor que se detallan abajo.
- Las 22 tablas de negocio, particiones por sede, agregaciones mediante claves foráneas compuestas, 10 vistas de reporte, 20 consultas analíticas y la integración `dblink` ya instalada.
- Las modificaciones de V4 relativas a vistas de vendedor y operaciones de los módulos.

## Qué cambia

| Antes | Ahora | Motivo |
|---|---|---|
| Seis `panel.html` y portal anterior | Un React/Vite central | No duplicar frontend, mejorar navegación y diseño |
| Seis `.env` para mantener manualmente | Un `.env` raíz privado y una plantilla | Configuración local reproducible |
| Varios `.bat` de instalación y arranque | `ejecutar.py` | Un único punto de entrada |
| Cuentas de PostgreSQL usadas como analogía del login | `identidad.usuarios` + hashes PBKDF2 + cookie HTTP | Separar autenticación de aplicación y conexión técnica |
| Vendedor consultaba `ventas.pedidos_venta` y ejecutaba `SET ROLE` con usuario técnico | Pasarela valida sede/rol y Ventas consulta vistas `ventas.vendedor_*_sede_N` | Evitar error de membresía y aplicar sede |
| Documentación repetida por fase | Manuales numerados 00–07 | Una ruta de lectura |
| Entrega académica mezclada con aplicaciones | Eliminada del proyecto ejecutable | No afecta ejecución de la plataforma |
| Scripts SQL repetidos | Se conservan históricos 00–07 y ajustes 08–09, con advertencia | Evitar recrear tablas por error |

## Qué NO se hizo

- No se ejecutaron cambios sobre tu proyecto Neon real desde este entorno.
- No se borraron bases, datos, roles o usuarios técnicos.
- No se publicó GitHub/Render en tu cuenta ni se introdujeron credenciales reales.
- No se migraron seis microservicios a Java: se incluye un módulo Spring Boot de referencia, **opcional**, que consulta el HTTP de Catálogo, sin duplicar lógica de negocio.
- No se ejecutó la compilación final de Vite/React contra npm por falta de acceso al registro en el entorno de creación: compílala desde tu computador, donde sí tienes Internet.

## Criterio de versión

A partir de ahora el proyecto principal es este directorio. Actualizaciones futuras deben modificarlo **en sitio**, con commits de Git, sin crear una carpeta `Fase_N` ni introducir un segundo `.env`.

**Fuente del código:** el RAR V4 proporcionado en la conversación. Las cuentas y portal son la consolidación nueva.
