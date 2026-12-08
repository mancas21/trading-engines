#!/usr/bin/env bash
# Watchdog de los 4 loops del pipeline (sandbox / maquina local).
# Cada 30s verifica bridge, scanner, supervisor y monitor; relanza el que
# haya muerto. Idempotente: nunca duplica procesos. Log en /tmp/loops_watchdog.log
#
# Uso:  nohup scripts/loops_watchdog.sh > /tmp/watchdog.out 2>&1 &
#
# NOTA: esto cubre crashes de proceso (excepcion, OOM, error de red fatal).
# NO cubre un reinicio completo de la maquina/sandbox: ahi hay que relanzar
# este script (una linea) o desplegar el kit systemd de deploy/vps/.
set -u
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
PY="$ROOT/venv/bin/python"
LOG=/tmp/loops_watchdog.log

log() { echo "$(date -u +%FT%TZ) $*" >> "$LOG"; }

# venv minimo solo para el bridge (fastapi/uvicorn/websockets)
if [ ! -x "$PY" ]; then
    uv venv "$ROOT/venv" --quiet 2>>"$LOG"
    uv pip install --python "$PY" --quiet fastapi 'uvicorn[standard]' websockets >>"$LOG" 2>&1
    log "venv recreado"
fi

start_bridge()   { (cd "$ROOT" && PORT=8000 nohup "$PY" market-data-bridge/server.py > /tmp/bridge.log 2>&1 &); }
start_scanner()  { (cd "$ROOT/scanner-engine" && nohup "$PY" scanner.py --interval 15 --port 8090 > /tmp/scanner.log 2>&1 &); }
start_supervisor(){ (cd "$ROOT/reader" && nohup "$PY" reader_supervisor.py --loop --dry-run > /tmp/supervisor.log 2>&1 &); }
start_monitor()  { (cd "$ROOT/reader" && nohup "$PY" monitor_15m.py > /tmp/monitor_loop.log 2>&1 &); }

log "watchdog iniciado (pid $$)"
while true; do
    pgrep -f "market-data-bridge/server.py" >/dev/null || { start_bridge;    log "RELANZADO bridge"; }
    pgrep -f "scanner.py --interval 15"     >/dev/null || { start_scanner;   log "RELANZADO scanner"; }
    pgrep -f "reader_supervisor.py --loop"  >/dev/null || { start_supervisor; log "RELANZADO supervisor"; }
    pgrep -f "monitor_15m.py"               >/dev/null || { start_monitor;   log "RELANZADO monitor"; }
    sleep 30
done
