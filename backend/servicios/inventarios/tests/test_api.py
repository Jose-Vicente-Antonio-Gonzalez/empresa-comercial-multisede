"""Pruebas de API con conexión SIMULADA: NO acceden a Neon ni alteran datos."""
import pytest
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
        if 'current_database()' in self.sql:return {'base':'bd_inventarios'}
        if 'COUNT(*) AS ' in self.sql:return {'registros':309}
        if 'RETURNING id_sede' in self.sql:return {'id_sede':1,'id_almacen':1,'id_producto':81,'existencia_actual':4,'stock_minimo':2}
        return None
    def fetchall(self):return []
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
    assert cliente.get('/salud/bd').json()['base']=='bd_inventarios'
    redireccion=cliente.get('/panel',follow_redirects=False)
    assert redireccion.status_code==307
    assert '8010' in redireccion.headers['location']
    assert cliente.get('/docs').status_code==200

def test_acceso_denegado_sin_clave(cli):
    cliente,_=cli
    assert cliente.get('/api/inventarios/existencias').status_code==401

def test_consulta_autorizada(cli):
    cliente,con=cli
    resultado=cliente.get('/api/inventarios/existencias',headers={'X-API-Key':'CLAVE_TEST_87654321'})
    assert resultado.status_code==200
    assert isinstance(resultado.json(),list)
    assert len(con.consultas)>0

def test_fragmentos_y_existencia(cli,monkeypatch):
    from app import main
    llamadas=[]
    monkeypatch.setattr(main,'validar_referencias',lambda *args: llamadas.append(args))
    c,con=cli
    r=c.post('/api/inventarios/existencias',headers={'X-API-Key':'CLAVE_TEST_87654321'},json={
       'id_sede':1,'id_almacen':1,'id_producto':81,'existencia_actual':4,'stock_minimo':2})
    assert r.status_code==200 and llamadas==[(1,81)]
    assert 'ON CONFLICT' in con.consultas[-1][0]
    a=c.get('/api/inventarios/fragmentos',headers={'X-API-Key':'CLAVE_TEST_87654321'})
    assert a.status_code==200
    assert 'tableoid' in con.consultas[-1][0]

