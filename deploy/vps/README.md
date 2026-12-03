# Despliegue VPS 24/7 — trading-engines

Stack read-only (bridge Binance Futures + scanner multi-venue + supervisor del
reader) como servicios systemd en un VPS Linux. Nada de ejecución de órdenes:
es el mismo pipeline de lectura que corre en local, pero sin depender de que
el ordenador esté encendido.

## Qué corre

| Servicio | Puerto | Qué hace |
|---|---|---|
| `trading-engines-bridge` | `127.0.0.1:8000` | DOM, trades/CVD, liquidaciones, funding/OI de Binance Futures |
| `trading-engines-scanner` | `127.0.0.1:8090` | Colector multi-venue (binance/okx/kraken/bybit), ciclo cada 15 s |
| `trading-engines-reader` | — | Supervisor con hijo único `phase_brief.py` (arranca en `--dry-run`) |

systemd sustituye a los watchdogs de Windows (`scripts/engines_watchdog.ps1`,
`market-data-bridge/watchdog.py`): `Restart=always/on-failure` es el bucle de
reanimación. Todo escucha en `127.0.0.1`; no hay nada expuesto a internet.

## Requisitos

- VPS Linux (Debian/Ubuntu o similar) con `python3` (3.10+), `git`, `sudo`
- Abrir nada: ni puertos ni firewalls de entrada. El acceso es por SSH.

## Instalación

```bash
sudo mkdir -p /opt/trading-engines && sudo chown "$USER" /opt/trading-engines
git clone https://github.com/mancas21/trading-engines.git /opt/trading-engines
cd /opt/trading-engines
sudo ./deploy/vps/install.sh
```

`install.sh` es idempotente: tras un `git pull`, re-ejecútalo para actualizar
venv y units.

Prerrequisito: el fix de portabilidad de `reader/reader_supervisor.py`
(ruta de Python hardcodeada de Windows → `sys.executable`) debe estar
fusionado antes de que el servicio `trading-engines-reader` arranque bien
en Linux.

## Verificación

```bash
./deploy/vps/check.sh
journalctl -u trading-engines-bridge -f      # log del bridge
journalctl -u trading-engines-scanner -f     # log del scanner
journalctl -u trading-engines-reader -f      # log del supervisor
```

Lectura completa desde el VPS:
`cd reader && /opt/trading-engines/.venv/bin/python live_reader.py --symbol BTCUSDT --text`

## Cómo mirarlo desde el portátil (sin exponer puertos)

Túnel SSH: los puertos del VPS aparecen en tu máquina local.

```bash
ssh -N -L 8000:127.0.0.1:8000 -L 8090:127.0.0.1:8090 usuario@tu-vps
```

## El brief horario (envío)

El hijo `phase_brief.py` arranca en `--dry-run` en el unit: produce y loguea
el brief pero no lo envía. Para activar el envío real:

1. Copia el `.env` de notificaciones (nunca versionado) a
   `market-data-bridge/.env` en el VPS con los mismos permisos que en local.
2. Edita `/etc/systemd/system/trading-engines-reader.service` y quita
   `--dry-run` del `ExecStart`.
3. `sudo systemctl daemon-reload && sudo systemctl restart trading-engines-reader`

## Actualización del código

```bash
cd /opt/trading-engines && git pull
sudo ./deploy/vps/install.sh     # re-instala venv/units y reinicia
```

## Limpieza pendiente (historial)

El repo tuvo antes un `vps-reader/` con un servicio systemd en *vps-japan*
(ELIMINADO del repo en la doctrina 2026-11-28; su apagado en el VPS quedó
pendiente para el usuario). Antes de reutilizar ese VPS, apagar el servicio
viejo: `systemctl list-units | grep -i reader` y `disable --now` si existe.
