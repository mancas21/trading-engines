# Auditoría del `MultiPair_Crypto_Strategy_Research_Report`

**Fecha:** 2026-12-03 · **Fuente:** `C:\Users\Lenovo\.minimax\workspace\mp_research\` (código, parquet, resultados e HTML).
**Estado:** verificación y auditoría, sin órdenes reales, sin cambios en el VPS.

---

## 1. Reproducibilidad y fidelidad del motor

Copié el workspace a un temporal y ejecuté:

- `verify_report.py`: HTML bien formado, 21 bloques de estrategia (MP-00…MP-20), 45 imágenes embebidas, sin `nan`/`None` filtrados. ✅
- `validate.py`:
  - Buy & hold sintónico coincide con el retorno real hasta 5 decimales en BTC/SOL/DOGE. ✅
  - Costes de ida y vuelta: 5 bps + 3 bps → $31,97 esperados vs $32,00. ✅
  - Corromper la última barra de señal no cambia el equity: **no look-ahead**. ✅
  - Benchmark equal-weight 13 pares: **+69,51 %**, coincide con el informe. ✅
- `run_all.py`: **reprodujo exactamente** el `summary.csv` del informe en 21 s (MP-18 +125,22 %, MP-17 +76,81 %, etc.).

**El motor es sólido y los números del informe son reproducibles.** El problema está en la interpretación.

---

## 2. Lo que el propio informe admite

En "Caveats": *un solo régimen, seis meses; ningún parámetro se optimizó out-of-sample porque no se pidió ningún periodo OOS*; y *las estadísticas de trade no son comparables entre libros de asignación* (risk-parity registra un "trade" por activo, inflando win rate y PF).

Eso ya descalifica cualquier comparación de Sharpe/PF entre MP-16/17/19/20 (13 pares, benchmark 69,51 %) y el resto (11 pares, benchmark 55,46 %).

---

## 3. Hallazgos nuevos

**Concentración (los 5 mejores trades como % del profit bruto):**

| Estrategia | Trades | Top-5 share | Mediana trade | 1ª mitad | 2ª mitad |
|---|---:|---:|---:|---:|---:|
| MP-18 (mejor, +125 %) | 29 | **84,0 %** | **−$13,72** | +19,66 % | +88,22 % |
| MP-16 | 13 | 66,3 % | +$242,59 | −13,72 % | +60,23 % |
| MP-17 | 74 | 57,6 % | +$17,41 | **−5,91 %** | +87,91 % |
| MP-13 | 169 | 54,2 % | −$8,33 | +3,48 % | +12,04 % |

MP-18 —la estrella del informe— gana el 84 % del dinero en 5 operaciones y tiene mediana **negativa**: 24 de 29 trades pierden o apenas ganan. MP-17 y MP-16 ganan casi todo en la segunda mitad del periodo.

**Profit factor imposible:** MP-16 reporta PF **392,14** con `gross_loss = −$9,78` en 13 operaciones. Es el artefacto que el propio informe anticipa al decir que las stats de risk-parity son "structurally flattering".

**Prueba de selección múltiple (Deflated Sharpe, 21 intentos, 6 meses):**

| | SR raw | SR esperado máx bajo nulo | DSR z | Prob. |
|---|---:|---:|---:|---:|
| MP-18 | 3,04 | 2,72 | 0,05 | **0,52** |
| MP-17 | 2,21 | 2,72 | −0,11 | 0,46 |
| MP-13 | 1,98 | 2,72 | −0,09 | 0,47 |

Tras corregir por 21 estrategias y por la cola gorda (kurtosis 8,8–39,6), **ninguna shrink de Sharpe es significativa**: la probabilidad de que MP-18 sea puro azar es ~52 %.

---

## 4. Veredicto

1. **El motor y los números son correctos y reproducibles.** No hay bug de look-ahead ni de costes.
2. **Ninguna estrategia está validada.** Todo ocurre en una ventana alcista de 6 meses, sin OOS, con 21 pruebas y resultados dominados por 5 operaciones.
3. El "mejor" resultado (+125 %, Sharpe 3,04) tiene mediana de trade negativa y DSR≈0,52: no es evidencia de edge, es sobreajuste/regime.
4. Para creerlo haría falta repetir MP-18/17/13 en **datos posteriores a 2026-10-01** y en otros regímenes, con la regla congelada y sin re-optimizar.

No se despliega nada. El grid neutral del VPS sigue intacto.

---

## Archivos

- Workspace original: `C:\Users\Lenovo\.minimax\workspace\mp_research\`
- Copia y auditoría: `C:\Users\Lenovo\AppData\Local\Temp\opencode\mp_research_copy\` (`validate.py`, `run_all.py`, `audit_results.py`, `dsr.py`, `validation.txt`, `audit_results.txt`)
