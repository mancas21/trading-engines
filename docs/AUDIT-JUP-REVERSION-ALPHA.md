# Auditoría JUPReversionAlpha (paquete `JUP-RALLY-STRATEGY`)

**Fecha:** 2026-11-30 · **Archivos:** `Qwen_python_...-jup strategy.py`, `Qwen_json_...-jup.json`, `Qwen_bash_...-jup.sh`
**Estado:** solo backtest, sin órdenes reales, sin cambios en el VPS.

---

## 1. Qué ejecuté

- Estrategia copiada tal cual a `user_data/strategies/JUPReversionAlpha.py`.
- Config del paquete adaptada solo con `dry_run_wallet=10000` (el JSON no lo traía); el resto idéntico: futures aislado, `can_short=True`, `max_open_trades=2`, stake `unlimited`, leverage 1.
- Datos: **24.796 velas 1h de JUPUSDT** (2024-01-31 → 2026-11-29) y filtro BTC 1d (1.429 velas), más el funding histórico real de JUP en la ruta que espera el loader.
- Costes: **0,04 % por lado** (`--fee 0.0004`), verificados en los trades.
- Ventanas del propio `.sh`: completo `20240131-20261129` y OOS `20250701-20261030`.
- El paso de hyperopt del `.sh` se ejecutó después de instalar **Optuna 4.9.0 + cmaes 0.13.0** (freqtrade no usa el paquete `hyperopt`). Primero se midió el OOS con parámetros por defecto y después con los parámetros optimizados; ambos resultados se reportan abajo.

---

## 2. Resultados

| Variante | Ventana | Trades | Win % | Neto % | Max DD |
|---|---|---:|---:|---:|---:|
| **JUPReversionAlpha (original)** | completo | 121 | 33,9 | **−31,09** | 38,88 % |
| **JUPReversionAlpha (original)** | OOS 2025-07→2026-10 | 56 | 35,7 | **−10,29** | 18,23 % |
| Sin trailing nativo (`trailing_stop=False`) | completo | 121 | 33,1 | −28,61 | 36,68 % |
| Sin trailing nativo | OOS | 56 | 35,7 | −11,16 | 19,03 % |
| **Parámetros optimizados** (hyperopt 400 epochs) | train 2024-01→2025-06 | **5** | 60,0 | +5,00 | — |
| **Parámetros optimizados** | completo | **11** | 54,5 | +3,80 | 2,60 % |
| **Parámetros optimizados** | OOS 2025-07→2026-10 | **6** | 50,0 | **−1,14** | 2,60 % |

Sharpe/Sortino/Calmar del original en el completo: −1,09 / −0,81 / −1,50. Profit factor 0,65.

Quitar el trailing mejora ligeramente dentro de muestra pero **empeora en OOS**: no es una solución.

---

## 3. Por qué pierde

Desglose de salidas (periodo completo):

| Motivo de salida | Trades | PnL total | Medio |
|---|---:|---:|---:|
| `trailing_stop_loss` | **112** | **−4.928,42** | −44,00 |
| `rsi_exhaust_l` (señal) | 8 | +2.303,37 | +287,92 |
| `stop_loss` | 1 | −483,60 | −483,60 |

Prácticamente toda la actividad son salidas por trailing stop, con pérdida media de 44 USDT. Las pocas salidas por señal son grandes ganadoras. La arquitectura de salida es la inversa de lo que necesita un rally: **corta los ganadores temprano y deja correr los perdedores** hasta el trailing.

**Lado short muerto:** 119 long y solo **2 short** en 121 operaciones, aunque `can_short=True` y hay un bloque short completo con RSI, MACD, vela bajista y funding. En OOS vuelven a ser 2 de 56. La supuesta "ventaja estadística" de las caídas no se materializa.

**Time stops nunca ejecutados:** la estrategia define `custom_exit` con 22 días para long y 40 para short, más "sin seguimiento a los 7 días". La duración media de los trades es de **14 horas**, así que ninguna de esas reglas llega a dispararse. Es código muerto en la práctica.

**No es solo comisión:** bruto (antes de fees) −2.737,28 USDT; comisiones 371,37; neto −3.108,65. La señal ya pierde dinero antes de costes. Las pérdidas por año: 2024 −1.036,60; 2025 −1.957,00; 2026 −115,00.

---

## 4. Checklist de auditoría

| Punto | Veredicto | Detalle |
|---|---|---|
| Look-ahead | **OK** | BTC 1d usa `shift(1)` del cierre (línea 185); funding con `merge_asof` backward (231–233). Sin repintado evidente. |
| `custom_stoploss` activo | **OK** | `use_custom_stoploss = True` en línea 61 (a diferencia de las versiones SOL, aquí sí está). |
| Warmup | **OK** | `startup_candle_count = 300` para EMA200. |
| Funding | **OK** | Loader propio, tolera NaN (pre-oct-2024) y usa solo settlements pasados. Archivo provisto en la ruta esperada. |
| Costes | **OK** | Fees incluidos y verificados; funding como guard, no modelado como coste decarry en el backtest (menor que el fees). |
| Sesgo de selección | **Problema** | Docstring: umbrales y duraciones derivados de "20/20 rallies" y "76 caídas" del propio JUP 2024–2026. Diseñado sobre los datos evaluados. |
| Salidas | **Problema grave** | 112/121 salidas por trailing con pérdida media −44; las 8 salidas por señal ganan +288 de media. |
| Lado short | **Problema** | Prácticamente nunca opera (2 trades). Gran parte del código es inactivo. |
| Time stop | **Problema** | Nunca se dispara: los trades duran horas, no semanas. |
| Out-of-sample | **Problema** | −10,29 % con parámetros por defecto. El hyperopt de 400 epochs dio +5 % en train con **5 trades** y −1,14 % en OOS con **6 trades**: sobreajuste a una muestra minúscula, no evidencia. |
| Muestras | **OK (limitado)** | 121 completo / 56 OOS; suficiente para descartar, no para afirmar. |

---

## 4b. Walk-forward con hyperopt (400 epochs)

Tras instalar Optuna/cmaes se ejecutó exactamente el paso 3 del `.sh`: 400 epochs, `CalmarHyperOptLoss`, espacios buy/sell, entrenamiento `20240131-20250630`, parámetros exportados y backtest OOS `20250701-20261030`.

| | Trades | Neto |
|---|---:|---:|
| Mejor resultado en train | **5** | +5,00 % |
| Completo con parámetros optimizados | **11** | +3,80 % |
| **OOS con parámetros optimizados** | **6** | **−1,14 %** |
| OOS con parámetros por defecto | 56 | −10,29 % |

La optimización "mejoró" el porcentaje reduciendo el número de operaciones de 56 a **6** en el OOS y a **5** en el entrenamiento. Eso es sobreajuste puro: la métrica de Calmar premia una curva limpia de cinco trades, no un edge. Con 6 operaciones en 16 meses, el −1,14 % y el +3,80 % son indistinguibles de ruido; la conclusión no cambia.

Parámetros elegidos (RSI de compra 29,7, MACD normalizado −0,0048, `use_short=True`): siguen sin generar casi shorts y no resuelven el problema del trailing.

---

## 5. Veredicto

**Descartar.** JUPReversionAlpha pierde −31,09 % en el completo y −10,29 % en el out-of-sample, con un profit factor de 0,65. El problema no es de parámetros: el 93 % de las operaciones salen por un trailing stop que pierde dinero de media, el lado short nunca opera y los time-stops nunca se activan. Quitar el trailing no arregla el OOS, y optimizar 400 epochs solo consiguió reducir el OOS a 6 operaciones, sin evidencia de edge.

Para volver a intentarlo haría falta rediseñar la salida (dejar correr los ganadores con un stop escalonado real en lugar del trailing porcentual), verificar por qué el short no dispara, y repetir la validación con datos no vistos — no re-ajustar los umbrales sobre los mismos rallies.

---

## Archivos

- `user_data/strategies/JUPReversionAlpha.py`, `JUPNoTrail.py`
- `user_data/config_jup.json`
- `user_data/data/binance/futures/JUP_USDT_USDT-1h-futures.feather`, `BTC_USDT_USDT-1d-futures.feather`, `user_data/data/binance/JUPUSDT_funding.json`
- `user_data/backtest_results/backtest-result-2026-11-30_21-19-17.zip` (completo), `21-20-19.zip` (OOS default), `21-56-14.zip` (OOS optimizado) y `21-56-33.zip` (completo optimizado)
- `C:\Users\Lenovo\AppData\Local\Temp\opencode\sol-rally-backtest\jup_*.txt`, `jup_analyze.py`, `JUPReversionAlpha_optimized.json` (parámetros exportados, movidos fuera de `user_data/strategies` para que no se carguen automáticamente en futuros backtests)
