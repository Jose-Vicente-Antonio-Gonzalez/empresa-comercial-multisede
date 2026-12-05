# Publicacion paso a paso — GitHub + Render (vista privada de demostracion)

**Estado actual:** estructura preparada para GitHub/Render, **no publicada**. No incluyas la carpeta de SQL Neon, el Excel maestro ni el archivo `.env` en Git. El login web de demostracion conocido no debe quedar expuesto sin una segunda barrera.

## A. Comprobar en VS Code

1. Deten los procesos locales (`Ctrl+C`) y copia el parche V4 sobre tu proyecto React + FastAPI. **No sustituir `.env`**.
2. Abre Terminal en la raiz y ejecuta:

   ```powershell
   py ejecutar.py --pruebas
   py ejecutar.py
   ```

3. Verifica `http://127.0.0.1:8010`: login admin, vendedor_norte, vendedor_sur, compras. Prueba `Ventas > Pedidos > doble clic > Registrar pago`; `Compras > Ordenes > ficha > Recepcion`; `Administracion > Preparar sede` SIN activar.
4. Si necesitas comprobar Vite por separado:

   ```powershell
   cd frontend
   npm.cmd install
   npm.cmd run build
   cd ..
   ```

5. Sin un build Vite correcto y sin probar navegacion real, **no publiques**.

## B. Preparar GitHub (repositorio PRIVADO)

Instala [Git para Windows](https://git-scm.com/downloads/win) si aun no tienes el comando `git`. En la carpeta raiz:

```powershell
git --version
git init
git branch -M main
git add .
py publicacion/revisar_repositorio.py
git status --short
git diff --cached --stat
git commit -m "Interfaz V4, asistentes y preparacion de despliegue"
```

**Revisa manualmente lo que se va a subir**, en especial antes de `git commit`. Si `.env` o archivos SQL con claves aparecen, retíralos con `git rm --cached RUTA` y vuelve a revisar.

Desde [GitHub](https://github.com/) crea un repositorio **privado**, vacio, sin README generado, y copia su URL HTTPS. Sustituye `URL_PRIVADA_DE_TU_REPO`:

```powershell
git remote add origin URL_PRIVADA_DE_TU_REPO
git push -u origin main
```

A partir de ahi los cambios siguientes seran `git add .`, `git commit -m "..."`, `git push`.

## C. Preparar Render (primero, vista de demostracion protegida)

1. Desde [Render](https://dashboard.render.com/) conecta tu cuenta GitHub y da acceso al repositorio privado.
2. Selecciona **New → Blueprint** y el repositorio. Render encontrara `render.yaml`: un servicio Docker que construye React, inicia la Pasarela y los seis microservicios internos. Es adecuado como **demo consolidada**, no equivale a microservicios independientes en varios contenedores.
3. En la configuracion de las variables `sync: false`, introduce los valores correspondientes de tu **`.env` local**, exclusivamente en Render: `DATABASE_URL_CATALOGO`, `DATABASE_URL_IDENTIDAD`, `DATABASE_URL_COMPRAS`, `DATABASE_URL_INVENTARIOS`, `DATABASE_URL_VENTAS`, `DATABASE_URL_REPORTES`, `DATABASE_URL_AUDITOR_IDENTIDAD` y las siete `CLAVE_*`. El valor `PORTAL_SESSION_SECRET` se genera en Render.
4. Crea una contraseña distinta de las cuentas DEMO, de al menos 24 caracteres, para `PORTAL_PREVIEW_PASSWORD`, que Render solicitara durante la creacion. **No la escribas en el repositorio**. Esta es la barrera adicional que protege toda la aplicacion remota. Nombre de usuario de esa barrera: `preview`.
5. Verifica que `ENTORNO=publico`, `MODO_DEMO=0`, `PORT=10000` y `ACTIVAR_SET_ROLE_POSTGRES=0` queden definidos en Render.
6. Lanza el despliegue. Si ves un error consulta el registro de compilacion Docker, `logs/pasarela.log` y `/salud`. Espera a que Render indique estado operativo; no existe una URL asignada hasta completar la publicacion.
7. En la URL `https://...onrender.com`, primero el navegador solicitara usuario `preview` y tu `PORTAL_PREVIEW_PASSWORD`; despues aparece el login normal. Usa las credenciales DEMO **solo durante esta vista privada**.

> El middleware bloquea toda navegacion publica cuando `ENTORNO=publico` y `PORTAL_PREVIEW_PASSWORD` no existe. `/salud` queda accesible para las verificaciones de Render.

## D. Antes de invitar a otras personas

- **Rota la contraseña del propietario Neon** compartida previamente. La clave de `neondb_owner` no debe guardarse en el codigo ni compartirse en chats, repositorios o capturas.
- Idealmente crea una **rama de Neon para demostracion** y conecta Render a esa rama, no a la base de trabajo. Evita que pruebas de ventas modifiquen los mismos registros en la sesion local.
- Prueba roles desde el enlace HTTPS, carga de datos, dos sedes, registrar pago, consultar detalle, compatibilidad movil, errores y control de acceso.
- Si despues quieres acceso publico sin la barrera `preview`, **antes** sustituye cuentas demostrativas y protege el acceso de produccion; el entorno actual no esta preparado para ese paso.
- Los planes de apertura de sede en V4 quedan en cada navegador (localStorage); no se sincronizan entre computadoras.

## Enlaces oficiales

- Render Blueprints: https://render.com/docs/blueprint-spec
- Variables secretas: https://render.com/docs/configure-environment-variables
- Render Docker: https://render.com/docs/docker
- GitHub primer repositorio: https://docs.github.com/en/get-started/start-your-journey/hello-world
