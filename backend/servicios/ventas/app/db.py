"""Conexion PostgreSQL para el microservicio de Ventas y Pagos.

- La URL se lee de un .env LOCAL (nunca va dentro del codigo).
- Cada peticion abre y cierra una conexion; el pooler de Neon gestiona
  las conexiones del lado de PostgreSQL.
- No crea bases, tablas ni datos de prueba.
"""
import logging
import os
import re
from pathlib import Path
from typing import Generator, Any

from dotenv import load_dotenv
from fastapi import HTTPException

# Carga el archivo .env de la carpeta del microservicio, incluso si uvicorn
# se ejecuta desde otro directorio.
load_dotenv(dotenv_path=Path(__file__).resolve().parents[1] / '.env')
logger = logging.getLogger(__name__)

_ROL_SEDE_RE = re.compile(r'^rol_vendedor_sede_[1-4]$')


def aplicar_rol_sede(conexion: Any, sede: int | None) -> str | None:
    """Prepara el acceso a vistas de sede. El login web se valida en Pasarela.

    usr_ventas_app es una cuenta técnica; no debe ejecutar SET ROLE sin que
    el administrador haya configurado expresamente esa membresía. Las rutas
    de vendedor seleccionan únicamente vistas con CHECK OPTION de su sede.
    La prueba SQL del rol usr_vendedor_sede_N se realiza por separado.
    """
    if sede is None:
        return None
    if sede not in (1, 2, 3, 4):
        raise HTTPException(status_code=400, detail='Sede de vendedor inválida.')
    if os.getenv('ACTIVAR_SET_ROLE_POSTGRES', '0') == '1':
        rol = f'rol_vendedor_sede_{sede}'
        with conexion.cursor() as cur:
            cur.execute(f'SET LOCAL ROLE {rol}')
        return rol
    return None


def restaurar_rol(conexion: Any, rol_activo: str | None) -> None:
    # SET LOCAL se revierte al cerrar la transacción; no cambia la sesión técnica.
    if rol_activo and not conexion.closed:
        with conexion.cursor() as cur:
            cur.execute('RESET ROLE')


def get_connection() -> Generator[Any, None, None]:
    """Dependencia FastAPI: entrega una conexion y la cierra al terminar."""
    database_url = os.getenv('DATABASE_URL', '').strip()
    if not database_url:
        raise HTTPException(
            status_code=503,
            detail='Falta configurar DATABASE_URL en el archivo .env de Ventas y Pagos.',
        )
    try:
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