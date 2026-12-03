# Cambio de objetivo: de PnL a retorno futuro (señal → label)

**Fecha:** 2026-11-29 · **Estado:** investigación, sin órdenes reales, sin cambios en el VPS.
**Objetivo nuevo:** medir si una señal predice el retorno futuro a 1h/4h/24h, en vez de optimizar el PnL de un backtest.

---

## 1. Datos y protocolo

- **9 pares USD-M futures**, 1h: SOL/BTC/ETH/XRP 34.293 velas (2023-01→2026-11), SUI/PEPE ~31k, ARB ~32k, JUP ~25k, HYPE ~13k (lista desde 2025-05).
- **12 señales** (pullback, breakout, RSI reset, VWAP reclaim, rango, cruce EMA, Donchian, momentum de volumen, trailing ancho, breakout estricto, reversión extrema, continuación de tendencia).
- **Label:** `close(t+H)/close(t) − 1` para H = 1, 4, 24 velas.
- **Purga:** el label debe cerrar dentro de la ventana evaluada; en la validación trimestral se descartan además H velas después de cada frontera (embargo).
- **Tamaño efectivo:** los labels a 24 h se solapan, así que `n_eff = n / 24` para el t-stat. En el análisis de episodios se agrupan señales separadas por <24 h y se cuenta solo la primera (episodios independientes).
- **Costes** en el análisis operable: 0,08 % comisiones + 0,05 % slippage = **0,13 % ida y vuelta**.
- **Limitaciones declaradas:** los datos 1h de 8 pares guardan solo close y volumen; ADX/ATR se aproximan con `|EMA21/EMA50−1|` y desviación de retornos, y VWAP usa close como precio típico. No hay precios de open reales (se usó el close de la vela siguiente como proxy de entrada). Los labels son de precio, no incluyen funding.

---

## 2. Resultado de las 12 señales (exceso sobre el drift incondicional del par)

A 24 h:

| Señal | Pares con exceso + | n | Exceso | t (n_eff) | Trimestres + |
|---|---:|---:|---:|---:|---:|
| breakout | 8/9 | 5.198 | +0,65 % | 1,36 | 49,2 % |
| donchian | 8/9 | 5.389 | +0,59 % | 1,24 | 42,2 % |
| **strict_breakout** | 8/9 | 2.016 | **+1,03 %** | 1,19 | 56,3 % |
| extreme_mr | 8/9 | 4.029 | +0,65 % | 1,55 | **68,6 %** |
| vol_momentum | 8/9 | 2.102 | +0,34 % | 0,49 | 52,8 % |
| pullback | 4/9 | 8.111 | +0,03 % | 0,12 | 36,7 % |
| range_mr | 1/9 | 5.802 | −0,39 % | −1,67 | 33,3 % |
| trend_cont | 5/9 | 35.787 | +0,03 % | 0,23 | 35,9 % |

**Ninguna señal sobrevive a corrección por pruebas múltiples.** Con 12 señales y 3 horizontes (36 pruebas), el umbral de Bonferroni al 5 % exige |t| ≈ 3,2; el mejor t es 1,55. `--` La consistencia trimestral tampoco endorse nada: la señal más estable (extreme_mr, 68,6 % de trimestres positivos) tiene un exceso de solo +0,65 % y t=1,55.

`range_mr` es claramente perjudicial (exceso −0,39 %, solo 1/9 pares positivo, 33 % de trimestres).

---

## 3. Análisis operable: episodios independientes y costes

Al agrupar señales solapadas en episodios y descontar 0,13 %:

| Señal | Episodios | Pares + | Bruto/episodio | Neto/episodio | Hit | t |
|---|---:|---:|---:|---:|---:|---:|
| **strict_breakout** | 788 | 7/9 | +0,92 % | **+0,79 %** | 47,6 % | **3,02** |
| breakout | 1.587 | 5/9 | +0,44 % | +0,31 % | 44,8 % | 1,94 |
| donchian | 1.200 | 6/9 | +0,51 % | +0,38 % | 45,3 % | 1,91 |
| extreme_mr | 973 | 7/9 | +0,29 % | +0,16 % | 51,0 % | 0,96 |
| pullback | 2.087 | 4/9 | +0,10 % | −0,03 % | 45,9 % | −0,32 |
| range_mr | 1.712 | 3/9 | −0,08 % | −0,21 % | 48,0 % | −2,11 |

`strict_breakout` parecía el hallazgo: t=3,02 con costes. Pero al separar ventanas:

| Ventana | Episodios | Neto/episodio | t |
|---|---:|---:|---:|
| Todo el periodo (2023–2026) | 788 | +0,79 % | 3,02 |
| **Solo 2025–2026 (OOS)** | 387 | **+0,33 %** | **0,92** |
| OOS con entrada en la vela siguiente | 387 | +0,15 % | 0,45 |

**El edge desaparece fuera de muestra.**

---

## 4. Selección limpia de parámetros (2023–2024 → test 2025–2026)

Para evitar elegir parámetros con el mismo periodo que se evalúa, barrí 36 configuraciones de `strict_breakout` (periodo 20/30/40/60, volumen 1,5/1,8/2,5, tendencia 1 %/1,5 %/2 %) y elegí la mejor **solo con 2023–2024**:

| Config (elegida en train) | Train neto / t | **Test neto / t** | Hit test |
|---|---|---:|---:|
| hh20, vol>2,5, trend>2 % | +2,34 % / 3,89 | **+0,99 % / 1,77** | 50,3 % |
| hh40, vol>2,5, trend>2 % | +2,44 % / 3,88 | +1,28 % / 2,16 | 52,1 % |
| hh30, vol>2,5, trend>2 % | +2,39 % / 3,87 | +1,30 % / 2,23 | 52,4 % |
| hh60, vol>1,8, trend>1 % | +1,09 % / 3,76 | −0,07 % / −0,26 | 45,1 % |

De las 36 configuraciones, 29 tienen exceso positivo en el test intacto y la correlación entre t(train) y t(test) es 0,605. Esto es **sugestivo pero no significativo**: la mejor configuración da t=1,77 en el test, por debajo del umbral de 2 (y muy por debajo del umbral corregido por 36 pruebas).

### Fragilidad de la configuración seleccionada en el test

- Mediana por episodio: **+0,05 %** (casi cero). Media recortada 5 %: +0,57 %.
- **Los 5 mejores episodios aportan el 71 % de todo el retorno.**
- Por pares: positiva en 8/9, pero **JUP (el par con más episodios, n=42) es negativa (−0,37 %)**; BTC y ETH tienen medias altas con n=2 y n=8.
- Por trimestres: 6 de 8 positivos; 2026Q1 −0,93 % (n=27) y 2026Q4 −3,54 % (n=7).

Es el perfil clásico de un edge de cola: unos pocos movimientos grandes sostienen la media, con mucha sensibilidad al par y al trimestre.

---

## 5. Conclusión del cambio de objetivo

1. El cambio de objetivo **sí encontró una hipótesis direccional** que no aparecía con el PnL: los breakouts con volumen anómalo (>2,5×) y tendencia fuerte (>2 %) tienen retornos futuros a 24 h positivos tras costes en train y en test.
2. **No está validada.** t=1,77 en el test intacto, mediana casi cero, 71 % del retorno en 5 episodios, y el par con más muestras es negativo. No pasa el umbral de pruebas múltiples ni el de significancia simple.
3. Las señales de reversión (`range_mr`) son dañinas de forma consistente; las de momentum/breakout son las únicas con exceso positivo amplio.
4. **No desplegar nada en vivo.** Para validar de verdad haría falta: más historia (2020–2026 para los 9 pares con OHLC real), precios de open reales para la entrada, etiquetas ajustadas por funding, y una réplica en paper trading con la regla fija "entrar al breakout, salir 24 h después" antes de hablar de capital.

---

## Archivos

| Ruta | Contenido |
|---|---|
| `fwd/*.feather` | 1h de los 9 pares (2023→2026) |
| `forward_study.py`, `forward_results.json` | 12 señales × 9 pares × 3 horizontales, purge/embargo |
| `forward_tradable.py`, `forward_tradable.json` | Episodios independientes y costes |
| `robust_breakout.py`, `strict_breakout_robust.json` | Robustez, rejilla de 36 configuraciones |
| `selection_oos.py`, `selection_oos.json` | Selección en 2023–2024 y test intacto 2025–2026 |
| `final_candidate.py` | Desglose final del candidato en el test |
