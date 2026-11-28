# Auditoría 6 días — Grid neutral en testnet (17–23 nov 2026)

**Ventana:** 2026-11-17 23:27 UTC → 2026-11-23 23:00 UTC.
**Ámbito:** Binance USDT-M **testnet**, 9 pares, grid neutral puro (sin S02–S10), 4 niveles/lado @ 0,5 %, 60 USDT/nivel, topes 240/símbolo y 720 total, stop −4 %, cooldown 60 min.
**Entorno:** bot 24/7 en `vps-japan`; build actual desplegada 23-nov 22:38 UTC (sin errores en journal, `--check` OK, bruto 726,99).
**Pregunta respondida:** ¿conviene cambiar el stop de −4 %?

---

## 1. Resumen ejecutivo

| Concepto | Valor |
|---|---:|
| Equity 17-nov → 23-nov | 4.694,93 → 4.636,39 (**−58,54 / −1,25 %**) |
| Realizado / comisiones / funding (API) | −42,90 / −8,99 / −0,06 |
| uPnL abierto al cierre | −12,40 |
| Ejecuciones API / fills en log | 1.399 / 410 |
| Stops / reanclas | 36 / 52 |
| Pérdida bruta de los 36 stops | **−181,72** (−176,30 ya neta de la comisión de cierre) |
| Resultado del resto del grid | **+134,50** |
| Fills a un precio **ya llenado** | **216 / 410 (53 %)**, hasta 6 repeticiones |

**Conclusión 1.** El grid, por sí solo, gana dinero. Todo lo que se pierde viene de los 36 stops: son el 100 % de la pérdida neta y más.

**Conclusión 2.** Ensanchar el stop **no arregla nada, lo empeora**: −5 % → −192,38; −6 % → −211,18; −8 % → −244,73; −10 % → −273,98. Con −8 %, 27 de los 36 stops habrían salido **peor** (−107,21) y solo 9 mejor (+44,20).

**Conclusión 3.** Quitar el stop casi no cambia el resultado a 24 h (−174,50 vs −181,72) pero abre un hueco intermedio de **−394,14**, y ese cálculo es *optimista*: no incluye las compras adicionales que seguirían llenándose durante la caída. Solo 10 de 36 posiciones volvieron a su precio medio en 24 h.

**Conclusión 4 (causa raíz).** El 53 % de los fills se repitieron al mismo precio (XRP 0,9635 hasta 6 veces). Eso apila 3–6 niveles en la misma zona, eleva el nocional del stop a 180–343 USDT y convierte un retroceso normal en una pérdida de 7–14 USDT por evento.

> **Recomendación: mantener el stop en −4 %.** No ampliarlo a −8 % (cuesta −63 más en esta muestra) y no retirarlo. Actuar sobre el **re-armado del mismo nivel**, que es el generador real de pérdidas.

---

## 2. Fuentes, método y límites

| Fuente | Contenido |
|---|---|
| API Binance testnet (`userTrades`, `income`, `futuresAccount`) | 1.399 ejecuciones, 521 órdenes, 2.141 filas de income, posiciones y equity finales |
| Logs del bot (`neutral_bot.jsonl*`) | 583 eventos: 410 fills, 36 stops, 52 reanclas, 45 `anchor_set`, 4 arranques |
| Klines 1m de testnet | 8.693 barras × 9 símbolos, 17-nov 22:00 → 23-nov 22:52, **sin huecos** |
| `exchangeInfo` + `premiumIndex` | tick, step, min_notional y 21 funding rates por símbolo |

**Dos modelos complementarios:**

1. **Contrafactual evento por evento** (base de la decisión): para cada uno de los 36 stops se toma la posición **real** del log (cantidad, uPnL, nocional), se reconstruye el precio medio y se recorre el path real de klines 1m durante 24 h con umbrales de −4/−5/−6/−8/−10 % y sin stop. Conservador: mantiene fija la posición, así que **subestima** la pérdida de los stops anchos y del "sin stop" (en la realidad seguirían entrando compras).
2. **Replay completo del grid** (contraste de dinámica): réplica de las reglas del bot con ciclos de 20 s (3 sub-pasos por vela), re-armado inmediato del nivel llenado, comisiones maker 0,02 % / taker 0,04 %, slippage 5 bps en el stop, funding real y guardia diaria. Path intra-vela O→L→H→C / O→H→L→C.

**Validación y sesgos declarados:**
- Los 36 precios reales de cierre del stop coinciden con el mark del log dentro del 1 % (**36/36**).
- El replay a −4 % da −152,76 frente a los −58,54 reales: **sobreestima la pérdida** por sobrellenado y por usar klines de trades de testnet en vez del libro real. Por eso se usa solo para comparaciones *relativas*, no como predicción.
- El log perdió fills (desync del build antiguo): por eso los números de dinero salen de la API y el log solo se usa para identificar eventos.

**Conciliación de la ventana:**
- Wallet: 4.700,73 → 4.648,79 = **−51,94** = −42,90 (realizado) − 8,99 (comisiones) − 0,06 (funding). Cuadra exactamente.
- Equity: 4.694,93 → 4.636,39 = **−58,54**; la diferencia de −5,81 frente al wallet es el uPnL abierto que había al arrancar (−5,81) más el uPnL final (−12,40).

---

## 3. Resultado real

### Por día (realizado y comisiones de la API)

| Día | Ejecuciones | Realizado | Comisiones |
|---|---:|---:|---:|
| 17-nov (desde 23:27) | 47 | −5,27 | 0,61 |
| 18-nov | 244 | −7,98 | 0,81 |
| 19-nov | 121 | **+10,38** | 0,81 |
| 20-nov | 232 | **−40,50** | 2,08 |
| 21-nov | 333 | −13,25 | 2,16 |
| 22-nov | 211 | **+29,37** | 0,86 |
| 23-nov | 211 | −15,64 | 1,65 |
| **Total** | **1.399** | **−42,90** | **8,99** |

El 20-nov concentra el peor día: nueve stops en pocas horas (15:12–18:47 UTC) coincidiendo con la bajada general.

### Por símbolo (API)

| Símbolo | Realizado | Comisiones | Ejecuciones | Stops |
|---|---:|---:|---:|---:|
| HYPEUSDT | **−27,57** | 1,30 | 208 | 5 |
| ARBUSDT | **−22,98** | 0,91 | 249 | 7 |
| SUIUSDT | −10,31 | 0,74 | 96 | 4 |
| XRPUSDT | −9,63 | 0,84 | 46 | 3 |
| ETHUSDT | −3,56 | 0,68 | 43 | 3 |
| SOLUSDT | +2,26 | 1,11 | 124 | 3 |
| BTCUSDT | +3,63 | 0,56 | 38 | 1 |
| JUPUSDT | +9,99 | 1,80 | 400 | 6 |
| 1000PEPEUSDT | **+15,27** | 1,06 | 195 | 4 |

HYPE y ARB explican el 59 % de la pérdida bruta. JUP y PEPE son los únicos contribuyentes claramente positivos **a pesar** de tener 6 y 4 stops respectivamente: su grid compensó con creces.

---

## 4. Anatomía de los 36 stops

**Tamaño de la posición al dispararse el stop** (en unidades de 60 USDT/nivel):

| Niveles apilados ≈ | Nocional | Stops |
|---|---:|---:|
| 1 | ~60 | 12 |
| 2 | ~120 | 12 |
| 3 | ~180 | 8 |
| 4 | ~240 | 2 |
| 6 | ~343 | 1 |

Mediana **114,60 USDT**, máximo **343,17 USDT** (HYPE, 18-nov 16:11). Es decir: **32 de 36 stops ocurrieron sobre posiciones de 1–3 niveles**, pero el apilamiento ocasional es lo que produce los eventos grandes.

**Distribución temporal:** 18-nov: 2 · 19-nov: 3 · 20-nov: 9 · 21-nov: 11 · 23-nov: 11.

**Peores 6 eventos (PnL bruto del stop):**

| Fecha UTC | Símbolo | Pérdida | Nocional |
|---|---|---:|---:|
| 11-18 16:11 | HYPE | −13,92 | 343,17 |
| 11-21 02:41 | HYPE | −9,70 | 226,71 |
| 11-20 15:12 | SOL | −9,18 | 229,04 |
| 11-21 12:35 | SUI | −7,83 | 190,49 |
| 11-21 13:49 | XRP | −7,62 | 188,78 |
| 11-23 13:56 | HYPE | −7,55 | 184,47 |

Tras cada stop, **21 de 36 posiciones habrían alcanzado −8 %** en las siguientes 24 h y solo **10/36 volvieron a su precio medio** en ese plazo. El stop no está recortando rebotes: está cortando posiciones que siguen cayendo o que se quedan por debajo del entry.

---

## 5. Contrafactual: ¿qué habría pasado con otro stop?

Misma posición real, path de 1m posterior, cierre al cruzar el umbral (5 bps de slippage) o mark a 24 h si no se cruza:

| Política | Pérdida total | vs. −4 % |
|---|---:|---:|
| **−4 % (real)** | **−181,72** | — |
| −5 % | −192,38 | −10,66 |
| −6 % | −211,18 | −29,46 |
| −8 % | −244,73 | **−63,01** |
| −10 % | −273,98 | −92,26 |
| Sin stop (mark a 24 h) | −174,50 | +7,22 |
| Sin stop (peor MAE del path) | −394,14 | −212,42 |

**Desglose de por qué −8 % es peor:**
- Mejoró 9/36 stops: **+44,20** (por ejemplo HYPE 18-nov: −13,92 → −2,81; ETH 21-nov 03:33: −4,76 → +2,37).
- Empeoró 27/36 stops: **−107,21** (por ejemplo SOL 20-nov: −9,18 → −17,76; XRP 20-nov: −6,99 → −13,37).
- El stop más ancho se cruza en 21/36 casos, y cuando se cruza la pérdida se duplica.

**Desglose de "sin stop":**
- Mejoró 20/36 (+69,68), peor 16/36 (−62,46): beneficio neto de solo **+7,22** a 24 h.
- A cambio, el peor punto abierto del path es **−394,14**, más del doble de lo que realmente se perdió.
- Además, es un límite inferior: sin stop el bot seguiría comprando en la caída, así que la posición sería mayor y la pérdida también.

**Lectura:** el stop de −4 % cuesta ~7 USDT bruto (~2 USDT netos de comisión) frente a simplemente aguantar 24 h, y a cambio elimina un hueco de −394. Es una póliza barata. Ensancharla cuesta 63 USDT y no compra protección adicional.

---

## 6. Replay completo del grid (contraste)

| Variante | Neto | Stops | Fills | Max DD | Bruto máx. |
|---|---:|---:|---:|---:|---:|
| Stop −4 % (baseline) | −152,76 | 43 | 396 | 172,84 | 972 |
| **Stop −4 % + rearme corregido** | **−119,11** | 47 | 421 | **127,65** | 1.005 |
| Stop −6 % | −91,44 | 28 | 356 | 123,76 | 997 |
| Stop −8 % | −133,42 | 18 | 250 | 154,86 | 1.006 |
| **Stop −8 % + rearme corregido** | **−172,62** | 25 | 238 | 183,88 | 884 |
| Sin stop | −55,39 | 0 | 77 | 126,79 | 867 |
| Sin stop + rearme corregido | −51,23 | 0 | 67 | 139,22 | 884 |

**Importante:** en este replay "sin stop" parece el mejor, pero es un artefacto de tres factores: (1) la ventana termina con un rebote, (2) sin stops el bot deja de operar (77 fills vs 396) y se queda **simplemente sentado sobre −80,78 de uPnL abierto**, y (3) el modelo sobreestima el coste de los stops. No es una recomendación de quitar el stop. El contrafactual del apartado 5, que parte de la posición real, es la base de la decisión.

Lo que sí es consistente entre ambos modelos: **−8 % es peor que −4 %** (con y sin corrección de rearme), y la corrección de rearme mejora el resultado con −4 % y no salva −8 %.

---

## 7. El problema estructural: re-armado del mismo nivel

El bot vuelve a colocar el nivel que acaba de llenarse en el siguiente ciclo de 20 s si el mark está a ≥5 bps del precio de fill. Medido en los 410 fills reales:

- 274 combinaciones distintas de (símbolo, lado, precio).
- **80 combinaciones repetidas, con 216 fills (53 % del total).**
- Hasta **6 fills al mismo precio**: XRP BUY 0,9635.
- Otros casos: JUP BUY 0,2484 ×5, ARB BUY 0,1067 ×5, JUP BUY 0,2176 ×5, HYPE SELL 61,245 ×5.
- Ejemplo literal: PEPE BUY1 a 0,0038237 llenó el 23-11 23:35:00, 23:35:20 y 23:45:29.

**Consecuencias encadenadas:**
1. Se apila inventario en un solo precio en lugar de distribuirlo.
2. El precio medio apenas mejora, así que un movimiento de −4 % desde la zona alcanza antes el stop.
3. El book se queda permanentemente en el tope, así que no hay capacidad para reaccionar.
4. El tope es **blando**: bloquea órdenes nuevas, no los fills de órdenes ya colocadas. Máximo real por símbolo **354,11 USDT** (HYPE, 18-nov 14:34) contra un límite de 240; máximo total 1.211,56 antes del reinicio. Hoy `--check` marca 726,99 frente al tope de 720.

**Simulación del arreglo** (mismo window, mismo −4 %): exigir que el precio se aleje **un spacing completo (0,5 %)** del precio de fill antes de volver a colocar ese nivel → neto **−152,76 → −119,11 (+33,65)** y max DD **172,84 → 127,65 (−45,19)**. Es una mejora direccional en un simulador sesgado: hay que validarla en paper/A-B antes de tocar producción.

---

## 8. Decisión propuesta

1. **Mantener el stop en −4 %.** Coste frente a aguantar: ~7 bruto / ~2 neto. Ensanchar a −8 %: −63 en esta muestra y peor en 27/36 eventos. Quitarlo: hueco de −394 y −80 abiertos en el replay.
2. **No cambiar nada en caliente hoy.** El build desplegado está sano; la siguiente actuación es el re-armado, no el stop.
3. **Preparar el fix del re-armado:** tras un fill, no re-colocar ese nivel hasta que el mark haya recorrido ≥0,5 % a favor (BUY: mark ≥ fill×1,005; SELL: mark ≤ fill×0,995). Es decir, hace falta un viaje de ida y vuelta para recargar el mismo nivel. Simular también un tope **duro** que cancele órdenes del lado bloqueado al llegar a 240/720.
4. **Validar antes de desplegar:** ejecutar el fix en paper o en shadow-mode unos días y comparar fills repetidos, nocional medio por stop y DD, con el stop siempre en −4 %.

---

## 9. Decisión tomada y estado del fix (23-nov)

**Decisión del usuario: mantener el stop en −4 %.** No se cambió nada en el VPS. Verificación posterior: servicio `active`, `--check` OK (bruto 726,82), `STOP_LOSS_PCT = 0,04` y md5 de `neutral_bot.py` intacto (`69511726e866aa0bb0328a3f3e107af6`).

**Fix de re-armado preparado, NO desplegado:**
- Candidato: `C:\Users\Lenovo\AppData\Local\Temp\opencode\neutral-bot-deploy\neutral_bot_rearmfix.py` (copia del build actual + la regla de un espaciado de recorrido).
- El repo local `execution\neutral_bot.py` sigue **sin cambios**.

Validación local realizada:
1. `py_compile` correcto.
2. Test unitario con cliente falso (`test_rearm.py`): el build actual recarga BUY1 con el mark a solo 0,1 % del fill; el candidato lo bloquea hasta que se aleja 0,5 % y lo libera después. Mismo resultado para el lado SELL. ✅
3. Test de compatibilidad (`test_state_compat.py`) con una copia del `grid_state.json` real del VPS: estado v2 cargado sin alterar anclas ni slots, `last_fill` añadido y persistido en los 9 símbolos. ✅

**Despliegue en modo sombra (decisión del usuario, 23-nov 23:16 UTC):**
- Decisión: **modo sombra en el VPS**, no sustituir el build vivo.
- `neutral_bot_shadow.py` en `/opt/trading-engines/execution` (md5 `8d06c24085afbfd7c948852862b488df`), servicio `neutral-shadow.service` **enabled/active**, `Restart=always`, mismo intervalo de 20 s.
- Aislamiento: lock propio `neutral_bot_shadow`, estado propio `state/grid_state_shadow.json`, log propio `logs/neutral_bot_shadow.jsonl` (cubierto por el logrotate existente).
- El sombra **refleja el estado vivo en cada ciclo** y detecta los fills por su cuenta comparando los slots del ciclo anterior, para no perder el fill aunque el vivo ya haya recolocado el nivel.
- Mutaciones bloqueadas por código: `place_order`, `cancel` y `close_position_market` nunca se llaman (registran `shadow_would_place` / `shadow_would_cancel`); `risk_guard.daily_check` está desactivado en sombra para no escribir el `KILL_SWITCH` compartido.
- Test de seguridad (`test_shadow_safety.py`): un ciclo completo contra un cliente falso que registra mutaciones → **0 mutaciones**, 44 intenciones registradas. ✅
- Verificación en caliente: `neutral-bot` sigue `active`, `--check` **OK** (bruto 727,69), md5 del build vivo intacto, sin errores en el journal del sombra. **No se ha creado ninguna orden huérfana.**

**Qué medir en los próximos días:** `shadow_detected_fill` y los bloqueos por re-armado frente a los fills repetidos del vivo, nocional medio por stop y max DD. Solo con esos datos se decidirá si se promueve el candidato a build principal (siempre con el stop en −4 %).

---

## Apéndice A — Los 36 stops (contrafactual por evento)

`Pérdida −4 %` es el uPnL real del log. `−8 %`/`sin stop` son la simulación del mismo path. `Recup.` = primera vez que el precio volvió al promedio de entrada en 24 h.

| Símbolo | Hora UTC | −4 % | −8 % | Sin stop | Toca −8 % | MAE % | Recup. |
|---|---|---:|---:|---:|---|---:|---|
| ARB | 11-18 14:38 | −7,11 | −8,46 | −8,46 | — | −5,5 | — |
| HYPE | 11-18 16:11 | −13,92 | −2,81 | −2,81 | — | −4,75 | 11-19 07:07 |
| JUP | 11-19 00:41 | −2,50 | +1,23 | +1,23 | — | +7,49 | 11-19 19:07 |
| ARB | 11-19 17:03 | −2,30 | −4,45 | −6,53 | 11-20 02:35 | −11,25 | — |
| SUI | 11-19 21:16 | −4,69 | −8,89 | −16,05 | 11-20 13:31 | −13,5 | — |
| JUP | 11-20 01:54 | −7,21 | −13,32 | −15,19 | 11-20 04:50 | −11,83 | — |
| ARB | 11-20 04:31 | −4,60 | −8,91 | −14,39 | 11-20 18:48 | −12,61 | 11-20 08:21 |
| HYPE | 11-20 11:55 | −4,74 | −8,83 | −13,06 | 11-20 15:19 | −15,97 | — |
| SOL | 11-20 15:12 | −9,18 | −17,76 | −6,90 | 11-20 20:36 | −10,78 | — |
| XRP | 11-20 15:16 | −6,99 | −13,37 | −6,12 | 11-20 20:34 | −10,06 | — |
| PEPE | 11-20 15:17 | −4,74 | −8,91 | −6,36 | 11-21 03:31 | −10,65 | — |
| JUP | 11-20 15:47 | −2,40 | −4,58 | −3,12 | 11-21 04:07 | −9,53 | 11-20 22:13 |
| ETH | 11-20 16:02 | −4,77 | −8,68 | −2,04 | 11-21 03:31 | −9,62 | — |
| ARB | 11-20 18:47 | −4,75 | −8,90 | −3,16 | 11-21 03:32 | −10,26 | — |
| HYPE | 11-21 02:41 | −9,70 | −17,62 | −5,18 | 11-21 03:32 | −9,86 | — |
| SUI | 11-21 03:30 | −2,45 | −4,44 | −1,55 | 11-21 03:53 | −9,81 | — |
| ETH | 11-21 03:33 | −4,76 | +2,37 | +2,37 | — | −4,92 | 11-21 06:47 |
| XRP | 11-21 04:08 | −6,99 | +3,03 | +3,03 | — | −4,73 | 11-21 11:33 |
| JUP | 11-21 05:32 | −5,07 | −2,11 | −2,11 | — | −5,44 | 11-21 13:48 |
| SUI | 11-21 12:35 | −7,83 | −15,98 | −13,96 | 11-22 09:58 | +9,32 | — |
| PEPE | 11-21 13:36 | −0,64 | −0,40 | −0,40 | — | +5,42 | 11-22 05:20 |
| HYPE | 11-21 13:37 | −2,45 | −5,13 | −4,75 | 11-22 12:17 | +8,76 | — |
| ARB | 11-21 13:39 | −6,28 | −8,81 | −8,81 | — | +6,56 | — |
| XRP | 11-21 13:49 | −7,62 | −5,61 | −5,61 | — | +5,16 | — |
| JUP | 11-21 13:50 | −2,50 | −2,90 | −2,90 | — | +6,4 | — |
| JUP | 11-23 03:21 | −2,68 | −5,39 | −3,57 | 11-23 05:43 | +14,76 | — |
| SUI | 11-23 11:39 | −3,41 | −7,08 | −2,47 | 11-23 13:58 | +13,26 | — |
| HYPE | 11-23 13:56 | −7,55 | −15,48 | −4,64 | 11-23 14:03 | +12,57 | — |
| SOL | 11-23 13:56 | −7,46 | −15,40 | −3,22 | 11-23 14:16 | +11,21 | — |
| PEPE | 11-23 13:58 | −2,84 | −5,34 | +0,20 | 11-23 14:17 | +9,95 | 11-23 22:35 |
| ETH | 11-23 13:59 | −2,33 | −4,70 | −0,87 | 11-23 14:26 | +9,38 | — |
| BTC | 11-23 14:08 | −4,74 | −2,33 | −2,33 | — | +7,43 | — |
| ARB | 11-23 14:12 | −2,81 | +1,78 | +1,78 | — | +8,29 | 11-23 19:10 |
| PEPE | 11-23 17:42 | −2,30 | −4,00 | −4,00 | — | −6,72 | — |
| SOL | 11-23 19:37 | −4,69 | −6,34 | −6,34 | — | −5,39 | — |
| ARB | 11-23 19:37 | −4,72 | −6,21 | −6,21 | — | −5,44 | — |
| **Total** | | **−181,72** | **−244,73** | **−174,50** | **21/36** | | **10/36** |

---

## Apéndice B — Archivos del análisis

Ubicación: `C:\Users\Lenovo\AppData\Local\Temp\opencode\neutral-bot-deploy\`

| Archivo | Uso |
|---|---|
| `fetch_klines.py` / `klines_1m.json` | Klines 1m correctos (2026) de los 9 pares |
| `truth_window.py` / `truth_window.json` | Verdad de la API paginando `userTrades` hacia atrás |
| `events_6d.json` | 583 eventos del log de los 6 días |
| `rules_funding.json` | tick/step/min_notional y funding real |
| `stop_counterfactual.py` / `.json` / `.txt` | Contrafactual de los 36 stops y curva de umbrales |
| `simulate_grid_v2.py` / `sim_results.json` | Replay completo del grid |
| `simulate_grid_v3.py` / `sim_results_v3.json` | Replay con corrección de re-armado |
| `rearm_stats.py`, `per_symbol_truth.py`, `truth_breakdown.py` | Estadísticas de apilamiento y conciliación |
