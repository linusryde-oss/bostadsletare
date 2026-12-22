# Tillfällig koll av hur hyresvärdarnas sidor ser ut
import re, json
from concurrent.futures import ThreadPoolExecutor
from playwright.sync_api import sync_playwright
def koll(a):
    u,typ=a; ut=["\n##### "+u]
    with sync_playwright() as p:
        b=p.chromium.launch(); s=b.new_page(locale="sv-SE"); svar=[]
        s.on("response",lambda r: svar.append(r) if re.search(r"/widgets/\?|FilterObjects|market/objects\?",r.url) or (typ=="x" and "json" in r.headers.get("content-type","")) else None)
        if typ=="v":
            s.route("**/FilterObjects/",lambda r: r.continue_(post_data=r.request.post_data.replace("pageSize=12","pageSize=600")))
        try:
            s.goto(u,timeout=30000); s.wait_for_timeout(9000)
            for r in svar[:8]:
                x=r.text()
                if typ=="f":
                    d=json.loads(x[x.index("(")+1:x.rindex(")")]); ut.append("NYCKLAR "+str({k:(list(v) if isinstance(v,dict) else type(v).__name__) for k,v in d.items()})[:1500])
                    for k,v in d.get("data",{}).items(): 
                        if "objektlista" in k: ut.append(f"DATA {k} n={len(v) if v else 0} {json.dumps(v,ensure_ascii=False)[:2500]}")
                elif typ=="v":
                    h=json.loads(x)["partialView"]; i=h.find("Linköping"); ut.append(f"V {len(h)} lkpg={h.count('Linköping')} kort={h.count('object-card-link')}\n{re.sub(chr(92)+'s+',' ',h[max(0,i-1200):i+1800])}")
                elif typ=="b":
                    for o in json.loads(x)["items"]:
                        o.pop("description",None); ut.append(json.dumps(o,ensure_ascii=False)[:900])
                else: 
                    i=max(0,x.find("Linköping")); ut.append(f"-- {r.url[:200]} {len(x)} {x[max(0,i-300):i+700] if i else ''}")
            t=re.sub(r"\s+"," ",s.inner_text("body")); ut.append("TEXT "+t[:200 if typ in "fvb" else 3000])
            ut.append("LANKAR "+str(s.eval_on_selector_all("a","a=>a.map(x=>x.href).filter(h=>/refid|market.residential.|detalj/i.test(h)).slice(0,6)")))
        except Exception as e: ut.append("FEL "+repr(e)[:400])
        b.close()
    return "\n".join(ut)
L=[("https://www.stangastaden.se/sokledigt/ledigabostader/?paginationantal=100","f"),("https://www.studentbostader.se/en/find-apartments/search-apartments/?paginationantal=100","f"),
("https://www.victoriahem.se/sok-ledigt/ledigt-just-nu/","v"),("https://kundsidor.botrygg.se/market/residential","b"),
("https://k2a.se/bo-hos-oss/sok-ledigt/?bostadstyp=student","x"),("https://www.lundbergs.se/","x"),("https://minasidor.victoriahem.se/ledigt/lagenhet","x")]
with ThreadPoolExecutor(7) as e:
    for t in e.map(koll,L): print(t)
