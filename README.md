# trading-engines — repo de SOLO LECTURA y ANÁLISIS

**Doctrina (2026-11-28):** este repo ya no alberga bots, estrategias, gates ni
reglas. Es una estación de lectura y análisis del mercado: solo viven aquí las
**fuentes de información** y las herramientas de análisis. TradingView se fue
para siempre. ATAS **queda pero permanece cerrado** — solo emite data cuando se
abre a propósito.

Toda la maquinaria retirada (execution/, quant-alert-engine/, strategies/,
early-engine/, vps-reader/, el motor de reglas del scanner, el gate del
reader, signal_engine/event_blackout del bridge) está en el historial de git
— último commit con ella: la conversión de 2026-11-28.

| Carpeta | Qué es | Entrada |
|---|---|---|
| `scanner-engine/` | **Colector de datos multi-venue** (Binance/OKX/Kraken/Bybit): libros + cintas → features cross-venue → ledger crudo de decision-points con retorno hacia adelante. Sin reglas, sin score, sin dirección | `:8090` `/health /rank /features /backtest` |
| `atas-bridge/` | **Puente de datos ATAS (cerrado)** + feeds Binance DOM/CVD. Recibe del exportador C# cuando ATAS se abre a propósito y sirve `/dom /cvd /indicators /state`. Sin señales ni reglas | `:8000` · `bridge_server.py` |
| `reader/` | **Lector multi-fuente + brief de fases**: live_reader (estructura de klines + macro) y phase_brief (clasificación mecánica 24h a Telegram, sin sesgo) | `phase_brief.py`, `live_reader.py` |
| `openmarket-brief/` | **Brief OpenMarket**: screen diario + tarjeta live a Telegram desde el MCP de OpenMarket (read-only, sin claves de exchange) | `om_brief.py` |
| `reader/coinglass.py` | **Fuente Coinglass** (derivados cross-exchange): funding por exchange, OI por exchange, liquidaciones 1/4/12/24h, long/short, taker, Fear & Greed. Key en `atas-bridge/.env` (`COINGLASS_API_KEY`) | `coinglass.py --board` |
| `backtest_prompts100/` | **Análisis de backtest** (histórico): batería de 100 prompts, resultados y docs. Nada corre en vivo | `run_all.py` |
| `automation/` | Ops de lectura: export CSV de reader.db, reportes, backups de DBs, health-check | `health_check.py` |
| `docs/` | Auditorías y triajes históricos (la justificación de por qué todo esto se retiró) | — |
| `scripts/` | Watchdogs y launchers de lo que SÍ corre | `engines_watchdog.ps1` |

## Lo que corre (servicios)

1. **Scanner** (`:8090`): `scanner-engine/launch_scanner.vbs` — colector puro.
2. **Bridge** (`:8000`): `atas-bridge/launch_bridge.vbs` — sirve datos; ATAS cerrado.
3. **Reader** (brief de fases): `reader/start-reader.ps1` — hijo único `phase_brief.py`.
4. **Watchdogs**: tarea "Scanner+Reader Watchdog" (relanza 1-3), "ATAS Bridge Watchdog"
   (relanza 2), "Git Sync Watchdog" (push). La tarea "Execution Watchdog" fue
   BORRADA con execution/.

## Pendiente externo

- **VPS (vps-japan)**: el servicio systemd de vps-reader sigue desplegado ahí
  evaluando reglas que ya no existen — apagarlo (`systemctl stop/disable`) es
  acción pendiente del usuario fuera de este repo.

## Secret hygiene

Los `.env` reales están git-ignored; solo `.env.example` se versionan. El
canónico es `atas-bridge/.env` (creds de Telegram que reusan reader/briefs).
`execution/.env` se conservó SOLO porque el servidor MCP de Alpaca de la
sesión lo lee — reconfigurar el MCP y borrarlo es acción pendiente del usuario.
Nunca `git add -f` un `.env`.
