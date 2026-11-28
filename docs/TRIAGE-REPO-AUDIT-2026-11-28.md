# TRIAGE — Auditoría externa del repo (2026-11-28)

**Fuente:** auditoría externa del repo `mancas21/trading-engines` (GitHub),
entregada por el usuario el 2026-11-28. **Método:** cada claim verificado
contra el código real antes de aceptarlo (mismo protocolo que la auditoría
del gate: el auditor anterior acertó T1/T2 pero sobrestimó el scorecard).

---

## Veredicto por claim

### 🚨 1. Business Logic

| Claim del auditor | Veredicto | Evidencia |
|---|---|---|
| "Edge negativo probado — deploying garantizará pérdidas" | **CONFIRMADO pero YA MITIGADO por diseño** | `PLAN_REDESIGN.md`: "0 de 29 familias", OOS PF 0.994 — y TODAS esas señales están en `enabled: false`. El gate direccional fue ELIMINADO el 2026-11-13 (v3.5.0, bias NEUTRAL por construcción). `execution/` es **testnet de Binance** con `dry_run` por defecto; su propio README: "Ninguna cifra de PnL de testnet es evidencia de edge". **No existe trading real sobre señales sin edge.** |
| "Historia de fail-open / dos risk brains" | CONFIRMADO como histórico, ya corregido | Documentado en STATUS.md y arreglado; el risk_guard vigente es fail-closed (verificado). |
| "Overfitting en backtest_prompts100" | CONFIRMADO, veredicto ya registrado | La criba encontró CERO candidatos (2026-10-30); las estrategias no corren. |

### 🔓 2. Seguridad

| Claim | Veredicto | Evidencia |
|---|---|---|
| "CDP expuesto a internet — arbitrary code execution" | **REFUTADO** | `tradingview-bridge` NO es un servidor: son scripts `.mjs` locales que el agente corre contra el CDP de TradingView Desktop (localhost, mismo dominio de confianza). No hay listener, no hay exposición de red (`grep listen/createServer` vacío). |
| ".env parse frágil" | CONFIRMADO → **CORREGIDO** | `bridge_server.py` endurecido: BOM strip, comentarios, unwrapping de comillas, validación de charset de clave, descarta claves inválidas con log. |
| "200+ bare except Exception" | CONFIRMADO (393 en 226 ficheros) → **MITIGACIÓN PARCIAL, resto POR DOCTRINA** | Los fail-opens de telemetría son DELIBERADOS ("degrada, no truena" — filosofía documentada). Los paths de RIESGO ya son fail-closed (risk_guard con catches específicos de OSError). Refactorizar los 393 es churn; la regla nueva: código NUEVO usa excepciones específicas, y los paths de riesgo se auditan antes que la telemetría. |
| "f-string DDL — SQL injection" | CONFIRMADO como patrón (2 sitios), riesgo teórico → **CORREGIDO** | Identificadores eran constantes internas (no input de usuario). Ahora: whitelist estricta de nombre + rechazo de tokens de inyección en el decl (`;`, `--`, `/*`, `"`). Tests: 252 scanner + 28 reader OK. |

### 🏗️ 3. Arquitectura

| Claim | Veredicto |
|---|---|
| "Monorepo sprawl, 3 lenguajes, 7 engines" | CONFIRMADO **por diseño**: laboratorio personal evolucionado; la consolidación es decisión de proyecto, no fix puntual. El usuario ya resolvió el solapamiento QAE/scanner sacando QAE del pipeline ("solo spam"). |
| "KILL_SWITCH por fichero — usar Redis/Postgres" | **REFUTADO como flaw**: el kill switch por fichero es deliberado en un sistema single-machine single-trader — creado a mano por el humano, observable, polaridad fail-safe (existe = bloqueado). Redis añadiría infraestructura sin beneficio. Opcional: escritura atómica (tmp+rename). |
| "_archive clutter" | CONFIRMADO — tarea de limpieza P2. |
| "Windows-centric, no Docker/systemd" | CONFIRMADO **por diseño**: el sistema corre en el PC local del usuario; la variante VPS/cloud se resolvió por otra vía (TakeProfit cloud alerts). Docker no aplica al deployment actual. |

### 🧹 4. Calidad

| Claim | Veredicto |
|---|---|
| "Magic numbers en neutral_bot" | CONFIRMADO — P2 (centralizar a config). |
| "SQLite locking" | CONFIRMADO → **CORREGIDO**: WAL habilitado en los dos writers calientes (reader/verdict_recorder, scanner-engine/recorder). |
| "Logging inconsistente" | CONFIRMADO — P2 gradual (logging_setup.py existe; adoptar donde falte). |

---

## Correcciones aplicadas (2026-11-28)

1. **WAL** en `reader/verdict_recorder.py` y `scanner-engine/recorder.py` — elimina el riesgo `database is locked` entre reader/cron/supervisor.
2. **Whitelist DDL** en ambos migradores — identificadores validados, tokens de inyección rechazados. Corrige el fallo del primer intento (el decl legítimo `INTEGER NOT NULL DEFAULT 0` — ahora el criterio es rechazo de tokens peligrosos, no whitelist de keywords).
3. **`.env` parse endurecido** en `bridge_server.py`.

Tests: 252 scanner + 28 reader OK tras los cambios.

## Pendiente (registrado, no ejecutado)

- **Auditoría de excepts en paths de riesgo/execution** (los de telemetría quedan por doctrina).
- **Limpieza de `_archive/`** y consolidación de lanzadores.
- **Centralizar los magic numbers de `neutral_bot.py`** a config validada.
- **Logging estructurado** en los módulos que aún usan print().

## La corrección más importante al auditor

El claim inicial — *"Deploying this system will mathematically guarantee losses over time"* — describe un sistema que **no existe**: no hay trading real sobre señales sin edge. El flujo real es: testnet con dry-run por defecto, gate direccional eliminado, alerts cloud solo de niveles estadísticos, y TODO el edge medido documentado como negativo/inexistente en los propios ficheros que el auditor leyó. La auditoría confirmó la autocrítica del repo, no un defecto oculto.
