"""Daily-timeframe (DAY interval) screen across the 9 pairs."""
import os, sys, json, asyncio
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import om_brief as OB
HERE=os.path.dirname(os.path.abspath(__file__))
async def main():
    a=json.load(open(OB.TOKEN_PATH,encoding="utf-8")).get("access_token")
    c=OB.create_mcp_http_client(headers={"Authorization":f"Bearer {a}"})
    syms=[p[1] for p in OB.PAIRS]
    uni={"kind":"symbols","exchange":"BINANCE_FUTURES","symbols":syms}
    screens=[("price","price",{}),("rsi14","rsi",{"period":14}),
             ("ema20","ema",{"period":20}),("ema50","ema",{"period":50}),
             ("atr14","atr",{"period":14}),("chg7d","delta_pct",{"bars":7}),
             ("cvd7d","cvd",{"bars":7}),("funding","funding_rate",{}),
             ("oi7d","open_interest_delta_pct",{"bars":7})]
    data={p[0]:{"pair":p[0]} for p in OB.PAIRS}
    async with OB.streamable_http_client(OB.URL,http_client=c) as (r,w):
        async with OB.ClientSession(r,w) as s:
            await s.initialize()
            for key,metric,params in screens:
                out=await OB.om_call(s,"metric_screen",{"metric":metric,"params":params,"interval":"DAY","universe":uni})
                rows=out.get("rows") if isinstance(out,dict) else out
                if isinstance(rows,list):
                    for x in rows:
                        if not x.get("ok"): continue
                        sym=next((p[0] for p in OB.PAIRS if p[1]==x["symbol"]),None)
                        if sym:
                            data[sym][key]=x.get("value")
                            if x.get("approximate"): data[sym][key+"_approx"]=True
                await asyncio.sleep(6)
    for sym,R in data.items():
        if R.get("price") and R.get("ema20"): R["vs_ema20"]=(R["price"]/R["ema20"]-1)*100
        if R.get("price") and R.get("ema50"): R["vs_ema50"]=(R["price"]/R["ema50"]-1)*100
        if R.get("price") and R.get("atr14"): R["atr_pct"]=R["atr14"]/R["price"]*100
    json.dump(list(data.values()),open(os.path.join(HERE,"daily_screen.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
    print(f"{'pair':9}{'price':>11}{'7d%':>8}{'vsE20d':>8}{'vsE50d':>8}{'RSId':>7}{'ATR%d':>7}{'CVD7d$M':>10}{'OI7d%':>8}{'fund%':>9}")
    for R in sorted(data.values(),key=lambda R:-(R.get('vs_ema20') or -99)):
        print(f"{R['pair']:9}{(R.get('price') or 0):>11.5g}{(R.get('chg7d') or 0):>8.2f}{(R.get('vs_ema20') or 0):>8.2f}{(R.get('vs_ema50') or 0):>8.2f}{(R.get('rsi14') or 0):>7.1f}{(R.get('atr_pct') or 0):>7.2f}{(R.get('cvd7d') or 0)/1e6:>10.1f}{(R.get('oi7d') or 0):>8.2f}{(R.get('funding') or 0):>9.4f}")
    print("\napprox flags:", {R['pair']:[k for k in R if k.endswith('_approx')] for R in data.values() if any(k.endswith('_approx') for k in R)})
asyncio.run(main())