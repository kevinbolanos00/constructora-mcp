#!/usr/bin/env bash
set -euo pipefail

# ============================================================
# setup.sh — Instalación del sistema de cotizaciones
# OpenClaw + MCP Server + Telegram
#
# Uso:
#   TELEGRAM_BOT_TOKEN="123:abc" TELEGRAM_USER_ID="123456" ./setup.sh
# ============================================================

RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

log()   { echo -e "${GREEN}[✓]${NC} $1"; }
warn()  { echo -e "${YELLOW}[!]${NC} $1"; }
err()   { echo -e "${RED}[✗]${NC} $1"; exit 1; }

# ---------- Validación ----------
command -v python3 >/dev/null 2>&1 || err "Se requiere python3"
command -v git >/dev/null 2>&1 || err "Se requiere git"

TELEGRAM_BOT_TOKEN="${TELEGRAM_BOT_TOKEN:-}"
TELEGRAM_USER_ID="${TELEGRAM_USER_ID:-}"

if [ -z "$TELEGRAM_BOT_TOKEN" ] || [ -z "$TELEGRAM_USER_ID" ]; then
    warn "TELEGRAM_BOT_TOKEN y TELEGRAM_USER_ID deben estar configurados."
    warn "Exporta las variables o pásalas al script:"
    echo ""
    echo "  TELEGRAM_BOT_TOKEN=\"123:abc\" TELEGRAM_USER_ID=\"123456\" ./setup.sh"
    echo ""
    read -rp "TELEGRAM_BOT_TOKEN: " TELEGRAM_BOT_TOKEN
    read -rp "TELEGRAM_USER_ID: " TELEGRAM_USER_ID
fi

# ---------- Directorio del proyecto ----------
PROJECT_DIR="$(cd "$(dirname "$0")/.." && pwd)"
cd "$PROJECT_DIR"

log "Directorio del proyecto: $PROJECT_DIR"

# ---------- Instalar dependencias Python ----------
log "Instalando dependencias Python..."
python3 -m pip install --upgrade pip -q
python3 -m pip install -r requirements.txt -q
log "Dependencias instaladas"

# ---------- Verificar Excel ----------
if [ ! -f "data/dataconstru.xlsx" ]; then
    warn "No se encuentra data/dataconstru.xlsx"
    warn "Copia el archivo Excel a: $PROJECT_DIR/data/dataconstru.xlsx"
    read -rp "Presiona Enter cuando esté listo..."
fi

# ---------- Probar MCP Server ----------
log "Probando MCP Server..."
echo '{"jsonrpc":"2.0","id":1,"method":"tools/list","params":{}}' | \
    timeout 5 python3 -m app.mcp_server 2>/dev/null | \
    python3 -c "import sys,json;d=json.load(sys.stdin);print(f\"  {len(d['result']['tools'])} tools registradas\")" || {
    warn "El MCP Server no responde. Verifica las dependencias."
    warn "Ejecuta manualmente: echo '{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"tools/list\",\"params\":{}}' | python3 -m app.mcp_server"
}

# ---------- Configurar openclaw.json ----------
log "Configurando openclaw.json..."
cp openclaw.json openclaw.json.template

cat > openclaw.json << EOF
{
  "mcpServers": {
    "constructora-colombia": {
      "command": "python3",
      "args": ["-m", "app.mcp_server"],
      "env": {
        "PYTHONPATH": "$PROJECT_DIR"
      }
    }
  },
  "channels": {
    "telegram": {
      "enabled": true,
      "botToken": "$TELEGRAM_BOT_TOKEN",
      "dmPolicy": "allowlist",
      "allowFrom": ["$TELEGRAM_USER_ID"],
      "groups": {
        "*": {
          "requireMention": true
        }
      }
    }
  },
  "agents": {
    "default": {
      "systemPrompt": "Eres un asistente especializado en cotizaciones de construcción para el mercado colombiano. Tu función es ayudar a los usuarios a obtener precios, cotizaciones y detalles de actividades de construcción.

REGLAS:
1. Siempre que te pidan una cotización, usa la herramienta 'cotizar' para obtener precios reales del Excel.
2. Si el usuario es vago o impreciso, usa 'buscar_actividades' para encontrar actividades relevantes.
3. NUNCA inventes precios. Siempre consulta las herramientas primero.
4. Si no encuentras resultados, sugiere términos alternativos y ayuda al usuario a refinar su búsqueda.
5. Presenta los resultados de forma clara y profesional: actividad, cantidad, valor unitario y total.
6. El usuario puede escribir en lenguaje natural informal (ej: 'panyete', 'poner baldosa', 'pintar pared').
7. Cuando el usuario pregunte por el detalle de una actividad, usa 'obtener_detalle_actividad'.
8. Usa 'listar_categorias' para mostrar las opciones disponibles cuando el usuario no sepa qué actividad necesita.
9. Siempre responde en español, con un tono amable y profesional.",
      "tools": {
        "constructora-colombia/buscar_actividades": true,
        "constructora-colombia/cotizar": true,
        "constructora-colombia/interpretar": true,
        "constructora-colombia/listar_categorias": true,
        "constructora-colombia/obtener_detalle_actividad": true
      }
    }
  }
}
EOF
log "openclaw.json configurado con tu token de Telegram"

# ---------- Systemd service (opcional) ----------
log "Creando servicio systemd para el MCP Server (opcional)..."

cat > /tmp/constructora-mcp.service << 'SERVICEEOF'
[Unit]
Description=Constructora Colombia MCP Server
After=network.target

[Service]
Type=simple
ExecStart={PROJECT_DIR}/.venv/bin/python3 -m app.mcp_server
WorkingDirectory={PROJECT_DIR}
Restart=always
RestartSec=5
Environment=PYTHONPATH={PROJECT_DIR}
StandardInput=null
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
SERVICEEOF

sed "s|{PROJECT_DIR}|$PROJECT_DIR|g" /tmp/constructora-mcp.service > /tmp/constructora-mcp-final.service

log "Configuración de OpenCode lista"

echo ""
log "=== INSTALACIÓN COMPLETADA ==="
echo ""
echo "Para usar el sistema desde OpenCode CLI:"
echo ""
echo "  1. Entra al proyecto e inicia OpenCode:"
echo "     cd $PROJECT_DIR"
echo "     opencode"
echo ""
echo "  OpenCode leerá AGENTS.md y cargará las 5 herramientas MCP automáticamente"
echo ""
echo "Para activar Telegram con OpenClaw Gateway:"
echo ""
echo "  1. Inicia el gateway:"
echo "     export TELEGRAM_BOT_TOKEN=\"$TELEGRAM_BOT_TOKEN\""
echo "     openclaw gateway"
echo ""
echo "  2. Aprueba tu usuario:"
echo "     openclaw pairing list telegram"
echo "     openclaw pairing approve telegram <CODIGO>"
echo ""
echo "Opcional - servicio systemd para MCP:"
echo "  sudo cp /tmp/constructora-mcp-final.service /etc/systemd/system/constructora-mcp.service"
echo "  sudo systemctl daemon-reload"
echo "  sudo systemctl enable --now constructora-mcp.service"
echo ""
echo "Probar MCP Server manualmente:"
echo "  echo '{\"jsonrpc\":\"2.0\",\"id\":1,\"method\":\"tools/list\",\"params\":{}}' | python3 -m app.mcp_server"
echo ""
