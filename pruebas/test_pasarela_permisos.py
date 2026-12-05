"""Pruebas de la pasarela sin modificar Neon: sesión, autorizaciones, sede y rutas."""
from pathlib import Path
import sys
from unittest.mock import AsyncMock
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'backend'/'pasarela'))
from app import main as mod
from app.autenticacion import crear_hash
from app.permisos import menu,puede_leer,puede_escribir,sede_restringida

HASH=crear_hash('Demo2026!')

def registro(username,rol,sede=1):
    return {'id_usuario': {'admin':6,'gerencia':7,'vendedor_norte':1,'compras':9,'inventarios':8,'auditor':5,'gerente1':25}.get(username,20),
            'nombre_usuario':username,'rol':rol,'id_sede':sede,'id_empleado':sede,
            'nombre_completo':'Persona de prueba','estado':'activo','estado_empleado':'activo','password_hash':HASH}

USUARIOS={x['nombre_usuario']:x for x in [registro('admin','administrador'),registro('gerencia','gerencia',3),registro('vendedor_norte','vendedor',1),registro('compras','compras'),registro('inventarios','inventario',4),registro('auditor','auditor'),registro('gerente1','administrador_lector')]}

@pytest.fixture
def entorno(monkeypatch):
    monkeypatch.setenv('PORTAL_SESSION_SECRET','1234567890'*5)
    monkeypatch.setenv('MODO_DEMO','0')
    def buscar(username=None,user_id=None):
        if username:return USUARIOS.get(username)
        return next((x for x in USUARIOS.values() if x['id_usuario']==user_id),None)
    monkeypatch.setattr(mod,'buscar_usuario',buscar)
    mock=AsyncMock(return_value=[{'id_sede':1,'id_pedido':15}])
    monkeypatch.setattr(mod,'llamar',mock)
    mod.intentos.clear()
    with TestClient(mod.app) as cli:
        yield cli,mock

def entrar(cli,nombre):
    r=cli.post('/api/sesion/iniciar',json={'usuario':nombre,'clave':'Demo2026!'})
    assert r.status_code==200,r.text
    estado=cli.get('/api/sesion/actual')
    assert estado.status_code==200,estado.text
    return estado.json()['csrf']

def test_public_salud(entorno):
    cli,_=entorno
    assert cli.get('/salud').json()['microservicios']==6

def test_unauthenticated_denied(entorno):
    cli,_=entorno
    assert cli.get('/api/sesion/actual').status_code==401
    assert cli.get('/api/datos/catalogo/productos').status_code==401

def test_login_incorrecto(entorno):
    cli,_=entorno
    assert cli.post('/api/sesion/iniciar',json={'usuario':'admin','clave':'Incorrecta'}).status_code==401

def test_login_correcto(entorno):
    cli,_=entorno
    entrar(cli,'admin')
    perfil=cli.get('/api/sesion/actual').json()
    assert perfil['es_admin_global'] is True
    assert len(perfil['menu'])==6

def test_vendedor_solo_sede(entorno):
    cli,mock=entorno
    entrar(cli,'vendedor_norte')
    assert cli.get('/api/datos/ventas/pedidos').status_code==200
    assert mock.await_args.kwargs['params']['vendedor_sede']=='1'
    assert cli.get('/api/datos/ventas/devoluciones').status_code==403
    assert cli.get('/api/datos/compras/ordenes').status_code==403

def test_vendedor_no_admin(entorno):
    cli,_=entorno
    entrar(cli,'vendedor_norte')
    assert cli.get('/api/administracion/usuarios').status_code==403
    assert cli.get('/api/datos/identidad/usuarios').status_code==403

def test_seller_cannot_write_catalogo(entorno):
    cli,_=entorno
    token=entrar(cli,'vendedor_norte')
    assert cli.post('/api/operaciones/catalogo/productos',json={'nombre':'x'},headers={'X-CSRF-Token':token}).status_code==403

def test_seller_wrong_sede_denied(entorno):
    cli,_=entorno
    token=entrar(cli,'vendedor_norte')
    res=cli.post('/api/operaciones/ventas/pagos',json={'id_sede':2,'id_pedido':5,'valor':100},headers={'X-CSRF-Token':token})
    assert res.status_code==403

def test_seller_valid_payment_uses_view_context(entorno):
    cli,mock=entorno
    token=entrar(cli,'vendedor_norte')
    res=cli.post('/api/operaciones/ventas/pagos',json={'id_sede':1,'id_pedido':5,'valor':100},headers={'X-CSRF-Token':token})
    assert res.status_code==200
    assert mock.await_args.kwargs['datos']['vendedor_sede']==1

def test_csrf_required(entorno):
    cli,_=entorno
    entrar(cli,'vendedor_norte')
    assert cli.post('/api/operaciones/ventas/pagos',json={'id_sede':1}).status_code==403

def test_gerencia_lectura_no_escritura(entorno):
    cli,_=entorno
    entrar(cli,'gerencia')
    assert cli.get('/api/datos/reportes/vista_reporte_corporativo').status_code==200
    assert cli.post('/api/operaciones/compras/ordenes',json={}).status_code==403

def test_auditor_restringido(entorno):
    cli,_=entorno
    token=entrar(cli,'auditor')
    assert cli.get('/api/datos/identidad/auditoria').status_code==200
    assert cli.get('/api/datos/identidad/usuarios').status_code==403
    assert cli.post('/api/operaciones/catalogo/productos',json={},headers={'X-CSRF-Token':token}).status_code==403

def test_administracion_solo_admin(entorno,monkeypatch):
    cli,_=entorno
    monkeypatch.setattr(mod.administracion,'lista_cuentas',lambda u: [{'nombre_usuario':'admin'}])
    entrar(cli,'admin')
    assert cli.get('/api/administracion/usuarios').json()[0]['nombre_usuario']=='admin'

def test_recorrido_guia(entorno):
    cli,_=entorno
    entrar(cli,'gerencia')
    r=cli.get('/api/recorrido')
    assert r.status_code==200
    assert r.json()['pasos']==[]
    assert [x['id'] for x in r.json()['rutas']]==['gerencia']
    assert 'Neon' in r.json()['simulacion']

def test_menu_por_rol():
    assert sede_restringida(USUARIOS['vendedor_norte'])==1
    vendedor=menu(USUARIOS['vendedor_norte'])
    assert not any(x['id']=='compras' for x in vendedor)
    assert puede_escribir(USUARIOS['vendedor_norte'],'ventas','pagos')
    assert not puede_leer(USUARIOS['vendedor_norte'],'ventas','devoluciones')
    assert not puede_escribir(USUARIOS['auditor'],'catalogo','productos')

def test_asistente_pagos_sede_vendedor(entorno):
    cli,mock=entorno
    entrar(cli,'vendedor_norte')
    r=cli.get('/api/asistentes/ventas/pedidos-con-saldo')
    assert r.status_code==200
    assert mock.await_args.args[:2]==('ventas','/api/ventas/pedidos-con-saldo')
    assert mock.await_args.kwargs['params']['vendedor_sede']=='1'

def test_asistente_pagos_denegado_para_compras(entorno):
    cli,mock=entorno
    entrar(cli,'compras')
    assert cli.get('/api/asistentes/ventas/pedidos-con-saldo').status_code==403


def test_recepcion_ayudante_solo_compras(entorno):
    cli,mock=entorno
    entrar(cli,'compras')
    r=cli.get('/api/asistentes/compras/ordenes/17/pendientes')
    assert r.status_code==200
    assert mock.await_args.args[:2]==('compras','/api/compras/ordenes/17/pendientes')
    assert cli.get('/api/asistentes/compras/ordenes/-2/pendientes').status_code==422


def test_nueva_sede_solo_admin_y_inactiva(entorno):
    cli,mock=entorno
    admin_body={'nombre':'Sede Nueva 5','ciudad':'Bogota','direccion':'Calle 12 # 4 - 5', 'tipo_sede':'venta','almacen':'Almacen prueba 5'}
    token=entrar(cli,'vendedor_norte')
    assert cli.post('/api/administracion/sedes/preparar',json=admin_body,headers={'X-CSRF-Token':token}).status_code==403
    cli.post('/api/sesion/cerrar',headers={'X-CSRF-Token':token})
    token=entrar(cli,'admin')
    mock.reset_mock()
    mock.side_effect=[{'id_sede':5,'nombre':'Sede Nueva 5','estado':'inactiva'},{'id_almacen':10,'id_sede':5,'estado':'inactivo'}]
    r=cli.post('/api/administracion/sedes/preparar',json=admin_body,headers={'X-CSRF-Token':token})
    assert r.status_code==200,r.text
    assert r.json()['estado']=='preparacion'
    assert mock.await_args_list[0].kwargs['datos']['estado']=='inactiva'
    assert mock.await_args_list[1].kwargs['datos']['estado']=='inactivo'


def test_rutas_tutorial_por_rol(entorno):
    cli,_=entorno
    entrar(cli,'admin')
    rutas=cli.get('/api/recorrido').json()['rutas']
    assert {r['id'] for r in rutas}>={'general','vendedor','administrador','compras','inventario','gerencia','auditor'}
    assert any(e['recurso']=='pagos' for r in rutas if r['id']=='vendedor' for e in r['pasos'])


def test_detalle_venta_por_sede_y_aislamiento(entorno):
    cli,mock=entorno
    entrar(cli,'vendedor_norte')
    assert cli.get('/api/detalle/ventas/pedidos/35?id_sede=2').status_code==403
    r=cli.get('/api/detalle/ventas/pedidos/35?id_sede=1')
    assert r.status_code==200
    assert mock.await_args.args[:2]==('ventas','/api/ventas/pedidos/1/35/detalle')
    assert mock.await_args.kwargs['params']['vendedor_sede']=='1'


def test_detalle_compras_requiere_rol(entorno):
    cli,mock=entorno
    entrar(cli,'vendedor_norte')
    assert cli.get('/api/detalle/compras/ordenes/20').status_code==403
    assert cli.get('/api/detalle/ventas/devoluciones/20').status_code==403


def test_detalle_recepcion_permitido_compras(entorno):
    cli,mock=entorno
    entrar(cli,'compras')
    r=cli.get('/api/detalle/compras/recepciones/12')
    assert r.status_code==200
    assert mock.await_args.args[:2]==('compras','/api/compras/recepciones/12/detalle')


def test_preflight_sede_solo_admin(entorno):
    cli,mock=entorno
    entrar(cli,'vendedor_norte')
    assert cli.get('/api/administracion/sedes/5/preflight').status_code==403


def test_preflight_sede_preliminar_no_activa(entorno):
    cli,mock=entorno
    entrar(cli,'admin')
    mock.side_effect=[
        [{'id_sede':5,'estado':'inactiva','nombre':'Nueva sede'}],
        [{'id_almacen':20,'id_sede':5,'estado':'inactivo'}]
    ]
    r=cli.get('/api/administracion/sedes/5/preflight')
    assert r.status_code==200,r.text
    assert r.json()['operativa'] is False
    assert [c['estado'] for c in r.json()['controles']]==['preparado','preparado','pendiente','pendiente','pendiente']


def test_vista_previa_remota_protegida(entorno,monkeypatch):
    from base64 import b64encode
    cli,_=entorno
    monkeypatch.setenv('ENTORNO','publico')
    monkeypatch.setenv('PORTAL_PREVIEW_PASSWORD','UnPasswordPruebas!_solo_para_test_24')
    assert cli.get('/salud').status_code==200
    assert cli.get('/api/configuracion-publica').status_code==401
    auth=b64encode(b'preview:UnPasswordPruebas!_solo_para_test_24').decode('ascii')
    assert cli.get('/api/configuracion-publica',headers={'Authorization':'Basic '+auth}).status_code==200
    monkeypatch.delenv('PORTAL_PREVIEW_PASSWORD')
    assert cli.get('/api/configuracion-publica').status_code==503


def test_ruta_general_protegida_ante_vendedor(entorno):
    cli,_=entorno
    entrar(cli,'vendedor_norte')
    payload=cli.get('/api/recorrido').json()
    assert [r['id'] for r in payload['rutas']]==['vendedor']
    assert payload['pasos']==[]


def test_ruta_general_protegida_ante_auditor(entorno):
    cli,_=entorno
    entrar(cli,'auditor')
    payload=cli.get('/api/recorrido').json()
    assert [r['id'] for r in payload['rutas']]==['auditor']
    assert payload['pasos']==[]


def test_login_unico_sin_ventana_preview(entorno,monkeypatch):
    cli,_=entorno
    monkeypatch.setenv('ENTORNO','publico')
    monkeypatch.setenv('PORTAL_ACCESO_DIRECTO','1')
    monkeypatch.setenv('PORTAL_PREVIEW_PASSWORD','password_de_prueba_123456789')
    r=cli.get('/api/configuracion-publica')
    assert r.status_code==200
    assert 'WWW-Authenticate' not in r.headers
    assert cli.get('/api/sesion/actual').status_code==401


def test_bloquear_acceso_directo_con_claves_demo(monkeypatch):
    from app import main as mod
    monkeypatch.setenv('ENTORNO','publico')
    monkeypatch.setenv('PORTAL_ACCESO_DIRECTO','1')
    class Cursor:
        def __enter__(self):return self
        def __exit__(self,*a):pass
        def execute(self,sql):pass
        def fetchall(self):return [{'nombre_usuario':'admin','password_hash':HASH}]
    class Conn:
        def __enter__(self):return self
        def __exit__(self,*a):pass
        def cursor(self):return Cursor()
    monkeypatch.setattr(mod,'conectar_identidad',lambda:Conn())
    with pytest.raises(RuntimeError,match='clave demostrativa'):
        mod.comprobar_usuarios_publicos()


def test_no_crear_cuentas_publicas_con_clave_demo(monkeypatch):
    from app.usuarios import CuentaNueva,registrar_cuenta
    from fastapi import HTTPException
    monkeypatch.setenv('ENTORNO','publico')
    u=USUARIOS['admin']
    datos=CuentaNueva(nombre_usuario='nuevo',clave='Demo2026!',rol='vendedor',id_sede=1,
                       nombre_completo='Cuenta Prueba',num_documento='002001',cargo='Vendedor')
    with pytest.raises(HTTPException) as e:registrar_cuenta(u,datos)
    assert e.value.status_code==422


def test_administrador_lector_menu_total_pero_sin_escritura(entorno):
    cli,_=entorno
    entrar(cli,'gerente1')
    perfil=cli.get('/api/sesion/actual').json()
    assert perfil['rol']=='administrador_lector'
    assert perfil['es_admin_global'] is True
    assert perfil['solo_lectura'] is True
    assert len(perfil['menu'])==6
    assert all(not item['registros'] for item in perfil['menu'])
    assert cli.get('/api/datos/identidad/usuarios').status_code==200
    assert cli.get('/api/datos/reportes/vista_reporte_corporativo').status_code==200


def test_administrador_lector_rechaza_post_en_todos_los_modulos(entorno):
    cli,mock=entorno
    token=entrar(cli,'gerente1')
    mock.reset_mock()
    for servicio,recurso in [('catalogo','productos'),('identidad','empleados'),
                              ('identidad','auditoria'),('compras','ordenes'),
                              ('inventarios','existencias'),('ventas','pedidos')]:
        r=cli.post(f'/api/operaciones/{servicio}/{recurso}',
                   json={},headers={'X-CSRF-Token':token})
        assert r.status_code==403,(servicio,recurso,r.text)
    assert mock.await_count==0


def test_administrador_lector_ve_usuarios_pero_no_puede_modificarlos(entorno,monkeypatch):
    cli,_=entorno
    token=entrar(cli,'gerente1')
    from app.usuarios import lista_cuentas
    from fastapi import HTTPException
    # La comprobacion de acceso al listado se hace antes de cualquier consulta SQL.
    assert mod.es_administrador_global(USUARIOS['gerente1']) is True
    assert mod.puede_administrar(USUARIOS['gerente1']) is False
    # Simulamos la base solo para el GET; las escrituras deben ser rechazadas por el servidor.
    monkeypatch.setattr(mod.administracion,'conectar_identidad',lambda: _ConexionListaFake())
    r=cli.get('/api/administracion/usuarios')
    assert r.status_code==200 and r.json()[0]['nombre_usuario']=='gerente1'
    for metodo,ruta,datos in [
      ('post','/api/administracion/usuarios',{'nombre_usuario':'ataque','clave':'MuySegura45678!','rol':'vendedor','id_sede':1}),
      ('patch','/api/administracion/usuarios/6/estado',{'estado':'inactivo'}),
      ('patch','/api/administracion/usuarios/6/rol',{'rol':'administrador'}),
      ('patch','/api/administracion/usuarios/6/clave',{'clave':'MuySegura45678!'})]:
      respuesta=getattr(cli,metodo)(ruta,json=datos,headers={'X-CSRF-Token':token})
      assert respuesta.status_code==403,(ruta,respuesta.text)
    r=cli.post('/api/administracion/sedes/preparar',headers={'X-CSRF-Token':token},json={
       'nombre':'Sede Nueva','ciudad':'Bogota','direccion':'Calle 5 No 10','almacen':'Bodega'
    })
    assert r.status_code==403,r.text


class _ConexionListaFake:
    def __enter__(self):return self
    def __exit__(self,*a):pass
    def cursor(self):return self
    def execute(self,*a):pass
    def fetchall(self):return [{'id_usuario':25,'id_empleado':25,'nombre_usuario':'gerente1',
                                 'rol':'administrador_lector','estado':'activo',
                                 'nombre_completo':'Gerente de consulta 1','id_sede':1,
                                 'cargo':'Administrador solo lectura','correo':None}]
