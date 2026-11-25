#!/bin/sh
# Rebuild tools/src/assess/<short>.txt = machine draft + hand fixes (tools/src/fixes/<short>.txt).
cd "$(dirname "$0")/.."
for s in "$@"; do
  cp "tools/src/drafts/$s.txt" "tools/src/assess/$s.txt"
  if [ -f "tools/src/fixes/$s.txt" ]; then python -I tools/setq.py "$s" "tools/src/fixes/$s.txt"; fi
done
