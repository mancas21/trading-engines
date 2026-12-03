# Auditoría SOLRallyCatcher V3 (`sol-rally-3` — filtro de funding)

**Fecha:** 2026-11-29 · Archivo: `Qwen_python_20261129_82cemexii-sol-rally-3.py`
**Condiciones:** SOLUSDT 1h, 54.419 velas (2020-09-14 → 2026-11-29), wallet 10.000, stake 1.000, fee 0,04 %/lado. OOS = 2026-01-01 → 2026-11-29.
**Estado:** solo backtest, sin cambios en producción.

---

## 1. Resultado

| Versión | Trades | Win % | Completo | OOS 2026 | Max DD |
|---|---:|---:|---:|---:|---:|
| V1 | 469 | 72,9 | **−42,57 %** | **−11,63 %** | 43,16 % |
| V2 | 608 | 64,0 | −66,45 % | −11,72 % | 68,00 % |
| **V3 (original)** | 584 | 63,9 | −65,25 % | −13,43 % | 66,56 % |
| V3 con funding histórico real | 541 | 62,5 | −69,19 % | −13,43 % | 70,47 % |

V3 es prácticamente igual que V2 en muestra y **peor fuera de muestra** (−13,43 % vs −11,72 % y vs −11,63 % de V1). Ninguna de las tres versiones tiene edge.

---

## 2. Hallazgo crítico: el filtro de funding no funciona en backtest

El código (líneas 99–109) hace:

```python
funding_df = self.dp.funding_rate(metadata['pair'])
dataframe['funding_rate'] = funding_df['funding_rate'].reindex(dataframe['date'], method='ffill')
```

Pero `DataProvider.funding_rate()` en freqtrade **hace una llamada de red y devuelve un dict con el funding actual**, no un histórico (`freqtrade/data/dataprovider.py:591`). Un dict no tiene `.empty` ni columnas, así que se lanza una excepción y el `except` escribe `funding_rate = 0.0` para **todas** las velas.

Verificado con una variante de diagnóstico sobre 9.755 velas:

```
rows=9755 nonzero=0 min=0.0 max=0.0
```

Por tanto:
- El filtro de entrada `funding_rate < 0.00015` **siempre se cumple** (0 < 0,00015): no filtra nada.
- La salida por `funding_rate > 0.0005` **nunca dispara**.
- El "doble check" de `confirm_trade_entry` (líneas 190–199) también cae en el `except` y devuelve `True`: otro código muerto.

Para medir lo que sí habría pasado, inyecté los **6.880 funding rates reales** descargados de la API (`funding.json`), haciendo ffill del último settlement conocido antes de cada vela (sin look-ahead). Resultado:

| Métrica | V3 original | V3 con funding real |
|---|---:|---:|
| Trades | 584 | 541 (−43) |
| Stops | 203 (−24.496,60) | 188 (−22.685,80) |
| Trailing winners | 327 (+15.006,90) | 289 (+12.988,10) |
| Neto | −65,25 % | **−69,19 %** |
| OOS 2026 | −13,43 % | −13,43 % (idéntico) |

El filtro elimina 15 stops (ahorro de 1.811 USDT) pero también 38 ganadores (pérdida de 2.018 USDT): **neto negativo**. En 2026 no bloqueó ninguna entrada, por eso OOS es idéntico. Es decir, corregir el bug tampoco salva la estrategia.

Además, `custom_stoploss` (líneas 177–185) **tampoco se ejecuta**: falta `use_custom_stoploss = True` (el valor por defecto es `False`, confirmado en el log). Es el mismo error que en V2.

---

## 3. Desglose de la pérdida (V3 original)

| Salida | Trades | PnL total | Medio |
|---|---:|---:|---:|
| `trailing_stop_loss` | 327 | +15.006,90 | +45,89 |
| `exit_signal` | 53 | +2.971,30 | +56,06 |
| `stop_loss` (−12 %) | **203** | **−24.496,60** | −120,67 |

Con −120,67 de pérdida media y ~+46 de ganancia media, el break-even exige ~72 % de aciertos; V3 tiene 63,9 %. Por año: 2021 −1.337,50; 2022 −3.253,90; 2023 +548,80; 2024 −362,90; 2025 −478,60; 2026 −908,40. Solo 2023 es positivo.

---

## 4. Checklist

| Punto | Veredicto |
|---|---|
| Look-ahead | **OK** — indicadores sobre vela cerrada, fill en la vela siguiente. |
| Funding en backtest | **Problema grave** — código muerto, funding siempre 0; corregido solo en la variante de auditoría. |
| `custom_stoploss` | **Problema** — definido pero no activado (`use_custom_stoploss=False`). |
| Bias de selección | **Problema** — docstring línea 22 dice "validado: 16/20 rallies", ajustado sobre el mismo historial. |
| Costes | Fees OK; funding no modelado por freqtrade (estimación externa +87,85 en V3 original, −42,99 con funding real). Sin slippage. |
| Overfitting | **Problema** — cada versión añade filtros "validados" y el resultado no mejora; V3 es peor que V1. |
| Fuera de muestra | **Problema** — −13,43 %, peor que V1 y V2. |

---

## 5. Veredicto

**Descartar V3.** Es la segunda iteración que añade filtros supuestamente validados sobre los mismos 20 rallies y no produce ninguna mejora: −65,25 % en muestra, −13,43 % fuera de muestra, drawdown del 66 %. El filtro de funding que presenta como novedad **ni siquiera se ejecuta en backtest**, y al corregirlo el resultado empeora.

Las tres versiones comparten el mismo defecto estructural: entrar en activos sobrevendidos por debajo de la EMA200 con un stop del 12–15 % frente a ganancias medias del ~46 %. Sin un edge bruto demostrado en datos no vistos, no hay configuración de umbrales que lo rescate.
