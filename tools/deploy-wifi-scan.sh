#!/usr/bin/env bash
# Copia o firmware wifi-scan-node para uma placa e arranca-a.
# Uso: ./deploy-wifi-scan.sh /dev/ttyACM0
set -euo pipefail
PORT="${1:-/dev/ttyACM0}"
HERE="$(cd "$(dirname "$0")" && pwd)"
DIR="$HERE/../projects/wifi-scan-node"

[ -f "$DIR/config.py" ] || { echo " falta $DIR/config.py (copia de config.example.py)"; exit 1; }

python3 "$HERE/repl.py" "$PORT" cp "$DIR/main.py"   :main.py
python3 "$HERE/repl.py" "$PORT" cp "$DIR/config.py" :config.py
python3 "$HERE/repl.py" "$PORT" reset
echo "OK — $PORT arrancado com wifi-scan-node"