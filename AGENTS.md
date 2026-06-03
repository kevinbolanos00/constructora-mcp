# Constructora Colombia — MCP Server de Cotizaciones

## ¿Qué es este proyecto?

Es un **MCP Server** (Model Context Protocol) que expone herramientas de cotización para construcción colombiana. OpenCode (o OpenClaw Gateway) se conecta a este servidor MCP para obtener precios reales desde un archivo Excel.

La IA (OpenCode/OpenClaw) es el cerebro: recibe mensajes del usuario, decide qué herramientas llamar, analiza resultados y responde.

Python es solo la herramienta: busca en el Excel, calcula cantidades, extrae dimensiones.

## Stack técnico

- **Python 3** con MCP SDK para las herramientas
- **pandas + openpyxl** para leer el Excel
- **rapidfuzz** para búsqueda inteligente por similitud
- **OpenCode** como agente IA (CLI)
- **OpenClaw Gateway** para Telegram
- **Excel** como fuente única de datos

## Estructura del proyecto

```
/
├── app/
│   ├── mcp_server.py       ← 5 herramientas MCP (el core)
│   ├── config.py           ← configuración central
│   ├── main.py             ← FastAPI (solo debug, no usar en prod)
│   ├── database/
│   │   ├── excel_reader.py ← lee el Excel con openpyxl
│   │   └── models.py       ← modelos de datos
│   ├── tools/
│   │   ├── search.py       ← búsqueda fuzzy (rapidfuzz)
│   │   └── calculator.py   ← cálculo de cantidades y cotizaciones
│   └── utils/
│       └── text_parser.py  ← NLP: detecta intención, dimensiones, actividad
├── data/
│   └── dataconstru.xlsx    ← BASE DE DATOS (NO MODIFICAR)
├── deploy/
│   └── setup.sh            ← instalación en Ubuntu
├── openclaw.json           ← configuración OpenClaw Gateway + Telegram
└── opencode.json           ← configuración OpenCode CLI
```

## Base de datos (dataconstru.xlsx)

El archivo `data/dataconstru.xlsx` contiene:

- **1.165 actividades** de construcción con precios Colombia 2026
- **21 recursos salariales** (oficiales, ayudantes, maestros, etc.)
- **18 categorías** (capítulos): SUBANALISIS, PRELIMINARES, DEMOLICIONES, MOV_TIERRA, CONCRETOS, MAMPOSTERIA, REVOQUES, ESTUCO, PISOS, HIDRAULICA, APARATOS, CARP_MADERA, CARP_METALICA, ELECTRICAS, CUBIERTA, COMUNICACIONES, EQUIPOS, URBANISMO

Cada actividad tiene: nombre, unidad (m2, m3, ml, un, kg), recurso, horas, valor/hora, subtotal, total, y recursos detallados.

**REGLAS DE ORO:**
1. NUNCA inventes precios. Siempre consulta las herramientas MCP.
2. El Excel es la fuente ÚNICA y OFICIAL de información.
3. Si no encuentras en el Excel, dilo y sugiere términos alternativos.
4. No modifiques el Excel. Es solo lectura.

## Herramientas MCP disponibles

### 1. `buscar_actividades(query, top_k, categoria)`

Busca actividades por similitud con búsqueda fuzzy. Ideal cuando el usuario es impreciso.

- **query**: texto en lenguaje natural (ej: "poner baldosa barata", "enchape cerámico")
- **top_k**: número de resultados (default: 10)
- **categoria**: filtrar por capítulo (ej: "PISOS", "REVOQUES")

Devuelve: lista de actividades con nombre, unidad, categoría, total $, score de similitud.

*Úsala cuando:* el usuario describe una actividad pero no sabes exactamente cómo se llama en el Excel.

### 2. `cotizar(query)`

Calcula una cotización completa. Detecta dimensiones automáticamente.

- **query**: texto completo (ej: "Necesito cotización para poner cerámica en una habitación de 6x8")

Devuelve: actividad encontrada, cantidad calculada, valor unitario, total, y alternativas.

*Úsala cuando:* el usuario pide un precio o cotización específica con o sin dimensiones.

### 3. `interpretar(query)`

Analiza texto y extrae la intención del usuario.

- **query**: texto en lenguaje natural

Devuelve: si es cotización, qué actividad detectó, qué categoría sugiere, dimensiones encontradas.

*Úsala cuando:* quieras entender mejor qué pide el usuario antes de actuar.

### 4. `listar_categorias()`

Lista las 18 categorías/capítulos disponibles.

*Úsala cuando:* el usuario no sabe qué actividad necesita o quieras mostrar opciones.

### 5. `obtener_detalle_actividad(nombre_actividad)`

Obtiene el desglose completo de una actividad: recursos, horas, valores.

*Úsala cuando:* el usuario pregunta "cómo está compuesto ese precio" o "qué incluye".

## Cómo usar OpenCode en este proyecto

```bash
# 1. Parado en la raíz del proyecto
cd /opt/constructora

# 2. Iniciar OpenCode (carga tools MCP automáticamente)
opencode

# 3. Hacer consultas en lenguaje natural
#    "cotizame 48m2 de enchape ceramico"
#    "busca actividades de pisos con baldosa"
#    "que categorias hay disponibles?"
#    "dame detalle de Enchape en cerámica para muros"
```

## Reglas para la IA

1. **NO inventes precios.** Siempre llama las herramientas MCP.
2. **El Excel manda.** Si una herramienta no encuentra algo, no improvises.
3. **Sé proactivo.** Si el usuario es vago, usa `buscar_actividades` para explorar opciones.
4. **Muestra resultados claros.** Actividad, cantidad, valor unitario, total.
5. **Idioma:** siempre español colombiano, tono profesional pero amable.
6. **Si no hay resultados:** sugiere términos alternativos, muestra categorías disponibles.
7. **Dimensiones:** el usuario puede escribir "6x8", "10m2", "50 metros cuadrados", "3x4 metros".
8. **Sinónimos comunes:** "panyete" = revoque, "baldosa" = cerámica, "poner" = instalar.

## Ejemplos de consultas reales

| Usuario dice | Qué debe pasar |
|---|---|
| "Necesito cotización para poner cerámica en una habitación de 6x8" | Llamar `cotizar` → 48m2, $996,956 |
| "Ponme baldosa barata" | Llamar `buscar_actividades("baldosa")` → mostrar opciones con precios |
| "Cuanto vale pintar una pared de 10m2" | Llamar `cotizar` → pintura vinílica, 10m2, ~$82,169 |
| "Panyete para 30m2" | Llamar `cotizar` → revoque, 30m2 |
| "Qué categorías hay?" | Llamar `listar_categorias` |
| "Dame detalle de Enchape en cerámica" | Llamar `obtener_detalle_actividad` |
