#!/usr/bin/env bash
# Salud trading-engines (vps-gcp): corre deploy/vps/check.sh, loguea siempre
# y alerta por Telegram SOLO si algo cae. Cron: cada 15 min (usuario Lenovo).
set -u
LOG=/var/log/trading-engines-health.log
TS=$(date -u +%FT%TZ)
if [ -f "$LOG" ] && [ "$(stat -c%s "$LOG")" -gt 1048576 ]; then mv "$LOG" "$LOG.1"; fi
if /opt/trading-engines/deploy/vps/check.sh >>"$LOG" 2>&1; then
  echo "$TS OK" >>"$LOG"
else
  {
    echo "$TS FALLO check.sh"
    systemctl is-active trading-engines-bridge trading-engines-scanner trading-engines-reader trading-engines-monitor
  } >>"$LOG" 2>&1
  ENVF=/opt/trading-engines/market-data-bridge/.env
  if [ -f "$ENVF" ]; then
    set -a; . "$ENVF"; set +a
    if [ -n "${TELEGRAM_TOKEN:-}" ] && [ -n "${TELEGRAM_CHAT_ID:-}" ]; then
      curl -s -o /dev/null --max-time 15 "https://api.telegram.org/bot${TELEGRAM_TOKEN}/sendMessage" \
        -d chat_id="${TELEGRAM_CHAT_ID}" \
        -d text="trading-engines health FALLO en vps-gcp ($TS). Ver /var/log/trading-engines-health.log" || true
    fi
  fi
fi
exit 0
