import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"

EXCEL_PATH = DATA_DIR / "dataconstru.xlsx"

TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN", "")  # only used by FastAPI, not needed for MCP

SHEET_NAMES = {
    "SUBANALISIS": "SUBANALISIS",
    "PRELIMINARES": "PRELIMINARES",
    "DEMOLICIONES": "DEMOLICIONES Y RETI",
    "MOV_TIERRA": "MOV TIERRA",
    "CONCRETOS": "CONCRETOS",
    "MAMPOSTERIA": "MAMPOSTERIA",
    "REVOQUES": "REVOQUES-ENCHAPES",
    "ESTUCO": "ESTUCO Y PINTURAS",
    "PISOS": "PISOS",
    "HIDRAULICA": "INST HIDRA-SANIT",
    "APARATOS": "APARATOS-GRIFERIA-MUEBLES",
    "CARP_MADERA": "CARP MADERA-ALUMI",
    "CARP_METALICA": "CARP METALICA",
    "ELECTRICAS": "INST ELECTRICAS",
    "CUBIERTA": "CUBIERTA",
    "COMUNICACIONES": "INST RED COMUNICAC",
    "EQUIPOS": "EQ ESPECIALES",
    "URBANISMO": "URBANISMO",
    "SALARIO": "SALARIO",
}

CATEGORY_ALIASES = {
    "subanalisis": "SUBANALISIS",
    "preliminares": "PRELIMINARES",
    "demolicion": "DEMOLICIONES",
    "demoliciones": "DEMOLICIONES",
    "retiro": "DEMOLICIONES",
    "retiros": "DEMOLICIONES",
    "tierra": "MOV_TIERRA",
    "excavacion": "MOV_TIERRA",
    "excavaciones": "MOV_TIERRA",
    "concreto": "CONCRETOS",
    "concretos": "CONCRETOS",
    "mamposteria": "MAMPOSTERIA",
    "muro": "MAMPOSTERIA",
    "muros": "MAMPOSTERIA",
    "pared": "MAMPOSTERIA",
    "paredes": "MAMPOSTERIA",
    "bloque": "MAMPOSTERIA",
    "bloques": "MAMPOSTERIA",
    "ladrillo": "MAMPOSTERIA",
    "ladrillos": "MAMPOSTERIA",
    "revoque": "REVOQUES",
    "revoques": "REVOQUES",
    "enchape": "REVOQUES",
    "enchapes": "REVOQUES",
    "panyete": "REVOQUES",
    "pañete": "REVOQUES",
    "estuco": "ESTUCO",
    "pintura": "ESTUCO",
    "pinturas": "ESTUCO",
    "pintar": "ESTUCO",
    "piso": "PISOS",
    "pisos": "PISOS",
    "ceramica": "PISOS",
    "baldosa": "PISOS",
    "baldosas": "PISOS",
    "hidraulica": "HIDRAULICA",
    "sanitaria": "HIDRAULICA",
    "gas": "HIDRAULICA",
    "plomeria": "HIDRAULICA",
    "aparatos": "APARATOS",
    "griferia": "APARATOS",
    "carpinteria madera": "CARP_MADERA",
    "carpinteria aluminio": "CARP_MADERA",
    "carpinteria metalica": "CARP_METALICA",
    "electrica": "ELECTRICAS",
    "electricas": "ELECTRICAS",
    "cubierta": "CUBIERTA",
    "drywall": "CUBIERTA",
    "cielo raso": "CUBIERTA",
    "comunicaciones": "COMUNICACIONES",
    "equipos": "EQUIPOS",
    "urbanismo": "URBANISMO",
}

FUZZY_THRESHOLD = 60
TOP_K_RESULTS = 10

SALARIO_SHEET = "SALARIO"
DATA_HEADER_ROW_START = 23
