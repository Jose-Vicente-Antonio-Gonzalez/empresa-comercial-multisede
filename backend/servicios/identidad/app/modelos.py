"""Modelos Pydantic para empleados, usuarios y auditoría en bd_identidad."""
from typing import Literal
from pydantic import BaseModel, Field, field_validator


class EmpleadoNuevo(BaseModel):
    id_sede: int = Field(ge=1, le=4, description='ID de sede (1 a 4)')
    num_documento: str = Field(min_length=3, max_length=30, description='Número de documento único')
    nombre_completo: str = Field(min_length=3, max_length=120, description='Nombre completo del empleado')
    cargo: str = Field(min_length=2, max_length=70, description='Cargo del empleado')
    correo: str | None = Field(default=None, max_length=120, description='Correo electrónico opcional')
    estado: Literal['activo', 'inactivo'] = Field(default='activo', description='Estado inicial del empleado')

    @field_validator('num_documento', 'nombre_completo', 'cargo')
    @classmethod
    def no_vacio_tras_trim(cls, v: str) -> str:
        limpio = v.strip()
        if not limpio:
            raise ValueError('El campo no puede estar vacío.')
        return limpio

    @field_validator('correo')
    @classmethod
    def normalizar_correo(cls, v: str | None) -> str | None:
        if v is None:
            return None
        limpio = v.strip()
        return limpio if limpio else None


class EstadoEmpleadoActualizacion(BaseModel):
    estado: Literal['activo', 'inactivo'] = Field(description='Nuevo estado del empleado')


class UsuarioNuevo(BaseModel):
    id_empleado: int = Field(gt=0, description='ID de empleado existente en identidad.empleados (1 a 1)')
    nombre_usuario: str = Field(min_length=3, max_length=60, description='Nombre de usuario único')
    password_hash: str = Field(
        default='DEMO_HASH_PENDIENTE',
        min_length=4,
        max_length=255,
        description='Marcador de demostración (no es un sistema de login real)',
    )
    rol: Literal['administrador', 'administrador_lector', 'gerencia', 'inventario', 'compras', 'vendedor', 'auditor'] = Field(
        description='Rol del usuario en el sistema'
    )
    estado: Literal['activo', 'inactivo'] = Field(default='activo', description='Estado inicial del usuario')

    @field_validator('nombre_usuario', 'password_hash')
    @classmethod
    def limpiar_texto(cls, v: str) -> str:
        limpio = v.strip()
        if not limpio:
            raise ValueError('El campo no puede estar vacío.')
        return limpio


class EstadoUsuarioActualizacion(BaseModel):
    estado: Literal['activo', 'inactivo'] = Field(description='Nuevo estado del usuario')


class EventoAuditoriaNuevo(BaseModel):
    id_usuario: int = Field(gt=0, description='ID de usuario registrado en bd_identidad')
    accion: str = Field(min_length=2, max_length=60, description='Acción realizada (por ejemplo CONSULTA_DEMO)')
    objeto_consultado: str = Field(min_length=2, max_length=150, description='Tabla o módulo al que se accedió')