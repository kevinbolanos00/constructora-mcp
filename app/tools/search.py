from rapidfuzz import fuzz, process
from app.database.models import Actividad, ResultadoBusqueda
from app.database.excel_reader import ExcelReader
from app.config import FUZZY_THRESHOLD, TOP_K_RESULTS, CATEGORY_ALIASES

PALABRAS_RUIDO = {
    "barato", "barata", "economico", "economica", "bonito", "bonita",
    "quiero", "necesito", "cotizacion", "cotizar", "presupuesto",
    "buscar", "encuentra", "dame", "muestrame", "listar", "ver",
    "por", "favor", "gracias", "para", "una", "un",
    "poner", "colocar", "instalar", "hacer", "aplicar", "construir",
    "fabricar", "armar", "fundir", "vaciar", "tapar", "rellenar",
    "valor", "precio", "costo", "cuanto", "cuesta",
    "pintar", "enchapar", "revoque", "pañete", "estuco",
}


class BuscadorInteligente:
    def __init__(self, excel_reader: ExcelReader):
        self.reader = excel_reader
        self._indice_textos: list[str] = []
        self._indice_actividades: list[Actividad] = []
        self._construir_indice()

    def _construir_indice(self):
        actividades = self.reader.get_actividades()
        for act in actividades:
            textos = [
                act.nombre.lower(),
                f"{act.nombre} {act.unidad}".lower(),
                f"{act.categoria} {act.nombre}".lower(),
            ]
            for t in textos:
                self._indice_textos.append(t)
                self._indice_actividades.append(act)

    def _limpiar_query(self, query: str) -> str:
        palabras = query.lower().strip().split()
        palabras = [p for p in palabras if p not in PALABRAS_RUIDO and len(p) > 1]
        return " ".join(palabras)

    def _calcular_mejor_score(self, query: str, texto: str) -> float:
        s1 = fuzz.token_sort_ratio(query, texto)
        s2 = fuzz.partial_ratio(query, texto)
        s3 = fuzz.token_set_ratio(query, texto)
        return max(s1, s2, s3)

    def _ajustar_threshold(self, query: str, threshold: int) -> int:
        palabras = query.split()
        if len(palabras) <= 2:
            return max(threshold - 15, 30)
        if len(palabras) <= 3:
            return max(threshold - 5, 40)
        return threshold

    def buscar(self, query: str, top_k: int = TOP_K_RESULTS, threshold: int = FUZZY_THRESHOLD) -> list[ResultadoBusqueda]:
        query_raw = query.lower().strip()
        query_clean = self._limpiar_query(query)
        if not query_clean:
            query_clean = query_raw

        threshold_actual = self._ajustar_threshold(query_clean, threshold)

        variantes = list(set([query_clean, query_raw]))
        if query_clean != query_raw:
            variantes.append(f"{query_clean} {query_raw}")

        resultados_por_actividad: dict[int, ResultadoBusqueda] = {}
        scorers = [fuzz.token_sort_ratio, fuzz.partial_ratio, fuzz.token_set_ratio]

        for variante in variantes:
            for scorer in scorers:
                resultados = process.extract(
                    variante,
                    self._indice_textos,
                    scorer=scorer,
                    limit=top_k * 3,
                )
                for texto_match, score, _ in resultados:
                    if score < threshold_actual:
                        continue
                    idx = self._indice_textos.index(texto_match)
                    act = self._indice_actividades[idx]
                    act_id = id(act)
                    mejor_score = self._calcular_mejor_score(variante, texto_match)
                    if act_id not in resultados_por_actividad or mejor_score > resultados_por_actividad[act_id].score:
                        resultados_por_actividad[act_id] = ResultadoBusqueda(
                            actividad=act,
                            score=mejor_score,
                            coincidencia=texto_match,
                        )

        return sorted(resultados_por_actividad.values(), key=lambda r: r.score, reverse=True)[:top_k]

    def buscar_por_categoria(self, query: str, categoria: str, top_k: int = 5) -> list[ResultadoBusqueda]:
        resultados = self.buscar(query, top_k=top_k * 3)
        return [r for r in resultados if r.actividad.categoria == categoria][:top_k]

    def detectar_categoria(self, query: str) -> str | None:
        query_lower = query.lower().strip()
        palabras = query_lower.split()
        for palabra in palabras:
            if palabra in CATEGORY_ALIASES:
                return CATEGORY_ALIASES[palabra]
        for frase, categoria in sorted(CATEGORY_ALIASES.items(), key=lambda x: -len(x[0])):
            if frase in query_lower:
                return categoria
        return None

    def obtener_unidad(self, actividad: Actividad) -> str:
        return actividad.unidad if actividad.unidad else " und "

    def get_sugerencias(self, query: str, top_k: int = 5) -> list[str]:
        resultados = self.buscar(query, top_k=top_k)
        return [r.actividad.nombre for r in resultados]
