"""Card rendering + Telegram photo delivery for the OpenMarket quant brief.

Renders the styled HTML card to PNG via headless Chrome (full visual design:
colors, regime banner, monospace table, emoji), then sends via Telegram sendPhoto.
Falls back to HTML sendMessage if rendering fails. sendMessage uses a 45s timeout
+ retry (the Telegram API is slow/flaky from this host).
"""
import os, json, time, html, subprocess, tempfile, urllib.request, urllib.error

CHROME = r"C:\Program Files\Google\Chrome\Application\chrome.exe"
HERE = os.path.dirname(os.path.abspath(__file__))

def esc(x): return html.escape(str(x), quote=False)

def card_html(title, subtitle, regime, regime_cls, decision, table_header, table_rows,
              sections, footer):
    """sections: list of (heading, [lines]). table_rows: list of pre-formatted strings."""
    reg_colors = {"bear":("#e05656","rgba(224,86,86,.16)"),
                  "bull":("#4fae4e","rgba(79,174,78,.16)"),
                  "neut":("#d9a441","rgba(217,164,65,.16)")}
    fg,bg = reg_colors.get(regime_cls, reg_colors["neut"])
    sec_html=""
    for heading,lines in sections:
        sec_html+=f'<div class="sec">{esc(heading)}</div>'
        for ln in lines:
            sec_html+=f'<div class="kv">{ln}</div>'  # lines may contain safe <b> markup
    rows="\n".join(table_rows)
    return f"""<!DOCTYPE html><html><head><meta charset="utf-8"><style>
*{{box-sizing:border-box;margin:0;padding:0}}
body{{background:#0e1621;font-family:'Segoe UI',Arial,sans-serif;width:540px}}
.card{{width:540px;background:#182533;color:#e9edf0;padding:18px 20px;font-size:15px;line-height:1.5}}
.hdr{{font-size:19px;font-weight:700;display:flex;align-items:center;gap:8px}}
.pill{{font-size:12px;background:#22303f;color:#7d8b99;border-radius:6px;padding:2px 8px;font-weight:600}}
.sub{{color:#7d8b99;font-size:13px;margin:3px 0 10px}}
.regime{{display:inline-block;font-size:13px;font-weight:700;padding:4px 11px;border-radius:7px;color:{fg};background:{bg};margin-bottom:10px}}
.decision{{font-weight:600;margin:6px 0;font-size:15px}}
.decision .muted{{color:#7d8b99;font-weight:400;font-size:13px}}
pre{{font-family:Consolas,'Cascadia Code',monospace;font-size:13.5px;line-height:1.6;background:#1e2c3a;border-radius:9px;padding:11px 13px;margin:8px 0;white-space:pre;color:#cdd6dd}}
.sec{{color:#6ab7ff;font-weight:700;font-size:12.5px;letter-spacing:.05em;text-transform:uppercase;margin:12px 0 4px}}
.kv{{margin:3px 0;font-size:14px}}
.kv .muted{{color:#7d8b99}}
b.g{{color:#4fae4e}} b.r{{color:#e05656}} b.y{{color:#d9a441}}
.foot{{color:#7d8b99;font-size:12px;margin-top:14px;border-top:1px solid #2a3a4a;padding-top:10px}}
</style></head><body><div class="card">
<div class="hdr">{title}</div>
<div class="sub">{esc(subtitle)}</div>
<div class="regime">{esc(regime)}</div>
<div class="decision">{decision}</div>
<pre>{rows}</pre>
{sec_html}
<div class="foot">{footer}</div>
</div></body></html>"""

def render_png(html_str, out_png):
    """Render HTML to PNG via headless Chrome; autocrop bottom whitespace with PIL.
    Uses a UNIQUE temp profile + HTML file per call so concurrent renders never
    collide on the Chrome profile lock."""
    import tempfile, shutil
    out_png = os.path.abspath(out_png)
    tmp_dir = tempfile.mkdtemp(prefix="omcard_")
    tmp_html = os.path.join(tmp_dir, "card.html")
    prof = os.path.join(tmp_dir, "prof")
    with open(tmp_html,"w",encoding="utf-8") as f: f.write(html_str)
    file_url = "file:///" + tmp_html.replace("\\","/")
    cmd=[CHROME,"--headless=new","--disable-gpu","--no-sandbox","--hide-scrollbars",
         "--no-first-run","--no-default-browser-check","--disable-extensions",
         "--disable-background-networking","--mute-audio",
         f"--user-data-dir={prof}","--force-device-scale-factor=2",
         "--window-size=540,1600",f"--screenshot={out_png}",file_url]
    try:
        r=subprocess.run(cmd,capture_output=True,text=True,timeout=60)
        if not os.path.exists(out_png):
            raise RuntimeError(f"chrome screenshot failed rc={r.returncode}: {(r.stderr or '')[-200:]}")
    finally:
        shutil.rmtree(tmp_dir, ignore_errors=True)
    # autocrop: trim rows from bottom that match the page background (#0e1621)
    try:
        from PIL import Image
        im=Image.open(out_png).convert("RGB"); w,hh=im.size; px=im.load()
        bg=(14,22,33)
        def is_bg_row(y):
            for x in range(0,w,max(1,w//40)):
                p=px[x,y]
                if abs(p[0]-bg[0])>6 or abs(p[1]-bg[1])>6 or abs(p[2]-bg[2])>6: return False
            return True
        bottom=hh
        while bottom>1 and is_bg_row(bottom-1): bottom-=1
        if bottom<hh: im.crop((0,0,w,min(hh,bottom+8))).save(out_png)
    except Exception:
        pass
    return out_png

def _tg_request(url, data=None, headers=None, timeout=45, tries=3):
    last=None
    for k in range(tries):
        try:
            req=urllib.request.Request(url,data=data,headers=headers or {},method="POST" if data else "GET")
            with urllib.request.urlopen(req,timeout=timeout) as r:
                return json.loads(r.read().decode())
        except urllib.error.HTTPError as e:
            body=e.read().decode()[:200]
            if e.code==429:
                try: wait=json.loads(body).get("parameters",{}).get("retry_after",5)
                except Exception: wait=5
                time.sleep(wait+1); last=f"429 wait {wait}"; continue
            return {"ok":False,"error":f"HTTP {e.code} {body}"}
        except Exception as e:
            last=f"{type(e).__name__}"; time.sleep(2+2*k); continue
    return {"ok":False,"error":last or "failed"}

def send_text(tok, cid, text, parse_mode="HTML"):
    body=json.dumps({"chat_id":cid,"text":text,"parse_mode":parse_mode,"disable_web_page_preview":True}).encode()
    return _tg_request(f"https://api.telegram.org/bot{tok}/sendMessage",data=body,
                       headers={"Content-Type":"application/json"})

def send_photo(tok, cid, png_path, caption=""):
    """multipart/form-data sendPhoto."""
    boundary="----omquantbrief%d"%int(time.time())
    with open(png_path,"rb") as f: photo=f.read()
    parts=[]
    def field(name,value):
        parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"{name}\"\r\n\r\n{value}\r\n".encode())
    field("chat_id",str(cid))
    if caption: field("caption",caption); field("parse_mode","HTML")
    parts.append(f"--{boundary}\r\nContent-Disposition: form-data; name=\"photo\"; filename=\"card.png\"\r\nContent-Type: image/png\r\n\r\n".encode())
    parts.append(photo); parts.append(f"\r\n--{boundary}--\r\n".encode())
    data=b"".join(parts)
    return _tg_request(f"https://api.telegram.org/bot{tok}/sendPhoto",data=data,
                       headers={"Content-Type":f"multipart/form-data; boundary={boundary}"})