# Tillfällig koll av hur hyresvärdarnas sidor ser ut
import re, urllib.request
from concurrent.futures import ThreadPoolExecutor
from playwright.sync_api import sync_playwright
def rob(h):
    try: return urllib.request.urlopen(urllib.request.Request(f"https://{h}/robots.txt",headers={"User-Agent":"bostadsletare/1.0"}),timeout=15).read().decode()[:400]
    except Exception as e: return repr(e)
def koll(u):
    ut=["\n##### "+u]
    with sync_playwright() as p:
        b=p.chromium.launch(); s=b.new_page(locale="sv-SE"); svar=[]
        def on(r):
            t=r.headers.get("content-type","")
            if ("json" in t or "widgets" in r.url) and not re.search("cookiebot|google|imbox|weglot|sentry",r.url): svar.append(r)
        s.on("response",on)
        try:
            s.goto(u,timeout=30000); s.wait_for_timeout(9000)
            for r in svar[:14]:
                try: x=r.text()
                except Exception as e: x=repr(e)
                i=max(x.find("Linköping"),0); ut.append(f"-- {r.request.method} {r.url[:300]} {r.status} {len(x)} POST={str(r.request.post_data)[:300]}\n{x[:900]}\n...{x[max(0,i-500):i+900] if i else ''}")
            t=s.inner_text("body"); ut.append("TEXT "+t[:2500])
            ut.append("LANKAR "+str(s.eval_on_selector_all("a","a=>a.map(x=>x.href).filter(h=>/obje|lagenh|residential.|Linkoping\\//i.test(h)).slice(0,12)")))
        except Exception as e: ut.append("FEL "+repr(e)[:500])
        b.close()
    return "\n".join(ut)
for h in ["marknad.stangastaden.se","marknad.studentbostader.se","kundsidor.botrygg.se","api.homeq.se"]: print("ROBOTS",h,rob(h))
with ThreadPoolExecutor(5) as e:
    for t in e.map(koll,["https://www.willhem.se/sok-bostad/Linkoping/","https://www.stangastaden.se/sokledigt/ledigabostader/","https://www.studentbostader.se/en/find-apartments/search-apartments/","https://www.victoriahem.se/sok-ledigt/ledigt-just-nu/","https://kundsidor.botrygg.se/market/residential"]): print(t)
