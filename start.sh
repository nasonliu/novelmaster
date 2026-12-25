#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

echo "启动 NovelMaster 叙事工坊..."
echo "后端 API: http://127.0.0.1:8000"
echo "前端界面: http://localhost:5173"

cleanup() {
  echo ""
  echo "正在停止前后端服务..."
  kill "${BACKEND_PID:-}" "${FRONTEND_PID:-}" 2>/dev/null || true
  wait "${BACKEND_PID:-}" "${FRONTEND_PID:-}" 2>/dev/null || true
}
trap cleanup EXIT INT TERM

(cd "$ROOT_DIR/backend" && uv run uvicorn app.main:app --reload --host 127.0.0.1 --port 8000) &
BACKEND_PID=$!

(cd "$ROOT_DIR/frontend" && pnpm dev --host 127.0.0.1 --port 5173) &
FRONTEND_PID=$!

wait
