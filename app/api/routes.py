from fastapi import APIRouter, HTTPException
from app.api.schemas import (
    BuscarRequest, CotizarRequest, InterpretarRequest,
    ResultadoBusquedaResponse, ActividadResponse, CotizacionResponse,
    ItemCotizacionResponse, CategoriasResponse,
)
from app.database.excel_reader import ExcelReader
from app.tools.search import BuscadorInteligente
from app.tools.calculator import CalculadorCotizacion
from app.utils.text_parser import TextParser

router = APIRouter()

reader = ExcelReader()
buscador = BuscadorInteligente(reader)
calculador = CalculadorCotizacion()
parser = TextParser()


@router.get("/health")
def health():
    return {"status": "ok", "sistema": "OpenClaw Construcción Cotizador"}


@router.post("/interpretar")
def interpretar(req: InterpretarRequest):
    resultado = parser.extraer_intencion(req.query)
    return resultado


@router.post("/buscar", response_model=list[ResultadoBusquedaResponse])
def buscar(req: BuscarRequest):
    if not req.query.strip():
        raise HTTPException(status_code=400, detail="query es requerida")

    if req.categoria:
        resultados = buscador.buscar_por_categoria(req.query, req.categoria, top_k=req.top_k)
    else:
        resultados = buscador.buscar(req.query, top_k=req.top_k, threshold=req.threshold)

    return [
        ResultadoBusquedaResponse(
            actividad=ActividadResponse(
                nombre=r.actividad.nombre,
                unidad=r.actividad.unidad,
                categoria=r.actividad.categoria,
                recurso=r.actividad.recurso,
                horas=r.actividad.horas,
                valor_hora=r.actividad.valor_hora,
                subtotal=r.actividad.subtotal,
                total=r.actividad.total,
                recursos_detalle=r.actividad.recursos_detalle,
            ),
            score=r.score,
            coincidencia=r.coincidencia,
        )
        for r in resultados
    ]


@router.post("/cotizar")
def cotizar(req: CotizarRequest):
    interpretacion = parser.extraer_intencion(req.query)
    dims = req.dimensiones or interpretacion.get("dimensiones", {})

    if not dims:
        dims = calculador.extraer_dimensiones(req.query)

    query_busqueda = interpretacion.get("actividad_detectada") or req.query
    resultados = buscador.buscar(query_busqueda, top_k=3)

    if not resultados:
        raise HTTPException(status_code=404, detail="No se encontraron actividades para cotizar")

    mejor = resultados[0].actividad
    cantidad = calculador.calcular_cantidad(mejor, dims)

    if cantidad <= 0:
        cantidad = 1.0

    cotizacion = calculador.generar_cotizacion(mejor, cantidad, descripcion=req.query)

    return CotizacionResponse(
        items=[
            ItemCotizacionResponse(
                actividad=i.actividad,
                unidad=i.unidad,
                cantidad=i.cantidad,
                valor_unitario=i.valor_unitario,
                subtotal=i.subtotal,
            )
            for i in cotizacion.items
        ],
        total=cotizacion.total,
        descripcion=cotizacion.descripcion,
        interpretacion={
            "actividad_detectada": interpretacion.get("actividad_detectada"),
            "dimensiones": interpretacion.get("dimensiones", {}),
            "categoria_sugerida": buscador.detectar_categoria(req.query),
            "cantidad_calculada": cantidad,
        },
    )


@router.get("/categorias")
def listar_categorias():
    cats = reader.get_categorias()
    return CategoriasResponse(categorias=cats)


@router.get("/actividades")
def listar_actividades(categoria: str | None = None):
    if categoria:
        acts = reader.get_actividades_por_categoria(categoria)
    else:
        acts = reader.get_actividades()
    return [
        ActividadResponse(
            nombre=a.nombre,
            unidad=a.unidad,
            categoria=a.categoria,
            recurso=a.recurso,
            horas=a.horas,
            valor_hora=a.valor_hora,
            subtotal=a.subtotal,
            total=a.total,
            recursos_detalle=a.recursos_detalle,
        )
        for a in acts[:50]
    ]


@router.get("/sugerencias")
def sugerencias(query: str, top_k: int = 5):
    return {"sugerencias": buscador.get_sugerencias(query, top_k=top_k)}
