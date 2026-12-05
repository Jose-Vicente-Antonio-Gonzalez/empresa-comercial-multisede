"""Pruebas de API con conexión SIMULADA: NO acceden a Neon ni alteran datos."""
import pytest
from datetime import date
from fastapi.testclient import TestClient
from app.main import app
from app.db import get_connection

class FakeCursor:
    def __init__(self, con):self.con=con;self.sql='';self.par=None
    def __enter__(self):return self
    def __exit__(self,*args):return False
    def execute(self,query,params=None):
        self.sql=query;self.par=params;self.con.consultas.append((query,params))
    def fetchone(self):
        if 'current_database()' in self.sql:return {'base':'bd_compras'}
        if 'COUNT(*) AS ' in self.sql:return {'ordenes':60}
        if 'INSERT INTO compras.ordenes_compra' in self.sql:return {'id_orden_compra':61,'estado':'pendiente'}
        if 'FROM compras.ordenes_compra' in self.sql and 'FOR UPDATE' in self.sql:return {'fecha_orden':date(2026,1,1),'estado':'pendiente'}
        if 'INSERT INTO compras.recepciones_compra' in self.sql:return {'id_recepcion':900,'fecha_recepcion':date(2026,1,3),'estado':'confirmada'}
        if 'INSERT INTO compras.detalle_recepcion' in self.sql:return {'id_recepcion':900,'id_producto':1,'cantidad_recibida':4}
        return None
    def fetchall(self):
        if 'FROM compras.detalle_orden_compra' in self.sql:return [{'id_producto':1,'cantidad_solicitada':10}]
        return []
class FakeConn:
    def __init__(self):self.consultas=[]
    def cursor(self):return FakeCursor(self)

@pytest.fixture
def cli(monkeypatch):
    monkeypatch.setenv('API_ACCESS_KEY','CLAVE_TEST_87654321')
    con=FakeConn()
    def fake():yield con
    app.dependency_overrides[get_connection]=fake
    with TestClient(app) as c:yield c,con
    app.dependency_overrides.clear()

def test_puertos_y_panel(cli):
    cliente,_=cli
    assert cliente.get('/salud').status_code==200
    assert cliente.get('/salud/bd').json()['base']=='bd_compras'
    redireccion=cliente.get('/panel',follow_redirects=False)
    assert redireccion.status_code==307
    assert '8010' in redireccion.headers['location']
    assert cliente.get('/docs').status_code==200

def test_acceso_denegado_sin_clave(cli):
    cliente,_=cli
    assert cliente.get('/api/compras/ordenes').status_code==401

def test_consulta_autorizada(cli):
    cliente,con=cli
    resultado=cliente.get('/api/compras/ordenes',headers={'X-API-Key':'CLAVE_TEST_87654321'})
    assert resultado.status_code==200
    assert isinstance(resultado.json(),list)
    assert len(con.consultas)>0

def test_crear_orden_y_validar_servicios(cli,monkeypatch):
    from app import main
    llamadas=[]
    monkeypatch.setattr(main,'validar_referencias',lambda *args: llamadas.append(args))
    c,con=cli
    r=c.post('/api/compras/ordenes',headers={'X-API-Key':'CLAVE_TEST_87654321'},json={
       'id_proveedor':1,'id_almacen_destino':1,'id_empleado':1,'fecha_estimada':'2027-01-01',
       'detalles':[{'id_producto':1,'cantidad_solicitada':5,'costo_unitario':'15000.00'}]})
    assert r.status_code==201 and llamadas
    assert len([x for x in con.consultas if 'INSERT INTO compras.' in x[0]])==2



def test_recepcion_valida_y_orden_actualizada(cli):
    c,con=cli
    r=c.post('/api/compras/recepciones',headers={'X-API-Key':'CLAVE_TEST_87654321'},json={
       'id_orden_compra':4,'fecha_recepcion':'2026-01-03',
       'detalles':[{'id_producto':1,'cantidad_recibida':4}]})
    assert r.status_code==201,r.text
    assert r.json()['estado_orden']=='parcial'
    assert any('INSERT INTO compras.detalle_recepcion' in sql for sql,_ in con.consultas)

def test_recepcion_producto_no_pedido(cli):
    c,_=cli
    r=c.post('/api/compras/recepciones',headers={'X-API-Key':'CLAVE_TEST_87654321'},json={
       'id_orden_compra':4,'fecha_recepcion':'2026-01-03',
       'detalles':[{'id_producto':99999,'cantidad_recibida':4}]})
    assert r.status_code==422

def test_recepcion_supera_pendiente(cli):
    c,_=cli
    r=c.post('/api/compras/recepciones',headers={'X-API-Key':'CLAVE_TEST_87654321'},json={
       'id_orden_compra':4,'fecha_recepcion':'2026-01-03',
       'detalles':[{'id_producto':1,'cantidad_recibida':99}]})
    assert r.status_code==409


def test_asistente_recepcion_muestra_pendiente_orden(cli):
    c,con=cli
    r=c.get('/api/compras/ordenes/17/pendientes',headers={'X-API-Key':'CLAVE_TEST_87654321'})
    assert r.status_code==200
    assert any('cantidad_pendiente' in q and 'compras.detalle_recepcion' in q for q,_ in con.consultas)
    assert con.consultas[-1][1]==(17,)
