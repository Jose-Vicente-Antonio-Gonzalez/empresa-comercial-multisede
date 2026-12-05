"""Identidad de aplicación: usuario de negocio != usuario técnico PostgreSQL."""
from __future__ import annotations
import hashlib
import hmac
import os
import secrets
from typing import Any
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired

ITERACIONES = 310_000

def crear_hash(clave: str) -> str:
    salt = secrets.token_bytes(16)
    token = hashlib.pbkdf2_hmac('sha256', clave.encode('utf-8'), salt, ITERACIONES)
    return f'pbkdf2_sha256${ITERACIONES}${salt.hex()}${token.hex()}'

def verificar_hash(clave: str, guardado: str) -> bool:
    try:
        metodo, n, salt, token = guardado.split('$',3)
        if metodo != 'pbkdf2_sha256' or not 150000 <= int(n) <= 1000000:
            return False
        comp = hashlib.pbkdf2_hmac('sha256', clave.encode('utf-8'), bytes.fromhex(salt), int(n))
        return hmac.compare_digest(comp, bytes.fromhex(token))
    except (ValueError, TypeError, AttributeError):
        return False

def _firmador() -> URLSafeTimedSerializer:
    secreto = os.getenv('PORTAL_SESSION_SECRET','')
    if len(secreto) < 32:
        raise RuntimeError('PORTAL_SESSION_SECRET requiere al menos 32 caracteres; configura .env')
    return URLSafeTimedSerializer(secreto, salt='empresa-comercial-sesion-v2')

def crear_sesion(datos: dict[str,Any]) -> str:
    return _firmador().dumps(datos)

def leer_sesion(cookie: str|None) -> dict|None:
    if not cookie: return None
    try:
        d = _firmador().loads(cookie, max_age=8*3600)
        return d if isinstance(d,dict) else None
    except (BadSignature,SignatureExpired):
        return None

def conectar_identidad():
    import psycopg
    from psycopg.rows import dict_row
    url = os.getenv('DATABASE_URL_IDENTIDAD','').strip()
    if not url: raise RuntimeError('Configura DATABASE_URL_IDENTIDAD en .env')
    return psycopg.connect(url, row_factory=dict_row, connect_timeout=12, prepare_threshold=None)

def buscar_usuario(username: str|None = None, user_id:int|None=None) -> dict|None:
    if not username and not user_id: return None
    col = 'u.nombre_usuario' if username is not None else 'u.id_usuario'
    value = username if username is not None else user_id
    with conectar_identidad() as conn:
        with conn.cursor() as cur:
            cur.execute(f'''SELECT u.id_usuario,u.id_empleado,u.nombre_usuario,u.password_hash,
                u.rol,u.estado,e.id_sede,e.nombre_completo,e.estado AS estado_empleado
                FROM identidad.usuarios u
                JOIN identidad.empleados e ON e.id_empleado=u.id_empleado
                WHERE {col}=%s''',(value,))
            return cur.fetchone()
