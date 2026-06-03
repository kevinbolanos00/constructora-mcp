from pydantic import BaseModel
from typing import Optional


class BuscarRequest(BaseModel):
    query: str
    top_k: int = 10
    threshold: int = 60
    categoria: Optional[str] = None


class ActividadResponse(BaseModel):
    nombre: str
    unidad: str
    categoria: str
    recurso: str
    horas: float
    valor_hora: float
    subtotal: float
    total: float
    recursos_detalle: list[dict]


class ResultadoBusquedaResponse(BaseModel):
    actividad: ActividadResponse
    score: float
    coincidencia: str


class CotizarRequest(BaseModel):
    query: str
    dimensiones: Optional[dict] = None


class ItemCotizacionResponse(BaseModel):
    actividad: str
    unidad: str
    cantidad: float
    valor_unitario: float
    subtotal: float


class CotizacionResponse(BaseModel):
    items: list[ItemCotizacionResponse]
    total: float
    descripcion: str
    interpretacion: dict = {}


class CategoriasResponse(BaseModel):
    categorias: list[str]


class InterpretarRequest(BaseModel):
    query: str
