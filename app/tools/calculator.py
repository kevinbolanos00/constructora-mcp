import re
from app.database.models import Actividad, ItemCotizacion, Cotizacion


class CalculadorCotizacion:
    @staticmethod
    def extraer_dimensiones(texto: str) -> dict[str, float]:
        dims = {}
        patrones = [
            (r"(\d+(?:[.,]\d+)?)\s*[xX*]\s*(\d+(?:[.,]\d+)?)", "area_base"),
        ]
        for patron, key in patrones:
            match = re.search(patron, texto)
            if match:
                a = float(match.group(1).replace(",", "."))
                b = float(match.group(2).replace(",", "."))
                dims[key] = a * b
                dims["lado1"] = a
                dims["lado2"] = b

        patrones_metros = [
            (r"(\d+(?:[.,]\d+)?)\s*(?:m2|metros\s+cuadrados|mt2)", "m2"),
            (r"(\d+(?:[.,]\d+)?)\s*(?:m3|metros\s+cubicos|mt3)", "m3"),
            (r"(\d+(?:[.,]\d+)?)\s*(?:m\b|metros?\b)(?:\s+lineal)?", "ml"),
        ]
        for patron, key in patrones_metros:
            if key not in dims:
                match = re.search(patron, texto, re.IGNORECASE)
                if match:
                    dims[key] = float(match.group(1).replace(",", "."))

        if "area_base" in dims and "m2" not in dims:
            dims["m2"] = dims["area_base"]

        return dims

    @staticmethod
    def calcular_cantidad(actividad: Actividad, dimensiones: dict[str, float]) -> float:
        unidad = actividad.unidad.lower().strip()
        if unidad == "m2" and "m2" in dimensiones:
            return dimensiones["m2"]
        if unidad == "m3" and "m3" in dimensiones:
            return dimensiones["m3"]
        if unidad in ("ml", "m", "mt") and "ml" in dimensiones:
            return dimensiones["ml"]
        if unidad == "und" or unidad == "un":
            return 1.0
        if "m2" in dimensiones:
            return dimensiones["m2"]
        return 1.0

    def generar_cotizacion(
        self,
        actividad: Actividad,
        cantidad: float,
        descripcion: str = "",
    ) -> Cotizacion:
        valor_unitario = actividad.total if actividad.total > 0 else (
            actividad.valor_hora * actividad.horas if actividad.valor_hora > 0 else 0
        )
        if valor_unitario == 0:
            valor_unitario = actividad.subtotal if actividad.subtotal > 0 else 0

        item = ItemCotizacion(
            actividad=actividad.nombre,
            unidad=actividad.unidad,
            cantidad=cantidad,
            valor_unitario=round(valor_unitario, 0),
            subtotal=round(valor_unitario * cantidad, 0),
        )
        return Cotizacion(
            items=[item],
            total=round(item.subtotal, 0),
            descripcion=descripcion,
        )

    def generar_cotizacion_multiple(
        self,
        actividades: list[tuple[Actividad, float]],
        descripcion: str = "",
    ) -> Cotizacion:
        items = []
        for act, cant in actividades:
            valor_unitario = act.total if act.total > 0 else (
                act.valor_hora * act.horas if act.valor_hora > 0 else 0
            )
            if valor_unitario == 0:
                valor_unitario = act.subtotal if act.subtotal > 0 else 0
            items.append(ItemCotizacion(
                actividad=act.nombre,
                unidad=act.unidad,
                cantidad=cant,
                valor_unitario=round(valor_unitario, 0),
                subtotal=round(valor_unitario * cant, 0),
            ))
        total = sum(item.subtotal for item in items)
        return Cotizacion(items=items, total=round(total, 0), descripcion=descripcion)
