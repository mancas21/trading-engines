# Validación final del cambio de objetivo (OHLC real, 9 pares)

**Fecha:** 2026-11-30 · **Estado:** investigación cerrada, sin órdenes reales, sin cambios en el VPS.

---

## 1. Protocolo final

- **Datos:** 9 pares USD-M futures, OHLCV 1h 2023-01 → 2026-11 (SOL/BTC/ETH/XRP 34.294 velas; SUI/PEPE ~31k; ARB ~32k; JUP ~25k; HYPE ~13k desde 2025-05) y funding real de cada par (3.290–6.196 settlements).
- **Regla evaluada:** entrada al **open de la vela siguiente** a la señal, salida al close 24 h después, sin reentradas mientras haya un episodio abierto (separación mínima 24 h entre episodios).
- **Costes:** 0,08 % comisiones + 0,05 % slippage = 0,13 % ida y vuelta, más el funding real pagado por un long en los intervalos de 8 h dentro de la posición.
- **Selección limpia:** 36 configuraciones (periodo 20/30/40, volumen 1,8/2,5, ADX 20/25/30) evaluadas **solo en 2023–2024**; la mejor se lleva al test intacto **2025–2026**.
- **Indicadores reales:** ADX y ATR de TA-Lib, VWAP con precio típico real (no proxies).

---

## 2. Configuración seleccionada y resultado

**Señal:** `close > máximo(high, 30 velas).shift(1)` **y** `volumen / SMA50 > 2,5` **y** `ADX14 > 20`.

| Métrica | Train 2023–2024 | **Test 2025–2026 (intacto)** |
|---|---:|---:|
| Episodios | 703 | **706** |
| Neto/episodio sin funding | +0,872 % (t=3,74) | **+0,372 % (t=1,88)** |
| Neto/episodio con funding | +0,830 % (t=3,57) | **+0,359 % (t=1,81)** |
| Hit | — | 48,0 % |
| Mediana | — | **−0,133 %** |

Por pares en el test: positiva en 8/9 (HYPE +2,02 %, SUI +1,19 %, JUP +0,50 %, SOL +0,51 %, XRP +0,24 %, ARB +0,04 %), negativa en BTC −0,07 %, ETH −0,20 % y PEPE −0,01 %.

---

## 3. ¿Es azar? Dos pruebas con respuestas distintas

**Control nulo emparejado** (5.000 permutaciones; entradas aleatorias del mismo par y mismo decil de ATR%, dentro de las mismas ventanas):

| | Media |
|---|---:|
| Observado | **+0,359 %** |
| Nulo emparejado | −0,174 % |
| IC95 nulo | [−0,490 %, +0,157 %] |
| **p(≥ observado)** | **0,0006** (percentil 99,9) |

La señal está claramente por encima de entradas aleatorias equivalentes. Incluso con corrección de Bonferroni por las 36 configuraciones (0,0006 × 36 = 0,022) sigue siendo significativa.

**Bootstrap por trimestre** (20.000 remuestreos de los 8 trimestres del test):

| Métrica | Valor |
|---|---:|
| Media bootstrap | +0,330 % |
| IC95 | **[−0,508 %, +0,990 %]** |
| p(≤ 0) | **0,186** |

El intervalo incluye cero: **la media no es estable en el tiempo**. 4 de 8 trimestres son negativos (2025Q1 −0,31 %, 2025Q4 −0,70 %, 2026Q2 −0,09 %, 2026Q4 **−2,97 %**). La mediana de todos los episodios es negativa: la media depende de unos pocos episodios grandes.

---

## 4. Placebo temporal: dónde está realmente el retorno

Midiendo el retorno a 24 h desplazando el momento de la señal:

| Desplazamiento | Retorno medio |
|---|---:|
| −24 h (los 24 h **previos** a la ruptura) | **+12,26 %** (t=35) |
| −12 h | +10,26 % (t=20) |
| +12 h | +1,08 % (t=2,73) |
| +24 h | +0,82 % (t=2,23) |

La ruptura ocurre **después** de una subida enorme; el retorno futuro es pequeño. La señal mide momentum ya realizado, no un-edge predictivo independiente.

---

## 5. Veredicto final

1. **Hay evidencia de que el timing de la señal no es aleatorio** (p=0,0006 frente a entradas emparejadas por volatilidad), incluso tras corregir por 36 configuraciones.
2. **No hay evidencia suficiente de que sea operable de forma estable:** t=1,81 en el test, mediana negativa, hit 48 %, bootstrap trimestral p=0,186 y un trimestre con −2,97 %.
3. El gran retorno está en el pasado de la señal; el futuro aporta ~0,36 % neto por episodio, con una inconsistencia temporal que todavía no hemos resuelto.
4. **No desplegar.** Para convertirlo en una estrategia haría falta un libro de órdenes real para estimar la capacidad de llenado, una regla de salida distinta del holding fijo de 24 h, y una replicación en paper con el mismo protocolo antes de hablar de capital.

---

## Archivos

| Ruta | Contenido |
|---|---|
| `fwd_ohlc/*.feather`, `*_funding.json` | 9 pares OHLCV 1h + funding real |
| `final_ohlc_validation.py`, `final_grid.json` | Selección 2023–2024 y test 2025–2026 con OHLC real |
| `matched_final_fast.py`, `matched_final.json` | Control nulo emparejado por ATR% |
| `final_bootstrap.py` | Bootstrap por trimestre y desglose final |
| `permutation_test.py`, `forward_study.py`, `forward_results.json` | Estudio original y placebos |
