# Actualizacion V4: fichas, filtros, recorridos, sedes y publicacion

Esta carpeta es un parche sobre la V3 React+FastAPI que ya ejecutaste, NO sobre los SQL de Neon. Para conservar `.env`, aplica solo los archivos con la misma ruta y acepta reemplazar.

## Instalar sin tocar Neon

1. Cierra la terminal que ejecuta `py ejecutar.py` con `Ctrl+C`.
2. Haz una copia local de la carpeta que ya funciona.
3. Copia el contenido del ZIP de actualizacion en la **raiz del proyecto**, no dentro de `frontend/`. Confirma reemplazo de los nombres coincidentes.
4. Conserva el `.env` anterior. No se necesitan nuevas tablas ni correr SQL 00–08.
5. En la terminal principal ejecuta: `py ejecutar.py --pruebas`.
6. Inicia: `py ejecutar.py`.
7. Prueba: vendedor Norte → Ventas → Pedidos → Consultar → doble clic → pago; Compras → Ordenes → doble clic → recepcion; Admin → Preparar sede → planes y verificacion.

## Que esta listo

- Fichas de detalle para consultas; doble clic, Enter y boton Ver.
- Desplazamiento horizontal superior sincronizado con el de abajo, filtros por columna y exportacion del resultado filtrado.
- Precarga de pagos, recepciones, inventario, catalogo/producto, clientes y proveedores segun permisos.
- Capitulos del centro de aprendizaje con eventualidades por rol.
- Preparacion guiada de nueva sede: creacion preliminar inactiva, plan de stock exportable, checklist comercial y diagnostico del servidor sin activacion.
- Vista remota protegida por `PORTAL_PREVIEW_PASSWORD`, Render Blueprint y verificador antes de GitHub.

## Que NO debe asumirse

- Los filtros se aplican solo al lote que devuelve la consulta (normalmente hasta 100 filas), no a toda Neon.
- Un plan de stock exportado NO es una orden de compra ni cambia existencias.
- No se automatizo la particion fisica y activacion de nuevas sedes. El boton de apertura queda bloqueado deliberadamente.
- No se alteraron los esquemas Neon ni credenciales.
- Las pruebas de API usan respuestas simuladas; falta el build real de Vite y la verificacion manual en tu navegador local.

## Para publicar

Despues de comprobar la interfaz, abre `documentacion/13_PUBLICACION_GITHUB_RENDER_V4.md` y sigue los pasos Git y Render. No subas `database/`, `.env`, Excel maestro de claves ni los SQL de instalacion al repositorio. Se incluye `.gitignore` actualizado y un control `py publicacion/revisar_repositorio.py` para el indice Git.
