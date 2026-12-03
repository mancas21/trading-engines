# Auditoría del informe `multi_pair_strategy_report-minimax3.1`

**Fecha:** 2026-12-03 · **Archivo:** PDF de 23 páginas, "Twenty Multi-Pair Strategies — 6-Month Backtest Report" (SOL, BTC, ETH, AVAX, LINK; 1h; mar–sep 2026).
**Estado:** solo análisis/replicación, sin órdenes reales, sin cambios en el VPS.

---

## 1. Qué contiene y qué no

El PDF da, para 20 estrategias, nombre, arquetipo, retorno, alpha vs B&H, Sharpe, Sortino, MaxDD, win rate, número de trades, profit factor y "Avg Expectancy (R)". **No incluye código ni definiciones operativas** de las señales, así que una réplica exacta es imposible con este archivo solo.

Costes declarados: 0,05 % comisiones + 0,05 % slippage; riesgo 1 % por trade; stops 2×ATR; trailing en la mayoría.

---

## 2. Consistencia interna: la columna Expectancy está rota

Con profit factor PF, win rate `w` y pérdida media de 1R, la expectancy teórica por trade es:

```
E[R] = w · (PF·(1−w)/w) − (1−w)
```

Comparación con la columna del informe:

| Estrategia | Retorno | Win% | PF | E[R] teórica | E[R] informe | Factor |
|---|---:|---:|---:|---:|---:|---:|
| MP-STRAT-13 | +6,92 % | 42,9 | 1,67 | 1,65 R | **16,91 R** | 10× |
| MP-STRAT-19 | +5,42 % | 48,1 | 1,51 | 1,11 R | **15,76 R** | 14× |
| MP-STRAT-06 | −21,20 % | 47,1 | 0,88 | 0,46 R | −0,87 R | −2× |
| MP-STRAT-11 | −65,80 % | 28,8 | 0,31 | 0,05 R | **−36,25 R** | **−667×** |

En los 20 casos la discrepancia va de 10× a casi 700×, y en varios cambia de signo. Con +6,92 % de retorno total y 49 trades, una expectancy de 16,91 R/trade a 1 % de riesgo implicaría **+828 %** de retorno. Esa columna no es interpretable y debe descartarse.

El resto de columnas sí es internamente coherente: `alpha = retorno − 35,85 %` cuadra, `win% × trades` da el número entero de ganadores esperado, y los ranking por retorno/Sharpe/PF son monótonos.

---

## 3. El resultado económico que sí se sostiene

- **Solo 2 de 20 estrategias tienen retorno positivo** (MP-STRAT-13 +6,92 %; MP-STRAT-19 +5,42 %).
- **Ambas pierden contra B&H**: alpha −28,93 % y −30,43 %.
- Las otras 18 pierden dinero, con drawdowns de −9,6 % a −69,7 %.
- Con PF>1 solo 2 de 20; ninguna supera el benchmark.

La conclusión del informe —ninguna estrategia bate buy & hold en esa ventana— es correcta y no depende de la columna rota.

---

## 4. Verificación independiente del benchmark

Usando mis propias velas 1h de los mismos 5 pares para 2026-03-01 → 2026-09-30 (5.136 barras):

| Par | Retorno |
|---|---:|
| SOL | +39,18 % |
| BTC | +25,20 % |
| ETH | +36,86 % |
| AVAX | +19,68 % |
| LINK | +62,76 % |
| **B&H equal-weight** | **+36,74 %** |

El informe declara **+35,85 %**: diferencia de 0,89 puntos, perfectamente explicable por el corte exacto de fechas y la fuente de datos. **El benchmark es real.**

Réplica aproximada de MP-STRAT-13 (rotación a los 2 pares con mayor momentum de 24 h, rebalanceo diario, 0,1 % coste por rotación): **+20,13 %**, también por debajo de B&H. No es una réplica exacta —el PDF no define la señal—, pero apunta en la misma dirección: la rotación no captura el rally general.

---

## 5. Veredicto

1. **La tesis del informe se mantiene**: en mar–sep 2026, ninguna de las 20 estrategias batió al buy & hold equal-weight.
2. **La columna "Avg Expectancy (R)" es inválida** y no debe usarse para comparar estrategias.
3. La réplica exacta requiere el código de las señales. Si me lo pasas, puedo reproducir los 20 backtests con mis datos y comparar número a número, aplicando además los gates de lookahead/recursividad y la corrección de t-stats solapados que ya usa el resto de la auditoría.

---

## Archivos

- `C:\Users\Lenovo\AppData\Local\Temp\opencode\sol-rally-backtest\report_minimax.txt` (texto extraído del PDF)
- `audit_report.py`, `audit_report2.py` (consistencia interna)
- `replicate_minimax.py` (verificación de B&H y réplica aproximada del mejor strategy)
