"""Único punto de entrada: Python, frontend compilado y siete procesos FastAPI.

Uso:
  py ejecutar.py                  # preparar y arrancar
  py ejecutar.py --usuarios-demo  # actualizar cuentas demo (confirma)
  py ejecutar.py --pruebas        # suite offline
  python ejecutar.py --publicado  # modo Docker/Render, sin instalar
"""
from __future__ import annotations
import argparse
import importlib.util
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT=Path(__file__).resolve().parent
SERVICIOS={'catalogo':8001,'identidad':8002,'compras':8003,'inventarios':8004,'ventas':8005,'reportes':8006}

def entorno():
    p=ROOT/'.env'
    if not p.exists():
        shutil.copyfile(ROOT/'configuracion'/'entorno.ejemplo',p)
        print('Creado .env en la raíz. Edita las 6 URL de Neon y guarda el archivo.')
        print('Luego ejecuta el MISMO comando: py ejecutar.py')
        return None
    valores={}
    for line in p.read_text(encoding='utf8').splitlines():
        line=line.strip()
        if not line or line.startswith('#') or '=' not in line:continue
        k,v=line.split('=',1)
        valores[k.strip()]=v.strip().strip('\"').strip("'")
    return valores

def validar(valores):
    faltantes=[]
    for s in SERVICIOS:
        v=valores.get('DATABASE_URL_'+s.upper(),'')
        if not v.startswith('postgresql://') or 'TU_HOST' in v or ':CLAVE@' in v:
            faltantes.append('DATABASE_URL_'+s.upper())
    for s in SERVICIOS:
        if len(valores.get('CLAVE_'+s.upper(),''))<8:
            faltantes.append('CLAVE_'+s.upper())
    if faltantes:
        print('Edita en .env estas conexiones de Neon: '+', '.join(faltantes));return False
    if len(valores.get('PORTAL_SESSION_SECRET',''))<32 or 'REEMPLAZA_' in valores.get('PORTAL_SESSION_SECRET',''):
        import secrets
        nuevo=secrets.token_urlsafe(40)
        p=ROOT/'.env';txt=p.read_text(encoding='utf8')
        import re
        txt=re.sub(r'^PORTAL_SESSION_SECRET=.*$',f'PORTAL_SESSION_SECRET={nuevo}',txt,flags=re.M)
        p.write_text(txt,encoding='utf8')
        valores['PORTAL_SESSION_SECRET']=nuevo
        print('Generada una clave de sesión privada en .env.')
    return True

def instalar(react=True):
    interpreter=ROOT/'.venv' / ('Scripts/python.exe' if os.name=='nt' else 'bin/python')
    if not interpreter.exists():
        print('Creando entorno Python (.venv)...')
        subprocess.check_call([sys.executable,'-m','venv',str(ROOT/'.venv')])
    try:
        subprocess.check_call([str(interpreter),'-c','import fastapi, psycopg, httpx, itsdangerous'])
    except subprocess.CalledProcessError:
        print('Instalando dependencias de backend...')
        subprocess.check_call([str(interpreter),'-m','pip','install','-r',str(ROOT/'requirements.txt')])
    if not react:return str(interpreter)
    npm='npm.cmd' if os.name=='nt' else 'npm'
    if not shutil.which(npm):
        raise RuntimeError('Instala Node.js LTS (con npm) para compilar React.')
    if not (ROOT/'frontend/node_modules').exists():
        print('Instalando dependencias de React...')
        subprocess.check_call([npm,'install'],cwd=ROOT/'frontend')
    dist=ROOT/'frontend/dist/index.html'
    src=ROOT/'frontend/src'
    reciente=max([p.stat().st_mtime for p in src.rglob('*') if p.is_file()],default=0)
    if not dist.exists() or dist.stat().st_mtime<reciente:
        print('Compilando frontend React...')
        subprocess.check_call([npm,'run','build'],cwd=ROOT/'frontend')
    return str(interpreter)

def correr_interfaz(interpreter,config,publico=False):
    procs=[];logs=ROOT/'logs';logs.mkdir(exist_ok=True)
    base=os.environ.copy();base.update(config)
    gateway_port=int(os.getenv('PORT','8010')) if publico else 8010
    ok=True
    try:
        for nombre,puerto in SERVICIOS.items():
            env=base.copy();env['DATABASE_URL']=config['DATABASE_URL_'+nombre.upper()]
            env['API_ACCESS_KEY']=config['CLAVE_'+nombre.upper()]
            if nombre=='identidad':
                env['AUDITOR_API_KEY']=config.get('CLAVE_AUDITOR','')
                env['AUDITOR_DATABASE_URL']=config.get('DATABASE_URL_AUDITOR_IDENTIDAD','')
            if nombre=='compras':
                env['CATALOGO_API_KEY']=config['CLAVE_CATALOGO'];env['IDENTIDAD_API_KEY']=config['CLAVE_IDENTIDAD']
            if nombre=='inventarios':env['CATALOGO_API_KEY']=config['CLAVE_CATALOGO']
            env['PORTAL_PUBLIC_URL']=f'http://127.0.0.1:{gateway_port}'
            p=ROOT/'backend/servicios'/nombre
            f=open(logs/f'{nombre}.log','a',encoding='utf8')
            cmd=[interpreter,'-m','uvicorn','app.main:app','--host','127.0.0.1','--port',str(puerto),'--no-access-log']
            proc=subprocess.Popen(cmd,cwd=p,env=env,stdout=f,stderr=subprocess.STDOUT)
            procs.append((nombre,proc,f))
        env=base.copy();env['DATABASE_URL_IDENTIDAD']=config['DATABASE_URL_IDENTIDAD']
        env['ENTORNO']='publico' if publico else config.get('ENTORNO','local')
        env['MODO_DEMO']='0' if publico else config.get('MODO_DEMO','1')
        for n in SERVICIOS:
            env['URL_'+n.upper()]=f'http://127.0.0.1:{SERVICIOS[n]}'
        f=open(logs/'pasarela.log','a',encoding='utf8')
        cmd=[interpreter,'-m','uvicorn','app.main:app','--host','0.0.0.0' if publico else '127.0.0.1',
             '--port',str(gateway_port),'--no-access-log']
        proc=subprocess.Popen(cmd,cwd=ROOT/'backend/pasarela',env=env,stdout=f,stderr=subprocess.STDOUT)
        procs.append(('pasarela',proc,f))
        print('\n'+'='*61)
        print('EMPRESA COMERCIAL — SISTEMA INICIADO')
        print('Frontend + Pasarela:',f'http://127.0.0.1:{gateway_port}')
        print('Servicios internos: Catálogo 8001 | Identidad 8002 | Compras 8003')
        print('Inventarios 8004 | Ventas 8005 | Reportes 8006')
        print('Registro de errores y actividad: logs/   |   Cerrar: Ctrl+C')
        print('='*61+'\n')
        while True:
            time.sleep(2)
            for n,p,_ in procs:
                if p.poll() is not None:
                    raise RuntimeError(f'El proceso {n} terminó (código {p.returncode}); revisa logs/{n}.log')
    except KeyboardInterrupt:
        print('\nCerrando los siete procesos...')
    except Exception as e:
        ok=False
        print('\nERROR:',e)
    finally:
        for _,p,_ in procs:
            if p.poll() is None:p.terminate()
        for _,p,f in procs:
            try:p.wait(timeout=5)
            except subprocess.TimeoutExpired:p.kill()
            f.close()
    return 0 if ok else 1

def diagnosticar(interpreter,config):
    codigo = r'''
import os,sys
import psycopg
conteos={'catalogo':('catalogo','productos'),'identidad':('identidad','empleados'),
'compras':('compras','ordenes_compra'),'inventarios':('inventarios','inventarios'),
'ventas':('ventas','pedidos_venta'),'reportes':('reportes','vista_reporte_corporativo')}
fallos=0
for servicio,(esquema,tabla) in conteos.items():
 try:
  with psycopg.connect(os.environ['DATABASE_URL_'+servicio.upper()],connect_timeout=8,prepare_threshold=None) as conn:
   with conn.cursor() as q:
    q.execute('SELECT current_database()');bd=q.fetchone()[0]
    q.execute('SELECT count(*) FROM '+esquema+'.'+tabla);n=q.fetchone()[0]
    print('[OK]',servicio,bd,n,'registros')
 except Exception as e:
  fallos+=1
  print('[ERROR]',servicio,type(e).__name__,'(revisa URL, SSL, permisos y Neon)')
print('DIAGNOSTICO:',6-fallos,'de 6 conexiones correctas')
sys.exit(1 if fallos else 0)
'''
    env=os.environ.copy();env.update(config)
    return subprocess.call([interpreter,'-c',codigo],env=env)

def main():
    ap=argparse.ArgumentParser(description='Empresa Comercial: un comando, una configuración')
    ap.add_argument('--publicado',action='store_true',help='Servidor cloud: no instala paquetes ni usa modo demo')
    ap.add_argument('--usuarios-demo',action='store_true',help='Prepara cuentas de demostración en bd_identidad (confirmación)')
    ap.add_argument('--pruebas',action='store_true',help='Ejecuta pruebas locales del proyecto')
    ap.add_argument('--diagnostico',action='store_true',help='Comprueba las seis bases Neon, sin modificarlas')
    args=ap.parse_args()
    if args.pruebas:
        pyvenv=ROOT/'.venv' / ('Scripts/python.exe' if os.name=='nt' else 'bin/python')
        interpreter=str(pyvenv) if pyvenv.exists() else sys.executable
        conjuntos=[('pasarela', ROOT, str(ROOT/'pruebas'))]
        conjuntos += [(n,ROOT/'backend/servicios'/n,'tests') for n in SERVICIOS]
        fallos=0
        for nombre,carpeta,tests in conjuntos:
            print('\n'+'='*12+' PRUEBAS '+nombre.upper()+' '+'='*12, flush=True)
            e=os.environ.copy();e['PYTHONPATH']=str(carpeta)
            if subprocess.call([interpreter,'-m','pytest',tests,'-q'],cwd=carpeta,env=e)!=0:fallos+=1
        tests_js=sorted((ROOT/'frontend'/'pruebas').glob('*.test.mjs'))
        if tests_js:
            print('\n'+'='*12+' PRUEBAS FRONTEND '+'='*12, flush=True)
            if not shutil.which('node'):
                print('No se encontro Node.js para las pruebas JS.');fallos+=1
            elif subprocess.call(['node','--test',*[str(x) for x in tests_js]],cwd=ROOT/'frontend')!=0:
                fallos+=1
        print('\nResultado:', 'TODOS LOS CONJUNTOS PASARON' if not fallos else f'{fallos} conjuntos con errores')
        return 0 if not fallos else 1
    if args.publicado:
        config=os.environ.copy()
        if not validar(config):return 2
        return correr_interfaz(sys.executable,config,True)
    config=entorno()
    if config is None:return 2
    if not validar(config):return 2
    interpreter=instalar(react=not (args.usuarios_demo or args.diagnostico))
    if args.usuarios_demo:
        env=os.environ.copy();env.update(config)
        return subprocess.call([interpreter,'-c','from app.semillas_demo import preparar;raise SystemExit(preparar())'],
                               cwd=ROOT/'backend/pasarela',env=env)
    if args.diagnostico:return diagnosticar(interpreter,config)
    return correr_interfaz(interpreter,config)
if __name__=='__main__':raise SystemExit(main())
