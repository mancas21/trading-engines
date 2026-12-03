# Auditoría del harness multi-par (`MUILTIPAIR-STRATEGY-HARNESS`)

**Fecha:** 2026-11-30 · **Estado:** solo backtest, sin órdenes reales, sin cambios en el VPS.

## 1. Qué contiene el paquete

| Archivo | Función |
|---|---|
| `...dua1qvdvj...py` | **MultiPairReversion**: reversión multi-par con umbrales por percentiles rolling y reloj de swing adaptativo |
| `...ydh9k9zle...py` | **RegimeMPR**: misma idea con capa de régimen (TREND_UP/DOWN, RANGE, TRANSITION, CHAOS, SQUEEZE) |
| `...2zjz6w98m...py` | `regime.py`: clasificador causal (ER, z-score de deriva, percentil de vol, histéresis) |
| `...m4ah2ksoo...py` | `regime_diagnostics.py`: retornos forward por régimen (evaluación, no señal) |
| `...ktqwmtk24...py` | `calibration_check.py`: duración de swings por par |
| `...b9j1gvofb...py` | snippet para agrupar resultados por `enter_tag` |
| dos `.sh` | gates de lookahead/recursividad, backtest IS/OOS y A/B |
| `.json` | config: 12 pares, max 8 trades, futures, leverage 1 |
| `.csv` | tabla de gates: lookahead 0, recursividad 0, >200 trades, ≥60 % pares rentables, PF OOS>1,25, degradación <35 %, DD<25 %, PnL short aparte |

---

## 2. Arreglos necesarios para que corriera

1. **`regime.py`**: `ta.BBANDS(nbdevup=2)` falla en TA-Lib por tipos enteros → `2.0`.
2. **Filtro BTC**: al procesar BTC como par informativo, `merge_asof` colisionaba y dejaba `btc_ok` con sufijos (`KeyError`). Se omite el gate para el propio BTC y se asegura la columna en ambas estrategias.
3. **`startup_candle_count=2600`** de RegimeMPR supera el límite de freqtrade (5×500 velas) → 2400.
4. **BTC 1d**: el clasificador pide 2400 velas diarias de calentamiento; se descargó BTC spot desde 2017-08 y se guardó como `BTC_USDT_USDT-1d-futures.feather` (futures solo empieza en 2019).

Estos son arreglos de entorno/compatibilidad, **no cambios de señal**.

---

## 3. Datos y corridas

- 12 pares USD-M futures 1h (SOL, JUP, AVAX, LINK, ARB, OP, INJ, SUI, TIA, WIF, PYTH, SEI), 24k–34k velas cada uno desde 2024 o antes, más funding real y BTC 1d.
- Costes: **0,04 % por lado** (`--fee 0.0004`), verificados en los trades.
- IS `20240131-20250630`, OOS `20250701-20261030`, sin tocar parámetros.

| Estrategia | Ventana | Trades | Win % | Neto % | PF | Max DD | Pares + |
|---|---|---:|---:|---:|---:|---:|---:|
| MultiPairReversion | IS | 372 | 35,5 | −19,91 | 0,75 | 21,11 % | **1/12** |
| MultiPairReversion | OOS | 306 | 38,2 | −10,39 | 0,80 | 11,44 % | **4/12** |
| RegimeMPR | IS | 619 | 36,8 | −24,28 | 0,67 | 25,84 % | **3/12** |
| RegimeMPR | OOS | 498 | 42,4 | −12,78 | 0,77 | 14,35 % | **0/12** |

---

## 4. Gate table del propio harness

| # | Criterio | MPR | RegimeMPR |
|---|---|---|---|
| 1 | lookahead-analysis = 0 | ✅ **No bias detected** (0/20) | ✅ **No bias detectado** (0/20) tras sustituir el reloj adaptativo por un time-stop fijo |
| 2 | recursive-analysis = 0 | ✅ **0 exacto** al startup de 1700 (antes 1,304 % → 4,098 %) | ✅ **0 exacto** al startup de 1700 |
| 3 | >200 trades | ✅ 372 / 306 | ✅ 619 / 498 |
| 4 | ≥60 % pares rentables | ❌ 1/12 IS, 4/12 OOS | ❌ 3/12 IS, **0/12 OOS** |
| 5 | PF OOS > 1,25 | ❌ 0,80 | ❌ 0,77 |
| 6 | Degradación IS→OOS <35 % | OOS "mejora" (−19,91→−10,39), pero ambas negativas: no es señal de calidad | igual (−24,28→−12,78) |
| 7 | Max DD <25 % | ✅ 21,11 / 11,44 | ❌ 25,84 en IS |
| 8 | PnL short aparte | ❌ −20,5 IS / −8,1 OOS (2 trades) | ✅ +3,9 IS / **+265,4 OOS** (56/50 trades) |

**Solo 2 de 8 criterios se cumplen de forma clara** (trades y drawdown de MPR), y los que importan fallan: lookahead de RegimeMPR, recursividad de ambos, pares rentables y profit factor.

**Corrección:** la histéresis **no** es el leak. `ffill` propaga pasado hacia adelante y `cumcount()` numera los runs en orden de aparición: ambos son causales. Verificado truncando el futuro en 60 barras de SOL: **0/60 cambian de régimen**; y en la barra marcada de TIA no cambia ninguna columna. La causa real es `min_periods` en los percentiles rolling. Hipótesis inicial descartada: la causa más probable era la histéresis del clasificador (`regime.py:129–132`): `run_len >= confirm_bars` se calcula sobre la serie completa y luego `raw.where(ok).ffill()` rellena los runs cortos hacia atrás con el estado aceptado anterior. Ese relleno usa conocimiento de que el run iba a ser corto (información futura). El propio harness advertía que los percentiles rolling eran el punto más delicado; aquí el problema está en la capa de régimen.

---

## 5. Por qué no funciona

**Lado long destruye el resultado:**
- MPR OOS: long 304 trades **−1.031,1**, short 2 trades −8,1.
- RegimeMPR OOS: long 448 trades **−1.543,5**, short 50 trades **+265,4**. El único segmento con edge es el short en TREND_DOWN (`td_rally`), y es insuficiente para compensar.

**El régimen más usado es el que pierde:** en RegimeMPR OOS, `tr_revert` (TRANSITION) acumula 416 trades y **−1.375,2**. `td_rally` (short) suma +265,4; `tu_pullback` cambia de +352,0 en IS a −203,5 en OOS. `rg_revert` apenas opera (2 trades).

**El clasificador no valida sus propias suposiciones** (`regime_diagnostics.py` sobre SOL/JUP):
- TREND_UP/DOWN solo el 1–3 % de las velas; el 75–80 % del tiempo está en RANGE/TRANSITION/CHAOS/SQUEEZE.
- "CHAOS es más volátil que RANGE": **1,22× en SOL y 1,06× en JUP**, frente al >1,3× que el propio harness esperaba.
- La dirección del régimen se invierte entre pares: TU−TD a 72 h da **t=+5,13 en SOL** y **t=−2,59 en JUP**.
- La reversión `r_rsi<0,15` en CHAOS parecía la única con edge (t naive 8,79 SOL / 6,00 JUP), pero esos t usan labels de 48 h **solapados**. Corregido con muestreo no solapado y Newey-West: SOL t=2,08 / NW=2,63 (n_indep=28), JUP t=1,50 / NW=1,86 (n_indep=19). Ni la prohibición de CHAOS ni la idea de que sea "el único bucket con edge" están demostradas. El t naive de TU vs TD (7,14 en SOL) cae a 0,63 (p=0,54) con el mismo corrección.

---

## 6. Paso 1: arreglo del aparato de medida (sin tocar la tesis)

Según el protocolo acordado, solo se corrige la instrumentación:

- `pct_rank`: `min_periods = window` (ventana completa o NaN), en `regime.py` y en `MultiPairReversion.py`.
- `W = VOL_WIN = 1440` (60 días) en ambas estrategias; `W_MIN=400` eliminado.
- `swing_clock`: `min_periods = lookback` (12 swings completos o NaN).
- `startup_candle_count = 1700` en ambas (`1440 + 250 < 1700`).
- `regime_diagnostics.py`: t-stats con muestreo no solapado cada 48 h y Newey-West(lags=48), más versión no solapada del test TU vs TD.
- `validation/find_leak.py`: bisect full vs truncado por columna en la barra TIA y test de 60 barras SOL.

Resultado del diagnóstico corregido: el "edge" de CHAOS pasa de t=7,73 a t_no-solapado=2,08 / NW=2,63 en SOL y de 5,37 a 1,50 / 1,86 en JUP; TU vs TD de t=7,14 a t=0,63 (p=0,54). La volatilidad CHAOS/RANGE queda en 1,19× (SOL) y 1,30× (JUP), en el límite, no 1,3× claro.

**Segunda ronda de arreglos (aparato):**

- La desviación de `r_disc` (4,098 %) venía de la semilla de la EMA200, no de `min_periods`: en la barra 2025-06-01, con 1700 velas `r_disc=0,08819` y con 1999 `0,08472`. Se sustituyeron **EMA21/50/200 por SMA** (ventana finita) en ambas estrategias → **recursive-analysis = 0 exacto** al startup de 1700 en las dos.
- El bisect del lookahead de RegimeMPR: sin gate BTC → sigue sesgada; sin protecciones → sigue; sin `custom_stake_amount` → sigue; sin `custom_stoploss` → 3 sesgadas; **sin `custom_exit` → 0 sesgadas**. Dentro de `custom_exit`: sin los chequeos de régimen → sigue (1); con reloj fijo y sin `self._last(pair)` → **0**.
- El culpable es el **reloj adaptativo**: usaba pivotes con ventana centrada (`swing_clock` miraba k velas futuras y luego aplicaba `shift(k)`) y `get_analyzed_dataframe().iloc[-1]`. Se reescribió `swing_clock` con ventana solo pasada y se sustituyó `.iloc[-1]` por búsqueda por fecha en un dataframe cacheado. Aun así RegimeMPR sigue con **2 entradas sesgadas**.

**Cierre del Paso 1 (con autorización para tocar el reloj de salida):**

El reloj adaptativo se sustituyó por un **time-stop fijo de 480 h** en `custom_exit` (se conserva `no_follow_through` a 7 días con pérdida >2 %). No es un ajuste de umbral de entrada. Resultado:

| Gate | MPR | RegimeMPR |
|---|---|---|
| lookahead-analysis | ✅ 0/20 sesgadas | ✅ **0/20 sesgadas** (antes 2) |
| recursive-analysis | ✅ 0 exacto | ✅ 0 exacto |

**Ambas estrategias tienen el aparato limpio.** Comparación antes/después del cambio de reloj en RegimeMPR:

| RegimeMPR | IS | OOS | PF OOS | Pares + OOS |
|---|---:|---:|---:|---:|
| Reloj adaptativo (con leak) | −24,28 % | −12,78 % | 0,77 | 0/12 |
| **Time-stop fijo (gate limpio)** | **−30,47 %** | **−16,26 %** | 0,72 | 1/12 |

Quitar el leak **empeora** el resultado: el reloj adaptativo estaba recortando pérdidas, aunque lo hiciera con una dependencia de ventana inaceptable. Con el reloj fijo, 415 longs OOS pierden −1.741,2 y los 41 shorts ganan +115,0; `tr_revert` sigue concentrando 388 trades y −1.588,5. La dirección sigue siendo la variable de primer orden.

**El OOS está quemado:** haber identificado `td_rally` (+115 en OOS) dentro del propio OOS lo convierte en una hipótesis nueva, no en evidencia. No se pasa al pre-registro de H1, no se escribe v4 y no se hace hyperopt sin datos nuevos.

---

## 7. Veredicto

**No pasa el harness por economía, ya no por instrumentación.** Con el aparato limpio (lookahead 0/20 y recursive 0 en ambas), ninguna estrategia llega a PF>1,25 ni a ≥60 % de pares rentables. RegimeMPR con reloj fijo gana en solo 1/12 pares en OOS. La capa de régimen no añade valor: concentra el 85 % de las operaciones en TRANSITION, el peor bucket, y lo hace con tamaño 0,4 aunque es un estado de "no sé". El único hallazgo positivo (`td_rally` short, +115 en el OOS con reloj fijo) apareció post-hoc dentro del propio OOS: es una hipótesis nueva, no evidencia out-of-sample, y requiere datos no mirados para validarse.

La conclusión de las auditorías anteriores se refuerza: los problemas no son de umbrales ni de optimización, sino de **dónde se entra y cómo se sale**. Antes de seguir, el harness debería exigir que el clasificador demuestre lo que afirma (volatilidad de CHAOS, estabilidad de dirección entre pares) y que la señal se mida en datos no usados para diseñarla.

---

## Archivos

- `user_data/strategies/MultiPairReversion.py`, `RegimeMPR.py`, `regime.py` (con los 3 arreglos de compatibilidad)
- `user_data/config_mpr.json`
- `user_data/data/binance/futures/*` (12 pares + BTC 1d), `*_funding.json`
- `validation/regime_diagnostics.py`, `calibration_check.py`
- `user_data/backtest_results/backtest-result-2026-11-30_18-*.zip` y `19-*.zip`
- `C:\Users\Lenovo\AppData\Local\Temp\opencode\sol-rally-backtest\mpr_*.txt`, `mpr_gates.py`, `mpr_diagnostics.txt`
