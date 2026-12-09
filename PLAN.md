# PLAN — carta del repo (solo lectura y análisis)

**Vigente:** este fichero es la carta del repo. Lo que contradiga esta carta se retira, no se reactiva.

## 1. Doctrina

1. **Este repo es de SOLO LECTURA y ANÁLISIS.** Ningún bot, ninguna
   estrategia, ningún gate y ninguna regla vive aquí. No hay ejecución de
   órdenes, ni señales, ni puntuaciones, ni capas que decidan sesgo.
2. **Única fuente de charts: TakeProfit.** No sustituirla por OpenMarket,
   velas de Binance ni otra plataforma. Si el chart de TakeProfit no está
   accesible en una lectura, declararlo no disponible.
3. **Fuentes live no-chart:** `market-data-bridge` para Binance Futures
   (DOM, trades/CVD, liquidaciones, funding/OI); scanner para datos multi-venue;
   CoinGecko y Yahoo solo como referencias de precio cuando correspondan.
4. El snapshot CLI no lee OHLCV ni calcula estructura de chart. Los briefs
   horarios usan ticker 24h de Binance + cobertura del scanner, no velas.
5. **ATAS, LiveExporter, TradingView, QAE y OpenMarket no forman parte del
   pipeline operativo.** No reactivarlos ni conservarlos como fallback.
6. El repo es de solo lectura y análisis: sin órdenes, señales, gates ni scores.
## 2. Disposición ejecutada el 2026-11-28

| Componente | Destino |
|---|---|
| `execution/` (routers, neutral_bot, risk_guard, alpaca) | BORRADO + tarea "Execution Watchdog" eliminada + neutral_bot y su wrapper cmd matados en vivo |
| `quant-alert-engine/` (QAE + venv + docs QAE) | BORRADO |
| `strategies/` (3 rotaciones archivadas) | BORRADO (veredictos: capfloor muerta, smcrot overfit OOS −78.7%, ewexh OOS −44.5%) |
| `early-engine/` (detectores + SMC, shadow) | BORRADO (decisión del usuario: muere con todo) |
| `vps-reader/` | BORRADO del repo; **servicio systemd en vps-japan PENDIENTE de apagar por el usuario** |
| Scanner: `rules.json`, `rules_eval.py`, `promotion.py`, `audit_tick.py`, `rule5_candidate_test.py`, `watch_outcomes.py`, `/verdict` | BORRADO; scanner re-baseado a **colector puro** (`poll → features → record`), `/rank` crudo |
| Reader: `verdict.py` (el gate), `audit_atas.py`, `verdict_recorder.py`, `watch_early.py`, calibraciones | BORRADO; `verdict_notify.py` reducido a utilidad de envío; supervisor con hijo único `phase_brief.py` |
| Bridge: integración ATAS/exportador y utilidades asociadas | ELIMINADOS; los feeds Binance se migraron a `market-data-bridge` con procedencia explícita y watchdog propio |
| `automation/bias_alert.py` | BORRADO (alerta direccional, descendiente del gate) |
| `PLAN_REDESIGN.md`, `STATUS.md` | BORRADOS; esta carta los sustituye |

## 3. Lo que SÍ corre (y qué NO)

Componentes retenidos: `market-data-bridge` (`:8000`), scanner collector
(`:8090`), reader/briefs read-only y charting de TakeProfit. Verificar health
antes de cualquier lectura; la presencia en el repo no prueba que un proceso
esté vivo.

Fuera del pipeline: OpenMarket, ATAS/LiveExporter, TradingView, QAE, bots de
ejecución, gates, motores de alertas direccionales y ejecución de órdenes.
## 4. Reglas de vida del repo

- Las fuentes nuevas se agregan como **módulos de lectura** (patrón
  `reader/polymarket_direct.py`): host fijo, params
  validados, key por .env, sin lógica de señal.
- El brief horario `reader/phase_brief.py` resume cotización 24h y cobertura
  del scanner; no consume velas ni emite lectura de chart.
- TakeProfit es la única fuente admitida para estructura de chart. Si el acceso
  no permite leerlo, declarar el dato ausente; no usar fuentes alternativas.
- El ledger del scanner es una **medición** (direction=0, candidate=0 para
  siempre); su `/rank` es evidencia cruda, no convicción.
- Si se mide algo nuevo (episodios, correlaciones, estadísticas de piso), se
  hace como script de análisis read-only, no como motor.
- El motor de validación formal vive FUERA (`Documents/backtest-system`);
  desde 2026-12-09 este repo no contiene ningún puente ni artefacto de
  backtest: la capa live no sabe que exista.

## 5. Historia (referencias)

Las justificaciones de cada retirada están en el historial de git (los
AUDIT-* de estrategias, PROTOCOL-SHADOW y BACKTEST-SYSTEM-LINK se retiraron
del repo el 2026-12-09 por la doctrina de solo-lecturas-y-análisis). Los
veredictos de medición: reglas del scanner 1/2/4 DROP (cero edge bruto,
coste-driven), Reglas 6/7 del gate eliminadas tras test §5.7 NO VALIDADO,
QAE "solo spam", early-watch RETIRADA (régimen invertido), strategies/
archivadas por OOS.
