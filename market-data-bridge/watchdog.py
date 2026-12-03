"""Ensure the read-only Binance data service is running on localhost:8000."""
from __future__ import annotations

import json
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent
URL = "http://127.0.0.1:8000/health"
SERVICE = "binance-market-data"
LOG_DIR = ROOT / "logs"
LOG_FILE = LOG_DIR / "market_data_bridge.log"


def current_health() -> dict | None:
    try:
        request = urllib.request.Request(URL, headers={"User-Agent": "market-data-watchdog/1.0"})
        with urllib.request.urlopen(request, timeout=3) as response:
            data = json.loads(response.read())
        return data if data.get("service") == SERVICE else None
    except Exception:
        return None


# Only these known-legacy bridge processes may be auto-stopped when they hold
# :8000. Anything else is left alone; the port conflict is reported instead.
# (The retired ATAS bridge, atas-bridge/bridge_server.py, defaulted to this port.)
_LEGACY_LISTENER_PATTERNS = (
    "*atas-bridge*bridge_server.py*",
    "*liveexporter*",
)

def _replace_stale_listener() -> bool:
    """Stop a *known-legacy* process occupying :8000. Returns True if the port is clear."""
    ps = r"""
$ids = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue |
  Select-Object -ExpandProperty OwningProcess -Unique
$patterns = @('LEGACY_PATTERNS')
foreach ($id in $ids) {
  $p = Get-CimInstance Win32_Process -Filter "ProcessId=$id" -ErrorAction SilentlyContinue
  if (-not $p) { continue }
  $isSelf = $p.CommandLine -like '*market-data-bridge*server.py*'
  $isLegacy = $false
  foreach ($pat in $patterns) { if ($p.CommandLine -like $pat) { $isLegacy = $true } }
  if (-not $isSelf -and $isLegacy) {
    Stop-Process -Id $id -Force -ErrorAction SilentlyContinue
  }
}
""".replace("LEGACY_PATTERNS", ",".join(f"'{pat}'" for pat in _LEGACY_LISTENER_PATTERNS))
    subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                   timeout=15, check=False)
    return _port_listener_is_self()


def _port_listener_is_self() -> bool:
    ps = r"""
$ids = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue |
  Select-Object -ExpandProperty OwningProcess -Unique
if (-not $ids) { 'FREE' } else {
  foreach ($id in $ids) {
    $p = Get-CimInstance Win32_Process -Filter "ProcessId=$id" -ErrorAction SilentlyContinue
    if ($p -and $p.CommandLine -like '*market-data-bridge*server.py*') { 'SELF' } else { 'FOREIGN' }
  }
}
"""
    try:
        out = subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                             capture_output=True, text=True, timeout=15, check=False).stdout
    except Exception:                                   # noqa: BLE001
        return False
    lines = [line.strip() for line in out.splitlines() if line.strip()]
    return bool(lines) and all(line in ("FREE", "SELF") for line in lines)


def _start() -> None:
    LOG_DIR.mkdir(exist_ok=True)
    log = open(LOG_FILE, "a", encoding="utf-8")
    flags = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0) | getattr(subprocess, "DETACHED_PROCESS", 0)
    subprocess.Popen(
        [sys.executable, str(ROOT / "server.py")],
        cwd=str(ROOT), stdin=subprocess.DEVNULL, stdout=log, stderr=subprocess.STDOUT,
        creationflags=flags, close_fds=True,
    )
    log.close()


def ensure_running() -> bool:
    if current_health() is not None:
        return True
    if not _replace_stale_listener():
        # :8000 is held by an unknown process — do NOT kill it. Report and leave
        # the decision to a human.
        try:
            LOG_DIR.mkdir(exist_ok=True)
            with open(LOG_FILE, "a", encoding="utf-8") as log:
                log.write(f"{time.strftime('%Y-%m-%d %H:%M:%S')} "
                          "watchdog: :8000 held by a foreign process; NOT stopped, needs human attention\n")
        except OSError:
            pass
        return False
    time.sleep(1)
    _start()
    for _ in range(20):
        time.sleep(0.5)
        if current_health() is not None:
            return True
    return False


if __name__ == "__main__":
    raise SystemExit(0 if ensure_running() else 1)
