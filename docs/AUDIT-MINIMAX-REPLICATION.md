# Réplica independiente del informe minimax3.1 (20 estrategias)

**Fecha:** 2026-12-03 · **Fuentes:** PDF de métricas + HTML `index 20 strategies-minimax 3.1` (que sí trae una línea de especificación por estrategia).
**Motor:** `C:\Users\Lenovo\AppData\Local\Temp\opencode\sol-rally-backtest\minimax_engine.py`.
**Datos:** mismos 5 pares (SOL/BTC/ETH/AVAX/LINK), 1h, 2026-03-01 → 2026-09-30 (5.136 velas), OHLC reales descargados de Binance futures.
**Costes:** 0,05 % fee + 0,05 % slippage por lado; riesgo 1 % por trade; stop inicial 2×ATR(14); trailing 2×ATR.

---

## 1. Advertencia metodológica

El HTML da especificaciones de **una línea** por estrategia (ej. "weekly rotation to top-2 by 24h return"), pero no define: hora exacta de rebalanceo, regla de sizing cuando varias señales compiten, precedencia entre stop y señal de salida, ni cómo tratar los huecos de warmup. La réplica es por tanto una **aproximación declarada**, no una reproducción literal. Las diferencias frente al informe son esperables.

Benchmark: nuestro B&H equal-weight da **+36,92 %** frente al **+35,85 %** del informe: el marco de datos es correcto.

---

## 2. Resultados de la réplica

| ID | Informe | Réplica | ID | Informe | Réplica |
|---|---:|---:|---|---:|---:|
| 01 | −7,50 % | −3,72 % | 11 | −65,80 % | +12,64 % (*) |
| 02 | −49,72 % | −6,05 % | 12 | −40,83 % | +3,99 % |
| 03 | −39,62 % | +11,31 % | 13 | **+6,92 %** | −3,36 % |
| 04 | −45,49 % | −11,51 % | 14 | −34,04 % | +6,84 % |
| 05 | −61,07 % | −6,62 % | 15 | −46,13 % | +6,05 % (*) |
| 06 | −21,20 % | −7,48 % | 16 | −49,27 % | −6,54 % |
| 07 | −20,51 % | −10,41 % | 17 | −3,41 % | +2,41 % |
| 08 | −41,11 % | −15,67 % | 18 | −4,00 % | −4,98 % |
| 09 | −29,78 % | 0 trades (*) | 19 | **+5,42 %** | −5,74 % |
| 10 | −26,47 % | −10,41 % | 20 | −10,58 % | −8,43 % |

(*) Resultados no fiables en la réplica: MP-STRAT-09 no abrió operaciones por una definición incompleta de z-score cross-sectional; MP-STRAT-11 y 15 muestran 100 % de aciertos con 4–9 trades, síntoma de artefacto en la precedencia stop/salida, no de un edge.

**Seis estrategias dan positivo en la réplica** (03, 11, 12, 14, 15, 17), pero **ninguna supera el B&H de +36,92 %**. Las dos mejores del informe (13 y 19) son negativas en la réplica.

---

## 3. Qué es robusto y qué no

**Robusto:**
- El benchmark (~36 % en la ventana) y la conclusión de que la rotación/signals no lo baten.
- La columna "Avg Expectancy (R)" del informe es inválida (factor 10×–667× frente a la identidad PF/win-rate); ya documentado en `AUDIT-MINIMAX-REPORT.md`.

**No robusto:**
- El ranking exacto de las 20 estrategias. Cambia por completo entre informe y réplica (ej. MP-STRAT-03: −39,62 % informe vs +11,31 % réplica; MP-STRAT-13: +6,92 % vs −3,36 %). Con especificaciones de una línea y métricas internamente inconsistentes, el ranking del informe no es verificable.
- Nuestros propios números para 09/11/15 son artefactos de implementación; no deben tomarse como resultados.

---

## 4. Veredicto

**La tesis del informe se sostiene; su tabla de resultados no es reproducible con la información entregada.** Con reglas estándar derivadas de las especificaciones, ninguna de las 20 estrategias bate buy & hold. Para una comparación número a número haría falta el código fuente original del motor, no solo el resumen en HTML/PDF.

No se despliega nada; el grid neutral del VPS sigue intacto.
