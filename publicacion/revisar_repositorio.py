"""Comprobacion sin red antes de ejecutar git push. No imprime valores sensibles."""
from __future__ import annotations
import subprocess
import re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
RIESGOS=[]

def revisar(archivos):
    for f in archivos:
        p=Path(f)
        nombre=p.name.lower()
        ruta=p.as_posix().lower()
        if nombre=='.env' or nombre.startswith('.env.') or nombre.endswith('.env'):
            RIESGOS.append(f+' [archivo de entorno]')
        elif ruta.startswith('database/') or ruta.startswith('base_de_datos_neon_definitiva/'):
            RIESGOS.append(f+' [scripts SQL/de instalacion privada]')
        elif nombre.endswith(('.xlsx','.rar','.zip')) and any(k in nombre for k in ('clave','credencial','neon','demo')):
            RIESGOS.append(f+' [archivo de credenciales/base de datos]')
        elif 'credenciales' in nombre:
            RIESGOS.append(f+' [documento de credenciales]')
        # Detecta tambien cadenas reales pegadas en codigos o manuales.
        ruta_f=ROOT/p
        if ruta_f.is_file() and ruta_f.stat().st_size<2_000_000 and not nombre.endswith(('.png','.jpg','.svg','.ico','.jar','.pdf')):
            contenido=ruta_f.read_text(encoding='utf-8',errors='ignore')
            if re.search(r'npg_[A-Za-z0-9]{10,}',contenido):
                RIESGOS.append(f+' [posible clave de Neon]')
            if re.search(r'postgresql(?:\+psycopg)?://[^\s\"\']+@',contenido):
                urls=re.findall(r'postgresql(?:\+psycopg)?://[^\s\"\']+@[^\s\"\']*',contenido)
                if any(not any(marca in u for marca in ('TU_HOST','HOST_REAL',':CLAVE@',':CONTRASENA@')) for u in urls):
                    RIESGOS.append(f+' [cadena de conexion con credenciales]')

if __name__=='__main__':
    print('EMPRESA COMERCIAL — REVISION ANTES DE GITHUB')
    if not (ROOT/'.gitignore').exists():
        RIESGOS.append('Falta .gitignore')
    if not (ROOT/'render.yaml').exists() or 'PORTAL_PREVIEW_PASSWORD' not in (ROOT/'render.yaml').read_text(encoding='utf-8'):
        RIESGOS.append('Render no tiene clave de vista previa obligatoria')
    if (ROOT/'.git').exists():
        r=subprocess.run(['git','ls-files','--cached'],cwd=ROOT,text=True,capture_output=True,check=False)
        if r.returncode!=0:
            RIESGOS.append('No se pudo inspeccionar el indice Git')
        else:
            revisar([p for p in r.stdout.splitlines() if p])
            print('Archivos versionados o preparados:',len(r.stdout.splitlines()))
    else:
        print('Git aun no esta inicializado. Repite esta revision DESPUES de git add .')
    if RIESGOS:
        print('BLOQUEADO: problemas de publicacion:')
        for x in RIESGOS:print(' -',x)
        print('Retira esos archivos del indice antes de subir: git rm --cached RUTA')
        raise SystemExit(1)
    print('[OK] Sin archivos de credenciales o SQL privado detectados en el indice Git.')
    print('NOTA: este control no detecta todos los secretos. Revisa manualmente git diff --cached.')
