"""Fresh full quant battery for a LIVE chat analysis (NO Telegram send)."""
import os, sys, json, asyncio
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import om_brief as OB
HERE=os.path.dirname(os.path.abspath(__file__))
async def main():
    access=json.load(open(OB.TOKEN_PATH,encoding="utf-8")).get("access_token")
    client=OB.create_mcp_http_client(headers={"Authorization":f"Bearer {access}"})
    results=[]
    async with OB.streamable_http_client(OB.URL,http_client=client) as (r,w):
        async with OB.ClientSession(r,w) as s:
            await s.initialize()
            for sym,raw in OB.PAIRS:
                try:
                    R=await OB.battery_pair(s,sym,raw); results.append(R); print(f"  {sym} done",flush=True)
                except Exception as e:
                    print(f"  {sym} ERR {type(e).__name__} {str(e)[:80]}",flush=True)
    json.dump(results,open(os.path.join(HERE,"fresh_live.json"),"w",encoding="utf-8"),ensure_ascii=False,indent=1)
    print("FRESH BATTERY DONE", len(results), flush=True)
asyncio.run(main())