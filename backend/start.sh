#!/usr/bin/env bash
# ─── Start Whisper Backend ──────────────────────────────────────
set -e
cd "$(dirname "$0")"

echo "🔧 Activating virtual environment..."
source venv/bin/activate

echo "📦 Installing dependencies (if needed)..."
pip install -q -r requirements.txt

echo ""
echo "🚀 Starting FastAPI backend on http://localhost:8000"
echo "   Press Ctrl+C to stop"
echo ""
uvicorn main:app --reload --host 0.0.0.0 --port 8000
