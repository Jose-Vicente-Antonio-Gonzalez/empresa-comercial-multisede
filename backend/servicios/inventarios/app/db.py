"""Conexion PostgreSQL para el microservicio de Inventarios y Transferencias.

- La URL se lee de un .env LOCAL (nunca va dentro del codigo).
- Cada peticion abre y cierra una conexion; el pooler de Neon gestiona
  las conexiones del lado de PostgreSQL.
- No crea bases, tablas ni datos de prueba.
"""
import logging
import os
from pathlib import Path
from typing import Generator, Any

from dotenv import load_dotenv
from fastapi import HTTPException

# Carga el archivo .env de la carpeta del microservicio, incluso si uvicorn
# se ejecuta desde otro directorio.
load_dotenv(dotenv_path=Path(__file__).resolve().parents[1] / '.env')
logger = logging.getLogger(__name__)


def get_connection() -> Generator[Any, None, None]:
    """Dependencia FastAPI: entrega una conexion y la cierra al terminar."""
    database_url = os.getenv('DATABASE_URL', '').strip()
    if not database_url:
        raise HTTPException(
            status_code=503,
            detail='Falta configurar DATABASE_URL en el archivo .env de Inventarios y Transferencias.',
        )
    try:
        # Importacion aqui: la documentacion Swagger puede arrancar incluso
        # si aun se estan instalando paquetes. El usuario debe instalar deps.
        import psycopg
        from psycopg.rows import dict_row
    except ImportError as exc:
        raise HTTPException(status_code=503, detail='Instala las dependencias con pip install -r requirements.txt.') from exc

    try:
        connection = psycopg.connect(
            database_url,
            row_factory=dict_row,
            connect_timeout=15,
            prepare_threshold=None,  # compatible con PgBouncer transaction pooling
        )
    except psycopg.OperationalError as exc:
        logger.warning('No se pudo conectar con Neon (tipo de error: %s).', type(exc).__name__)
        raise HTTPException(
            status_code=503,
            detail='No fue posible conectar con Neon. Revisa DATABASE_URL, rol, SSL y conectividad.',
        ) from exc

    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()
