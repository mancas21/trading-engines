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


def _replace_stale_listener() -> None:
    """Stop a process occupying :8000 unless it is this service."""
    ps = r"""
$ids = Get-NetTCPConnection -LocalPort 8000 -State Listen -ErrorAction SilentlyContinue |
  Select-Object -ExpandProperty OwningProcess -Unique
foreach ($id in $ids) {
  $p = Get-CimInstance Win32_Process -Filter "ProcessId=$id" -ErrorAction SilentlyContinue
  if ($p -and $p.CommandLine -notlike '*market-data-bridge*server.py*') {
    Stop-Process -Id $id -Force -ErrorAction SilentlyContinue
  }
}
"""
    subprocess.run(["powershell", "-NoProfile", "-Command", ps],
                   stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                   timeout=15, check=False)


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
    _replace_stale_listener()
    time.sleep(1)
    _start()
    for _ in range(20):
        time.sleep(0.5)
        if current_health() is not None:
            return True
    return False


if __name__ == "__main__":
    raise SystemExit(0 if ensure_running() else 1)
