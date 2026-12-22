import json
from playwright.sync_api import sync_playwright
seen={}
for b in json.load(open('docs/bostader.json')): seen.setdefault(b['vard'],b)
with sync_playwright() as p:
    br=p.chromium.launch()
    for v,b in seen.items():
        s=br.new_page()
        try:
            s.goto(b['url'],wait_until="domcontentloaded",timeout=25000); s.wait_for_timeout(5000)
            t=s.inner_text("body"); print("LANK",v,b['adress'],b['adress'] in t,str(b['hyra'])[-3:] in t,s.url[:90])
        except Exception as e: print("LANK",v,repr(e)[:150])
