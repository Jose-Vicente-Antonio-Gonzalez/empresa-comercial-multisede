# 05 — Publicación en GitHub y Render (paso a paso)

## Antes de publicar

1. Comprueba **funcionamiento local real con las seis bases Neon** mediante `py ejecutar.py --diagnostico`.
2. Asegúrate de tener la **versión consolidada** en una carpeta nueva. No publiques paquetes `.rar/.zip` acumulados.
3. Sustituye las contraseñas web compartidas y los accesos de demostración (incluidos los usuarios que haya creado `--usuarios-demo`); usa una contraseña distinta para cada cuenta con acceso remoto.
4. Cambia las claves `CLAVE_*` y las contraseñas PostgreSQL de aplicación, y actualiza las URLs en `.env` local. **No hay que cambiar `usr_integracion_ro` si las conexiones `dblink` funcionan**.
5. Inspecciona `.gitignore`: no incluir `.env`, `.venv`, `frontend/node_modules`, `frontend/dist`, `logs`, respaldo ZIP ni archivos locales de contraseñas.
6. Realiza una prueba por rol y una prueba de registro después de cambiar las claves. Con el servidor todavía local, valida que vendedor solo actúe en su sede.

## Publicar código en GitHub privado

1. Inicia sesión en <https://github.com/>.
2. Instala GitHub Desktop desde <https://desktop.github.com/> y accede con tu cuenta.
3. GitHub Desktop: **File → Add local repository → Choose...** y selecciona la carpeta raíz de la versión consolidada.
4. Si no existe repositorio, selecciona **Create a Repository Here**. Nombre recomendado: `empresa-comercial`.
5. Abre **Changes** y comprueba que **no aparezca ningún archivo `.env` o credencial de Neon**. No publiques nada si aparecen secretos.
6. Crea el commit `Sistema multisede React FastAPI version consolidada`.
7. Pulsa **Publish repository** y marca **Keep this code private**.
8. Confirma en la web que están `frontend`, `backend`, `configuracion`, `database`, `documentacion`, `Dockerfile`, `render.yaml` y `ejecutar.py`.

## Crear la aplicación en Render

1. Entra a <https://dashboard.render.com/> y conecta la cuenta GitHub.
2. Selecciona **New → Blueprint** y tu repositorio privado.
3. Verifica que use la rama `main` y el archivo `render.yaml` de raíz.
4. Render propondrá **un solo servicio web Docker** llamado `empresa-comercial-web` en plan **Starter**. Revisa el costo en Render antes de confirmar.
5. Se pedirán **seis `DATABASE_URL_*` más `DATABASE_URL_AUDITOR_IDENTIDAD` si usas auditorías** y **siete `CLAVE_*`**, todas privadas. Copia los valores de tu entorno ya rotados; no los escribas en `render.yaml`.
6. `PORTAL_SESSION_SECRET` se genera en Render; `ENTORNO=publico`, `MODO_DEMO=0`. No necesitas crear una base PostgreSQL en Render.
7. Confirma el despliegue; Render construirá React con Node y el backend con Python en Docker, luego iniciará la Pasarela y seis servicios en el contenedor.
8. Revisa los **Logs**. El estado `Live` solo significa que la API responde; abre la URL HTTPS terminada en `.onrender.com` y entra con una cuenta web **no compartida**.
9. Prueba `/salud`, `/api/docs` y luego las operaciones autorizadas desde el portal. Verifica con otro equipo y con un perfil Vendedor y uno Gerencia.
10. Registra en `documentacion/07_PRUEBAS_Y_LIMITACIONES.md` los resultados y limita las pruebas de escritura a datos sintéticos.

## Lo que significa este despliegue

- **Un contenedor**: React compilado + Pasarela + seis procesos FastAPI HTTP, todos conectados a seis bases Neon separadas.
- Es una **simplificación operativa para la demostración académica**, no un clúster de seis servidores físicamente independientes. Render debe tener suficiente memoria/CPU para los siete procesos; de lo contrario, aumenta recursos o utiliza servicios separados.
- Con seis servicios realmente aislados, publica los seis como *private services* en Render o alternativa y la Pasarela como *web service*, adaptando las `URL_*`. Requiere configuración de red interna y más recursos.

## Futuras actualizaciones

Editar en VS Code → GitHub Desktop **Changes** → **Commit** → **Push origin**. Si Render tiene despliegue automático activo, volverá a compilar desde `main`. No hay que crear repositorios nuevos para cada modificación.

## Fuentes oficiales

- [Render: Docker](https://render.com/docs/docker)
- [Render: Blueprint YAML](https://render.com/docs/blueprint-spec)
- [Render: Blueprints](https://render.com/docs/infrastructure-as-code)
- [Vite: requisitos y compilación](https://vite.dev/guide/)
- [Neon: Console y bases de datos](https://neon.tech/docs)

**Estado de esta entrega:** incluye los archivos preparados, no significa que ya se haya creado el servicio en tu cuenta ni que se haya realizado la publicación remota.
