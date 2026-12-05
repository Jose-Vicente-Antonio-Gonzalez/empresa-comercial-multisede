# GitHub y Render · primera publicación, desde cero

**Objetivo:** repositorio GitHub **privado** y URL de demostración **protegida** en Render. No publicar la instalación Neon con contraseñas. Este procedimiento NO instala servicios en GitHub directamente: GitHub almacena código; Render ejecuta el aplicativo.

## 1. Si GitHub pide doble factor

1. Entra a <https://github.com/settings/security> y accede a tu cuenta.
2. Si aún no activaste doble factor, abre `Password and authentication` → `Enable two-factor authentication`.
3. Instala en tu móvil una app TOTP (Google Authenticator, Microsoft Authenticator, etc.).
4. Escanea el QR de GitHub con esa app. Copia el **código temporal de seis dígitos**, no el QR ni el secreto.
5. En GitHub confirma el código y guarda los **códigos de recuperación** en tu gestor de contraseñas o en un lugar privado. Marca que los guardaste.
6. Si el código falla, verifica que la hora del celular se configure automáticamente y usa el código nuevo que acaba de generarse. Si perdiste el teléfono, sigue la recuperación oficial. No se puede ni se debe saltar 2FA.

La **conexión de GitHub con ChatGPT es opcional**. Para publicar solamente necesitas poder iniciar sesión en GitHub y autorizar el acceso desde Git (en navegador) o GitHub Desktop. No compartas códigos temporales con nadie.

Documentación oficial: <https://docs.github.com/en/authentication/securing-your-account-with-two-factor-authentication-2fa/configuring-two-factor-authentication>

## 2. Comprueba V5 ANTES de subirla

Desde VS Code (terminal PowerShell) en la carpeta donde está `ejecutar.py`:

```powershell
py ejecutar.py --pruebas
cd frontend
npm.cmd run build
cd ..
py ejecutar.py
```

Prueba `admin`, `vendedor_norte`, `compras`, filtros y laboratorio seguro. Detén `py ejecutar.py` con `Ctrl+C` una vez confirmado.

## 3. Abre un repositorio PRIVADO en GitHub

1. Abre <https://github.com/new>.
2. `Repository name`: `empresa-comercial-multisede`.
3. Selecciona **Private**.
4. No marques inicializar con README, `.gitignore` ni licencia: ya tienes archivos del proyecto.
5. Clic en **Create repository**. Mantén visible la página; necesitarás la URL HTTPS como `https://github.com/TU_USUARIO/empresa-comercial-multisede.git`.

## 4. Prepara Git en VS Code

Si `git --version` no funciona, instala Git para Windows desde <https://git-scm.com/downloads/win> y reinicia VS Code. Repite estos comandos desde la **raíz** de tu proyecto (no desde `frontend`):

```powershell
git --version
git init
git branch -M main
git config --global user.name "Tu nombre"
git config --global user.email "tu-correo-de-GitHub"
git add .
py publicacion/revisar_repositorio.py
git status --short
git diff --cached --stat
```

**ALTO si aparecen en `git status`**: `.env`, `DATABASE_URL`, archivos SQL con claves, Excel maestro, credenciales, carpeta de bases Neon, respaldo ZIP/RAR. Si por error algo ya está en el índice, quita el archivo: `git rm --cached RUTA` (no borra la copia local), revisa el `.gitignore` y repite el control.

Crea el primer commit:

```powershell
git commit -m "Versión V5 - consultas, formularios y entrenamiento"
git remote add origin https://github.com/TU_USUARIO/empresa-comercial-multisede.git
git push -u origin main
```

**No copies `TU_USUARIO` literalmente**. Sustitúyelo por tu usuario de GitHub. Si Git te pide autenticar, elige abrir navegador y completa la autorización: no pongas tu contraseña GitHub en el campo de token del repositorio.

Si aparece `remote origin already exists`: ejecuta `git remote -v` para ver la URL vigente y, si corresponde, `git remote set-url origin https://github.com/TU_USUARIO/empresa-comercial-multisede.git`. Para cambios posteriores bastarán `git add .`, `git commit -m "mensaje"`, `git push`.

Una alternativa GUI es [GitHub Desktop](https://desktop.github.com/): **File → Add local repository → Choose…** y luego **Publish repository** marcando **Keep this code private**. Requiere la misma autenticación segura, pero reduce los comandos.

## 5. Render · desplegar una vista privada

**No empieces esta fase hasta que el repositorio privado esté visible en GitHub y la compilación de React funcione localmente.**

1. Entra a <https://dashboard.render.com/> y autoriza GitHub.
2. Selecciona **New → Blueprint** y el repositorio privado. Render leerá `render.yaml` y construirá el `Dockerfile`.
3. Render solicitará variables `sync: false`. Copia desde el `.env` local, únicamente en el **panel privado de Render**, las 7 URLs PostgreSQL y las 7 claves de API. No las pegues en README, commits ni conversaciones. La clave `PORTAL_SESSION_SECRET` se genera con `generateValue: true`.
4. Para `PORTAL_PREVIEW_PASSWORD` genera una clave distinta, larga, no usada en Neon ni en el login de prueba. **No debe ser `Demo2026!`.** Render no debe iniciar público si falta la barrera.
5. Comprueba `ENTORNO=publico`, `MODO_DEMO=0`, `ACTIVAR_SET_ROLE_POSTGRES=0`, puerto 10000.
6. Ejecuta el despliegue y consulta `Events/Logs` hasta que esté listo. La URL `https://...onrender.com` será asignada por Render; no se debe inventar.
7. Al entrar a la URL, el navegador pide usuario `preview` y `PORTAL_PREVIEW_PASSWORD`. Tras esa barrera se muestra el login normal de Empresa Comercial.

El `Dockerfile` ejecuta React y los siete procesos FastAPI **dentro de un mismo contenedor**, suficiente para una demostración; no son siete servicios cloud independientes. Hay costos según el plan de Render elegido.

## 6. Verificación remota

Comprueba la URL HTTPS desde otra red o celular: login administrador y vendedor, consulta 2 sedes, ficha, filtros, operaciones sin permisos, simulación sin cambios, y `/salud`. Si una operación modifica Neon, registra su resultado y utiliza una rama de demostración; no trabajes sobre datos que quieras conservar.

Antes de cualquier exposición pública cambia la **contraseña del propietario Neon que fue compartida en la conversación**, mantén el repositorio privado y conserva la barrera `preview`. Las claves web de demostración son conocidas, no seguras para un sitio sin esa barrera.

Fuentes oficiales:
- 2FA GitHub: https://docs.github.com/en/authentication/securing-your-account-with-two-factor-authentication-2fa/configuring-two-factor-authentication
- Crear repositorio: https://docs.github.com/en/repositories/creating-and-managing-repositories/creating-a-new-repository
- Blueprint Render: https://render.com/docs/blueprint-spec
- Variables Render: https://render.com/docs/configure-environment-variables
