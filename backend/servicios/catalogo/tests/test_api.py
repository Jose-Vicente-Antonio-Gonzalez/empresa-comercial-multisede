"""Tests de la capa HTTP, con BD simulada: NUNCA conectan con Neon."""
from decimal import Decimal

import pytest
from fastapi.testclient import TestClient

from app.db import get_connection
from app.main import app


PRODUCTO = {
    'id_producto': 1,
    'sku': 'SKU-0001',
    'nombre': 'Producto de prueba 001',
    'id_categoria': 1,
    'categoria': 'Tecnologia',
    'unidad_medida': 'unidad',
    'precio_lista': Decimal('31700.00'),
    'estado': 'activo',
}


class CursorFalso:
    """Imita solo lo necesario de psycopg.cursor para las consultas del tutorial."""

    def __init__(self, conexion):
        self.conexion = conexion
        self.sql = ''
        self.parametros = None

    def __enter__(self):
        return self

    def __exit__(self, tipo, valor, traceback):
        return False

    def execute(self, sql, parametros=None):
        self.sql = sql
        self.parametros = parametros
        self.conexion.consultas.append((sql, parametros))

    def fetchall(self):
        if 'FROM catalogo.productos AS p' in self.sql:
            return [PRODUCTO]
        if 'FROM catalogo.categorias' in self.sql:
            return [{'id_categoria': 1, 'nombre': 'Tecnologia', 'descripcion': 'Equipos', 'estado': 'activa'}]
        if 'FROM catalogo.sedes' in self.sql:
            return [{'id_sede': 1, 'nombre': 'Sede Norte', 'ciudad': 'Bogota', 'tipo_sede': 'venta', 'estado': 'activa'}]
        if 'FROM catalogo.proveedores' in self.sql:
            return [{'id_proveedor': 1, 'identificacion': 'NIT-001', 'razon_social': 'Proveedor 1', 'ciudad': 'Bogota', 'estado': 'activo'}]
        return []

    def fetchone(self):
        if 'current_database()' in self.sql:
            return {'base': 'bd_catalogo'}
        if 'COUNT(*) AS productos' in self.sql:
            return {'productos': 80}
        if 'INSERT INTO catalogo.productos' in self.sql:
            return {'id_producto': 81, 'sku': 'SKU-PRUEBA-081', 'nombre': 'Producto nuevo', 'id_categoria': 1, 'estado': 'activo'}
        if 'WHERE p.id_producto = %s' in self.sql:
            return PRODUCTO if self.parametros == (1,) else None
        return None


class ConexionFalsa:
    def __init__(self):
        self.consultas = []

    def cursor(self):
        return CursorFalso(self)


@pytest.fixture()
def cliente(monkeypatch):
    monkeypatch.setenv('API_ACCESS_KEY', 'CLAVE_SOLO_PARA_TESTS_123456789')
    conexion = ConexionFalsa()

    def dependencia_falsa():
        yield conexion

    app.dependency_overrides[get_connection] = dependencia_falsa
    with TestClient(app) as test_client:
        yield test_client, conexion
    app.dependency_overrides.clear()


def test_servidor_y_documentacion(cliente):
    client, _ = cliente
    assert client.get('/salud').json() == {'estado': 'ok', 'servicio': 'catalogo'}
    assert client.get('/docs').status_code == 200


def test_conexion_bd_simulada(cliente):
    client, _ = cliente
    assert client.get('/salud/bd').json() == {'conexion': 'ok', 'base': 'bd_catalogo', 'productos': 80}


def test_sin_clave_no_puede_consultar_catalogo(cliente):
    client, _ = cliente
    assert client.get('/api/catalogo/productos').status_code == 401


def test_productos_con_clave(cliente):
    client, conexion = cliente
    response = client.get('/api/catalogo/productos?limite=5&busqueda=prueba',
                          headers={'X-API-Key': 'CLAVE_SOLO_PARA_TESTS_123456789'})
    assert response.status_code == 200
    assert len(response.json()) == 1
    assert response.json()[0]['sku'] == 'SKU-0001'
    sql, parametros = conexion.consultas[-1]
    assert '%s' in sql and '%prueba%' in parametros
    assert parametros[-2:] == (5, 0)
    assert 'prueba' not in sql  # SQL no debe incorporar entrada del usuario


def test_producto_inexistente(cliente):
    client, _ = cliente
    response = client.get('/api/catalogo/productos/9999',
                          headers={'X-API-Key': 'CLAVE_SOLO_PARA_TESTS_123456789'})
    assert response.status_code == 404


def test_listar_categorias(cliente):
    client, _ = cliente
    response = client.get('/api/catalogo/categorias',
                          headers={'X-API-Key': 'CLAVE_SOLO_PARA_TESTS_123456789'})
    assert response.status_code == 200
    assert response.json()[0]['nombre'] == 'Tecnologia'


def test_registrar_producto_simulado(cliente):
    client, conexion = cliente
    response = client.post('/api/catalogo/productos',
                           headers={'X-API-Key': 'CLAVE_SOLO_PARA_TESTS_123456789'},
                           json={'sku': 'SKU-PRUEBA-081', 'nombre': 'Producto nuevo',
                                 'id_categoria': 1, 'precio_lista': '24900.00'})
    assert response.status_code == 201
    assert response.json()['producto']['id_producto'] == 81
    sql, parametros = conexion.consultas[-1]
    assert 'INSERT INTO catalogo.productos' in sql
    assert parametros[0] == 'SKU-PRUEBA-081'


def test_producto_invalido_se_rechaza_antes_del_sql(cliente):
    client, conexion = cliente
    response = client.post('/api/catalogo/productos',
                           headers={'X-API-Key': 'CLAVE_SOLO_PARA_TESTS_123456789'},
                           json={'sku': 'XX', 'nombre': 'Producto nuevo',
                                 'id_categoria': 1, 'precio_lista': '-20'})
    assert response.status_code == 422
    assert conexion.consultas == []


def test_redireccion_al_portal_central(cliente):
    cliente,_=cliente
    respuesta=cliente.get('/panel',follow_redirects=False)
    assert respuesta.status_code==307
    assert respuesta.headers['location'].endswith(':8010')


def test_documentacion_tecnica_descrita_en_espanol(cliente):
    client, _ = cliente
    especificacion = client.get('/openapi.json').json()
    assert 'Catálogo y Terceros' in especificacion['info']['title']
    assert especificacion['paths']['/api/catalogo/productos']['get']['summary'].startswith('Buscar productos')
    assert especificacion['paths']['/api/catalogo/productos']['post']['summary'].startswith('Registrar')
    assert '/panel' not in especificacion['paths']  # ruta visual fuera de Swagger; portal central React
