# Auditoría SOLRallyCatcher V2 (`rally-strategy-2-sol`)

**Fecha:** 2026-11-29 · Archivo: `Qwen_python_20261129_287bnrhro-rally-strategy-2-sol.py`
**Condiciones idénticas a la auditoría V1:** SOLUSDT 1h, 54.419 velas (2020-09-14 → 2026-11-29), wallet 10.000, stake 1.000, 1 operación, fee 0,04 % por lado. OOS = 2026-01-01 → 2026-11-29.
**Estado:** solo backtest; sin cambios en producción.

---

## 1. Resultado: V2 es peor que V1

| Variante | Trades | Win % | Neto % | Max DD % |
|---|---:|---:|---:|---:|
| **V1 original** (auditoría anterior) | 469 | 72,9 | **−42,57** | 43,16 |
| **V2 original** (archivo adjunto) | 608 | 64,0 | **−66,45** | 68,00 |
| V2 + `startup_candle_count=200` | 608 | 64,0 | −66,45 | 68,00 |
| V2 + `use_custom_stoploss=True` | 608 | 59,7 | **−76,67** | 78,07 |
| V2 con el stop de V1 (−15 %) | 493 | 69,2 | −49,76 | 50,98 |

### Out-of-sample 2026

| Variante | Trades | Win % | Neto % | Max DD % |
|---|---:|---:|---:|---:|
| V1 | 96 | 69,8 | **−11,63** | 11,82 |
| V2 | 120 | 61,7 | −11,72 | 15,23 |
| V2 + custom stoploss | 122 | 61,5 | −11,87 | 15,25 |

**V2 no mejora nada fuera de muestra y empeora mucho dentro de muestra.** Las "optimizaciones" del docstring (RSI < 45, MACD < 0,05, EMA200 ×1,05, VWAP ×1,05) solo consiguen más entradas y más stops.

---

## 2. Por qué empeora

Desglose de salidas de V2 en el periodo completo:

| Motivo de salida | Trades | PnL total | Medio |
|---|---:|---:|---:|
| `trailing_stop_loss` | 343 | +15.880,20 | +46,30 |
| `exit_signal` | 53 | +2.944,30 | +55,55 |
| `stop_loss` (−12 %) | **211** | **−25.463,10** | −120,68 |
| `force_exit` | 1 | −6,40 | — |

Comparación con V1: 122 stops por −18.379,63. V2 tiene **73 % más stops** y pierde 7.083 USDT más en ellos. Aunque los trailing winners son más (343 vs 318), no compensan.

Por año: 2021 −1.590,30; 2022 −3.322,80; 2023 +749,90; 2024 −522,70; 2025 −383,40; 2026 −838,90. El único año claramente positivo sigue siendo 2023.

### El `custom_stoploss` está muerto en el código original

El método `custom_stoploss` (líneas 130–146) define una protección escalonada (5 % / 8 % / 15 %), pero la clase **no fija `use_custom_stoploss = True`**; freqtrade usa el valor por defecto `False`, así que el método nunca se ejecuta. Al activarlo expresamente en la variante de auditoría, el resultado empeora de −66,45 % a **−76,67 %**: los stops no bajan (211, −25.463,10 idénticos) pero el trailing de los ganadores cae de +15.880 a +14.858. La "protección dinámica" recorta ganancias sin evitar pérdidas.

### Aislamiento del efecto

Con el stop de V1 (−15 %) pero las entradas de V2, el resultado es −49,76 % frente al −42,57 % de V1. Es decir, **las entradas relajadas de V2 son malas por sí mismas**, no solo por el stop más cerrado.

Funding: la estimación externa con los tipos reales da +88,92 USDT recibidos, llevando el neto a −6.733,90. No cambia la conclusión.

---

## 3. Checklist de auditoría

| Punto | Veredicto | Detalle |
|---|---|---|
| Look-ahead | **OK** | Indicadores sobre vela cerrada, fill en la vela siguiente. Sin `security()`/repintado. |
| Warmup EMA200 | **Problema → corregido** | Sin `startup_candle_count`; añadido 200 en la variante. Sin cambio en el periodo completo, sí en la comparabilidad de ventanas. |
| Costes | **OK (parcial)** | Fees incluidos y verificados. Funding no modelado por freqtrade (estimado +88,92). Sin slippage. |
| Sesgo de selección | **Problema** | Docstring línea 11: umbrales "validados" ajustando los 20 mayores rallies de 2020–2026, es decir, sobre los mismos datos evaluados. |
| Overfitting | **Problema** | Relajar umbrales para "capturar más rallies" produjo 139 trades más y −23,88 puntos de resultado. Claro caso de optimizar la métrica equivocada (captura de rallies ≠ PnL). |
| Código muerto | **Problema** | `custom_stoploss` nunca se ejecuta; `confirm_trade_entry` siempre devuelve True. |
| Fuera de muestra | **OK (limitado)** | 2026 no se usó para diseñar; V2 sigue negativo (−11,72 %) y con peor DD que V1. |
| Simetría riesgo/beneficio | **Problema** | −120,68 de stop contra +46,30 de trailing: se necesita un 72,3 % de aciertos; V2 tiene 64,0 %. |

---

## 4. Veredicto

**Descartar V2.** Es peor que V1 en todas las dimensiones que importan: −66,45 % vs −42,57 %, drawdown 68 % vs 43 %, y ninguna mejora fuera de muestra. El relato de "validado contra los top 20 rallies" optimizó cuántos rallies se capturan, no cuánto dinero se gana. Activar el stop dinámico que trae el código empeora aún más las cosas.

La conclusión de la auditoría V1 se mantiene: **sin edge demostrado, no operar esta estrategia**. Para revisarla haría falta un diseño con hipótesis fijadas antes de mirar los datos, validación walk-forward con purga/embargo y varios pares, no re-ajustar umbrales sobre el mismo historial.
