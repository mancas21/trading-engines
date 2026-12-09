#!/usr/bin/env bash
# Instalador del stack trading-engines en un VPS Linux (Debian/Ubuntu).
# Idempotente: se puede re-ejecutar tras un git pull.
#
# Uso:  sudo ./install.sh [/ruta/al/repo]
set -euo pipefail

REPO_DIR="${1:-/opt/trading-engines}"
UNIT_DIR="/etc/systemd/system"
SUDO=""
if [ "$(id -u)" -ne 0 ]; then SUDO="sudo"; fi

echo "==> Repo: ${REPO_DIR}"
cd "${REPO_DIR}"

echo "==> Python venv + dependencias del bridge"
python3 -m venv .venv
.venv/bin/pip install --upgrade pip -q
.venv/bin/pip install -q -r market-data-bridge/requirements.txt

# El scanner y el reader son stdlib-only: no necesitan nada más.

echo "==> engines.env (si no existe)"
if [ ! -f deploy/vps/engines.env ] && [ -f deploy/vps/engines.env.example ]; then
    cp deploy/vps/engines.env.example deploy/vps/engines.env
fi

echo "==> Instalar units systemd"
for unit in trading-engines-bridge.service trading-engines-scanner.service trading-engines-reader.service trading-engines-monitor.service trading-engines-bot.service; do
    ${SUDO:+$SUDO }install -m 644 "deploy/vps/${unit}" "${UNIT_DIR}/${unit}"
done
${SUDO:+$SUDO }systemctl daemon-reload
${SUDO:+$SUDO }systemctl enable --now trading-engines-bridge.service trading-engines-scanner.service trading-engines-reader.service trading-engines-monitor.service trading-engines-bot.service

echo "==> Estado:"
systemctl --no-pager --full status trading-engines-bridge.service trading-engines-scanner.service trading-engines-reader.service trading-engines-monitor.service trading-engines-bot.service | grep -E "●|Active:" || true
echo "Listo. Verificación: ./check.sh"
