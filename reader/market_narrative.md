# MARKET NARRATIVE — estado de la historia por par (compartido entre sesiones)

**Actualizado:** 2026-11-28 (ATAS cerrado a propósito; early-engine retirado; fuentes: Binance + scanner crudo + TakeProfit) · **Mantenido por:** sesiones de análisis en vivo
(exec briefs) y el cron horario de briefs. REGLA: cada lectura/brief CONTINÚA
esta historia (qué cambió desde la última entrada) y la actualiza al cerrar.
Nunca reiniciar de cero.

---

## RÉGIMEN DE MERCADO (2026-11-28 14:52, post-conversión repo a solo-lectura)

**BAJISTA SINCRONIZADA SIN CAPITULACIÓN AÚN.** 11/12 pares con máximos
decrecientes (lh) en 12v vs 12v previas — todo el tablero baja junto, salvo
SPCX (hl+lh, compresión, pos 0.64) y XAU plano (+0.1%). El tape NO muestra
pánico: taker skew 24h entre 0.47-0.50 en los 12 pares (venta solo
ligeramente agresiva) — drift lento, no fuga. El funding de BTC que había
cruzado a ≈0 VOLVIÓ a +0.0018%/8h (+1.8% APR) con OI plano: el drift a
negativo NO se confirma, oscila. Única unanimidad del tablero: BTC 4/4 venues
bid-side en book top-5 (bids pasivos bajo el precio mientras gotea).

**Pisos episode-stats frescos (n=578-837 episodios gemelos, dd −8..−11%):**
1000PEPE 0.002985 (p25 0.002707) · ARB 0.0980 (p25 0.0899) · SUI 0.582 (p25
0.538) · XRP 0.866 (p25 0.824) · SOL 64.85 (p25 60.5) · BTC 56.524 (p25
54.587). Recuperación 30d en 62-68% de gemelos (BTC 83%).

**Gauges de combustible (funding × OI-24h):** 1000PEPE funding −0.0728%/8h
(−80% APR) con **OI +10.5%** = cortos APLICANDO, no quemando → piso
prematuro, el patrón §5.7 sigue armándose. ARB funding +11% APR POSITIVO con
OI −1.4% = **longs pagando en caída, combustible CARGADO para liquidaciones**.
BTC sin firma de suelo (funding neutro/positivo, OI plano).

Triggers que cambian la lectura: BTC funding sostenido negativo + OI sangrando
(= capitulación empieza) · PEPE OI cayendo con funding −0.07% (= combustible
quemándose, piso prematuro → firma) · ARB OI −5% intradía (= liquidación de
longs) · skew 24h <0.45 en el núcleo (= pánico de taker) · reclaim PEPE
0.00344 / ARB 0.120 (= quiebres anulados).

**TakeProfit cloud:** la alerta del piso de PEPE (cross_down 0.00344, Bybit
perp) disparó 27 veces el 28-nov en 4 ráfagas UTC = reclaim-and-fail
repetido (el precio pelea el piso roto desde abajo). Las 4 alertas de pisos
fueron REMOVIDAS ese mismo día a petición del usuario — sin capa de alertas
24/7 desde entonces (solo briefs horarios). Sigue pendiente el token
personal de la Platform API (footprint/TPO/order book — el reemplazo real
del order-flow sin ATAS).

**15:54 delta (1h después):** PEPE ROMPIÓ la micro-base 0.00339-0.00341
(0.003350, −5.2% 24h, pos 0.04) con OI subiendo a +11.3%/24h y funding
−0.069%/8h — los cortos siguen apilando, no capitulan; nuevo territorio sin
referencia local, piso gemelo 0.002985 (p25 0.002707). BTC funding se REVIRTIÓ
arriba: +0.0048%/8h (+5.2% APR, desde +1.8%) con OI +0.6% — largos comprando
el dip y pagando funding = combustible de liquidación-larga, lo contrario de
la capitulación. ARB pos 0.02 pegado al mínimo con OI −1.6% y funding positivo
(long-trap armado). SUI pos 0.04, a +1.4% del piso 0.644 — prueba inminente.
Skews 24h 0.47-0.50 en todo el tablero: sin pánico de tape. Coinglass sigue
bloqueado (401 Upgrade plan — cuenta sin plan activo).

---

## RÉGIMEN DE MERCADO (2026-11-28 19:55, brief 12 pares)

**LOS PISOS ESTÁN CAYENDO EN CASCADA.** Todos los pares lh=True salvo XAU
(hl y lh — compitiendo). ARB rompió su piso 0.120 (−7.9% debajo — la brecha
más profunda), 1000PEPE rompió 0.00344 (−1.2%), SUI en prueba (+2.0%), XRP
acercándose (+4.7%), SOL +7.5%. **El funding de BTC cruzó a ≈0 (−0.0000032)**
tras semanas positivo — el drift a negativo (la señal de capitulación
esperada) EMPEZÓ. BTC 59.4k, ETH 1.648, NVDA 147.9, JUP al mínimo de 24h.
Solo XAU compite. Scanner neutral ×12.

## 1000PEPE (par objetivo del bridge)

**Arco:** 0.00439 → flush 0.00369 → firma de suelo → absorción invalidada →
capitulación (tocó piso 0.00344, aguantó 1 día) → **28-nov: PISO CEDIDO con
cierre (0.003402, −1.1% bajo el piso)** con funding re-apiñado a −7.3×
(cortos pagando caro apostando el quiebre). El patrón que §5.7 midió como
perdedor (funding armado + piso roto) está ocurriendo EN VIVO.

**Territorio sin referencia:** 0.00369 (vieja pierna) y 0.00344 (piso
estadístico) ambos cedidos. Debajo no hay piso calculado — el nuevo episodio
requiere re-ejecutar episode-stats. Micro-base en construcción: 5m plana
0.00339-0.00341 (el suelo roto probado como resistencia).

**Niveles:** resistencia = 0.00344 (el piso roto, ahora techo); reclaim de
0.00344 anularía el quiebre. Abajo: sin referencia — pedir episode-stats
fresco para el nuevo episodio antes de dar cualquier "cuánto más cae".

## ARB — piso roto

ARB 0.11052, **−7.9% debajo de su piso estadístico 0.120** — la brecha más
profunda del tablero. Sin referencia debajo (episode-stats fresco necesario).

## SOL / XRP / SUI / ARB / HYPE (débiles, pisos estadísticos)

Suelos episode-stats vigentes: SOL 65.5 · SUI 0.644 · XRP 0.896 · ARB 0.120.
XRP 0.957 (rebotando del dollar level roto, mínimos crecientes), SUI 0.719 (a un 10% de su piso),
SOL 71.4 (a un 8% de su piso 65.5). Todos con mínimos crecientes en 12h — periferia construyendo
suelos mientras el núcleo gotea. HYPE = fuerza relativa recurrente (+2.3%
en tablero rojo).

**17-nov 19:40 COT:** SOL 75.3 rompió 74.29 (barrió 71.02, +5.5% 24h); XRP
0.984 recuperó 0.9766 y el dollar level, mira 0.9911; SUI 0.7356 comprime
0.7135-0.7441 (LH/HL, precio en el vértice); ARB 0.132 en medio del rango
0.1279-0.1351; HYPE 69.65 recuperó 68.82, techo 70.71. Pisos episode-stats
sin tocar: la periferia ya no construye suelo, empieza a resolverlo.

**18-nov 14:54 COT:** SUI 0.7178 (−0.3% 24h, RS vs BTC −1.8%/ETH −2.0%)
resolvió la compresión 0.7135-0.7441 POR ABAJO: barrido 0.7024 (nuevo mínimo
bajo 0.7056) y reclamo hasta 0.7239; ahora de vuelta dentro del valor 3d
(POC 0.7216, VAL 0.7149, VAH 0.7310) pero bajo el POC. Estructura 15m sigue
LH 0.7340 → 0.7286 → 0.7239: spring en prueba, sin CHOCH. Funding −0.008%/8h,
LS 2.18, OI 101M SUI; DOM Binance +20% (muro bid 0.7174/361k, ask 0.7202/374k);
tape 10s comprador 6.4k vs 1.5k pero cierra con prints de venta. ATAS cerrado:
sin footprint/CVD por barra, gate UNAVAILABLE → sin plan (Rule 10).

**27-nov 17:20 COT — JUP (target activo del bridge, lectura live):**
0,2472 Binance (+3,8% 24h, rango 0,2352-0,2535, pos 65,6%), 0,2473 OKX 5m.
Estructura 1h HH/HL con pivote alto 0,2535 y soporte 0,2465→0,2413; en 15m
LH reciente 0,2503→0,2491 con cierre 0,2472 (por debajo de EMA20 0,2480).
Flujo OKX 5m: CVD +63.829 en 50 barras, taker_buy 0,773 (agresión compradora),
PERO funding −0,0076%/8h (los largos pagan, grooves) y OI 3,65M: subida con
cortos cubriendo más que compra nueva. RSI 40,6 (débil). CoinGecko JUP 0,2475
(+3,9%), con BTC −1,5% y ETH −2,4% (JUP resiste en día rojo del núcleo).
Polymarket sin mercados (URLError). Gate verdict UNAVAILABLE por contrato roto
(dom_source=None en rules.json 3.5.0); scanner sí tiene 4 venues vivas: bias
NEUTRAL por construcción. Modo READ-ONLY: sin plan (Rule 10). Sin ATAS ni chart
tab de TakeProfit abierta: sin footprint ni tape.

**30-nov 14:35 COT — JUP (continuación de la lectura del 27-nov):** el rebote
que entonces se sostenía sobre 0,2465 falló: el precio perdió 0,2413 y hizo
mínimo 0,2338 (14:15 UTC), recuperó hasta 0,2469 (17:15 UTC) y ahora cotiza
**0,2420** (Binance 0,2419, −2,7% 24h; CoinGecko 0,2438, −2,0%). En 15m la
secuencia es LH 0,2487→0,2469 con HL 0,2338→0,2413: compresión, no tendencia;
cierre de la última barra cerrada 0,2434 por debajo de EMA20 0,2426 y EMA50
0,2428 (ambas por encima del precio). Fib del drop 0,2487→0,2338: 0,5 en
0,24125 y 0,618 en 0,2430 — el precio está justo entre ambos. TakeProfit WS2:
libro B 64% (1,15M) vs S 36% (641,7K), muro bid 0,2413 (79,92K) y muro ask
0,2429 (76,50K) con total ask 398,10K; spread 1 (0,04%); tape 0,1/s, 10s Δ
+36 (flujo casi nulo, sin pánico). Funding −0,00646%/8h (cortos pagan, igual
que el −0,0076% del 27-nov): sigue siendo subida/caída con cortos cubriendo, no
compra nueva. Macro rojo sincronizado: BTC −3,6%, ETH −2,4%, SOL −2,2%.
Polymarket sin mercados abiertos. **Cambio de régimen del repo:** el 28-nov se
retiró `reader/verdict.py` (repo convertido a solo lectura), así que ya no hay
gate ni bias publicado: scanner 4 venues vivas, bias NEUTRAL por construcción,
modo READ-ONLY sin plan (Rule 10). Niveles abiertos: 0,2413 (perderlo con
cierre 15m abre 0,2395/0,2338) y 0,2457–0,2469 (recuperar confirma el HL).

**30-nov 17:26 COT — JUP (misma sesión, 3 h después):** el escenario de
"recuperar 0,2457–0,2469" se CUMPLIÓ. Mínimo 0,2411 (20:15 UTC) defendido,
rally a 0,2477 (barra cerrada 22:00 UTC) y precio live **0,2463** en TakeProfit
(chart ahora en **5m**, lo cambió el usuario). La secuencia de LH quedó rota:
0,2469 → 0,2448 → 0,2454 → 0,2477; EMA20 0,2434 / EMA50 0,2431 ya están por
debajo del precio. TakeProfit WS2: tape **4,8/s · 10s Δ +3.939** con bloque de
compra 5.232 en 0,2462 (agresión compradora real, no shorts cubriendo); libro
B 64% (1,04M) vs S 36% (588,56K), muro ask 0,2470 (47,66K) y muros bid 0,2454
(78,48K) / 0,2455 (75,81K). Funding **+0,00003003** (+0,003%/8h): volvió a
positivo desde el −0,00646% de las 14:35 — los largos vuelven a pagar. Macro
menos rojo: JUP +0,27%, BTC −0,70%, ETH +0,97%, SOL +2,10% (JUP va detrás de
SOL/ETH). Polymarket sin mercados. Gate sigue retirado, READ-ONLY sin plan.
Niveles ahora: 0,2470 (muro ask / techo inmediato) y 0,2454–0,2455 (muros bid
que sostienen el rally); perder 0,2454 con cierre 15m devuelve el precio a la
compresión previa.

**30-nov 20:09 COT — JUP (cierre de sesión, con el indicador nuevo en vivo):**
el máximo 0,2506 (23:45 UTC) no se sostuvo; precio live **0,2454** TakeProfit /
0,2451 Binance (−1,1% 24h). 15m: HH 0,2506 con HL 0,2411→0,2424 y última barra
cerrada 0,2451, por debajo de EMA20 0,2458 pero sobre EMA50 0,2447. Chart ahora en
**5m** y el indicador `TPO and Footprint Confluence` ya está aplicado: POC y VAL
0,2440, VAH 0,2450, IB midpoint 0,2455, delta de footprint **+28.284** (agresión
compradora fuerte en el perfil). Precio entre VAH 0,2450 y IB 0,2455: aceptación
por encima del value area, sin confirmar el eje de sesión. Book WS2 B 59%
(1,01M) vs S 41% (714,83K), muros ask 0,2457/0,2458 (~58–59K) y muro bid 0,2449
(92,46K), total bid acumulado 0,2445 (350,92K). Tape header 0,0/s Δ 0 (sin flujo
fiable; solo prints aislados en 0,2454). Funding +0,0026%/8h, largo pagando
ligeramente. Macro: BTC −1,17%, ETH 0,00%, SOL +0,88%. Scanner 4 venues vivo;
gate retirado, READ-ONLY sin plan. Niveles abiertos: 0,2455 (IB midpoint) y
0,2449/0,2440 (muro bid / VAL); perder 0,2440 con cierre 15m rompe el value area.

**30-nov 20:44 COT — JUP (feed en vivo corregido):** el escenario bajista se
cumplió: perdió 0,2440 y cotiza **0,2425** Binance / 0,2427 TakeProfit (−0,98%
24h), justo sobre el mínimo local 0,2424 (21:30 UTC). 15m: mínimos 0,2411→0,2424
y máximo 0,2506; última barra cerrada 0,2429 (01:15 UTC), por debajo de EMA20
0,2454 y EMA50 0,2446. Book WS2 B 61% (1,07M) vs S 39% (697,64K) con muros bid
0,2420/0,2419 (~59–64K) y muro ask 0,2432 (63,16K); tape un bloque aislado de
compra 3.704 en 0,2427. El feed WebSocket del indicador traía flujo de XRPUSDT
porque `DataFeed` no conoce el instrumento del chart: se corrigió con
`?symbol=JUPUSDT` (v4) y ahora reporta para JUP tape Δ +2.842, book imbalance
−94,3% en el mejor libro, muros 0,2420/0,2421 y funding +0,0026%/8h. Macro JUP
−1,04% vs BTC −0,76%, ETH +0,58%, SOL +1,55%: JUP queda rezagado del rebote del
complejo. Scanner 4 venues vivo, gate retirado, sin plan. Niveles: 0,2446 (EMA50)
y 0,2454 (EMA20) para recuperar; 0,2420/0,2419 como piso, y 0,2411/0,2338 si cede.

**01-dic 11:21 COT — JUP (reversión completa en 15 h):** recuperó 0,2446 y 0,2454
y ahora cotiza **0,2476** Binance / 0,2479 TP (+1,48% 24h). Máximos 0,2496
(04:00 UTC), 0,2495 (09:30) y 0,2506 (11:30); mínimos 0,2404 (06:45), 0,2463
(10:00) y 0,2399 (14:30). Última barra cerrada 0,2479, ya por encima de EMA20
0,2458 y EMA50 0,2457 (casi igualadas: compresión de medias). Tape agresivo:
10s Δ **+11.464** con bloque de 11.512 en 0,2480; el feed v4 confirma el mismo
símbolo con tape Δ −11.788 en la muestra anterior (rápido reverso) y book
imbalance −99,1% en el mejor libro. Book WS2 B 61% (845,80K) vs S 39% (541,49K),
muro ask 0,2485 (29,61K) y muro bid 0,2472 (65,60K) con total 0,2471 (246,88K).
Funding volvió a **−0,00000474** (−0,00047%/8h): los cortos pagan otra vez.
Macro rojo→verde: BTC +2,94%, ETH +3,17%, SOL +3,00%, JUP +1,53% — el complejo
rebota más fuerte que JUP. Scanner 4 venues, feed/túnel activos, gate retirado.
Niveles: 0,2485/0,2496 como techo; 0,2463/0,2457 como soporte de la recuperación.

**01-dic 16:05 COT — JUP (falló el techo 0,2485):** el máximo 0,2508 (18:45
UTC) fue rechazado y el precio retrocedió a **0,2450** Binance / 0,2448 TP
(+0,29% 24h), por debajo de EMA20 0,2469 y EMA50 0,2466. 15m: mínimos 0,2463
→ 0,2399 → 0,2443, máximos 0,2506 → 0,2499 → 0,2508: LH seguido de HL todavía
vivo, con el rebote de 0,2443 sin llegar a las medias. Feed JUPUSDT en vivo:
tape Δ +771, book imbalance +17,7%, muro bid 0,2448 (182K) vs ask 0,2449
(60,8K). WS2 B 71% (1,31M) vs S 29% (546,03K), muro ask 0,2454 (51,21K) y
muro bid 0,2440 (194,80K) con total 0,2439 (622K). Funding volvió a positivo
+0,005%/8h (largos pagando). Macro risk-on sincronizado: BTC +3,28%, ETH +2,88%,
SOL +3,60%, JUP +0,44% — JUP se queda muy por detrás del complejo otra vez.
Scanner 4 venues, feed/túnel activos, gate retirado, sin plan. Niveles: 0,2466/
0,2469 (medias, techo inmediato) y 0,2443/0,2440 como piso; perder 0,2439 abre
0,2399.

**02-dic 13:35 COT — tablero de 12 pares (scanner + Binance 1h):** 10/12 en
rojo 24h; solo ARB +1,16% y XAU +0,13% verdes. HH/HL todavía vivo en BTC
(60.007, −1,44%, pos 0,29), JUP (0,2413, −1,14%, pos 0,36), SOL (72,38,
−1,32%, pos 0,24) y SUI (0,674, −0,56%, pos 0,46): son pullbacks dentro de
estructura alcista, no tendencias activas. Rango/mixto: PEPE 0,0034619 (−3,08%,
LH/HL), ARB 0,11725 (+1,16%, LH/HL), ETH 1.683,34 (−1,50%, solo HL). Flojos con
mínimos decrecientes: HYPE 66,90 (−3,81%, pos 0,16), XRP 0,9402 (pos 0,15),
NVDA 154,45 (pos 0,25), SPCX 136,17 (pos 0,27) y XAU 3.646 (LH/LL pero pos
0,83, divergente). JUP objetivo: rango 24h 0,236–0,2508, media 20/50 0,2469/
0,2466, soporte 0,236/0,2399. La rotura que cambia el tablero: BTC cerrar 1h
sobre 61.294 (reanuda HH/HL) o perder 59.475 (rompe el patrón del núcleo).

**02-dic 13:45 COT — SUI (session-stats v2 + ADX + funding):** precio 0,6743,
apertura de sesión UTC 0,6675, 14 barras 1h transcurridas, 61 sesiones
comparables. z horizon-matched **0,55 (LOW)** → sin estiramiento estadístico,
no se evalúa agotamiento. Régimen vol 0,53%/barra vs mediana 0,74% (ratio 0,71,
low-vol limítrofe, sin ajuste). Kurtosis exceso 9,29 → colas gordas, se usan
cuantiles empíricos. Piso estadístico: stretch −1σ 0,6429 / −2σ 0,6285;
N-bar(14) −2σ 0,6306; 1-bar −2σ 0,6618; p10 pullback 0,6443 y p5 0,6210.
Techo: stretch +1σ 0,6814 / +2σ 0,7101; p90 rally 0,7043. ADX14 1h 13,7 sin
tendencia, +DI 26,5 > −DI 18,9. Funding −0,00231%/8h (cortos pagan) con OI
91,85M SUI / $61,7M y LS 2,04 (67% long accounts): largos cargados por número,
pero pagando los cortos → asimetría/squeeze risk si sube. Feed SUIUSDT: tape Δ
+26.249, book imbalance +51,6%, muros 0,6742 (288,7K) vs 0,6743 (282,6K).
Macro SUI −0,44% vs BTC −1,23% / ETH −1,24%: resiste algo mejor. TakeProfit
sigue en JUP, sin tape/DOM propio de SUI. Modo READ-ONLY: contexto, sin plan.

**02-dic 13:51 COT — SUI (brief fresco con panel obligatorio):** precio 0,6759,
sesión 0,6675, 14 barras 1h, 61 sesiones comparables. z 0,63 LOW; sesión +2σ
0,7101 / −2σ 0,6285, 1-bar ±2σ 0,6879/0,6635; p10 0,6460, p90 0,7061. ADX14
14,1 con +DI 27,4 > −DI 17,5; vol 0,53% vs 0,74% (ratio 0,72) → compresión.
Funding −0,00231%/8h, OI 91,85M ($61,7M), LS 2,04 con 67% long accounts.
Estructura 1h HH 0,6816 pero LL 0,6601; 15m LH 0,6816→0,6758 con HL
0,6601→0,6671→0,6657: mixto. Feed SUIUSDT: tape Δ osciló −1.501 → +16.299 en
segundos, imbalance −51% → −15,7%, muros 0,6756/0,6760 vs 0,6757/0,6761.
CoinGecko SUI −0,21% vs BTC −1,46%, ETH −1,55%: resiste. CORRECCIÓN 14:00 COT: TakeProfit SÍ estaba abierto en SUI/USDT.P (chart 5m +
WS2 MarketDepth), mi lectura anterior declaró "sin widgets" por error de espera
del grid. WS2: B 58% (1,71M) vs S 42% (1,26M), muro ask 0,6760 (606,13K) y
muro bid 0,6739 (674,66K), footprint 5m Δ 7,9 neutro; tape en calentamiento
(0,0/s, sin prints). Además el indicador `TPO and Footprint Confluence` está
atado a `?symbol=JUPUSDT`: en el chart de SUI sus líneas de feed son flujo de
JUP, no de SUI — declarado y descartado. Sin plan (READ-ONLY).

**Solución del enlace del feed (14:10 COT):** Indie no expone el símbolo del
chart (`Context` solo OHLCV/tiempo/índices/chart de dibujo; no `self.symbol`),
así que no se puede ligar solo. Se publicó `TPO and Footprint Confluence Multi`
(`platform_uid=MHA2Rsh9HcFbrz8a67mY8`, v1, compile + runtime OK) con parámetro
**Flow symbol** que construye `?symbol=` en la URL del feed. En el chart de SUI
hay que dejarlo en `SUIUSDT`; las copias ligadas a JUP/SUI quedan como histórico.
Feed SUIUSDT verificado en vivo tras el cambio.

**02-dic 09:57 COT — briefing de apertura / tablero:** 10/12 pares en rojo 24h;
solo ARB +1,38% y XAU +0,18% verdes. HH/HL en BTC (59.824, −2,15%, pos 0,21),
JUP (0,2415, −0,49%, pos 0,37), SOL (72,44, −1,56%, pos 0,27) y SUI (0,6745,
−0,46%, pos 0,48): structure alcista pero en retroceso. Rango/mixto PEPE
(−2,58%, LH/HL), ARB (+1,38%, LH/HL), ETH (−2,10%, solo HL). Flojos HYPE −4,02%
pos 0,21, XRP pos 0,13, NVDA −4,38%, SPCX −0,96%, XAU divergente pos 0,82.
SUI panel: sesión 0,6675, 15 barras, z 0,71 LOW (61 sesiones), sesión ±2σ
0,7011/0,6319, 1-barra ±2σ 0,6882/0,6638, p10 0,6463, p90 0,7065; ADX14 13,6
con +DI 24,3 > −DI 19,5; vol 0,52% vs 0,74% (ratio 0,70) compresión; funding
−0,00231%/8h, OI 91,76M ($61,9M), LS 2,04 y 67,1% long accounts. Estructura 1h
HH 0,6816 / HL 0,6657; 15m LH 0,6816→0,677 y HL 0,6657→0,6711. TakeProfit:
WS1 chart en JUP, WS2 DOM en SUI (B 50% 1,15M vs S 50% 1,16M, muros 0,6777/
0,6753, footprint 5m Δ 2,55K); tape WS2 en calentamiento. Feed SUIUSDT:
tape Δ −10.937 → −6.591, imbalance +95,5% → −14,8% en segundos. Macro SUI
−0,59% vs BTC −2,19%, ETH −2,09%, SOL −1,69%. Sin plan (READ-ONLY).

**02-dic 10:55 COT — JUP (live analysis, par del chart y del DOM):** WS1 chart
y WS2 MarketDepth ambos en JUP/USDT.P; tape WS2 en calentamiento. Precio 0,2388,
sesión 0,2388, 16 barras 1h, rango 24h 0,236–0,2508 (pos 0,07). Stats v2:
z 0,007 (61 sesiones) LOW; sesión ±2σ 0,2187/0,2617, 1-barra ±2σ 0,2337/0,2440,
p10 0,2259, p90 0,2534; kurtosis 4,78; régimen 0,77 compresión. ADX14 11,5 con
−DI 25,3 > +DI 19,4 (sesgo bajista débil, sin tendencia). Funding −0,00119%/8h,
OI 52,45M JUP ($12,7M), LS 1,0186 y 50,5% long accounts (equilibrado).
Estructura 1h LH 0,2508→0,2452 con HL 0,236→0,2379; 15m HH reciente 0,2439 y
HL 0,2391: mixto, precio en la parte baja del rango. WS2 B 60% (1,49M) vs S 40%
(991,8K), muros 0,2399 (607,9K) / 0,2377 (654,1K), footprint 30m neutro. Feed
JUPUSDT: tape Δ −1.074 → +1.052, imbalance +54% → −56% en segundos. Macro JUP
−3,58% vs BTC −2,32%, ETH −2,10%, SOL −2,08%: el más débil del complejo.
Gate retirado, sin plan.

**26-nov 10:37 COT:** SUI 0.6602 en el value area 3d (POC 0.66775, VAH 0.67784,
VAL 0.64037) pero **bajo el POC** — el viejo piso 0.644 ya no está en juego:
la caída desde 0.7178 del 18-nov se asentó en la mitad baja del valor. DOM
Binance +4.6% (muro bid 0.6594/177k persistente, ask 0.6611/110k persistente);
ráfaga de compras a 0.6601 con sizes idénticos 1136.2 SUI ×6 = firma
algorítmica/TWAP, no flujo orgánico. CVD agregado 1m +157k / 5m +232k apenas
positivo; funding +0.0001, LS 1.90 ( desde 2.18), OI 97.3M (desde 101M):
longs menos hacinados pero aún sesgados. Spot CoinGecko 0.6589 (+5.0% 24h)
superando a BTC +3.24% / ETH +2.67%; Polymarket solo 6.0% a $1.40 antes de
2027 y 16.5% a dip $0.40. ATR p22, contracción −0.25, expected move 0.94%/16
barras: compresión, no expansión. SÍ hay datos en el chart de TakeProfit: OHLCV
100 barras 15m (Binance) y footprint 5m del widget — barrido 0.6492 a las 15:00
UTC con 12.5M velas (6x normal) y reclamo inmediato a 0.6601 = capitulación/
spring; footprint de la barra 55% compra 1.63M vs 45% venta 1.32M, delta +43.1K
en 0.6601, muro bid 0.6593/166K defendido. Pivotes 15m: LH 0.6696 → 0.6692 →
0.6650 → 0.6605 (aún sin CHoCH; hace falta cierre >0.6650). Fib del drop
0.6746→0.6492: retr 0.5 0.6619 (confluence con muro ask 0.6611) y retr 0.618
0.6589 (confluence con muro bid 0.6593). Lo que falta es el GATE: `verdict.py`
sigue **UNAVAILABLE** ("payload nulo") porque el bridge ATAS degradado no
entrega el payload, aunque los datos estén visibles en TakeProfit → sin plan
(Rule 10). Invalidación abierta: cierre >0.6650 = CHoCH / abre POC 0.66775;
cierre <0.6492 = la capitulación falló y expone VAL 0.64037.

**26-nov 13:51 — GATE recableado al scanner (decisión del usuario):** el gate ya
no depende de ATAS: `verdict.py --json --symbol <SYM>` usa `/features` y
`/verdict` de scanner-engine (4 venues, edad <300 s) cuando LiveExporter está
ausente, y solo emite UNAVAILABLE si fallan AMBAS fuentes. Se corrigió además un
`NameError` latente (`r6_enforcement`) y el bug de epoch (scanner publica
segundos, no ms). `live_reader` renombró el slot `atas`→`gate` y distingue
`source: scanner_multi_venue` con `atas_available: false`. Sesgo sigue siendo
**NEUTRAL por construcción**: reglas 6/7 retiradas y la `direction` del scanner
es provisional (ledger de candidatos), no se importa como sesgo. Lectura actual
SUI: gate NEUTRAL vivo, 4 venues, book_imb_5 todos del lado bid
(0.028–0.28), evidence_ok, unknowns `rule4_side`, CVD 1m/5m negativo. Sin plan
(Rule 10).

**26-nov 14:05 — auditoría de promoción ( usuario pidió promover ):** corri
`promotion.py` en modo read-only. NINGUNA regla de scanner-engine es promocionable:
regla 1 y 3 no hacen claim direccional (`direction_hint: null`); regla 2 REFUTADA
(n=2224, t=−31.13, mean=−0.001039) y regla 4 REFUTADA (n=18132, t=−36.52,
mean=−0.000778). Los candidatos del backtest system (SUI S02 PF 1.20, SOL/XRP
PF 1.59/1.76) tienen `conc_passes=false` y `conc_passes_decile=false` — la
ganancia depende de unas pocas operaciones — y varios son `verify: not_checked`
o STALE. Promover sería inventar evidencia; el gate sigue NEUTRAL.

**26-nov 14:20 — ejecutado 1 y 3 del plan de promoción:**
3) Retiradas reglas 2 y 4 con `promotion.py --retire`: audit_status ahora
`DROP refuted n=2224 n_eff=1880.9 t=-31.13` y `DROP refuted n=18138
n_eff=10603.3 t=-36.55`. Reiniciado el scanner (pid 6836): siguen evaluando
MET como observación honesta pero ya no producen candidato (`direction=neutral`,
`unknowns=rule2_side`).
1) Pre-registré R5 «continuación de precio a corto plazo» (momentum >0,05% en
5 filas, follow, coste 11bps+spread, señales separadas 5 filas, split
60/20/20 con held-out, Bonferroni t=2.13). Resultado: train t=−62,67,
validate t=−28,15, **held-out t=−29,29, mean=−0,001198, win 25%** → REFUTADA.
No se promueve nada: scripts de medición en `scanner-engine/rule5_candidate_test.py`.
El gate sigue NEUTRAL por construcción; para direccional hace falta una
hipótesis nueva con edge medido, no reetiquetar las refutadas.

**26-nov 14:35 — MODO OPERATIVO ( decisión del usuario ):** gate en **solo
lectura**. Sin hipótesis nuevas, sin reglas que produzcan dirección y sin
planes. `scanner /rank` 12/12 `direction=neutral` (scores 0/10/20 son
observación, no sesgo). El veredicto se usa únicamente para contextualizar el
análisis en vivo; no se promueve ni se retira nada más. Las reglas 2/4 ya
retiradas siguen publicando MET como observación, sin lado.

**26-nov 10:45 COT (tape TakeProfit):** el push se agotó en el muro ask. Tape
10s Δ llegó a +39.145 con compra por capas 0.6608→0.6618 y bloque monstruo
101.153 SUI @0.6612 (10:42:31), pero a las 10:45 el Δ 10s ya era +1.468 y el
precio volvió a 0.6611 (bid 0.6611/ask 0.6612, imbalance −1.2%). DOM actual:
muro bid 0.6601/132K, muro ask 0.6619/133K — el 0.6619 coincide con el retr
0.5 (0.6619) y con el BEAR FVG 0.6612-0.6642 de las 15:00. Nuevo BULL FVG
15m 0.6591-0.6611 (15:45) sostiene el reclamo; el BEAR FVG 14:45 0.6650-0.6667
sigue siendo la barrera para el CHoCH. Lectura: absorción en la resistencia,
no ruptura; el gate sigue UNAVAILABLE por el bridge, no por falta de datos.

## GATE

Retirado 2026-11-13 (rules 6/7 eliminadas, v3.5.0) — bias NEUTRAL por
construcción. Defecto abierto: el notificador pierde cambios de sesgo <60s.
Las banderas del early-engine (SMC CHOCH/BOS, detectores de flujo) están en
SHADOW — hechos, sin protocolo validado; no tratarlas como señal.

**17-nov:** scanner /rank 12/12 neutral. PEPE/BTC/ETH/HYPE/XAU solo cumplen
la regla 1; XRP la 4; ARB/SPCX/SUI tienen la regla 4 UNEVALUABLE; nadie
cumple 2/3/4. Sin plan (Rule 10).

**26-nov 13:35 COT:** SUI 0.6695 — la lectura de las 10:45 se INVALIDÓ como
"sin CHoCH": 15m hiló mínimos crecientes 0.6644 → 0.6665 → 0.6692 y máximos
0.6676 → 0.6694 → **0.6729** (18:15 UTC, 2.74M velas, el doble de lo normal).
Ahora retrocede a 0.6693, apenas sobre el retr 0.236 (0.66861) y el POC 3d
0.66762. DOM imbalance +5.6% (EMA +7.1%) con muro ask 0.6710/124K persistente
y bid 0.6682/168K ya no persistente; sin embargo el tape de los últimos 10s
fue 64 ventas / 0 compras (net −6.681 SUI) y el CVD agregado 1m −4.878 USD /
5m −25.387 USD: venta agresiva en el retroceso, no en la subida. ATR p13
(vol muy baja), expansión −0.21, expected move 0.94%/16 barras: el pico fue
una expansión aislada dentro de compresión. Funding +0.0001, LS 1.89, OI 97.3M;
Spot +2.99% 24h sobre BTC +1.84% / ETH +1.32%. Sin LiveExporter: gate
`verdict.py` **UNAVAILABLE** → sin plan. Invalidación abierta: perder 0.6686
(retr 0.236) y 0.6676 (POC) deshace el CHoCH; superar 0.6710 (muro ask) con
delta positivo reanuda hacia VAH 0.6775.

**26-nov 11:15 tablero (12 pares):** lideran SPCX 129.24 (+10.0%, 92% del
rango) y JUP 0.2342 (+9.9%, 88%), con NVDA 149.87 (13 HH vs 3 LL) y XAU 3577
(8 HH vs 2 LL) como las estructuras más limpias; flaquean ETH 1686 (51%, 3/3)
y el grupo PEPE 0.00346 (1 HH vs 4 LL) / SUI 0.6623 (2 HH vs 7 LL) / ARB
0.1126 (3/3), que suben pero siguen haciendo mínimos más bajos. BTC 60.424
(63%) y SOL 70.65 / XRP 0.9475 en recuperación. `/rank` 12/12 neutral → sin
señal direccional; la rotura que ordena el tablero es BTC sobre 61.603.

**26-nov 15:00 COT:** SUI 0.6734 bid / 0.6735 ask; última barra 15m (19:15)
cerró 0.6737 con máximo 0.6760. Estructura intacta: HH 0.6729 → 0.6733 →
0.6760 y HL 0.6644 → 0.6683 → 0.6717. Precio entre muro bid 0.6718/190K y
muro ask 0.6752/151K, ambos persistentes; imbalance +12.2% (EMA +8.1%), pero
tape 10s 23 ventas / 5 compras (net −474 SUI) y CVD 1m −21.6K / 5m −68.2K USD:
agresión vendedora ABSORBIDA por el libro — el precio sigue subiendo. Arriba:
VAH 0.6782 y LVN 0.6802; abajo: POC 0.6676. ATR p11 (vol muy baja), expected
move 0.95%/16 barras; el recorrido desde 0.6644 ya es ~1,4%. Spot +1.28% 24h
sobre BTC +0.76% / ETH +0.68%; funding +0.0001, LS 1.90. Gate NEUTRAL vivo
(scanner 4 venues, 15s) en modo solo lectura, sin plan.

**26-nov 15:10 — TakeProfit entra al pipeline de análisis:** el MCP de
TakeProfit NO expone ninguna herramienta de lectura de mercado (solo scripts,
alertas, backtests y docs: 38 tools verificadas), y el backend del chart
requiere la sesión logueada del navegador. Por eso el reader Python nunca lo
vio: las fuentes del skill eran bridge ATAS + REST público. Se agregó la fuente
16 «TakeProfit live workspace» a la skill: se lee del tab logueado con browse
(Chart widget → símbolo/TF/leyenda, TradeTape widget → `10s Δ` y prints,
MarketDepth widget → footprint por pantalla), y se declara en la línea de
salud con su timeframe. Lectura de prueba: chart 4h (el usuario lo cambió),
SUI/USDT.P 0.6754–0.6757, tape 6.8 prints/s con Δ10s pasando de +2.154 a
−7.655 en dos minutos — agresión vendedora apareciendo justo bajo el ask wall
0.6752. El gate sigue NEUTRAL/solo lectura; esto es contexto, no señal.

**26-nov 15:05 — fix de render del indicador (v7):** dos bugs. (1) VWAP: el
built-in `Vwap` de Indie acepta anchors `Session/Week/Month/Year`, NO `Day`;
el script pasaba `day`/`week` y nunca reseteaba, acumulando toda la historia
(VWAP 0.5481 en JUP y bandas 0.8742/0.2221, en SUI 2.1157/3.32/0.91). Se
mapea `day → Session`, `week → Week`: ahora VWAP 0.2334 con bandas 0.2354/
0.2314 junto al precio 0.2371. (2) Centrado: los boxes FVG/OB se dibujaban
desde TODA la historia (hasta 1.0000 en SUI 4h) y estiraban el eje; se acotó a
`DRAW_WINDOW=120` barras con borrado por antigüedad, y las zonas premium/
discount usan máximos/mínimos recientes en vez de los extremos históricos.
Verificado en vivo: con los tres dibujos activados el eje sigue 0.2050–0.2600
en JUP. Backup `SMQE_v2_Indie.pre_render_fix.bak.txt`. Nota: la columna de
perfil volcánico a la derecha (0.3890) es del widget de footprint, no del
indicador.

**26-nov 15:50 — LiveExporter de TakeProfit ( patrón ATAS ):** Indie no puede
escribir archivos ni HTTP, así que el equivalente es un colector del workspace
logueado: `browser.evaluate` lee el widget `TradeTape` (lado por clase
`tw-text-text-rise/fall`, precio, `×count`, tamaño), el chart da el símbolo y TF,
y Binance fapi completa OHLCV 5m. Se publica el esquema 2 en
`atas-bridge/_live_indicators_<SYM>.json` con `source: takeprofit_browser`,
`footprint: null`, `dom: null` y `capabilities` declaradas — el bridge lo lee
igual que al exporter C#: `/health.live_symbols` mostró JUPUSDT y `/indicators`
devolvió `source=takeprofit_browser`. Autjobs: lectura cada 15s y publicación
atómica (.tmp → move) cada 1 min. Límite honesto: los niveles de footprint/DOM
son canvas y no son legibles por DOM; las reglas que los necesitan degradan a
UNEVALUABLE, igual que con ATAS caído. El tape 30 prints se publica como
`tape.bar_*` con `bar_totals_source: takeprofit_tape_window_30` (no es total
real de barra).

**26-nov 22:00 — análisis JUP/USDT.P (chart live, 4h / footprint 5m):** precio
0.2393/0.2394. Estructura 15m alcista: mínimos 0.2328 → 0.2367 → 0.2388,
máximos 0.2366 → 0.2402 → 0.2405 (rechazado dos veces). 3d VA por encima:
POC 0.23438, VAH 0.23847, VAL 0.22029, `above_value` — precio extendido por
encima del valor, con LVN 0.2403–0.2435 como techo natural y HVN 0.2376 como
primer soporte. DOM imbalance +12.2% (EMA +10.8%), muro bid 0.2376/205K y ask
0.2413/99K, ambos persistentes. Divergencia de ventanas: cinta TakeProfit 10s
Δ −35.243 (venta agresiva en el rechazo 0.2405) vs cinta exporter 30 prints
13 buy/3 sell net +628; CVD 1m −8.2K / 5m −10.3K USD. Funding −0.0000192 y
LS 0.6551 (shorts cargados pagando funding) → riesgo de squeeze si se defiende
0.2376. ATR percentil 0, expansión −0.20, expected move 1.51%/16 barras.
CoinGecko 429 (no disponible esta lectura, no se estimó); Polymarket 0 mercados
abiertos para JUP. Gate vivo vía exporter (NEUTRAL, reglas retiradas), sin plan.

**03-dic 18:05 COT — JUP (live analysis; WS1 chart 15m + WS2 MarketDepth + Trade Tape):**
Tablero: BTC 53.537 (−9,4% 24h, rango 50.819–59.618, pos 31%) y XRP −7,8% lideran
la caída; JUP es la excepción: 0,2373–0,2382 (+2,0% 24h, rango 0,2067–0,2417, pos
87%). episode_stats: dd vs máx 7d −6,5% | 30d −13,2% | 90d −38,9% | ATH −87,2%;
BTC 24h −9,1% → IDIOSINCRÁTICO (rel +13,1pp); n=521 gemelos; forward 72h mediana
−0,2% | 7d −1,6%; piso adicional 10d mediana 0,2138 (p25 0,1949, peor decil
0,1764); recuperación al 95% del máx 7d en 30d: 83% de las veces (mediana 2 días).
Chart 15m (TakeProfit WS1): caída desde ~0,2500 (2-dic) hasta mínimo 0,2067 (3-dic
~07:00) y reversión en V; el precio cotiza bajo la línea de la orden Sell Limit
0,2449 (65 JUP, del usuario — NO tocada) y cerca del techo del rebote. La leyenda
del chart es canvas: no legible por DOM (límite conocido), niveles leídos
visualmente y por tanto aproximados.
WS2 MarketDepth: 0,2380, spread 1 (0,04%); B 63% (999,64K) vs S 37% (599,64K);
muros ask 0,2391–0,2392 (≈359–416K) y bid 0,2375 (84,81K) / 0,2374 (63,08K), con
profundidad acumulada bid 0,2371–0,2367 en 416–534K. Tape: 2,6 prints/s, 10s Δ
+8.004 con prints subiendo 0,2380→0,2382 (compra agresiva).
Feed JUPUSDT (bridge): CVD 60m −87.809 (buy 45,0–46,1%) → la hora es vendedora
aunque el precio sostenga; DOM imbalance +23,8% (EMA +22,4%); funding +0,00005
(neutro), OI 52,10M (+1,3% 24h), LS 0,7114 con 41,57% long / 58,43% short — los
cortos son ahora mayoría (el 2-dic era 50,5% long).
Scanner: 4 venues vivas; book_imb_5 binance +0,38 / kraken +0,46 / okx +0,13 /
bybit +0,02 (todos bid); touch_imbalance bybit 0,996 / binance 0,919 / okx 0,784 /
kraken 0,259; flow_by_venue okx 0,87 / binance 0,61 / bybit 0,58; spread mediano
8,4 bps, el más ancho del tablero (kraken 10,9 / okx 8,4 / binance y bybit 4,2).
Capitulation gauge (12 pares): JUP SIN FIRMA (funding +0,0001 vs p10 −0,0163, OI
+1,3% 24h); SOL "FUNDING EXTREMO, OI NO SANGRA" (−0,0132, OI +21,6%); 1000PEPE
"FUNDING EXTREMO, OI EN CONTRACCIÓN" (−0,0686, OI −6,7%) — el único con
combustible quemándose; BTC sin firma con OI +3,4% sobre −9,3% de precio.
Liquidaciones del bridge: lista vacía en la ventana capturada (no se puede
declarar que no las haya).
Triggers que cambian la lectura: perder 0,2374–0,2371 (muros bid) y 0,2359 (238K
en el DOM del bridge) abre el rango medio; sostener 0,2392 con delta positivo y
cierre 15m sobre 0,2417 (máx 24h) extiende el rebote; funding de JUP girando a
negativo con OI sangrando = firma de suelo (hoy no la hay).
Modo READ-ONLY: sin plan, sin señal. Fuentes: bridge :8000 (12/12 símbolos live),
scanner :8090 (12 pares, 4 venues; NVDA/SPCX 3v), TakeProfit (chart 15m + WS2
DOM/tape), CoinGecko (macro), Binance fapi 24h.

**03-dic 18:12 COT — CORRECCIÓN de la entrada anterior (verificación de muros):**
los niveles de la lectura de las 18:05 NO se sostienen como muros.
1) 0,2374–0,2371 nunca fueron muros: eran niveles ordinarios (31–61K) que el
precio ya atravesó. Precio 0,2382 (18:03) → 0,2365 (18:11): esos precios están
ahora en el lado ask (0,2371 22,1K / 0,2372 60,4K / 0,2373 34,5K / 0,2374 31,2K
en el bridge; 39,3K / 61,5K / 44,5K / 35,0K en el ladder de TakeProfit). El
trigger "perder 0,2374–0,2371" ya se cumplió.
2) 0,2359 con 238K NO es un muro: fue una orden de UNA sola muestra (18:03:50)
que ya no existe; ahora el nivel muestra 42,7K (bridge) / 36,0K (TakeProfit),
menos que sus vecinos 0,2358 (74,7K / 65,1K) y 0,2356 (84,1K / 76,8K). Error mío:
reporté como muro un nivel sin comprobar persistencia.
3) Corrección de mapeo del ladder de las 18:04: el 84,81K estaba en 0,2375
(correcto) pero el 63,08K estaba en 0,2373, no en 0,2374 (0,2374 = 20,86K); y el
acumulado 416–534K correspondía a 0,2370–0,2367, no a 0,2371–0,2367 (0,2371 =
383,64K).
Donde SÍ hay soporte ahora (bridge y TakeProfit coinciden): 0,2356–0,2358
(57–84K), 0,2352 (91,8K / 89,3K) y el bloque 0,2345–0,2346 del bridge
(210,5K + 146,4K ≈ 357K, persistente en 4 muestras de 5 s) — este último queda
FUERA de la ventana visible del ladder de TakeProfit, así que no está
cross-confirmado.
Contexto del mismo tramo: CVD 60m pasó de −105.615 a −131.056 (buy 45,4%), el
libro sigue B 63% (1,12M) vs S 37% (673,59K) con imbalance +30%, y el tape
5,5 prints/s con 10s Δ +8.247. LS 0,7161 (41,73% long).
Lección de método: un muro exige persistencia en varias muestras y, si se cita
como trigger, hay que re-verificarlo antes de usarlo.

**10-dic 08:20 COT — JUP (live analysis; chart 5m + WS2 MarketDepth + Trade Tape):**
siete días después de la lectura del 03-dic, el cuadro cambió de color. JUP
0,2011–0,2015 (era 0,2376 el 03-dic): **−15,4%**; el mínimo de 24h de entonces
(0,2067) está roto y ahora el rango es 0,1977–0,2092 con posición 33% (débil).
episode_stats: dd vs máx 7d −17,1% | 30d −26,3% | 90d −48,1% | ATH −89,1%; BTC 24h
−3,8% → **MERCADO** (rel +2,4pp), ya no IDIOSINCRÁTICO como el 03-dic; n=481
gemelos; forward 72h mediana −1,1% | 7d −1,6%; piso adicional 10d mediana
**0,1781** (p25 0,1632, peor decil 0,1494); recuperación al 95% del máx 7d en
30d: **56%** (mediana 7 días) frente al 83% del 03-dic — las probabilidades de
recuperación empeoraron. El piso estadístico del 03-dic (mediana 0,2138) ya fue
perforado por el precio.
Tablero 24h: la dirección del riesgo rotó a los perps de acciones — SPCX +4,8%
(pos 94%), HYPE +1,6%, NVDA +0,7%, ETH +0,45%, XAU +0,5% verdes; BTC −2,2%
(pos 28%) y SOL −2,8% (pos 19%) rojos; JUP −0,9%.
Chart 5m (TakeProfit WS1, con indicador SMQE v2 y panel de OI): caída desde
~0,2075 (00:00–02:00) hasta ~0,1980 (~07:00) y recuperación a 0,2012 (+0,0004,
+0,20% en la barra). Zonas dibujadas por el indicador (lectura visual, ±0,0005):
oferta ~0,2073–0,2078, media ~0,2040–0,2045, demanda ~0,1993–0,1999 — esta
última COINCIDE con el bloque real del libro. Leyenda SMQE: 0,2034 / 0,2058 /
0,2010 / 0,1983. Panel OI: O 52,155M · H 52,168M · L 52,155M · C 52,168M, curva
descendiendo de ~53,5M a 52,15M.
PROFUNDIDAD VERIFICADA (6 muestras del bridge en 30 s + ladder de TakeProfit en
fullscreen, cruzados): muro de compra **0,1999–0,2000** (media 243,8K + 154,4K,
6/6 muestras; TakeProfit marcaba 300,3K y 212,8K — coincidencia exacta), con
0,1995 (media 120,4K), 0,2005 (91,2K, muy estable) y 0,2006 (78,2K). Muro de venta
**0,2022 = 71,6K** (70,5–72,8K, 6/6; TakeProfit 72,79K — coincidencia exacta),
secundarios 0,2018 (66,9K) y 0,2020 (63,1K). Muro nuevo 0,2034 = 65,7K en 4/6
muestras con tamaño idéntico. Precio 0,2012–0,2015: ~1,1% sobre el bloque de
compra y ~0,7% bajo el muro de 0,2022.
Flujo: CVD 60m **+223.681** (buy 68,1%) — la hora es compradora, al revés que el
−131K del 03-dic; DOM imbalance +26,7% (EMA +26,2%); TakeProfit B 64% (1,61M) vs
S 36% (889K), spread 1 (0,05%). Tape: "0,0/s · 10s Δ 0" = WARMING UP (según README
del repo, no flujo cero), luego 1,5/s con 10s Δ +1.895.
Posicionamiento: funding −2,65e-06 a −6,08e-06 (casi plano, en torno a cero), OI
52,19M con **−4,3% 24h** y −3,1% 6h (OI sangrando), LS 0,7565 con 43,07% long
— los cortos siguen siendo mayoría (41,57% el 03-dic, 50,5% el 02-dic).
Capitulation gauge: **JUP SIN FIRMA** (funding −0,0005% vs p10 −0,0137): el OI se
drena pero el combustible no se está quemando todavía. **Los 12 pares salen SIN
FIRMA**; el 03-dic SOL ("funding extremo, OI no sangra") y 1000PEPE ("funding
extremo, OI en contracción") sí la tenían y hoy no.
Scanner: JUP/USD live en 4 venues; book_imb_5 binance +0,018 / okx +0,196 /
kraken +0,049 / bybit −0,050 (debilísimo ahora, contra +0,38/+0,13/+0,46/+0,02
el 03-dic); touch_imbalance binance 0,999 / okx 0,990 / kraken 0,032 / bybit
0,612; spread mediano 4,98 bps (kraken 13,4). **flow_by_venue de JUP viene VACÍO
(ausente, no cero)** en /features y en el snapshot del monitor.
Estado operativo: monitor_15m vivo (primer ciclo 08:19:33) con la alerta
"JUPUSDT below 0,2338" ACTIVA; flags del watchdog en 0 (reader 03-dic, scanner
06-dic, ambos sin fallo activo).
Triggers que cambian la lectura: defender el bloque 0,1999–0,2000 sostiene el
rebote; perder 0,1995/0,1997 (120K/112K) abre la banda del piso estadístico
(mediana 0,1781); superar 0,2022 y cerrar 15m arriba abre 0,2034 y luego la zona
media 0,2040–0,2045; firma de suelo = funding claramente negativa CON OI
sangrando (hoy el OI sangra, el funding no) — es lo que falta.
Modo READ-ONLY: sin plan, sin señal. Fuentes: bridge :8000 (12/12 live),
scanner :8090 (12 pares, 4 venues; NVDA/SPCX 3v), TakeProfit (chart 5m + WS2
DOM/tape), CoinGecko (macro), Binance fapi 24h.

**12-dic 08:54 COT — live full (SOL chart / JUP DOM):** WS1 Chart SOL/USDT.P
15m @57,86 (SMQE v2, CVD leyenda 92,7K→105,4K subiendo, OI chart 9,985M);
WS2 MarketDepth+TradeTape en **JUP** (no SOL): B 60% 1,92M vs S 40% 1,29M,
spread 0,05%, footprint 5m, tape en calentamiento (1 print 0,1929). SOL stats
v2: z 0,45 LOW, sesión ±2σ 53,48/60,39, 1-barra 56,91/58,75, p10 55,89, p90
60,40, régimen 0,74 compresión, ADX11,2 sin tendencia; funding +0,0033%/8h,
OI $579,5M, LS 3,17 / 76,0% long (largos cargados pagando). Estructura SOL
15m techos planos ~58,15, HL 57,74. JUP: 0,193, z −0,12 LOW, régimen 0,66,
ADX16,8 sin tendencia, funding +0,0043%, LS 0,62 / 38,1% long. SUI: 0,5813,
z 0,51 LOW, régimen 0,52, ADX6,9, funding −0,0202% (cortos pagan), LS 1,75.
Macro CoinGecko verde: BTC +2,72%, HYPE +2,51%, SUI +1,93%, SOL +1,45%,
JUP +1,19%. Scanner rank 12 respondiendo (health timeout), feed VPS SSH
timeout, Polymarket URLError sin mercados. Gate retirado, READ-ONLY, WAIT.

**12-dic 10:56 COT — barrido 12 pares (Binance fapi, 1h):** los 12 verdes 24h
(+0,81% XAU a +2,82% HYPE), rebote amplio tras el rojo del 10-dic. Solo BTC
(z 1,21 MEDIUM, ADX 24,6, HH/HL, pos 0,90), ARB (ADX 27,7, HH/HL, pos 0,36) y
SPCX (ADX 42,0 pero LH/HL, régimen 1,15 único sin compresión) con ADX ≥20; el
resto sin tendencia. 9/12 pegados a máximos (pos >0,8) con regímenes de
compresión <0,8 (XAU 0,31, XRP/ETH 0,36, SUI 0,40). Funding: SUI −0,0202% y
ARB −0,0154% (cortos pagan); HYPE +0,0050% (largos pagan). Crowding long
extremo NVDA 85,9% (LS 6,07, kurtosis 100 = dato anómalo, confianza baja) y
SOL 76,2%; único con mayoría corta JUP (38,3% long). SOL (chart 15m WS1):
58,01, z 0,70 LOW, ADX 12,9, banda 1-barra 57,01/58,93. JUP (WS2): 0,1937,
DOM B 62% 1,88M/S 38% 1,17M, tape 0,3/s Δ +26 (fino). Feed vps-japan timeout;
Polymarket URLError. Gate retirado, READ-ONLY, WAIT en los 12.

**12-dic 15:14 COT — SOL completo (chart 15m WS1 + feed GCP):** 57,54, sesión
57,50 (21 barras), rango 24h 55,98–58,33 pos 0,66. Stats v2: z 0,29 LOW,
sesión ±2σ 53,52/59,84, 1-barra 56,63/58,46, p10 55,62, p90 60,11, régimen
0,39 compresión fuerte. ADX14 13,2 con −DI 19,3 > +DI 13,8 (giro bajista
corto sin tendencia). Funding Binance +0,0024%/8h (largos pagan), OI $567,6M
en descenso desde $579M (10:56), LS 3,09 / longs 75,6% cargados. Estructura:
techo 58,33 (14:00 UTC) rechazado; 15m último low 57,22 rompe HLs 57,74–57,80;
1h aún HH/HL. Flujo feed: cinta +1073→+679 (compra agresiva decreciente),
imbalance −17%→−49% (libro cargado al ask), muros 57,51/57,52 con volumen ask
mayor; footprint Δ con columna roja grande ~13:00 COT en la caída. TPO hoy
(POC 57,76 / VAH 57,92 / VAL 57,44, lectura 11:58): precio salió del área por
abajo tras el rechazo. Indicadores ya corregidos en el chart: Multi v5 +
Flow Delta Subpane alimentados por el feed GCP. Macro SOL +2,61% 24h vs BTC
+2,66%, ETH +1,84%. Gate retirado, READ-ONLY, WAIT: vigilar 57,22–57,36
(soporte) y recuperar 57,90–58,00 con aceptación.
