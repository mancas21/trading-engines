# 20 estrategias propias de SOLUSDT — auditoría y resultados

**Fecha:** 2026-11-29 · **Estado:** solo backtest, sin órdenes reales, sin cambios en el VPS.
**Datos:** SOLUSDT 1h (54.419 velas, 2020-09→2026-11), 5m (306.361 velas, 2024-01→2026-11) y 6.880 funding rates reales de Binance (inyectados sin look-ahead mediante `funding_helper.py`).
**Costes:** 0,04 % por lado en todas las corridas. Stake 1.000 USDT, 1 operación, wallet 10.000.
**Protocolo:** hipótesis fijadas antes de medir; **2020–2024 = diseño/selección (IS)**, **2025–2026 = fuera de muestra (OOS)** para las 1h; 2024–2025 / 2026 para las 5m. Declaración: el diseño se informó de auditorías anteriores sobre los mismos datos, así que el OOS no es prístino para el proceso de ideas, aunque sí para estas 20 estrategias concretas.

---

## 1. Las 12 estrategias base

Todas comparten indicadores (EMA9/21/50/200, RSI14, MACD, ADX14, ATR14, VWAP24, ratio de volumen, máximos de Donchian y funding real) pero difieren en la hipótesis de entrada/salida y en stop/trailing.

| Estrategia | Hipótesis | TF | Trades | Neto full | **Neto IS** | **Neto OOS** |
|---|---|---|---:|---:|---:|---:|
| QS01Pullback | Pullback en tendencia (RSI<45, cerca de EMA21) | 1h | 107 | +0,63 % | **+201,90** | **−138,73** |
| QS02Breakout | Ruptura máximo 20 + volumen + ADX | 1h | 497 | −3,62 % | −508,23 | **+146,45** |
| QS03RSIReset | RSI<30 con precio sobre EMA200 | 1h | 34 | −3,14 % | −409,22 | +95,18 (14 trades) |
| QS04VWAPReclaim | Recuperación de VWAP con ADX | 1h | 708 | −3,90 % | −133,89 | −256,25 |
| QS05RangeMR | Reversión en rango (ADX<20, RSI<32) | 1h | 84 | −7,42 % | −496,09 | −246,21 |
| QS06EMACross | Cruce EMA9/21 con ADX>20 | 1h | 247 | −5,58 % | −231,40 | −326,80 |
| QS07FundingLong | Funding negativo (longs pagados) + tendencia | 1h | 139 | −4,43 % | −65,61 | −377,63 |
| QS08Donchian | Ruptura Donchian 40 | 1h | 319 | −7,13 % | −554,49 | −158,05 |
| QS09VolMomentum | Pico de volumen >2x + momentum | 1h | 375 | −8,20 % | −622,16 | −198,17 |
| QS10ATRWide | Entrada sobrevendida con trailing ancho | 1h | 1 | +0,46 % | 0 | +46,04 (1 trade) |
| QS11Breakout5m | Ruptura 5m con volumen | 5m | 2.332 | −30,73 % | −1.091,52 | −929,19 |
| QS12Pullback5m | Pullback 5m en tendencia | 5m | 3 | −0,14 % | −2,44 | 0 |

**Ninguna es positiva en IS y OOS a la vez.** QS01 gana en diseño y pierde en OOS. QS02 y QS03 pierden en diseño y ganan en OOS (QS03 con solo 14 trades, descartable). QS10 tiene una sola operación: estadísticamente vacío.

---

## 2. Prueba de vecindad: ¿son picos o zonas estables?

Ocho variantes around de las dos únicas candidatas (QS01 y QS02), cambiando stop, RSI, volumen y periodo de ruptura:

| Variante | Cambio | Neto IS | Neto OOS |
|---|---|---:|---:|
| QS01Pullback | base | +201,90 | −138,73 |
| QS01A | stop −5 % (de −8 %) | +47,60 | −132,38 |
| QS01B | stop −12 % | +213,92 | −111,85 |
| QS01C | RSI<55, vol>1,2 | −420,63 | −95,29 |
| QS01D | RSI<35, vol>0,5 | 0 trades | 0 |
| QS02Breakout | base | −508,23 | +146,45 |
| QS02E | renombre de indicator (idéntica a base) | −508,23 | +146,45 |
| QS02F | máximo 40 en vez de 20 | −128,75 | +14,98 |
| QS02G | vol>1,8 y ADX>25 | **+547,46** | **−164,30** |
| QS02H | vol>0,8, ADX>15, stop −10 % | −198,80 | −162,10 |

**El signo se invierte en todos los vecinos.** La mejor variante en diseño (QS02G, +547) es de las peores en OOS (−164). Esto es la definición de overfitting/regime-dependence: no hay una zona de parámetros estable, hay un pico que cambia de lado según el periodo.

---

## 3. Costes: otra vez el factor decisivo

Desglose de comisiones (neto → bruto antes de fees):

| Estrategia | IS neto | IS bruto | OOS neto | OOS bruto |
|---|---:|---:|---:|---:|
| QS01Pullback | +201,90 | +261,98 | −138,73 | −113,19 |
| QS02Breakout | −508,23 | −218,82 | +146,45 | +254,48 |
| QS02F | −128,75 | +108,80 | +14,98 | +110,16 |
| QS02G | +547,46 | +693,28 | −164,30 | −105,19 |
| QS04VWAPReclaim | −133,89 | **+271,65** | −256,25 | −95,60 |
| QS09VolMomentum | −622,16 | −399,20 | −198,17 | −121,47 |

Algunas señales tienen **edge bruto positivo** en diseño (QS04 +272, QS02F +109), pero las comisiones se lo comen. En OOS ese edge bruto desaparece o se invierte. Incluso la mejor hipótesis necesitaría varios puntos porcentuales más de ventaja bruta para sobrevivir a 8 pb por operación.

El filtro de funding propio (QS07), usando los datos reales correctamente inyectados, no salva la estrategia: −65,61 en IS y −377,63 en OOS, con solo 18 % de aciertos en OOS.

---

## 4. Conclusión

1. **Ninguna de las 20 configuraciones tiene expectancy positiva demostrada** en las dos ventanas. Las que ganan en diseño pierden en OOS y viceversa.
2. Las variantes de parámetro no forman una meseta: el signo cambia con cada ajuste y con cada régimen. Esto descarta "encontrar el parámetro correcto" como solución.
3. En 1h, el coste por operación (0,08 % ida y vuelta) sigue siendo del mismo orden que la ventaja bruta de las señales. En 5m la rotación multiplica el problema: QS11 pierde −30,73 %.
4. **No operar ninguna en vivo.** Para seguir investigando haría falta: (a) un objetivo de predicción claro (por ejemplo, retorno a 24 h) medido con purga/embargo, (b) validación walk-forward con varios pares, (c) datos de libro/tape si se quiere scalping, y (d) tratar el OOS como verdaderamente intacto desde el principio.

---

## Archivos

| Ruta | Contenido |
|---|---|
| `user_data/strategies/QS01…QS12.py` | 12 estrategias base |
| `user_data/strategies/QS01A–D.py`, `QS02E–H.py` | 8 variantes de sensibilidad |
| `user_data/strategies/funding_helper.py` | Inyección de funding histórico sin look-ahead |
| `user_data/backtest_results/backtest-result-2026-11-29_19-*.zip` y `20-*.zip` | 32 resultados (20 estrategias × 1–2 ventanas) |
| `C:\Users\Lenovo\AppData\Local\Temp\opencode\sol-rally-backtest\` | Generadores, consolidated `own_summary.json`, logs |
