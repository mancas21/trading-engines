# trading-engines — datos y análisis de solo lectura

**Doctrina vigente:** este repo recopila fuentes de mercado y ofrece herramientas de lectura/análisis. No ejecuta órdenes ni contiene un bot de trading.

Fuentes retenidas: `market-data-bridge/` para datos no-chart de Binance Futures (DOM, trades/CVD, liquidaciones, funding/OI), `scanner-engine/` para cobertura multi-venue, CoinGecko/Yahoo como referencias de precio cuando correspondan, y **TakeProfit como única fuente de charts**. El reader y el brief horario no consumen velas ni reconstruyen estructura de chart.

| Carpeta | Función | Entrada |
|---|---|---|
| `market-data-bridge/` | Servicio neutral Binance Futures: DOM, trades/CVD, liquidaciones, funding/OI | `:8000`; `server.py`, watchdog |
| `scanner-engine/` | Colector multi-venue read-only | `:8090` `/health`, `/features`, `/rank` |
| `reader/` | Snapshot de feeds no-chart, brief horario 24h y monitor de 15 min con alertas de precio (TZ COT); no calcula estructura de velas | `live_reader.py`, `phase_brief.py`, `monitor_15m.py` |
| TakeProfit | Única fuente autorizada de charts/estructura visual; lectura independiente del snapshot CLI; borrador de indicador Indie de estructura | Plataforma TakeProfit, `reader/jup_estructura.indie.py` |
| `backtest_prompts100/` | Análisis histórico | `run_all.py` |
| `automation/` | Health checks y utilidades de lectura | `health_check.py` |
| `deploy/vps/` | Kit de despliegue 24/7 en VPS Linux: units systemd, instalador y verificación | `install.sh`, `check.sh` |
| `docs/` | Auditorías y referencias históricas | — |
| `scripts/` | Watchdogs de los servicios retenidos | `engines_watchdog.ps1` |

## Servicios

1. **Binance market data** (`:8000`): `market-data-bridge/server.py`; solo datos no-chart.
2. **Scanner** (`:8090`): `scanner-engine/launch_scanner.vbs`; cobertura y features multi-venue.
3. **Reader**: `live_reader.py` reúne Binance, scanner y CoinGecko sin OHLCV; `phase_brief.py` resume ticker 24h + scanner.
4. **Charts**: solo TakeProfit. Si no se puede leer el chart actual de TakeProfit, declararlo no disponible; no sustituirlo por velas de Binance ni otra plataforma.

El servicio Binance consulta feeds públicos y etiqueta cada respuesta como `binance_futures*`; no representa datos de ATAS. No reactives QAE ni dependencias retiradas. Los análisis históricos/backtests pueden leer velas, pero eso no las convierte en una fuente de chart del pipeline live.

## Credenciales

Los `.env` reales están ignorados por git. La configuración compartida de notificaciones vive en `market-data-bridge/.env`; nunca versionar ni revelar su contenido.
