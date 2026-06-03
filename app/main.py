import uvicorn
import logging
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import router
from app.database.excel_reader import ExcelReader

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)

app = FastAPI(
    title="OpenClaw Cotizador Construcción",
    description="API de herramientas para cotizaciones de construcción en Colombia",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router, prefix="/api/v1")


@app.on_event("startup")
async def startup():
    logger.info("Cargando datos del Excel...")
    try:
        reader = ExcelReader()
        reader.cargar()
        n_acts = len(reader.get_actividades())
        n_sals = len(reader.get_salarios())
        logger.info(f"Datos cargados: {n_acts} actividades, {n_sals} recursos salariales")
    except Exception as e:
        logger.error(f"Error cargando datos: {e}")
        raise


if __name__ == "__main__":
    import sys
    if "--mcp" in sys.argv:
        from app.mcp_server import main as mcp_main
        import asyncio
        asyncio.run(mcp_main())
    else:
        uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
