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
        if 'current_database()' in self.sql:return {'base':'bd_reportes'}
        if 'COUNT(*) AS ' in self.sql:return {'vistas':10}
        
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
    assert cliente.get('/salud/bd').json()['base']=='bd_reportes'
    redireccion=cliente.get('/panel',follow_redirects=False)
    assert redireccion.status_code==307
    assert '8010' in redireccion.headers['location']
    assert cliente.get('/docs').status_code==200

def test_acceso_denegado_sin_clave(cli):
    cliente,_=cli
    assert cliente.get('/api/reportes/vista/vista_reporte_corporativo').status_code==401

def test_consulta_autorizada(cli):
    cliente,con=cli
    resultado=cliente.get('/api/reportes/vista/vista_reporte_corporativo',headers={'X-API-Key':'CLAVE_TEST_87654321'})
    assert resultado.status_code==200
    assert isinstance(resultado.json(),list)
    assert len(con.consultas)>0

def test_lista_blanca_de_reportes(cli):
    c,con=cli
    headers={'X-API-Key':'CLAVE_TEST_87654321'}
    r=c.get('/api/reportes/vistas',headers=headers)
    assert r.status_code==200 and len(r.json())==10
    antes=len(con.consultas)
    r=c.get('/api/reportes/vista/tabla_que_no_existe',headers=headers)
    assert r.status_code==404
    assert len(con.consultas)==antes

