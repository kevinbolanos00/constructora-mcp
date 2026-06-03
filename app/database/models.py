from dataclasses import dataclass, field
from typing import Optional


@dataclass
class Actividad:
    nombre: str
    unidad: str
    categoria: str
    recurso: str = ""
    horas: float = 0.0
    valor_hora: float = 0.0
    subtotal: float = 0.0
    total: float = 0.0
    recursos_detalle: list[dict] = field(default_factory=list)


@dataclass
class RecursoSalario:
    nombre: str
    incremento_smlv: float = 0.0
    salario_base: float = 0.0
    salario_prestaciones: float = 0.0
    valor_hora: float = 0.0


@dataclass
class CategoriaInfo:
    nombre_sheet: str
    nombre_legible: str
    actividades: list[Actividad] = field(default_factory=list)


@dataclass
class ResultadoBusqueda:
    actividad: Actividad
    score: float
    coincidencia: str = ""


@dataclass
class ItemCotizacion:
    actividad: str
    unidad: str
    cantidad: float
    valor_unitario: float
    subtotal: float


@dataclass
class Cotizacion:
    items: list[ItemCotizacion] = field(default_factory=list)
    total: float = 0.0
    descripcion: str = ""
