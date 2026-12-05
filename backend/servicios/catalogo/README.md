# Catálogo y Terceros

**Base:** `bd_catalogo` · **Puerto local:** `8001` · **Código:** `app/` · **Pruebas:** `tests/`.

## Responsabilidad

Este servicio administra o consulta productos, categorías, sedes, almacenes, proveedores y clientes. Consulta y registro de productos, categorías, proveedores, clientes y almacenes.

## Archivos clave

- `app/main.py`: rutas y operaciones SQL.
- `app/db.py`: conexión PostgreSQL utilizando variable `DATABASE_URL` inyectada por el lanzador.
- `app/modelos.py`: validación de entrada.
- `app/seguridad.py`: control interno `X-API-Key`.
- `tests/test_api.py`: pruebas locales con conexiones simuladas.

## Cómo arrancarlo

**No hay que entrar a esta carpeta ni crear otro `.env`.** Desde la raíz del proyecto ejecuta **`py ejecutar.py`**. La interfaz web está en `http://127.0.0.1:8010`; la documentación API de este servicio se encuentra en `http://127.0.0.1:8001/docs`.

El rol de la persona se comprueba desde la Pasarela y se reflejará en sus consultas autorizadas.
