"""Modelos para existencias y transferencias (cabecera + detalle) en bd_inventarios."""
from datetime import date
from typing import Literal
from pydantic import BaseModel, Field, model_validator


class ExistenciaNueva(BaseModel):
    id_sede: int = Field(ge=1, le=4, description='Sede/partición (1 a 4)')
    id_almacen: int = Field(gt=0, description='Almacén de esa sede; ID de catálogo')
    id_producto: int = Field(gt=0, description='Producto existente en Catálogo (otra base)')
    existencia_actual: int = Field(ge=0, le=1000000, description='Existencia final registrada')
    stock_minimo: int = Field(ge=0, le=1000000, description='Umbral de alerta')


class LineaTransferenciaNueva(BaseModel):
    id_producto: int = Field(gt=0, description='ID del producto del servicio de Catálogo')
    cantidad_enviada: int = Field(gt=0, le=100000, description='Unidades enviadas')


class LineaRecepcionTransferencia(BaseModel):
    id_producto: int = Field(gt=0, description='ID del producto en el detalle de la transferencia')
    cantidad_recibida: int = Field(ge=0, le=100000, description='Unidades recibidas para este producto')


class TransferenciaNueva(BaseModel):
    id_sede_origen: int = Field(ge=1, le=4, description='Sede origen (1 a 4)')
    id_almacen_origen: int = Field(gt=0, description='Almacén origen')
    id_sede_destino: int = Field(ge=1, le=4, description='Sede destino (1 a 4)')
    id_almacen_destino: int = Field(gt=0, description='Almacén destino')
    fecha_solicitud: date = Field(default_factory=date.today)
    fecha_despacho: date | None = Field(default=None)
    estado: Literal['solicitada', 'despachada', 'cancelada'] = 'solicitada'
    detalles: list[LineaTransferenciaNueva] = Field(min_length=1, max_length=50)

    @model_validator(mode='after')
    def validar_transferencia(self):
        if self.id_almacen_origen == self.id_almacen_destino and self.id_sede_origen == self.id_sede_destino:
            raise ValueError('El almacén de origen y el almacén de destino no pueden ser el mismo.')
        if self.fecha_despacho is not None and self.fecha_despacho < self.fecha_solicitud:
            raise ValueError('La fecha de despacho no puede ser anterior a la fecha de solicitud.')
        if self.estado == 'despachada' and self.fecha_despacho is None:
            raise ValueError('Si el estado es despachada, debes indicar fecha_despacho.')
        if self.estado == 'cancelada':
            self.fecha_despacho = None
        ids = [x.id_producto for x in self.detalles]
        if len(set(ids)) != len(ids):
            raise ValueError('Un producto no puede aparecer dos veces en una misma transferencia.')
        return self


class TransferenciaActualizacion(BaseModel):
    estado: Literal['solicitada', 'despachada', 'recibida', 'cancelada']
    fecha_despacho: date | None = Field(default=None)
    fecha_recepcion: date | None = Field(default=None)
    id_sede_origen: int | None = Field(default=None, ge=1, le=4, description='Sede origen (1 a 4) para ajustar stock al recibir')
    id_sede_destino: int | None = Field(default=None, ge=1, le=4, description='Sede destino (1 a 4) para ajustar stock al recibir')
    ajustar_existencias: bool = Field(default=True, description='Descuenta origen y suma destino al marcar como recibida')
    detalles_recepcion: list[LineaRecepcionTransferencia] | None = Field(
        default=None,
        description='Cantidad recibida por producto al pasar a recibida; si se omite, se usa cantidad_enviada',
    )