# Backtest final con el código original minimax3.1

**Fecha:** 2026-12-03 · **Código:** `engine.py`, `strategies_v2.py`, `precompute.py`, `run_v2.py` del paquete `MINIMAX-3.1- 20 STRATEGIES`.
**Datos:** SOL/BTC/ETH/AVAX/LINK 1h reales (futures Binance), 2026-03-01 → 2026-09-30.
**Nota:** el paquete no incluía `indicators.py` (lo importa `precompute.py`); se reconstruyó con EMA/SMA/RSI/ATR/ADX/Bollinger/Donchian/z-score estándar.

---

## 1. Resultado con el motor original

Ejecuté las 20 estrategias con el código original, sin cambiar umbrales. Costes y riesgo son los del engine (0,05 % fee + 0,05 % slippage, 1 % riesgo, stop 2×ATR, trailing).

| ID | Informe | **Código original + datos reales** |
|---|---:|---:|
| 01 | −7,50 % | −4,91 % |
| 02 | −49,72 % | −62,42 % |
| 03 | −39,62 % | −40,20 % |
| 04 | −45,49 % | −55,55 % |
| 05 | −61,07 % | −65,83 % |
| 06 | −21,20 % | −46,12 % |
| 07 | −20,51 % | −29,43 % |
| 08 | −41,11 % | −42,96 % |
| 09 | −29,78 % | −53,03 % |
| 10 | −26,47 % | −42,79 % |
| 11 | −65,80 % | −44,89 % |
| 12 | −40,83 % | −36,79 % |
| 13 | **+6,92 %** | **−19,12 %** |
| 14 | −34,04 % | −35,77 % |
| 15 | −46,13 % | −23,24 % |
| 16 | −49,27 % | −55,77 % |
| 17 | −3,41 % | −23,58 % |
| 18 | −4,00 % | −9,49 % |
| 19 | **+5,42 %** | **−16,12 %** |
| 20 | −10,58 % | −13,39 % |

**B&H equal-weight del propio engine: +36,74 %** (informe +35,85 %).

**Las 20 estrategias dan negativo con el código original y los datos reales**, incluidas las dos que el informe daba como únicas positivas (STRAT-13 y STRAT-19). Ninguna se acerca al benchmark.

---

## 2. Por qué no cuadran los números del informe

1. **Falta `indicators.py` en el paquete.** Tuve que reconstruirlo; cualquier diferencia en ATR, ADX, Donchian o z-score cambia entradas y stops. No es una reproducción bit a bit.
2. **El engine calcula mal el R-multiple**: en `close_position`, `risk_dollars = pos.risk_per_unit * pos.qty * self.risk_per_trade` vuelve a multiplicar por 1 %. Eso divide la expectancy real entre 100 y explica en parte la columna "Avg Expectancy (R)" del informe (16,91 R, −36,25 R…), ya marcada como inválida en la auditoría anterior.
3. Los datos del informe pueden venir de otra fuente/ventana (paréntesis "USDC" sugiere spot), aunque el B&H casi coincide.
4. El informe no entrega los `all_metrics.json` ni las velas usadas, así que no se puede hacer una comparación número a número.

---

## 3. Veredicto

- **Se mantiene la conclusión económica**: en mar–sep 2026, la rotación/signals no batió al buy & hold. Ahora además con el código original: ninguna de las 20 gana dinero con datos reales.
- **No se mantiene la tabla del informe**: sus dos únicos resultados positivos no aparecen al ejecutar el código entregado.
- Antes de usar cualquiera de estas estrategias harían falta: el `indicators.py` original, las velas exactas del informe y corregir el cálculo de R en `engine.py`.

No se despliega nada; el grid neutral del VPS sigue intacto.

---

## Archivos

- `user_data/strategies/...` no se toca; workspace: `C:\Users\Lenovo\AppData\Local\Temp\opencode\sol-rally-backtest\orig_run\`
- `orig_run/run_original.py`, `indicators.py`, `original_results.json`, `original_results.txt`
- Informes previos: `AUDIT-MINIMAX-REPORT.md`, `AUDIT-MINIMAX-REPLICATION.md`
