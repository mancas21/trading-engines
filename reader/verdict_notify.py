"""Utilidad de envío Telegram del reader — la única implementación del envío.

DOCTRINA 2026-11-28
===================
El watcher de cambios de sesgo y el digest de plantilla fueron RETIRADOS
junto con el gate: este repo es de solo lectura y análisis, no notifica
señales ni sesgos. Lo que queda aqui es el CAMINO de envío (creds + POST a
la Bot API) que reusan `phase_brief.py`, `automation/` y las pruebas — una
sola implementación, sin copiar el token a otro sitio.

Las credenciales se leen del .env del puente (el mismo que usa ATAS al
abrirse a propósito). NUNCA se escriben ni se imprimen.

Uso:
  python verdict_notify.py --test     # enviar un mensaje de prueba
"""
from __future__ import annotations

import argparse
import json
import re
import sys
import urllib.request
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent

# Host FIJO de la Bot API: el envío no puede apuntar a ningún otro sitio.
# El token y el chat se validan antes de tocar la URL: un token con caracteres
# de URL no puede interpolar host ni path.
_TG_HOST = "api.telegram.org"
_TG_TOKEN_RE = re.compile(r"^\d{6,}:[A-Za-z0-9_-]{20,}$")
_TG_CHAT_RE = re.compile(r"^-?\d{1,16}$")

# 2026-10-11 — DESACOPLADO de quant-alert-engine (retirado del repo entero).
# El .env del puente es el canónico: TELEGRAM_TOKEN/TELEGRAM_CHAT_ID.
# `load_env` acepta ambas grafias (con y sin doble underscore).
_ENV_CANDIDATES = (
    ROOT / "atas-bridge" / ".env",      # preferido: el puente es quien notifica
    HERE / ".env",
)


def load_env() -> dict:
    """Lee el primer .env disponible. NUNCA lo escribe ni lo imprime."""
    out: dict = {}
    for env_path in _ENV_CANDIDATES:
        if not env_path.exists():
            continue
        for line in env_path.read_text(encoding="utf-8", errors="replace").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, _, v = line.partition("=")
            out[k.strip()] = v.strip().strip("'\"")
        if out:
            break
    return out


def telegram_creds():
    env = load_env()
    tok = env.get("TELEGRAM__TOKEN") or env.get("TELEGRAM_TOKEN") or ""
    cid = env.get("TELEGRAM__CHAT_ID") or env.get("TELEGRAM_CHAT_ID") or ""
    return tok, cid


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    """El envío va a UN host fijo: un redirect no puede mover el POST."""
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def send(text: str) -> tuple[bool, str]:
    tok, cid = telegram_creds()
    if not _TG_TOKEN_RE.match(tok or ""):
        return False, "TELEGRAM_TOKEN invalido o ausente"
    if not _TG_CHAT_RE.match(str(cid or "")):
        return False, "TELEGRAM_CHAT_ID invalido o ausente"
    # Host constante + token validado + https fijo + sin redirects: la única
    # variable libre es el texto del mensaje, que va en el cuerpo JSON.
    url = f"https://{_TG_HOST}/bot{tok}/sendMessage"
    body = json.dumps({"chat_id": cid, "text": text,
                       "disable_web_page_preview": True}).encode()
    try:
        req = urllib.request.Request(
            url, data=body, method="POST",
            headers={"Content-Type": "application/json"})
        opener = urllib.request.build_opener(_NoRedirect)
        with opener.open(req, timeout=15) as r:
            j = json.loads(r.read().decode())
        return bool(j.get("ok")), (j.get("description") or "ok")
    except Exception as e:
        return False, f"{type(e).__name__}: {str(e)[:80]}"


def do_test() -> int:
    ok, why = send("prueba de envío del reader (verdict_notify, utilidad de envío)")
    print("enviado" if ok else f"FALLO: {why}")
    return 0 if ok else 1


def main() -> int:
    ap = argparse.ArgumentParser(description="envío Telegram del reader")
    ap.add_argument("--test", action="store_true", help="enviar mensaje de prueba")
    args = ap.parse_args()
    if args.test:
        return do_test()
    ap.print_help()
    return 0


if __name__ == "__main__":
    sys.exit(main())
