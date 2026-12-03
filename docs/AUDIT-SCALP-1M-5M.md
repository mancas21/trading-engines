# Auditoría de scalping SOLUSDT 1m / 5m

**Fecha:** 2026-11-29 · **Estado:** solo backtest, **sin órdenes reales**, sin cambios en el bot de testnet.
**Datos:** Binance USDⓈ-M SOLUSDT, **1.531.805 velas 1m** y **306.361 velas 5m**, 2024-01-01 → 2026-11-29 (descargadas de `fapi.binance.com`; el 5m se agrega del 1m).
**Costes:** 0,04 % por lado (0,08 % ida y vuelta), verificado en `fee_open`/`fee_close` de cada trade. Stake 1.000 USDT, 1 operación abierta, wallet 10.000.
**Ventana out-of-sample:** 2026-01-01 → 2026-11-29 (el periodo 2024–2025 se usó para diseñar/probar).

---

## 1. Resultado

**No hay edge de scalping con señales puramente OHLCV.** Las tres hipótesis probadas pierden dinero en 1m y en 5m, dentro y fuera de muestra. La causa no es el stop ni la salida: es que **la señal genera menos de 1 pb bruto por operación mientras la comisión cuesta 8 pb**.

| Estrategia | TF | Trades | Win % | Neto % | Max DD % |
|---|---|---:|---:|---:|---:|
| ScalpMR (reversión VWAP) | 1m | 0 | — | 0,00 | 0,00 |
| ScalpMO (cruce EMA + volumen) | 1m | 3.886 | 37,7 | **−29,58** | 29,63 |
| ScalpVR (reclaim VWAP) | 1m | 3.294 | 32,1 | **−26,26** | 26,27 |
| ScalpMR5 | 5m | 0 | — | 0,00 | 0,00 |
| ScalpMO5 | 5m | 985 | 46,9 | −8,84 | 8,95 |
| ScalpVR5 | 5m | 750 | 43,6 | −7,33 | 7,38 |
| ScalpMOHold (solo ROI/stop) | 1m | 3.419 | 51,3 | −28,17 | 28,49 |
| ScalpVRHold (solo ROI/stop) | 1m | 2.787 | 50,1 | −27,74 | 27,74 |
| ScalpMO5Hold | 5m | 963 | 49,2 | −9,30 | 9,67 |
| ScalpVR5Hold | 5m | 693 | 51,5 | **−5,15** | 5,25 |

### Out-of-sample 2026

| Estrategia | TF | Trades | Win % | Neto % | Max DD % |
|---|---|---:|---:|---:|---:|
| ScalpMO | 1m | 1.308 | 34,6 | −9,76 | 9,77 |
| ScalpVR | 1m | 1.123 | 25,4 | −8,71 | 8,72 |
| ScalpMO5 | 5m | 350 | 42,9 | −3,91 | 3,92 |
| ScalpVR5 | 5m | 282 | 38,3 | −2,95 | 3,01 |
| ScalpMO5Hold | 5m | 334 | 49,1 | −4,38 | 4,55 |
| ScalpVR5Hold | 5m | 254 | 50,4 | **−2,73** | 3,05 |

**Todas negativas fuera de muestra.** ScalpMR no llega a operar ni una vez: en 1m/5m la combinación RSI7 < 25 + precio bajo VWAP + EMA9 > EMA21 + volumen > 1 nunca se da.

---

## 2. La causa: costes, no señal

Desglose de comisiones sobre el resultado neto (periodo completo):

| Estrategia | Neto USDT | Comisiones | Bruto (sin fees) | Bruto/trade | Fee/trade |
|---|---:|---:|---:|---:|---:|
| ScalpMO 1m | −2.958,01 | 3.106,74 | +148,73 | **+0,038** | 0,800 |
| ScalpVR 1m | −2.626,30 | 2.633,40 | +7,10 | **+0,002** | 0,800 |
| ScalpMO5 | −883,59 | 787,43 | −96,16 | −0,098 | 0,799 |
| ScalpVR5 | −732,78 | 599,52 | −133,25 | −0,178 | 0,799 |
| ScalpMOHold 1m | −2.817,38 | 2.733,29 | −84,09 | −0,025 | 0,799 |
| ScalpVR5Hold | −515,34 | 554,02 | +38,68 | **+0,056** | 0,800 |

Incluso en el mejor caso (ScalpVR5Hold) la ventaja bruta es **0,056 USDT por operación** frente a **0,80 USDT de comisión**: haría falta multiplicar la señal por ~15 para solo empatar. En 2026 ese mismo variante ya es bruto negativo (−0,27/trade).

**Por qué empeora quitar la salida por señal:** en ScalpMO 1m las salidas por `exit_signal` suman −3.442,60 en 3.320 trades (−1,04/trade), mientras que las salidas por ROI suman +1.195,60. Al desactivar la señal de salida, esas pérdidas se convierten en stops: 1.412 stops por −9.568,10. El resultado neto no mejora (−29,58 % → −28,17 %).

**Conclusión mecánica:** con 0,08 % de coste de ida y vuelta, cualquier scalping necesita un edge bruto sostenido **> 8 pb por operación**. Aquí el edge observado es ≤ 1 pb y ni siquiera es estable en el tiempo. Además, el backtest **no modela slippage**: en 1m, un solo tick de deslizamiento por lado empeora todos estos números.

---

## 3. Checklist de auditoría

| Punto | Veredicto | Detalle |
|---|---|---|
| Look-ahead / repintado | **OK** | Indicadores calculados sobre la vela cerrada; freqtrade rellena en la apertura de la vela siguiente. `startup_candle_count = 200` para EMA50/VWAP. |
| Costes | **OK (parcial)** | Comisiones incluidas y verificadas. Funding **no incluido** (operaciones de minutos, coste despreciable frente a la comisión). Slippage **no modelado**: crítico en 1m. |
| Sesgo de selección | **Problema** | Tres hipótesis diseñadas después de ver el backtest de 1h; 10 variantes probadas → penalización por pruebas múltiples. No se probaron otros pares. |
| Overfitting | **Problema** | Ninguna variante es positiva; la "mejor" (ScalpVR5Hold) es bruto +0,056/trade en muestra y negativa en 2026. |
| Fuera de muestra | **OK (limitado)** | 2026-01 → 2026-11 no se usó para diseñar; 254–1.308 trades, suficientes para descartar edge, no para afirmar uno. |
| Outliers | **Problema** | En las variantes "hold" las pérdidas están en los stops (−9.568 en 1.412 trades), no en un par de eventos. |
| Fills realistas | **Problema** | A 1m, llenar siempre al open de la vela siguiente sin profundidad ni slippage es optimista; el edge bruto es demasiado pequeño para sobrevivir a eso. |

---

## 4. Veredicto y siguiente paso

1. **No ejecutar scalping 1m/5m en vivo**, ni en testnet con estas reglas: todas las variantes pierden dinero fuera de muestra y la ventaja bruta es insignificante frente a la comisión.
2. Para que un scalping tenga alguna oportunidad haría falta **información que estos datos no contienen** (CVD, footprint, profundidad del libro, agresor de los trades) y/o **comisiones maker** en lugar de taker. El edge tendría que ser > 8 pb brutos por operación de forma estable.
3. Si quieres, el siguiente experimento útil es un **scalping con datos de libro/tape** (los mismos queues que usa el grid neutral) en lugar de EMA/RSI sobre OHLCV; o probar **5m/15m con menos rotación** para bajar el impacto de la comisión.

---

## Archivos creados

| Ruta | Contenido |
|---|---|
| `user_data/strategies/ScalpMR.py`, `ScalpMO.py`, `ScalpVR.py` (+ variantes `5`, `Hold`) | 10 estrategias de scalping auditadas |
| `user_data/data/binance/futures/SOL_USDT_USDT-1m-futures.feather` | 1.531.805 velas 1m |
| `user_data/data/binance/futures/SOL_USDT_USDT-5m-futures.feather` | 306.361 velas 5m |
| `user_data/backtest_results/backtest-result-2026-11-29_18-*.zip` | 16 resultados de scalping |
| `C:\Users\Lenovo\AppData\Local\Temp\opencode\sol-rally-backtest\` | Scripts de descarga, análisis de costes y logs de cada corrida |
