import re


class TextParser:
    PALABRAS_CONSTRUCCION = {
        "poner", "instalar", "hacer", "colocar", "aplicar", "construir",
        "fabricar", "armar", "fundir", "vaciar", "tapar", "rellenar",
        "pintar", "enchapar", "revoque", "pañete", "estuco",
        "necesito", "quiero", "requiero", "cotizacion", "presupuesto",
        "valor", "cuanto", "costo", "precio",
    }

    ACTIVIDADES_COMUNES = {
        "ceramica": "enchape en ceramica",
        "baldosa": "instalacion de baldosa",
        "piso": "afinado de pisos",
        "muro": "muro en bloque",
        "pared": "muro en bloque",
        "bloque": "muro en bloque",
        "ladrillo": "muro en ladrillo",
        "techo": "placa de entrepiso",
        "columna": "columna de concreto",
        "viga": "viga de concreto",
        "ventana": "ventana en aluminio",
        "puerta": "puerta en madera",
        "pintura": "pintura vinilica en muros",
        "pintar": "pintura vinilica en muros",
        "estuco": "aplicacion de estuco",
        "revoque": "revoque 1:4 impermeabilizado",
        "pañete": "revoque 1:4 impermeabilizado",
        "panyete": "revoque 1:4 impermeabilizado",
        "enchape": "enchape en ceramica",
        "tanque": "tanque de agua",
        "lavamanos": "lavamanos",
        "sanitario": "sanitario",
        "ducha": "ducha",
        "cocina": "meson de cocina",
        "drywall": "cielo raso en drywall",
        "cielo raso": "cielo raso en drywall",
        "cubierta": "cubierta en teja",
        "teja": "cubierta en teja",
        "excavacion": "excavacion manual",
        "cimiento": "cimiento de concreto",
        "zapata": "zapata de concreto",
        "contrapiso": "contrapiso",
        "acabado": "acabado de piso",
        "andamio": "armado de andamio",
        "concreto": "concreto ciclopeo",
        "placa": "placa de entrepiso",
        "piso ceramico": "enchape en ceramica",
        "piso baldosa": "instalacion de baldosa",
    }

    @staticmethod
    def extraer_intencion(texto: str) -> dict:
        texto_lower = texto.lower().strip()
        resultado = {
            "es_cotizacion": False,
            "actividad_detectada": None,
            "dimensiones": {},
            "confianza": 0.0,
        }

        es_coti = any(p in texto_lower for p in [
            "cotizacion", "cotizar", "presupuesto", "cuanto cuesta",
            "necesito", "quiero", "requiero", "valor de",
            "valor del", "precio de", "cuanto vale", "cuesta",
        ])
        resultado["es_cotizacion"] = es_coti

        items_ordenados = sorted(TextParser.ACTIVIDADES_COMUNES.items(), key=lambda x: -len(x[0]))
        for palabra_clave, actividad_base in items_ordenados:
            if palabra_clave in texto_lower:
                resultado["actividad_detectada"] = actividad_base
                resultado["confianza"] = 0.7 if not es_coti else 0.85
                break

        from app.tools.calculator import CalculadorCotizacion
        resultado["dimensiones"] = CalculadorCotizacion.extraer_dimensiones(texto)

        return resultado

    @staticmethod
    def extraer_ubicacion(texto: str) -> str | None:
        patrones = [
            r"(?:en\s+(?:el\s+|la\s+|un\s+|una\s+)?)([\w\s]+?(?:cuarto|sala|habitacion|bano|cocina|patio|garage|terraza|oficina|local|bodega))",
        ]
        for patron in patrones:
            match = re.search(patron, texto, re.IGNORECASE)
            if match:
                return match.group(1).strip()
        return None

    @staticmethod
    def normalizar_query(texto: str) -> str:
        texto = texto.lower().strip()
        texto = re.sub(r"[^\w\sáéíóúñ]", " ", texto)
        texto = re.sub(r"\s+", " ", texto)
        stopwords = {"el", "la", "los", "las", "un", "una", "de", "del", "para", "con", "en", "por", "y", "e", "o", "a", "al"}
        palabras = [p for p in texto.split() if p not in stopwords]
        return " ".join(palabras)
