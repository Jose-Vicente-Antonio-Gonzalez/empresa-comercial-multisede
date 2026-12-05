# 01 — Instalación local desde cero (sin .bat)

## Requisitos

- Windows 10/11, Python 3.12+ con `py`, Node.js compatible con Vite 7 y npm, VS Code, conexión a Internet para instalar dependencias.
- Seis bases creadas y funcionales en Neon. **No volver a ejecutar SQL de creación** en esas bases.
- Un usuario técnico por base (`usr_catalogo_app`, `usr_identidad_app`, `usr_compras_app`, `usr_inventarios_app`, `usr_ventas_app`, `usr_reportes_app`).

## 1. Extraer y abrir

Descomprime el ZIP en una carpeta nueva `Empresa_Comercial`. Abre esa carpeta **completa** desde VS Code: menú **File → Open Folder**. No abras una subcarpeta `backend` o `frontend` como proyecto principal.

## 2. Crear configuración

Terminal de VS Code:

```powershell
py ejecutar.py
```

Si no existe `.env`, se creará automáticamente. El programa terminará después de avisarte que debes editarlo. Es un paso normal, no un error.

## 3. Completar las seis URL Neon

En la raíz abre `.env`. Completa las direcciones de las seis bases, conservando la correspondencia `DATABASE_URL_CATALOGO` → `bd_catalogo`, etc. Usa cadenas como:

```dotenv
DATABASE_URL_CATALOGO=postgresql://usr_catalogo_app:CONTRASENA@HOST_REAL/bd_catalogo?sslmode=require
```

Si el host termina con `-pooler`, se trata de la conexión agrupada; Psycopg se configura para evitar `prepared statements` incompatibles. Para comprobar errores de conexión puedes usar la conexión **directa** en una base y comparar. Si deseas registrar auditorías desde la interfaz, añade también `DATABASE_URL_AUDITOR_IDENTIDAD` con el rol `usr_auditor_app` y aplica, cuando corresponda, el ajuste SQL `11_AUDITOR_IDENTIDAD_SQL.sql` en `bd_identidad`. Son seis bases, aunque hay una **séptima URL técnica para permisos especiales de Auditoría**. Nunca compartas `.env` ni lo subas a GitHub.

## 4. Diagnóstico de las bases (solo lectura)

```powershell
py ejecutar.py --diagnostico
```

Muestra `OK` y un conteo para cada BD. Si falla, comprueba el rol, SSL, host, permisos y estado del proyecto Neon. No inserta ni modifica información.

## 5. Cuentas de demostración

**Recomendado: usa una rama de pruebas de Neon**, no la rama original. Para prepararlas:

```powershell
py ejecutar.py --usuarios-demo
```

Confirma escribiendo `APLICAR-DEMO`. El proceso actualiza nombres, roles y **hashes de contraseña** de un conjunto definido de usuarios en `bd_identidad` y crea administradores de sede si faltan. No altera cuentas técnicas PostgreSQL ni las otras cinco bases. No lo ejecutes nuevamente si ya administraste manualmente esas cuentas en el portal.

## 6. Arrancar el sistema

```powershell
py ejecutar.py
```

La primera ejecución instala el entorno Python, paquetes npm y compila React. Después ejecuta los seis procesos en `127.0.0.1:8001`…`:8006` y la Pasarela en `127.0.0.1:8010`.

Abre <http://127.0.0.1:8010> y entra como `admin` / `Demo2026!` (solo si ejecutaste el paso 5). Para detener todo: `Ctrl+C` en esa misma terminal.

Si algún proceso termina, consulta `logs/<servicio>.log`. **No hace falta ejecutar otros seis comandos ni abrir siete terminales.**

## 7. Probar roles

1. Administrador: módulo `Usuarios` → crear una cuenta nueva.
2. Gerencia: consultar `Reportes` y comprobar que no existe formulario de registros.
3. Vendedor Norte: consultar `Ventas` y comprobar que la sede es la **1**; no debe poder acceder a Compras ni Auditoría.
4. Compras: registrar una orden con detalle y consultar Recepciones.
5. Auditor: consultar registros y comprobar que no puede modificar Catálogo.
6. `Recorrido guiado`: seguir las diez escenas. **La caída de servicio es simulada**, no real.

## 8. Pruebas automatizadas sin alterar Neon

Con el entorno Python preparado:

```powershell
.\.venv\Scripts\python.exe -m pytest pruebas -q
```

Estas pruebas simulan respuestas de Identidad y de otros servicios para comprobar login y permisos sin escritura remota.

## Fallos frecuentes

| Síntoma | Acción |
|---|---|
| `py` no se reconoce | Instala Python y marca **Add Python to PATH** |
| `npm` no se reconoce | Instala Node.js LTS y reinicia VS Code |
| Error de `DATABASE_URL_*` | Revisa la variable y la base correcta |
| Error `password authentication failed` | Contraseña del rol técnico Neon; no es la clave web `Demo2026!` |
| El vendedor recibe error 403 | Asegura que `ventas.vendedor_*_sede_N` existan; el perfil solo accede a su sede |
| Puerto ocupado | Cierra el proyecto viejo y sus procesos Uvicorn |
| React no aparece, `/api/docs` sí | Faltó `npm install` / `npm run build`; lee logs |
| Inicio de sesión 401 | Debes crear cuentas demo o utilizar un usuario web que tenga un hash válido |
| Integración `dblink` falla | Verifica conexiones y permisos en `bd_reportes`, no reinstales todas las bases |
