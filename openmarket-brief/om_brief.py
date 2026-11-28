#!/usr/bin/env python3
"""OpenMarket Quant Brief -> Telegram. Single source of truth for the cards.

Three products (one script, three modes):
  python om_brief.py morning   # full 9-pair battery -> morning brief card
  python om_brief.py pulse     # light screen -> pulse card + factor-flip alerts (anti-spam)
  python om_brief.py test      # send a test card

Data: OpenMarket MCP (mcp.openmarket.xyz) via the cached Hermes OAuth token.
Delivery: Telegram bot creds from atas-bridge/.env (the proven channel).
State: state.json next to this file (factor-flip dedup + pulse baseline).

Self-bootstraps into the Hermes venv (which has the `mcp` SDK) if needed.
Read-only market data; no exchange keys, no orders.
"""
import os, sys, json, time, math, html, asyncio, statistics as st, subprocess
from datetime import datetime

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(HERE)
STATE = os.path.join(HERE, "state.json")
HERMES_VENV = os.path.join(os.environ.get("LOCALAPPDATA",""), "hermes", "hermes-agent", "venv", "Scripts", "python.exe")
TOKEN_PATH = os.path.join(os.environ.get("LOCALAPPDATA",""), "hermes", "mcp-tokens", "openmarket.json")
URL = "https://mcp.openmarket.xyz/"

# --- bootstrap into the venv that has `mcp` ---
try:
    import mcp  # noqa
except ImportError:
    if os.path.exists(HERMES_VENV) and os.path.abspath(sys.executable).lower() != HERMES_VENV.lower():
        os.execv(HERMES_VENV, [HERMES_VENV, os.path.abspath(__file__)] + sys.argv[1:])
    raise

from mcp import ClientSession
from mcp.client.streamable_http import streamable_http_client, create_mcp_http_client
import card_render as CR

PAIRS = [("BTC","BTCUSDT"),("ETH","ETHUSDT"),("SOL","SOLUSDT"),("XRP","XRPUSDT"),
         ("HYPE","HYPEUSDT"),("JUP","JUPUSDT"),("SUI","SUIUSDT"),("ARB","ARBUSDT"),
         ("1000PEPE","1000PEPEUSDT")]
RAW = dict(PAIRS)

# ---------------- Telegram delivery (reuse atas-bridge/.env) ----------------
def tg_creds():
    for envp in (os.path.join(REPO,"atas-bridge",".env"),
                 os.path.join(REPO,"quant-alert-engine",".env")):
        if not os.path.exists(envp): continue
        out={}
        for line in open(envp,encoding="utf-8",errors="replace"):
            line=line.strip()
            if not line or line.startswith("#") or "=" not in line: continue
            k,_,v=line.partition("="); out[k.strip()]=v.strip().strip("'\"")
        tok=out.get("TELEGRAM__TOKEN") or out.get("TELEGRAM_TOKEN")
        cid=out.get("TELEGRAM__CHAT_ID") or out.get("TELEGRAM_CHAT_ID")
        if tok and cid: return tok,cid
    return None,None

def send_telegram(text, parse_mode="HTML"):
    tok,cid=tg_creds()
    if not tok or not cid:
        print("telegram creds missing"); return False
    resp=CR.send_text(tok,cid,text,parse_mode)
    if not resp.get("ok"): print("telegram send fail:",resp.get("error"))
    return bool(resp.get("ok"))

def deliver_image(img_html, caption, fallback_text):
    """Render the styled card to PNG and sendPhoto; fall back to HTML text on failure."""
    tok,cid=tg_creds()
    if not tok or not cid:
        print("telegram creds missing"); return False
    png=os.path.join(HERE,"_card_live.png")
    try:
        CR.render_png(img_html, png)
        resp=CR.send_photo(tok,cid,png,caption)
        if resp.get("ok"): return True
        print("sendPhoto fail:",resp.get("error"),"— falling back to text")
    except Exception as e:
        print("render fail:",type(e).__name__,str(e)[:120],"— falling back to text")
    return send_telegram(fallback_text)

def esc(x): return html.escape(str(x), quote=False)

# ---------------- OpenMarket helpers ----------------
def unwrap(res):
    j="\n".join(c.text for c in res.content if getattr(c,"type","")=="text")
    try: return json.loads(j)
    except Exception: return j

async def om_call(s, name, args, tries=5):
    for k in range(tries):
        out=unwrap(await s.call_tool(name,args))
        if isinstance(out,dict) and ("rate" in str(out.get("error","")).lower() or out.get("rate_limited")):
            w=out.get("wait") or out.get("retry_after") or 15
            try: w=float(w)
            except Exception: w=15
            await asyncio.sleep(w+1); continue
        return out
    return out

def cm(ss):
    cols=ss["columns"]; rows=ss["rows"]; return {c:[r[i] for r in rows] for i,c in enumerate(cols)}
def ema(v,p):
    k=2/(p+1); e=v[0]; o=[e]
    for x in v[1:]: e=x*k+e*(1-k); o.append(e)
    return o
def rsi(v,p=14):
    g=[0.0]; ls=[0.0]
    for i in range(1,len(v)): d=v[i]-v[i-1]; g.append(max(d,0)); ls.append(max(-d,0))
    if len(v)<=p: return 50.0
    ag=st.mean(g[1:p+1]); al=st.mean(ls[1:p+1])
    for i in range(p+1,len(v)): ag=(ag*(p-1)+g[i])/p; al=(al*(p-1)+ls[i])/p
    return 100-100/(1+ag/al) if al else 100.0

# ---------------- full battery (morning) ----------------
async def battery_pair(s, sym, raw):
    base={"rawSymbol":raw,"exchanges":["BINANCE_FUTURES"]}
    usd={"transforms":{"transform.normalize.quote":"USD"}}
    jobs=[("candles",{**base,"type":"TRADE_SIDE_AGNOSTIC_AGG","interval":"HOUR","lookback":"30d"}),
          ("cvd_buy",{**base,**usd,"type":"TRADE_AGG","side":"BUY","interval":"HOUR","lookback":"7d"}),
          ("cvd_sell",{**base,**usd,"type":"TRADE_AGG","side":"SELL","interval":"HOUR","lookback":"7d"}),
          ("oi",{**base,**usd,"type":"OPEN_INTEREST_AGG","interval":"HOUR","lookback":"30d"}),
          ("funding",{**base,"type":"FUNDING_RATE_AGG","interval":"HOUR","lookback":"30d"}),
          ("liq",{**base,"type":"LIQUIDATION_AGG","interval":"HOUR","lookback":"7d"}),
          ("volprofile",{**base,"type":"VOLUME_PROFILE_AGG","interval":"HOUR","lookback":"24h","detail":"full"})]
    D={}
    for name,args in jobs:
        D[name]=await om_call(s,"points",args); await asyncio.sleep(6)
    R={"pair":sym}
    cd=D["candles"]
    if cd.get("series"):
        m=cm(cd["series"][0]); c=m["close"]; h=m["high"]; l=m["low"]; n=len(c)
        rets=[c[i]/c[i-1]-1 for i in range(1,n)]
        peak=c[0]; mdd=0
        for x in c: peak=max(peak,x); mdd=min(mdd,x/peak-1)
        R.update(last=c[-1],chg24h=(c[-1]/c[-24]-1)*100 if n>=24 else 0,
                 chg7d=(c[-1]/c[-168]-1)*100 if n>=168 else 0,
                 chg30d=(c[-1]/c[0]-1)*100, rv_ann=st.pstdev(rets)*math.sqrt(24*365)*100,
                 mdd=mdd*100, ema200=ema(c,200)[-1], rsi14=rsi(c),
                 range_pos=(c[-1]-min(l))/(max(h)-min(l))*100 if max(h)>min(l) else 50)
        R["vs_ema200"]=(c[-1]/R["ema200"]-1)*100
    bu,se=D["cvd_buy"],D["cvd_sell"]
    if bu.get("series") and se.get("series"):
        bm=cm(bu["series"][0]); sm=cm(se["series"][0]); smap=dict(zip(sm["t"],sm["volume"]))
        cum=0; tbr=[]; deltas=[]
        for tt,bb in zip(bm["t"],bm["volume"]):
            ss=smap.get(tt,0); d=bb-ss; cum+=d; deltas.append(d); tbr.append(bb/(bb+ss) if (bb+ss) else .5)
        R.update(cvd7d_usd=cum,taker_last=tbr[-1] if tbr else .5,
                 taker24=st.mean(tbr[-24:]) if len(tbr)>=24 else .5,cvd24_usd=sum(deltas[-24:]))
    if D["oi"].get("series"):
        oc=cm(D["oi"]["series"][0])["close"]
        R.update(oi24=(oc[-1]/oc[-24]-1)*100 if len(oc)>=24 else 0)
    if D["funding"].get("series"):
        fr=[x for x in cm(D["funding"]["series"][0])["rateClose"] if x is not None]
        R.update(funding=fr[-1] if fr else 0)
    if D["liq"].get("series"):
        for ss in D["liq"]["series"]:
            tot=sum(r[1] for r in ss["rows"])
            R["liq_shorts" if ss["id"]["side"]=="BUY" else "liq_longs"]=tot
    if D["volprofile"].get("series"):
        agg={}
        for pt in D["volprofile"]["series"][0].get("points",[]):
            prof=pt.get("Point",{}).get("profile",[])
            for i in range(0,len(prof),3):
                a=agg.setdefault(prof[i],[0,0]); a[0]+=prof[i+1]; a[1]+=prof[i+2]
        if agg:
            poc=max(agg.items(),key=lambda kv:kv[1][0]+kv[1][1])
            R.update(poc=poc[0],poc_sell_heavy=poc[1][1]>poc[1][0])
    return R

def factors(R):
    return {"aboveEMA200":(R.get("vs_ema200") or -1)>0,
            "takerBuy":(R.get("taker_last") or 0)>0.5,
            "cvdPos":(R.get("cvd24_usd") or R.get("cvd7d_usd") or -1)>0,
            "pocNotSell":not R.get("poc_sell_heavy",True),
            "rsiNotOB":(R.get("rsi14") or 100)<70}
def fscore(R): return sum(factors(R).values())

# ---------------- light pulse ----------------
async def pulse_data(s):
    syms=[p[1] for p in PAIRS]
    uni={"kind":"symbols","exchange":"BINANCE_FUTURES","symbols":syms}
    screens=[("price","price",{}),("ema200","ema",{"period":200}),
             ("taker","taker_buy_ratio",{"bars":1}),("cvd24","cvd",{"bars":24}),
             ("funding","funding_rate",{}),("rsi","rsi",{"period":14}),
             ("chg24h","delta_pct",{"bars":24})]
    data={p[0]:{"pair":p[0]} for p in PAIRS}
    for key,metric,params in screens:
        out=await om_call(s,"metric_screen",{"metric":metric,"params":params,"interval":"HOUR","universe":uni})
        rows = out.get("rows") if isinstance(out,dict) else out
        if isinstance(rows,list):
            for x in rows:
                if not x.get("ok"): continue
                sym=next((p[0] for p in PAIRS if p[1]==x["symbol"]),None)
                if sym: data[sym][key]=x.get("value")
        await asyncio.sleep(6)
    for sym,R in data.items():
        if R.get("price") and R.get("ema200"):
            R["vs_ema200"]=(R["price"]/R["ema200"]-1)*100
        R["last"]=R.get("price"); R["taker_last"]=R.get("taker"); R["rsi14"]=R.get("rsi")
        R["cvd24_usd"]=R.get("cvd24"); R["poc_sell_heavy"]=True  # pulse has no footprint; conservative
    return list(data.values())

# ---------------- cards (HTML) ----------------
def regime_line(results):
    below=sum(1 for R in results if (R.get("vs_ema200") or -1)<0)
    cvdneg=sum(1 for R in results if (R.get("cvd7d_usd") or R.get("cvd24_usd") or -1)<0)
    if below>=len(results)-1 and cvdneg>=len(results)-1:
        return "▼ RISK-OFF · rebote sin flujo","bear"
    if below<=2: return "▲ RISK-ON · tendencia alcista","bull"
    return "◆ MIXTO · sin consenso","neut"

def card_morning(results):
    now=datetime.now()
    order=sorted(results,key=lambda R:-fscore(R))
    reg,cls=regime_line(results)
    below=sum(1 for R in results if (R.get("vs_ema200") or -1)<0)
    rows=[]
    for R in order:
        sc=fscore(R); sig="🟢" if sc>=3 else ("🟡" if sc==2 else "🔴")
        cvd=R.get("cvd7d_usd"); cvds="−" if (cvd or -1)<0 else "+"
        rows.append(f"{sig} {esc(R['pair']):<8}{R.get('chg24h',0):+5.1f}% {R.get('vs_ema200',0):+5.1f}% {R.get('taker_last',0):.2f} {cvds}")
    table="\n".join(rows)
    top=order[0]; lag=order[-1]
    btc=next((R for R in results if R["pair"]=="BTC"),{})
    L=[f"📊 <b>QUANT BRIEF</b> · OpenMarket 1h",
       f"<i>{now:%a %d %b · %H:%M} HPS · Binance Futures</i>",
       f"<b>{esc(reg)}</b>",
       f"<b>DECISIÓN:</b> {below}/{len(results)} bajo EMA200 · CVD 7d neg en la mayoría",
       "",
       "<b>RANKING · calidad de rebote</b>",
       f"<pre>{table}\n         24h   vsE200 taker CVD</pre>",
       f"🟢 <b>{esc(top['pair'])}</b> mejor setup ({fscore(top)}/5) · 🔴 <b>{esc(lag['pair'])}</b> laggard",
       "",
       "<b>NIVELES · BTC driver</b>",
       f"px {btc.get('last',0):,.0f} · EMA200 {btc.get('ema200',0):,.0f} · RSI {btc.get('rsi14',0):.0f}",
       "",
       "<b>INVALIDACIÓN</b>",
       "alcista: BTC reclaim EMA200 + CVD sesión + · bajista: BTC pierde mínimos + taker &lt;0.5",
       "",
       f"<i>fuente: OpenMarket (single-venue, 719h) · probability: unvalidated</i>"]
    return "\n".join(L)

def card_pulse(results, changes):
    now=datetime.now()
    reg,cls=regime_line(results)
    L=[f"⚡ <b>QUANT PULSE</b> · 1h · {now:%H:%M}", f"<b>{esc(reg)}</b>"]
    for R in sorted(results,key=lambda R:-fscore(R))[:4]:
        L.append(f"{esc(R['pair'])} <b>{(R.get('last') or 0):.5g}</b> vsE200 {(R.get('vs_ema200') or 0):+.1f}% taker {(R.get('taker_last') or 0):.2f}")
    if changes:
        L.append(""); L.append("<b>Cambios</b>")
        for c in changes[:6]: L.append("· "+esc(c))
    L.append(""); L.append("<i>screen ligero · probability: unvalidated</i>")
    return "\n".join(L)

def card_flip(sym, factor, detail):
    return (f"🔔 <b>FACTOR FLIP · {esc(sym)}</b>\n{esc(factor)}\n"
            f"<i>{esc(detail)}</i>\n<i>probability: unvalidated · {datetime.now():%H:%M}</i>")

# ---------------- image cards (styled, rendered to PNG) ----------------
def _table_rows(results):
    order=sorted(results,key=lambda R:-fscore(R)); rows=[]
    for R in order:
        sc=fscore(R); sig="🟢" if sc>=3 else ("🟡" if sc==2 else "🔴")
        cvd=R.get("cvd7d_usd") or R.get("cvd24_usd"); cvds="−" if (cvd or -1)<0 else "+"
        rows.append(f"{sig} {R['pair']:<8}{(R.get('chg24h') or 0):+5.1f}% {(R.get('vs_ema200') or 0):+5.1f}% {(R.get('taker_last') or 0):.2f} {cvds}")
    rows.append("         24h   vsE200 taker CVD")
    return order,rows

def morning_img(results):
    order,rows=_table_rows(results); top=order[0]; lag=order[-1]
    btc=next((R for R in results if R["pair"]=="BTC"),{})
    below=sum(1 for R in results if (R.get("vs_ema200") or -1)<0)
    reg,cls=regime_line(results); now=datetime.now()
    sections=[("Destacados",[
        f'🟢 <b>{esc(top["pair"])}</b> mejor setup ({fscore(top)}/5) · 🔴 <b>{esc(lag["pair"])}</b> laggard',
        f'<span class="muted">{below}/{len(results)} bajo EMA200 · CVD 7d negativo en la mayoría</span>']),
      ("Niveles · BTC driver",[
        f'px <b>{(btc.get("last") or 0):,.0f}</b> · EMA200 <b>{(btc.get("ema200") or 0):,.0f}</b> · RSI {(btc.get("rsi14") or 0):.0f}']),
      ("Invalidación",[
        '<span class="muted">alcista: BTC reclaim EMA200 + CVD sesión + · bajista: BTC pierde mínimos + taker &lt;0.5</span>'])]
    return CR.card_html("📊 QUANT BRIEF", f"{now:%a %d %b · %H:%M} HPS · Binance Futures · OpenMarket 1h",
        reg, cls, '<b class="r">DECISIÓN: ver ranking</b> · convicción media<br><span class="muted">lectura de flujo, no señal validada</span>',
        None, rows, sections,
        "fuente: OpenMarket (single-venue, 719h) · <i>probability: unvalidated</i><br>ATAS cerrado · engine down")

def pulse_img(results, changes):
    order,rows=_table_rows(results); reg,cls=regime_line(results); now=datetime.now()
    sections=[]
    if changes:
        sections.append(("Cambios",[f'<span class="muted">{esc(c)}</span>' for c in changes[:6]]))
    return CR.card_html("⚡ QUANT PULSE", f"{now:%H:%M} HPS · OpenMarket 1h", reg, cls,
        '<b>Top setups</b> <span class="muted">(ranking completo en el morning brief)</span>',
        None, rows[:5], sections, "<i>screen ligero · probability: unvalidated</i>")

def flip_img(sym, factor, detail):
    now=datetime.now()
    return CR.card_html(f"🔔 FACTOR FLIP · {esc(sym)}", f"{now:%H:%M} HPS · OpenMarket",
        factor, "neut", f'<b>{esc(factor)}</b>', None, [esc(detail)],
        [("Qué vigilar",['<span class="muted">confirmación requiere flujo + libro · probability: unvalidated</span>'])],
        "<i>alerta de evento · anti-spam</i>")

# ---------------- state ----------------
def load_state():
    if os.path.exists(STATE):
        try: return json.load(open(STATE,encoding="utf-8"))
        except Exception: pass
    return {}
def save_state(s): json.dump(s,open(STATE,"w",encoding="utf-8"),ensure_ascii=False,indent=1)

FACTOR_LABEL={"aboveEMA200":"reclaim EMA200 (precio sobre tendencia)","takerBuy":"taker buy ratio > 0.5 (buyers lead)",
              "cvdPos":"CVD 24h gira a positivo (net buying)","rsiNotOB":"RSI sale de sobrecompra"}

def detect_flips(results, state):
    flips=[]; prev=state.get("pulse_factors",{})
    for R in results:
        sym=R["pair"]; f=factors(R); pf=prev.get(sym,{})
        for k,v in f.items():
            if k in pf and pf[k]!=v and k in FACTOR_LABEL:
                direction = "▲" if v else "▼"
                flips.append((sym,f"{direction} {FACTOR_LABEL[k]}",
                              f"px {(R.get('last') or 0):.5g} · vsE200 {(R.get('vs_ema200') or 0):+.1f}% · taker {(R.get('taker_last') or 0):.2f}"))
        prev[sym]=f
    state["pulse_factors"]=prev
    return flips

# ---------------- modes ----------------
async def run_morning():
    access=json.load(open(TOKEN_PATH,encoding="utf-8")).get("access_token")
    client=create_mcp_http_client(headers={"Authorization":f"Bearer {access}"})
    results=[]
    async with streamable_http_client(URL,http_client=client) as (r,w):
        async with ClientSession(r,w) as s:
            await s.initialize()
            for sym,raw in PAIRS:
                try:
                    R=await battery_pair(s,sym,raw); results.append(R)
                    print(f"  {sym} done",flush=True)
                except Exception as e:
                    print(f"  {sym} ERR {type(e).__name__}: {str(e)[:80]}",flush=True)
    if not results:
        print("no data"); return
    card=card_morning(results)
    ok=deliver_image(morning_img(results),
                     "📊 <b>QUANT BRIEF</b> · OpenMarket · <i>probability: unvalidated</i>", card)
    state=load_state(); state["factors"]={R["pair"]:factors(R) for R in results}
    state["last_morning"]=datetime.now().isoformat(); save_state(state)
    json.dump(results,open(os.path.join(HERE,"last_morning.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
    print(f"morning sent={ok} pairs={len(results)}")

async def run_pulse():
    access=json.load(open(TOKEN_PATH,encoding="utf-8")).get("access_token")
    client=create_mcp_http_client(headers={"Authorization":f"Bearer {access}"})
    async with streamable_http_client(URL,http_client=client) as (r,w):
        async with ClientSession(r,w) as s:
            await s.initialize()
            results=await pulse_data(s)
    state=load_state()
    flips=detect_flips(results,state)
    # pulse card only if something changed vs last pulse snapshot
    prev_snap=state.get("pulse_snap",{})
    changes=[]
    for R in results:
        ps=prev_snap.get(R["pair"],{})
        if ps.get("taker") is not None and R.get("taker_last") is not None:
            if (ps["taker"]>0.5)!=(R["taker_last"]>0.5):
                changes.append(f"{R['pair']} taker {ps['taker']:.2f}→{R['taker_last']:.2f}")
        if ps.get("vs_ema200") is not None and R.get("vs_ema200") is not None:
            if (ps["vs_ema200"]>0)!=(R["vs_ema200"]>0):
                changes.append(f"{R['pair']} vsE200 {ps['vs_ema200']:+.1f}→{R['vs_ema200']:+.1f}%")
    sent_flip=0
    for sym,factor,detail in flips:
        if send_telegram(card_flip(sym,factor,detail)): sent_flip+=1
        time.sleep(1)
    sent_pulse=False
    if changes or flips:
        sent_pulse=deliver_image(pulse_img(results,changes),
                                 "⚡ <b>QUANT PULSE</b> · <i>probability: unvalidated</i>", card_pulse(results,changes))
    state["pulse_snap"]={R["pair"]:{"taker":R.get("taker_last"),"vs_ema200":R.get("vs_ema200")} for R in results}
    state["last_pulse"]=datetime.now().isoformat(); save_state(state)
    print(f"pulse sent={sent_pulse} flips={sent_flip} changes={len(changes)}")

def run_test():
    ok=send_telegram("🧪 <b>OpenMarket Quant Brief</b> — canal configurado OK\n<i>test de conexión · probability: unvalidated</i>")
    print(f"test sent={ok}")

def main():
    mode=sys.argv[1] if len(sys.argv)>1 else "pulse"
    if mode=="test": run_test(); return
    if mode=="morning": asyncio.run(run_morning()); return
    if mode=="pulse": asyncio.run(run_pulse()); return
    print("usage: om_brief.py [morning|pulse|test]")

if __name__=="__main__":
    main()