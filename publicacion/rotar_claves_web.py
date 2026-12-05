r"""Migracion explicita de contrasenas web demo a contrasenas individuales.

Uso en Windows, desde la raiz del proyecto, con la aplicacion local detenida:
    .\.venv\Scripts\python.exe publicacion\rotar_claves_web.py

No modifica roles PostgreSQL, sedes ni otras bases.
"""
from __future__ import annotations
import csv
import hashlib
import hmac
import os
import secrets
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
PRIVADO=ROOT/'privado'
ARCHIVO=PRIVADO/'credenciales_web_publicacion.csv'
DEMO='Demo2026!'
ITERACIONES=310_000

def comprobar(clave,valor):
    try:
        metodo,rondas,sal,token=valor.split('$',3)
        if metodo!='pbkdf2_sha256':return False
        candidata=hashlib.pbkdf2_hmac('sha256',clave.encode(),bytes.fromhex(sal),int(rondas))
        return hmac.compare_digest(candidata,bytes.fromhex(token))
    except (AttributeError,ValueError,TypeError):return False

def nuevo_hash(clave):
    sal=secrets.token_bytes(16)
    token=hashlib.pbkdf2_hmac('sha256',clave.encode(),sal,ITERACIONES)
    return f'pbkdf2_sha256${ITERACIONES}${sal.hex()}${token.hex()}'

def main():
    from dotenv import load_dotenv
    try:import psycopg
    except ImportError:
        print('Falta psycopg. Ejecuta el comando usando .venv/Scripts/python.exe')
        return 2
    from psycopg.rows import dict_row
    load_dotenv(ROOT/'.env',override=False)
    url=os.getenv('DATABASE_URL_IDENTIDAD','')
    if not url.startswith('postgresql://'):
        print('No se encontro DATABASE_URL_IDENTIDAD en .env.');return 2
    if ARCHIVO.exists():
        print('Ya existe un archivo de credenciales privadas. No se sobreescribira:',ARCHIVO)
        return 2
    try:
        with psycopg.connect(url,row_factory=dict_row,connect_timeout=15,prepare_threshold=None) as c:
            with c.cursor() as q:
                q.execute('''SELECT u.id_usuario,u.nombre_usuario,u.rol,u.password_hash,e.id_sede
                             FROM identidad.usuarios u JOIN identidad.empleados e USING(id_empleado)
                             ORDER BY u.id_usuario''')
                usuarios=q.fetchall()
                pendientes=[u for u in usuarios if comprobar(DEMO,u['password_hash'])]
                if not pendientes:
                    print('No hay cuentas con la clave demostrativa. No se cambio nada.')
                    return 0
                print('Cuentas web con clave demostrativa que se van a actualizar:',len(pendientes))
                print('Se conservan los usuarios, roles y sedes; solo cambia password_hash.')
                print('El acceso web actual usara la nueva contrasena DESPUES de este paso.')
                if input('Escribe ROTAR para confirmar: ').strip()!='ROTAR':
                    print('Cancelado sin cambios.');return 1
                datos=[]
                for u in pendientes:
                    clave=secrets.token_urlsafe(21)
                    datos.append({'id':u['id_usuario'],'usuario':u['nombre_usuario'],
                                  'rol':u['rol'],'sede':u['id_sede'],'clave':clave,'hash':nuevo_hash(clave)})
                PRIVADO.mkdir(exist_ok=True)
                temporal=ARCHIVO.with_suffix('.csv.tmp')
                if temporal.exists():
                    print('Existe un archivo temporal previo; detente y revisalo:',temporal)
                    return 2
                try:
                    with temporal.open('x',encoding='utf-8-sig',newline='') as f:
                        w=csv.writer(f);w.writerow(['usuario','rol','sede','contrasena_nueva'])
                        for item in datos:
                            w.writerow([item['usuario'],item['rol'],item['sede'],item['clave']])
                    for item in datos:
                        q.execute('UPDATE identidad.usuarios SET password_hash=%s WHERE id_usuario=%s',
                                  (item['hash'],item['id']))
                    # Guardar las credenciales antes del COMMIT evita bloquear al administrador sin copia local.
                    temporal.replace(ARCHIVO)
                    c.commit()
                except Exception:
                    c.rollback()
                    # Si el archivo existe pero el COMMIT fallo, conservalo para permitir recuperacion.
                    print('No se pudo completar la rotacion. No repitas sin revisar los archivos privados.')
                    raise
                print('LISTO: contrasenas web actualizadas:',len(datos))
                print('Abre este CSV PRIVADO para encontrar la clave de admin y las demas cuentas:')
                print(ARCHIVO)
                print('NO incluyas privado/ en GitHub y no distribuyas las claves a personas no autorizadas.')
                return 0
    except Exception as exc:
        print('ERROR al conectar o modificar Identidad:',type(exc).__name__)
        print('Revisa el usuario tecnico y sus permisos; no pegues credenciales en un chat.')
        return 2

if __name__=='__main__':sys.exit(main())
