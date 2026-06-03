import sys
import json
import logging
from pathlib import Path
from mcp.server import Server
from mcp.server.stdio import stdio_server
from mcp.types import Tool, TextContent

from app.database.excel_reader import ExcelReader
from app.tools.search import BuscadorInteligente
from app.tools.calculator import CalculadorCotizacion
from app.utils.text_parser import TextParser

logging.basicConfig(level=logging.WARNING)
logger = logging.getLogger("mcp_construccion")

reader = ExcelReader()
reader.cargar()
buscador = BuscadorInteligente(reader)
calculador = CalculadorCotizacion()
parser = TextParser()

server = Server("constructora-colombia")


@server.list_tools()
async def handle_list_tools() -> list[Tool]:
    return [
        Tool(
            name="buscar_actividades",
            description="Busca actividades de construcción por similitud semántica usando búsqueda inteligente. "
                        "Útil cuando el usuario describe una actividad con palabras cotidianas. "
                        "Ej: 'poner baldosa barata' → encuentra 'Instalación de piso en baldosa', 'Enchape en cerámica', etc.",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Descripción de la actividad en lenguaje natural (ej: 'enchape cerámico para piso')",
                    },
                    "top_k": {
                        "type": "integer",
                        "description": "Cantidad de resultados a devolver (default: 10)",
                        "default": 10,
                    },
                    "categoria": {
                        "type": "string",
                        "description": "Filtrar por categoría (ej: PISOS, REVOQUES, CONCRETOS, MAMPOSTERIA, ESTUCO). "
                                        "Usar listar_categorias() para ver disponibles.",
                        "default": None,
                    },
                },
                "required": ["query"],
            },
        ),
        Tool(
            name="cotizar",
            description="Genera una cotización completa para una actividad de construcción. "
                        "Detecta automáticamente dimensiones escritas en lenguaje natural (ej: '6x8', '10m2', '50 metros cuadrados'). "
                        "Devuelve la actividad más relevante con su precio unitario y total calculado.",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Descripción completa de lo que se quiere cotizar (ej: 'Necesito cotización para poner cerámica en una habitación de 6x8')",
                    },
                },
                "required": ["query"],
            },
        ),
        Tool(
            name="interpretar",
            description="Analiza texto en lenguaje natural y extrae: intención (si es cotización), "
                        "actividad detectada, dimensiones (m2, ml, m3), y categoría sugerida. "
                        "Útil para entender qué está pidiendo el usuario antes de cotizar.",
            inputSchema={
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "Texto del usuario en lenguaje natural",
                    },
                },
                "required": ["query"],
            },
        ),
        Tool(
            name="listar_categorias",
            description="Lista todas las categorías (capítulos) de construcción disponibles en la base de datos. "
                        "Cada categoría contiene actividades relacionadas. "
                        "Útil para ayudar al usuario a navegar o filtrar búsquedas.",
            inputSchema={
                "type": "object",
                "properties": {},
            },
        ),
        Tool(
            name="obtener_detalle_actividad",
            description="Obtiene el detalle completo de una actividad específica incluyendo recursos, "
                        "horas, valores unitarios y desglose. Útil cuando se necesita el análisis de precio unitario.",
            inputSchema={
                "type": "object",
                "properties": {
                    "nombre_actividad": {
                        "type": "string",
                        "description": "Nombre exacto o parcial de la actividad a consultar",
                    },
                },
                "required": ["nombre_actividad"],
            },
        ),
    ]


@server.call_tool()
async def handle_call_tool(name: str, arguments: dict) -> list[TextContent]:
    try:
        if name == "buscar_actividades":
            return await _buscar_actividades(arguments)
        elif name == "cotizar":
            return await _cotizar(arguments)
        elif name == "interpretar":
            return await _interpretar(arguments)
        elif name == "listar_categorias":
            return await _listar_categorias()
        elif name == "obtener_detalle_actividad":
            return await _obtener_detalle(arguments)
        else:
            return [TextContent(type="text", text=f"Error: herramienta '{name}' no encontrada")]
    except Exception as e:
        logger.exception(f"Error en {name}")
        return [TextContent(type="text", text=f"Error: {str(e)}")]


async def _buscar_actividades(args: dict) -> list[TextContent]:
    query = args["query"]
    top_k = args.get("top_k", 10)
    categoria = args.get("categoria")

    if categoria:
        resultados = buscador.buscar_por_categoria(query, categoria, top_k=top_k)
    else:
        resultados = buscador.buscar(query, top_k=top_k)

    if not resultados:
        sugerencias = buscador.get_sugerencias(query, top_k=5)
        output = {
            "encontrados": 0,
            "mensaje": "No se encontraron actividades. Sugerencias de búsqueda:",
            "sugerencias": sugerencias,
        }
        return [TextContent(type="text", text=json.dumps(output, indent=2, ensure_ascii=False))]

    output = {
        "encontrados": len(resultados),
        "consulta": query,
        "resultados": [
            {
                "nombre": r.actividad.nombre,
                "unidad": r.actividad.unidad,
                "categoria": r.actividad.categoria,
                "total": round(r.actividad.total, 0) if r.actividad.total else 0,
                "subtotal": round(r.actividad.subtotal, 0) if r.actividad.subtotal else 0,
                "recurso": r.actividad.recurso,
                "horas": r.actividad.horas,
                "valor_hora": round(r.actividad.valor_hora, 0) if r.actividad.valor_hora else 0,
                "score": round(r.score, 1),
            }
            for r in resultados
        ],
    }
    return [TextContent(type="text", text=json.dumps(output, indent=2, ensure_ascii=False))]


async def _cotizar(args: dict) -> list[TextContent]:
    query = args["query"]

    interpretacion = parser.extraer_intencion(query)
    dims = interpretacion.get("dimensiones", {})
    if not dims:
        dims = calculador.extraer_dimensiones(query)

    query_busqueda = interpretacion.get("actividad_detectada") or query
    categoria = buscador.detectar_categoria(query)

    if categoria:
        resultados = buscador.buscar_por_categoria(query_busqueda, categoria, top_k=3)
    else:
        resultados = buscador.buscar(query_busqueda, top_k=3)

    if not resultados:
        return [TextContent(
            type="text",
            text=json.dumps({
                "error": "No se encontraron actividades para cotizar",
                "consulta": query,
            }, indent=2, ensure_ascii=False),
        )]

    mejor = resultados[0].actividad
    cantidad = calculador.calcular_cantidad(mejor, dims)
    if cantidad <= 0:
        cantidad = 1.0

    cotizacion = calculador.generar_cotizacion(mejor, cantidad, descripcion=query)

    output = {
        "cotizacion": {
            "actividad": mejor.nombre,
            "unidad": mejor.unidad,
            "cantidad": cantidad,
            "valor_unitario": cotizacion.items[0].valor_unitario,
            "subtotal": cotizacion.items[0].subtotal,
            "total": cotizacion.total,
        },
        "interpretacion": {
            "actividad_detectada": interpretacion.get("actividad_detectada"),
            "categoria": categoria,
            "dimensiones": dims,
        },
        "alternativas": [
            {
                "nombre": r.actividad.nombre,
                "unidad": r.actividad.unidad,
                "total": round(r.actividad.total, 0) if r.actividad.total else 0,
            }
            for r in resultados[1:4]
        ] if len(resultados) > 1 else [],
    }
    return [TextContent(type="text", text=json.dumps(output, indent=2, ensure_ascii=False))]


async def _interpretar(args: dict) -> list[TextContent]:
    query = args["query"]
    resultado = parser.extraer_intencion(query)
    dims = calculador.extraer_dimensiones(query)
    categoria = buscador.detectar_categoria(query)

    output = {
        "texto_original": query,
        "es_cotizacion": resultado["es_cotizacion"],
        "actividad_detectada": resultado["actividad_detectada"],
        "categoria_sugerida": categoria,
        "confianza": resultado["confianza"],
        "dimensiones": dims,
    }
    return [TextContent(type="text", text=json.dumps(output, indent=2, ensure_ascii=False))]


async def _listar_categorias() -> list[TextContent]:
    categorias = reader.get_categorias()
    output = {
        "total_categorias": len(categorias),
        "categorias": categorias,
    }
    return [TextContent(type="text", text=json.dumps(output, indent=2, ensure_ascii=False))]


async def _obtener_detalle(args: dict) -> list[TextContent]:
    nombre = args.get("nombre_actividad", "").lower()
    actividades = reader.get_actividades()

    for act in actividades:
        if nombre in act.nombre.lower():
            detalle = {
                "nombre": act.nombre,
                "unidad": act.unidad,
                "categoria": act.categoria,
                "recurso_principal": act.recurso,
                "horas": act.horas,
                "valor_hora": round(act.valor_hora, 0) if act.valor_hora else 0,
                "subtotal": round(act.subtotal, 0) if act.subtotal else 0,
                "total": round(act.total, 0) if act.total else 0,
                "recursos": [
                    {"recurso": r["recurso"], "horas": r["horas"]}
                    for r in act.recursos_detalle
                ] if act.recursos_detalle else [],
            }
            return [TextContent(type="text", text=json.dumps(detalle, indent=2, ensure_ascii=False))]

    return [TextContent(
        type="text",
        text=json.dumps({"error": f"No se encontró actividad con '{nombre}'"}, indent=2, ensure_ascii=False),
    )]


async def main():
    async with stdio_server() as (read_stream, write_stream):
        await server.run(read_stream, write_stream, server.create_initialization_options())


if __name__ == "__main__":
    import asyncio
    asyncio.run(main())
