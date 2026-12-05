"""Modelos de entrada/salida para Catálogo y Terceros. FastAPI valida los datos antes de ejecutar SQL."""
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, Field, field_validator, model_validator


def _limpiar_texto(valor: str | None) -> str | None:
    if valor is None:
        return None
    limpio = valor.strip()
    if not limpio:
        raise ValueError('Este campo no puede estar vacio o contener solo espacios.')
    return limpio


def _limpiar_texto_opcional(valor: str | None) -> str | None:
    if valor is None:
        return None
    limpio = valor.strip()
    return limpio if limpio else None


# --- Sedes ---
class SedeNueva(BaseModel):
    nombre: str = Field(min_length=2, max_length=80)
    ciudad: str = Field(min_length=2, max_length=70)
    direccion: str = Field(min_length=3, max_length=150)
    tipo_sede: Literal['venta', 'distribucion'] = 'venta'
    estado: Literal['activa', 'inactiva'] = 'activa'

    @field_validator('nombre', 'ciudad', 'direccion')
    @classmethod
    def validar_no_vacio(cls, v: str) -> str:
        return _limpiar_texto(v) or ''


class SedeActualizar(BaseModel):
    nombre: str | None = Field(default=None, min_length=2, max_length=80)
    ciudad: str | None = Field(default=None, min_length=2, max_length=70)
    direccion: str | None = Field(default=None, min_length=3, max_length=150)
    tipo_sede: Literal['venta', 'distribucion'] | None = None
    estado: Literal['activa', 'inactiva'] | None = None

    @field_validator('nombre', 'ciudad', 'direccion')
    @classmethod
    def validar_opcional(cls, v: str | None) -> str | None:
        return _limpiar_texto(v)


# --- Almacenes ---
class AlmacenNuevo(BaseModel):
    id_sede: int = Field(gt=0)
    nombre: str = Field(min_length=2, max_length=80)
    tipo_almacen: Literal['venta', 'bodega', 'distribucion'] = 'venta'
    estado: Literal['activo', 'inactivo'] = 'activo'

    @field_validator('nombre')
    @classmethod
    def validar_nombre(cls, v: str) -> str:
        return _limpiar_texto(v) or ''


class AlmacenActualizar(BaseModel):
    id_sede: int | None = Field(default=None, gt=0)
    nombre: str | None = Field(default=None, min_length=2, max_length=80)
    tipo_almacen: Literal['venta', 'bodega', 'distribucion'] | None = None
    estado: Literal['activo', 'inactivo'] | None = None

    @field_validator('nombre')
    @classmethod
    def validar_nombre_opt(cls, v: str | None) -> str | None:
        return _limpiar_texto(v)


# --- Categorías ---
class CategoriaNueva(BaseModel):
    nombre: str = Field(min_length=2, max_length=80)
    descripcion: str | None = Field(default=None)
    estado: Literal['activa', 'inactiva'] = 'activa'

    @field_validator('nombre')
    @classmethod
    def validar_nombre(cls, v: str) -> str:
        return _limpiar_texto(v) or ''

    @field_validator('descripcion')
    @classmethod
    def validar_desc(cls, v: str | None) -> str | None:
        return _limpiar_texto_opcional(v)


class CategoriaActualizar(BaseModel):
    nombre: str | None = Field(default=None, min_length=2, max_length=80)
    descripcion: str | None = Field(default=None)
    estado: Literal['activa', 'inactiva'] | None = None

    @field_validator('nombre')
    @classmethod
    def validar_nombre_opt(cls, v: str | None) -> str | None:
        return _limpiar_texto(v)

    @field_validator('descripcion')
    @classmethod
    def validar_desc_opt(cls, v: str | None) -> str | None:
        return _limpiar_texto_opcional(v)


# --- Proveedores ---
class ProveedorNuevo(BaseModel):
    identificacion: str = Field(min_length=2, max_length=25)
    razon_social: str = Field(min_length=2, max_length=120)
    ciudad: str | None = Field(default='Bogota', max_length=80)
    correo: str | None = Field(default=None, max_length=120)
    telefono: str | None = Field(default=None, max_length=30)
    estado: Literal['activo', 'inactivo'] = 'activo'

    @field_validator('identificacion', 'razon_social')
    @classmethod
    def validar_req(cls, v: str) -> str:
        return _limpiar_texto(v) or ''

    @field_validator('ciudad', 'correo', 'telefono')
    @classmethod
    def validar_opt(cls, v: str | None) -> str | None:
        return _limpiar_texto_opcional(v)


class ProveedorActualizar(BaseModel):
    identificacion: str | None = Field(default=None, min_length=2, max_length=25)
    razon_social: str | None = Field(default=None, min_length=2, max_length=120)
    ciudad: str | None = Field(default=None, max_length=80)
    correo: str | None = Field(default=None, max_length=120)
    telefono: str | None = Field(default=None, max_length=30)
    estado: Literal['activo', 'inactivo'] | None = None

    @field_validator('identificacion', 'razon_social')
    @classmethod
    def validar_no_vacio_opt(cls, v: str | None) -> str | None:
        return _limpiar_texto(v)

    @field_validator('ciudad', 'correo', 'telefono')
    @classmethod
    def validar_opt(cls, v: str | None) -> str | None:
        return _limpiar_texto_opcional(v)


# --- Productos y asociación producto_proveedor ---
class ProveedorProductoAsociacion(BaseModel):
    id_proveedor: int = Field(gt=0)
    costo_referencia: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    plazo_entrega_dias: int = Field(ge=0)


class ProductoNuevo(BaseModel):
    sku: str = Field(min_length=2, max_length=30, description='Código único del producto (SKU)')
    nombre: str = Field(min_length=2, max_length=120, description='Nombre comercial del producto')
    id_categoria: int = Field(gt=0, description='Categoría existente en el catálogo')
    unidad_medida: str = Field(default='unidad', min_length=1, max_length=20)
    precio_lista: Decimal = Field(ge=0, max_digits=12, decimal_places=2)
    estado: Literal['activo', 'inactivo'] = 'activo'
    id_proveedor: int | None = Field(default=None, gt=0, description='Proveedor inicial opcional')
    costo_referencia: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    plazo_entrega_dias: int | None = Field(default=None, ge=0)

    @field_validator('sku', 'nombre', 'unidad_medida')
    @classmethod
    def quitar_espacios(cls, valor: str) -> str:
        return _limpiar_texto(valor) or ''

    @model_validator(mode='after')
    def validar_proveedor_asociado(self):
        if self.id_proveedor is not None:
            if self.costo_referencia is None:
                self.costo_referencia = (self.precio_lista * Decimal('0.65')).quantize(Decimal('0.01'))
            if self.plazo_entrega_dias is None:
                self.plazo_entrega_dias = 5
        return self


class ProductoActualizar(BaseModel):
    sku: str | None = Field(default=None, min_length=2, max_length=30)
    nombre: str | None = Field(default=None, min_length=2, max_length=120)
    id_categoria: int | None = Field(default=None, gt=0)
    unidad_medida: str | None = Field(default=None, min_length=1, max_length=20)
    precio_lista: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    estado: Literal['activo', 'inactivo'] | None = None
    id_proveedor: int | None = Field(default=None, gt=0)
    costo_referencia: Decimal | None = Field(default=None, ge=0, max_digits=12, decimal_places=2)
    plazo_entrega_dias: int | None = Field(default=None, ge=0)

    @field_validator('sku', 'nombre', 'unidad_medida')
    @classmethod
    def quitar_espacios_opt(cls, valor: str | None) -> str | None:
        return _limpiar_texto(valor)


class Producto(BaseModel):
    id_producto: int
    sku: str
    nombre: str
    id_categoria: int
    categoria: str
    unidad_medida: str
    precio_lista: Decimal
    estado: str


# --- Clientes ---
class ClienteNuevo(BaseModel):
    tipo_documento: str = Field(min_length=1, max_length=10)
    num_documento: str = Field(min_length=2, max_length=30)
    nombre_completo: str = Field(min_length=2, max_length=120)
    correo: str | None = Field(default=None, max_length=120)
    telefono: str | None = Field(default=None, max_length=30)
    estado: Literal['activo', 'inactivo'] = 'activo'

    @field_validator('tipo_documento', 'num_documento', 'nombre_completo')
    @classmethod
    def validar_req(cls, v: str) -> str:
        return _limpiar_texto(v) or ''

    @field_validator('correo', 'telefono')
    @classmethod
    def validar_opt(cls, v: str | None) -> str | None:
        return _limpiar_texto_opcional(v)


class ClienteActualizar(BaseModel):
    tipo_documento: str | None = Field(default=None, min_length=1, max_length=10)
    num_documento: str | None = Field(default=None, min_length=2, max_length=30)
    nombre_completo: str | None = Field(default=None, min_length=2, max_length=120)
    correo: str | None = Field(default=None, max_length=120)
    telefono: str | None = Field(default=None, max_length=30)
    estado: Literal['activo', 'inactivo'] | None = None

    @field_validator('tipo_documento', 'num_documento', 'nombre_completo')
    @classmethod
    def validar_req_opt(cls, v: str | None) -> str | None:
        return _limpiar_texto(v)

    @field_validator('correo', 'telefono')
    @classmethod
    def validar_opt(cls, v: str | None) -> str | None:
        return _limpiar_texto_opcional(v)
