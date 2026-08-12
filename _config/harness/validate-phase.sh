#!/usr/bin/env bash
set -euo pipefail

# Valida que docs/sdlc/ tenga las 8 fases SDLC
ROOT=$(git rev-parse --show-toplevel 2>/dev/null || echo ".")

missing=0
for phase in 00-vision 01-prd 02-requirements 03-architecture 04-design 05-code 06-deploy 07-roadmap; do
  if [ ! -d "$ROOT/docs/sdlc/$phase" ]; then
    echo "❌ Falta fase: docs/sdlc/$phase"
    missing=1
  fi
done

# Valida que cada fase tenga índice
for phase_dir in "$ROOT"/docs/sdlc/*/; do
  if [ ! -f "${phase_dir}00-indice.md" ] && [ ! -f "${phase_dir}indice.md" ] && [ ! -f "${phase_dir}README.md" ]; then
    echo "⚠️  Sin archivo índice en $phase_dir"
  fi
done

if [ "$missing" -eq 0 ]; then
  echo "✅ Estructura SDLC completa"
fi
