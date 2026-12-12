#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

echo "🚀 Starting Open Landing Builder (Self-Hosted Landing Page Builder, Split Tests & Heatmaps)..."

if [ ! -f .env ] && [ -f .env.example ]; then
  echo "⚙️  First-time setup detected — copying .env.example to .env..."
  cp .env.example .env
fi

PORT_VAL="${PORT:-$(grep -E '^PORT=' .env 2>/dev/null | tail -n1 | cut -d'=' -f2 | tr -d '[:space:]' || true)}"
PORT_VAL="${PORT_VAL:-8107}"

# Fail fast with a clear message if the configured port is already in use
check_port_free() {
  local port="$1"
  if command -v python3 >/dev/null 2>&1; then
    if ! python3 - "$port" <<'PY'
import socket, sys
port = int(sys.argv[1])
s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
try:
    s.bind(("0.0.0.0", port))
except OSError:
    sys.exit(1)
finally:
    s.close()
PY
    then
      echo "❌ Port ${port} is already in use."
      echo "   Stop the process using port ${port} or set a different PORT in .env, then re-run ./start.sh."
      exit 1
    fi
  elif command -v lsof >/dev/null 2>&1; then
    if lsof -iTCP:"${port}" -sTCP:LISTEN -t >/dev/null 2>&1; then
      echo "❌ Port ${port} is already in use."
      echo "   Stop the process using port ${port} or set a different PORT in .env, then re-run ./start.sh."
      exit 1
    fi
  fi
}

check_port_free "${PORT_VAL}"

if [ "${USE_DOCKER:-0}" = "1" ]; then
  if ! command -v docker >/dev/null 2>&1; then
    echo "❌ Docker is not installed. Grab Docker Desktop free at https://www.docker.com/products/docker-desktop/"
    exit 1
  fi
  echo "🐳 Booting Open Landing Builder via Docker Compose..."
  docker compose up -d --build
  echo ""
  echo "✅ Open Landing Builder is running in Docker!"
  echo "👉 Open http://localhost:${PORT_VAL} in your browser"
  exit 0
fi

if ! command -v uv >/dev/null 2>&1; then
  echo "❌ uv is not installed. Install it in 5 seconds: curl -LsSf https://astral.sh/uv/install.sh | sh"
  exit 1
fi

echo "📦 Syncing Python dependencies with uv..."
uv sync

if [ ! -f web/dist/index.html ] || [ ! -f web/dist/tracker.js ]; then
  if ! command -v npm >/dev/null 2>&1; then
    echo "❌ Node.js / npm is required to build the frontend (web/dist is missing)."
    exit 1
  fi
  echo "🎨 Building React + Puck + rrweb frontend..."
  (cd web && npm install --no-audit --no-fund && npm run build)
fi

echo ""
echo "✅ Open Landing Builder is starting up!"
echo "👉 Open http://localhost:${PORT_VAL} in your browser"
echo "💡 Running on fictional DEMO DATA by default — connect real keys anytime in Settings."
echo ""

exec uv run uvicorn app.main:app --host 0.0.0.0 --port "${PORT_VAL}"
