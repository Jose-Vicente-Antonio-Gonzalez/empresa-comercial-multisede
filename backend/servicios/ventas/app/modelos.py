"""Modelos Pydantic para Ventas, Pedidos, Pagos y Devoluciones."""
from decimal import Decimal
from typing import Literal
from pydantic import BaseModel, Field, model_validator


class LineaPedidoNueva(BaseModel):
    id_producto: int = Field(gt=0, description='ID del producto del catálogo')
    cantidad: int = Field(gt=0, le=100000, description='Unidades solicitadas')
    precio_unitario: Decimal = Field(ge=0, max_digits=12, decimal_places=2, description='Precio unitario del producto')


class PedidoNuevo(BaseModel):
    id_sede: int = Field(ge=1, le=4, description='Sede del pedido (1..4)')
    id_almacen: int = Field(gt=0, description='Almacén que despacha el pedido')
    id_cliente: int = Field(gt=0, description='Cliente asociado al pedido')
    id_empleado: int = Field(gt=0, description='Empleado vendedor que registra el pedido')
    estado: Literal['pendiente', 'confirmado', 'completado', 'cancelado'] = 'pendiente'
    detalles: list[LineaPedidoNueva] = Field(min_length=1, max_length=100, description='Renglones del pedido')
    vendedor_sede: int | None = Field(default=None, ge=1, le=4, description='Sede (1..4) si actúa como vendedor de sede; None para acceso global')

    @model_validator(mode='after')
    def validar_unicidad_productos(self):
        ids = [d.id_producto for d in self.detalles]
        if len(ids) != len(set(ids)):
            raise ValueError('No puedes repetir el mismo producto dentro de un mismo pedido.')
        return self


class PagoNuevo(BaseModel):
    id_sede: int = Field(ge=1, le=4, description='Sede del pedido')
    id_pedido: int = Field(gt=0, description='Pedido existente de esa sede')
    valor: Decimal = Field(gt=0, max_digits=12, decimal_places=2)
    medio_pago: Literal['efectivo', 'tarjeta', 'transferencia', 'pse'] = 'transferencia'
    estado: Literal['confirmado', 'pendiente'] = 'confirmado'
    vendedor_sede: int | None = Field(default=None, ge=1, le=4, description='Sede (1..4) si actúa como vendedor de sede')


class LineaDevolucionNueva(BaseModel):
    id_producto: int = Field(gt=0)
    cantidad: int = Field(gt=0, le=100000)
    condicion_producto: Literal['bueno', 'danado', 'defectuoso'] = 'bueno'


class DevolucionNueva(BaseModel):
    id_sede: int = Field(ge=1, le=4)
    id_pedido: int = Field(gt=0)
    motivo: str = Field(min_length=3, max_length=200)
    detalles: list[LineaDevolucionNueva] = Field(min_length=1, max_length=50)
    vendedor_sede: int | None = Field(default=None, ge=1, le=4, description='Sede (1..4) si actúa como vendedor de sede')

    @model_validator(mode='after')
    def validar_unicidad(self):
        ids = [f.id_producto for f in self.detalles]
        if len(ids) != len(set(ids)):
            raise ValueError('No puedes repetir el mismo producto en una devolución.')
        return self
