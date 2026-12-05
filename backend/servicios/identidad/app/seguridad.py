"""Proteccion basica de API para esta practica academica.

La API usa una clave propia, DISTINTA de la contrasena de PostgreSQL.
En una version de produccion sera reemplazada por autenticacion por usuario,
tokens y autorizacion por rol. Mientras tanto, evita publicar la clave.
"""
import os
from secrets import compare_digest

from fastapi import HTTPException, Security
from fastapi.security import APIKeyHeader

api_key_header = APIKeyHeader(name='X-API-Key', auto_error=False)


def verificar_api_key(api_key: str | None = Security(api_key_header)) -> None:
    esperada = os.getenv('API_ACCESS_KEY', '').strip()
    if not esperada:
        raise HTTPException(status_code=503, detail='Primero configura API_ACCESS_KEY en el archivo .env.')
    if not api_key or not compare_digest(api_key, esperada):
        raise HTTPException(status_code=401, detail='Falta la clave X-API-Key o no es correcta.')


# Clave adicional del perfil auditor. Distinta de API_ACCESS_KEY.
_auditor_header=APIKeyHeader(name='X-Auditor-Key',auto_error=False)

def verificar_auditor_key(api_key:str|None=Security(_auditor_header)):
    esperada=os.getenv('AUDITOR_API_KEY','').strip()
    if not esperada:
        raise HTTPException(503,'El módulo de auditoría requiere AUDITOR_API_KEY.')
    if not api_key or not compare_digest(api_key,esperada):
        raise HTTPException(403,'Se requiere la clave del perfil auditor.')
