# trading-engines — datos y análisis de solo lectura

**Doctrina vigente:** este repo recopila fuentes de mercado y ofrece herramientas de lectura/análisis. No ejecuta órdenes ni contiene un bot de trading.

Fuentes retenidas: `market-data-bridge/` para datos no-chart de Binance Futures (DOM, trades/CVD, liquidaciones, funding/OI), `scanner-engine/` para cobertura multi-venue, CoinGecko/Yahoo como referencias de precio cuando correspondan, y **TakeProfit como única fuente de charts**. El reader y el brief horario no consumen velas ni reconstruyen estructura de chart.

| Carpeta | Función | Entrada |
|---|---|---|
| `market-data-bridge/` | Servicio neutral Binance Futures: DOM, trades/CVD, liquidaciones, funding/OI | `:8000`; `server.py`, watchdog |
| `scanner-engine/` | Colector multi-venue read-only | `:8090` `/health`, `/features`, `/rank` |
| `reader/` | Snapshot de feeds no-chart, brief horario 24h y monitor de 15 min con alertas de precio (TZ COT); no calcula estructura de velas | `live_reader.py`, `phase_brief.py`, `monitor_15m.py` |
| TakeProfit | Única fuente autorizada de charts/estructura visual; lectura independiente del snapshot CLI; borrador de indicador Indie de estructura | Plataforma TakeProfit, `reader/jup_estructura.indie.py` |
| `reader/` | Snapshot de feeds no-chart y brief horario 24h; no calcula estructura de velas | `live_reader.py`, `phase_brief.py` |
| TakeProfit | Única fuente autorizada de charts/estructura visual; lectura independiente del snapshot CLI | Plataforma TakeProfit |
| `automation/` | Health checks y utilidades de lectura | `health_check.py` |
| `deploy/vps/` | Kit de despliegue 24/7 en VPS Linux: units systemd, instalador y verificación | `install.sh`, `check.sh` |
| `docs/` | Auditorías y referencias históricas | — |
| `scripts/` | Watchdogs de los servicios retenidos | `engines_watchdog.ps1` |

## Servicios

1. **Binance market data** (`:8000`): `market-data-bridge/server.py`; solo datos no-chart.
2. **Scanner** (`:8090`): `scanner-engine/launch_scanner.vbs`; cobertura y features multi-venue.
3. **Reader**: `live_reader.py` reúne Binance, scanner y CoinGecko sin OHLCV; `phase_brief.py` resume ticker 24h + scanner.
4. **Charts**: solo TakeProfit. Si no se puede leer el chart actual de TakeProfit, declararlo no disponible; no sustituirlo por velas de Binance ni otra plataforma.
5. **Feed en vivo para Indie** (VPS): ver sección siguiente.

El servicio Binance consulta feeds públicos y etiqueta cada respuesta como `binance_futures*`; no representa datos de ATAS. No reactives QAE ni dependencias retiradas. Los análisis históricos/backtests pueden leer velas, pero eso no las convierte en una fuente de chart del pipeline live.

**Backtest fuera de este repo:** el laboratorio de 100 estrategias (`backtest_prompts100/`) y los estudios one-off (HMA IS/OOS, taker-flow edge) se movieron a `backtest-system/legacy/` el 2026-12-03 y el directorio retirado de este repo el 2026-12-09 (recuperable del historial). Aquí solo queda el puente de lectura (`scanner-engine/backtest_link.py` + `backtest_verify.py`) y la documentación del enlace.

## Feed en vivo para Indie

Servidor WebSocket que publica flujo de Binance Futures al indicador de TakeProfit Indie.

- **Código:** `backtest-system/feed_ws_server.py` (repo `BACKTEST`). Corre en `vps-japan` como `indie-feed.service`, expuesto por `indie-tunnel.service` (Cloudflare quick tunnel).
- **Datos:** REST público de Binance Futures, sin claves. Un buffer por símbolo (`?symbol=SUIUSDT`), registro cada 5 s, buffer de 1.000, `replay_done` al conectar.
- **Campos:** `tape_delta_10s`, `tape_rate`, `book_imbalance_pct`, `bid_wall_px/vol`, `ask_wall_px/vol`, `funding_rate`.
- **Indicador:** `TPO and Footprint Confluence Multi`, `platform_uid=MHA2Rsh9HcFbrz8a67mY8` (v1). Compila y pasa `runtime_quick`.
- **Limitación real:** Indie **no expone el símbolo del chart** (`Context` solo da OHLCV, tiempo, índices y el objeto `chart` de dibujo; no hay `self.symbol`/`ticker`). El `DataFeed` no puede ligarse solo al par abierto: el parámetro **Flow symbol** del indicador debe coincidir con el gráfico. Si no coincide, las líneas de feed son de otro par y deben descartarse, nunca imputarse al chart.
- **URL del túnel:** un quick tunnel cambia de hostname al reiniciar; la vigente se lee de `/home/ubuntu/indie_tunnel.log`.

## Lectura de TakeProfit

TakeProfit puede tener **varios workspaces abiertos a la vez**, y es intencional: cada uno aporta widgets distintos.

- Recorrer **todas** las pestañas (`[data-testid^="workspace-tab-"]`) y leer el `widgets-grid` visible de cada una; fusionar y **atribuir cada dato a su workspace** (`Chart ✓ WS1 · Tape Δ WS2`).
- Nunca borrar, consolidar ni reordenar workspaces del usuario.
- Los ids de pestaña cambian entre lecturas: enumerarlos cada vez, no reutilizarlos.
- `TradeTape` con `0.0/s · 10s Δ 0` es *warming up*, no flujo cero.
- El ladder y P/S de `MarketDepth` son canvas: requieren `fullscreen-toggle` + screenshot, y luego restaurar.
- Un `document.title` de marketing no significa que el workspace no cargó; manda el contenido de los widgets.

## Gate y sesgo: retirados

`reader/verdict.py` fue **retirado el 28-nov-2026** y el repo quedó en modo solo lectura. Ya no se publica gate ni sesgo:

- Los briefs declaran **gate ✗ retirado** y sesgo **NEUTRAL por construcción**.
- El scanner (`:8090`) no se imputa como señal.
- No se emiten planes de entrada/stop/target (READ-ONLY).

## Credenciales

Los `.env` reales están ignorados por git. La configuración compartida de notificaciones vive en `market-data-bridge/.env`; nunca versionar ni revelar su contenido.
