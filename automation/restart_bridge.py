#!/usr/bin/env python3
"""Restart the Binance market-data service when its local health endpoint fails.

Use:
    python restart_bridge.py --once
    python restart_bridge.py --loop
"""

import json
import subprocess
import sys
import time
import urllib.request


BRIDGE_URL = "http://127.0.0.1:8000/health"
BRIDGE_SCRIPT = r"C:\Users\Lenovo\trading-engines\market-data-bridge\server.py"
BRIDGE_DIR = r"C:\Users\Lenovo\trading-engines\market-data-bridge"


def bridge_alive():
    try:
        with urllib.request.urlopen(BRIDGE_URL, timeout=8) as r:
            return r.status == 200 and json.loads(r.read()).get("service") == "binance-market-data"
    except Exception:
        return False


def restart_bridge():
    print(f"[{__import__('datetime').datetime.now():%d/%m/%Y %H:%M:%S}] Market-data service unhealthy. Running watchdog...")
    try:
        proc = subprocess.Popen(
            [sys.executable, "watchdog.py"],
            cwd=BRIDGE_DIR,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP | subprocess.DETACHED_PROCESS,
        )
        print(f"  Watchdog launched with PID {proc.pid}")
        return True
    except Exception as e:
        print(f"  ERROR launching watchdog: {e}")
        return False


def main():
    import argparse

    parser = argparse.ArgumentParser(description="Watchdog del servicio de datos Binance")
    parser.add_argument("--once", action="store_true", help="Verificar una vez y salir")
    parser.add_argument("--loop", action="store_true", help="Bucle cada 60s")
    args = parser.parse_args()

    if args.once:
        if bridge_alive():
            print("Bridge :8000 responde OK")
            return 0
        else:
            print("Bridge :8000 NO responde. Intentando reinicio...")
            return 0 if restart_bridge() else 1
    elif args.loop:
        print("Watchdog del bridge iniciado (Ctrl+C para salir)")
        try:
            while True:
                if not bridge_alive():
                    restart_bridge()
                time.sleep(60)
        except KeyboardInterrupt:
            print("\nDetenido por el usuario")
        return 0
    else:
        parser.print_help()
        return 1


if __name__ == "__main__":
    import datetime
    sys.exit(main())