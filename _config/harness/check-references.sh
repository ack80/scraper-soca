#!/usr/bin/env bash
set -euo pipefail

# Valida que los enlaces entre documentos no estén rotos
ROOT=$(git rev-parse --show-toplevel 2>/dev/null || echo ".")
broken=0

# Busca referencias a archivos .md y verifica que existan
for ref in $(grep -roh '\[.*\](\([^)]*\.md\))' "$ROOT/docs" 2>/dev/null | sed 's/.*](//;s/)//'); do
  # Si es enlace relativo
  if [[ "$ref" != http* ]] && [[ "$ref" != /* ]]; then
    found=$(find "$ROOT/docs" -name "$(basename "$ref")" 2>/dev/null | head -1)
    if [ -z "$found" ]; then
      echo "🔗 Enlace roto: $ref"
      broken=1
    fi
  fi
done

if [ "$broken" -eq 0 ]; then
  echo "✅ Enlaces válidos"
fi
