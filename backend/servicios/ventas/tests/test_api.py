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
        if 'current_database()' in self.sql:return {'base':'bd_ventas'}
        if 'COUNT(*) AS ' in self.sql:return {'pedidos':300}
        if 'SELECT estado FROM ventas.pedidos_venta' in self.sql:return {'estado':'completado'}
        if 'INSERT INTO ventas.devoluciones' in self.sql:return {'id_devolucion':501}
        if 'AS total' in self.sql:return {'total':'20000.00'}
        if 'AS pagado' in self.sql:return {'pagado':'1000.00'}
        if 'INSERT INTO ventas.pagos' in self.sql:return {'id_pago':999,'id_sede':1,'id_pedido':1,'valor':'2000.00','estado':'confirmado'}
        return None
    def fetchall(self):
        if 'SELECT id_producto,cantidad FROM ventas.detalle_pedido' in self.sql:return [{'id_producto':1,'cantidad':3}]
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
    assert cliente.get('/salud/bd').json()['base']=='bd_ventas'
    redireccion=cliente.get('/panel',follow_redirects=False)
    assert redireccion.status_code==307
    assert '8010' in redireccion.headers['location']
    assert cliente.get('/docs').status_code==200

def test_acceso_denegado_sin_clave(cli):
    cliente,_=cli
    assert cliente.get('/api/ventas/pedidos').status_code==401

def test_consulta_autorizada(cli):
    cliente,con=cli
    resultado=cliente.get('/api/ventas/pedidos',headers={'X-API-Key':'CLAVE_TEST_87654321'})
    assert resultado.status_code==200
    assert isinstance(resultado.json(),list)
    assert len(con.consultas)>0

def test_pagar_pedido_y_no_exceder_saldo(cli):
    c,con=cli
    data={'id_sede':1,'id_pedido':1,'valor':'2000.00','medio_pago':'transferencia','estado':'confirmado'}
    r=c.post('/api/ventas/pagos',headers={'X-API-Key':'CLAVE_TEST_87654321'},json=data)
    assert r.status_code==201
    assert any('FOR UPDATE' in sql for sql,par in con.consultas)
    data['valor']='25000'
    fallo=c.post('/api/ventas/pagos',headers={'X-API-Key':'CLAVE_TEST_87654321'},json=data)
    assert fallo.status_code==409



def test_devolucion_de_producto_vendido(cli):
    c,con=cli
    r=c.post('/api/ventas/devoluciones',headers={'X-API-Key':'CLAVE_TEST_87654321'},json={
      'id_sede':1,'id_pedido':5,'motivo':'Producto en mal estado',
      'detalles':[{'id_producto':1,'cantidad':2,'condicion_producto':'defectuoso'}]})
    assert r.status_code==201,r.text
    assert r.json()['id_devolucion']==501
    assert any('INSERT INTO ventas.detalle_devolucion' in sql for sql,_ in con.consultas)

def test_devolucion_invalida_producto_no_vendido(cli):
    c,_=cli
    r=c.post('/api/ventas/devoluciones',headers={'X-API-Key':'CLAVE_TEST_87654321'},json={
      'id_sede':1,'id_pedido':5,'motivo':'Producto no vendido',
      'detalles':[{'id_producto':99999,'cantidad':1}]})
    assert r.status_code==422

def test_devolucion_invalida_cantidad(cli):
    c,_=cli
    r=c.post('/api/ventas/devoluciones',headers={'X-API-Key':'CLAVE_TEST_87654321'},json={
      'id_sede':1,'id_pedido':5,'motivo':'Cantidad no disponible',
      'detalles':[{'id_producto':1,'cantidad':5}]})
    assert r.status_code==409


def test_asistente_ventas_usa_vistas_del_vendedor(cli):
    c,con=cli
    r=c.get('/api/ventas/pedidos-con-saldo?vendedor_sede=2',headers={'X-API-Key':'CLAVE_TEST_87654321'})
    assert r.status_code==200
    sql=con.consultas[-1][0]
    assert 'ventas.vendedor_pedidos_sede_2' in sql
    assert 'ventas.vendedor_detalles_sede_2' in sql
    assert 'ventas.vendedor_pagos_sede_2' in sql
    assert 'GROUP BY id_sede, id_pedido' in sql
    # Se añade la sede al parámetro: no se permite que el frontend elija otra.
    assert con.consultas[-1][1][:2]==(2,2)
    assert c.get('/api/ventas/pedidos-con-saldo?vendedor_sede=1&id_sede=2',headers={'X-API-Key':'CLAVE_TEST_87654321'}).status_code==403


def test_asistente_ventas_sin_sede_usa_tablas_globales(cli):
    c,con=cli
    r=c.get('/api/ventas/pedidos-con-saldo',headers={'X-API-Key':'CLAVE_TEST_87654321'})
    assert r.status_code==200
    assert 'FROM ventas.pedidos_venta p' in con.consultas[-1][0]
