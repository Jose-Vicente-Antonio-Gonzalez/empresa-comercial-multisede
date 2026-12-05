# Empresa Comercial — Plataforma multisede

Proyecto consolidado de **seis bases PostgreSQL en Neon**, **seis servicios FastAPI**, una **Pasarela de acceso** y un **frontend React**. Esta carpeta reemplaza los paquetes acumulados de versiones anteriores: no se debe copiar sobre una versión antigua.

## Empieza aquí (Windows, VS Code)

1. Descomprime esta carpeta completa en una ubicación nueva, por ejemplo `Documentos/Empresa_Comercial/`.
2. Instala **Python 3.12 o superior** y **Node.js 20.19+/22.12+** con `npm`.
3. Abre la **carpeta raíz** en VS Code; Terminal > New Terminal.
4. Ejecuta `py ejecutar.py`. El programa crea **un único `.env`** y termina: es normal.
5. Edita el `.env` raíz: completa las seis `DATABASE_URL_*` con los usuarios de aplicación y bases Neon que ya tienes. Las `CLAVE_*` son claves de servicio local, distintas de las claves web.
6. Ejecuta `py ejecutar.py --diagnostico` para comprobar lectura de las seis bases sin escribir información.
7. **Solo en una rama Neon de pruebas o después de hacer respaldo**, ejecuta `py ejecutar.py --usuarios-demo`; introduce `APLICAR-DEMO`. Modifica cuentas de prueba en `bd_identidad`, pero no otras bases.
8. Ejecuta `py ejecutar.py` y abre **http://127.0.0.1:8010**. Para terminar presiona `Ctrl+C`.

La primera ejecución completa instala Python y npm dentro de `.venv` y `frontend/node_modules`, y compila React en `frontend/dist`. Requiere Internet para descargar dependencias. Una vez instaladas, la ejecución posterior emplea el mismo comando.

**Acceso local:** usa las credenciales de tu instalacion Neon vigente. Las cuentas DEMO solo se usan en entornos privados; no se incluyen claves en este README.

## Estructura — una ubicación para cada cosa

```text
Empresa_Comercial/
├── frontend/                   React + Vite: interfaz, componentes, estilos
│   ├── src/componentes/
│   ├── src/pantallas/
│   ├── src/lib/
│   └── src/styles.css
├── backend/
│   ├── pasarela/app/           Login, sesiones, matriz permisos, enlace HTTP, demo
│   └── servicios/              Catalogo, Identidad, Compras, Inventarios, Ventas, Reportes
│       └── <nombre>/app/       Rutas, modelos, conexión y seguridad del servicio
├── configuracion/
│   └── entorno.ejemplo        Plantilla del ÚNICO .env real en la raíz
├── database/
│   ├── sql_neon/               Instalación original 00–07; NO repetir en bases existentes
│   └── ajustes_post_instalacion/  Scripts 08–09, opcionales/condicionales
├── documentacion/              Manuales no duplicados y registro de cuentas locales
├── pruebas/                    Tests automáticos de sesión, roles y sede
├── extensiones/                Spring Boot (piloto Java, optativo)
├── ejecutar.py                 Único arranque y comandos de administración
├── Dockerfile                  Compilación y ejecución en la nube
├── render.yaml                 Configuración de Render
└── .gitignore                  Excluye credenciales, env y artefactos
```

## Comandos que sí existen

```powershell
py ejecutar.py                  # Arrancar interfaz y siete procesos locales
py ejecutar.py --diagnostico    # Consultar las seis bases Neon
py ejecutar.py --usuarios-demo  # Crear accesos fáciles para practicar (cambia bd_identidad)
py ejecutar.py --pruebas        # Verificar API, permisos y sesiones (sin escribir en Neon)
```

No hay `.bat` heredados, `comprobar_antes_de_publicar.py`, ni carpetas de entregas académicas en esta versión.

## Importante

- **No hemos borrado ni reiniciado Neon.** La nueva interfaz puede conectarse a las seis bases existentes; la rama Neon de ensayo es la alternativa para probar cambios sin riesgo.
- **No publiques** la contraseña común de las cuentas demostrativas. Para la nube cambia las contraseñas web, las claves internas de servicio y las contraseñas técnicas PostgreSQL.
- La app muestra únicamente las operaciones que cada perfil tiene autorizadas, y el backend vuelve a validarlas. No todos los flujos empresariales (p. ej. conciliación automática de movimientos) están implementados.
- El despliegue inicial en **un solo contenedor** mantiene procesos HTTP separados, pero no brinda aislamiento de fallos entre servidores físicos. La evolución a 6 servicios alojados individualmente está documentada.

Empieza por `documentacion/01_INICIO_LOCAL.md`; la arquitectura y la publicación están en los documentos 03 y 05.


## Novedades V4 y publicacion

- Consultas con ficha por doble clic, barra superior, filtros por columna y acciones contextuales por permiso.
- Formulario de pagos/recepciones precargado al elegir la ficha.
- Preparacion de sede por etapas **sin activar** sedes fuera del esquema particionado existente.
- Tutoriales por rol con respuestas a eventualidades.
- Guia tecnica: `documentacion/12_MEJORA_CONSULTAS_FICHAS_Y_APERTURA_V4.md`.
- Publicar GitHub + Render: `documentacion/13_PUBLICACION_GITHUB_RENDER_V4.md`.
- Antes de GitHub: `py publicacion/revisar_repositorio.py`, despues de `git add .`.

La vista remota requiere `PORTAL_PREVIEW_PASSWORD`; Render no puede abrir el sistema de demostracion a Internet sin esta barrera.
