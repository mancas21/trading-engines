#!/usr/bin/env bash
# Verificación rápida del stack en el VPS. Salida no-cero si algo está caído.
set -u
rc=0

for svc in trading-engines-bridge trading-engines-scanner trading-engines-reader; do
    if ! command -v systemctl >/dev/null 2>&1; then
        echo "N/D   systemd  ${svc} (sin systemctl en esta máquina)"
    elif systemctl is-active --quiet "${svc}.service"; then
        echo "OK    systemd  ${svc}"
    else
        echo "CAÍDO systemd  ${svc}"; rc=1
    fi
done

python3 - <<'EOF' || rc=1
import sys, urllib.request
for name, url in [
    ("bridge  :8000 /health", "http://127.0.0.1:8000/health"),
    ("scanner :8090 /health", "http://127.0.0.1:8090/health"),
]:
    try:
        with urllib.request.urlopen(url, timeout=8) as r:
            print(f"OK    http    {name}")
    except Exception as e:
        print(f"CAÍDO http    {name}: {e}")
        sys.exit(1)
EOF

exit $rc
