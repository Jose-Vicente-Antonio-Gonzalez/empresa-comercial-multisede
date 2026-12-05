# Identidad y Accesos

**Base:** `bd_identidad` · **Puerto local:** `8002` · **Código:** `app/` · **Pruebas:** `tests/`.

## Responsabilidad

Este servicio administra o consulta empleados, usuarios y auditorías. El login de la web está en Pasarela; este servicio ofrece información y auditoría. Registrar auditorías exige una conexión técnica específica.

## Archivos clave

- `app/main.py`: rutas y operaciones SQL.
- `app/db.py`: conexión PostgreSQL utilizando variable `DATABASE_URL` inyectada por el lanzador.
- `app/modelos.py`: validación de entrada.
- `app/seguridad.py`: control interno `X-API-Key`.
- `tests/test_api.py`: pruebas locales con conexiones simuladas.

## Cómo arrancarlo

**No hay que entrar a esta carpeta ni crear otro `.env`.** Desde la raíz del proyecto ejecuta **`py ejecutar.py`**. La interfaz web está en `http://127.0.0.1:8010`; la documentación API de este servicio se encuentra en `http://127.0.0.1:8002/docs`.

El rol de la persona se comprueba desde la Pasarela y se reflejará en sus consultas autorizadas.
