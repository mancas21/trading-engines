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
