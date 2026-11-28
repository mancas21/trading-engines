# PLAN — carta del repo (solo lectura y análisis)

**Vigente desde 2026-11-28.** Este fichero ya no es una lista de trabajo de
motores: es la carta constitucional del repo. Lo que contradiga esta carta se
retira, no se arregla.

## 1. Doctrina

1. **Este repo es de SOLO LECTURA y ANÁLISIS.** Ningún bot, ninguna
   estrategia, ningún gate y ninguna regla vive aquí. No hay ejecución de
   órdenes, ni señales, ni puntuaciones, ni capas que decidan sesgo.
2. **Solo fuentes de información**: colector multi-venue, puente de datos
   ATAS (cerrado), lectores multi-fuente, briefs a Telegram (lectura,
   nunca señal), baterías de backtest como análisis histórico.
3. **TradingView se fue para siempre** (commit `8dc2391`).
4. **ATAS queda pero permanece cerrado.** El puente y su exportador C# se
   conservan para poder abrirlo a propósito y que emita data; nada lo
   arranca solo ni consume sus señales (ya no hay reglas que consumir).
5. Lo retirado vive SOLO en el historial de git. Reintroducirlo exige
   rehacer la doctrina con el usuario, nunca "reactivar" código viejo.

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
| Bridge: `signal_engine.py`, `rules.json`, `event_blackout.py`, `/quant-alert` + buffer QAE, REGLAS en tarjeta | BORRADO; la tarjeta conserva solo secciones de datos (tape/DOM/CVD) |
| `automation/bias_alert.py` | BORRADO (alerta direccional, descendiente del gate) |
| `PLAN_REDESIGN.md`, `STATUS.md` | BORRADOS; esta carta los sustituye |

## 3. Lo que SÍ corre (y qué NO)

Corre: scanner colector (`:8090`), bridge de datos (`:8000`), supervisor del
reader (hijo único: brief de fases), openmarket-brief (por cron/demanda),
watchdogs de esas piezas + git sync.

NO corre ni volverá a correr: bots de ejecución, motores de señales,
notificadores de sesgo, vigilancias tempranas, grabadores de veredictos.

## 4. Reglas de vida del repo

- Las fuentes nuevas se agregan como **módulos de lectura** (patrón
  `reader/coinglass.py`, `reader/polymarket_direct.py`): host fijo, params
  validados, key por .env, sin lógica de señal.
- Los briefs (phase_brief, openmarket-brief) son **lectura mecánica o
  sintetizada**; ninguna línea sugiere entrada ni sesgo.
- El ledger del scanner es una **medición** (direction=0, candidate=0 para
  siempre); su `/rank` es evidencia cruda, no convicción.
- Si se mide algo nuevo (episodios, correlaciones, estadísticas de piso), se
  hace como script de análisis read-only, no como motor.
- El motor de validación formal vive FUERA (`Documents/backtest-system`);
  `scanner-engine/backtest_link.py` solo lee artefactos, nunca decide.

## 5. Historia (referencias)

Las justificaciones de cada retirada están en `docs/` (AUDIT-*, TRIAGE,
PROTOCOL-SHADOW, BACKTEST-SYSTEM-LINK) y en el historial de git. Los
veredictos de medición: reglas del scanner 1/2/4 DROP (cero edge bruto,
coste-driven), Reglas 6/7 del gate eliminadas tras test §5.7 NO VALIDADO,
QAE "solo spam", early-watch RETIRADA (régimen invertido), strategies/
archivadas por OOS.
