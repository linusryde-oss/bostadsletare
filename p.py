import base64,io,subprocess,sys,time
V=sys.argv[1]
from playwright.sync_api import sync_playwright
subprocess.Popen([sys.executable,"-m","http.server","8000","-d","docs"],stderr=subprocess.DEVNULL); time.sleep(1)
U="https://linusryde-oss.github.io/bostadsletare/?till=olivia"
def bild(s,n):
    d=s.screenshot(type="jpeg",quality=45,scale="css"); print("BILD",n,base64.b64encode(d).decode())
with sync_playwright() as p:
    b=p.webkit.launch()
    for namn,enhet in [x for x in [("d",{"viewport":{"width":1200,"height":800}}),("m",p.devices["iPhone 14"])] if x[0]==V]:
        s=b.new_context(**enhet).new_page(); s.on("pageerror",lambda e:print("PROV FEL",e))
        s.goto(U); s.wait_for_timeout(2500)
        for _ in range(3): s.click("#ruta",force=True); s.wait_for_timeout(700)
        s.wait_for_timeout(3200); bild(s,namn+"1"); s.wait_for_timeout(6000); bild(s,namn+"2")
        print("PROV",namn,"öppnat",s.is_hidden("#paket"),s.inner_text("#live"),s.evaluate("[document.documentElement.scrollWidth,innerWidth]"))
        s.evaluate("document.querySelector('#list').scrollIntoView()"); s.wait_for_timeout(2500); bild(s,namn+"3")
        s.evaluate("document.querySelector('#karta').scrollIntoView({block:'center'})"); s.wait_for_timeout(3000); bild(s,namn+"4")
        print("PROV nålar",s.locator(".nal").count(),"kartbitar",s.evaluate("[...document.querySelectorAll('.leaflet-tile')].filter(i=>i.naturalWidth).length"))
        r=s.evaluate("""async()=>{const o={};for(const h of homes_())for(const u of h.bilder){const v=o[h.vard]??=[0,0];await new Promise(k=>{const i=new Image;i.referrerPolicy='no-referrer';i.onload=()=>{v[0]++;k()};i.onerror=()=>{v[1]++;k()};i.src=u})}return o}""".replace("homes_()","await (await fetch('bostader.json')).json()")) if namn=="d" else ""
        print("PROV bilder [ok,fel]",r)
        s.locator(".foton button").first.click(); s.wait_for_timeout(500); print("PROV visare",s.locator("#visare").evaluate("d=>d.open"),s.inner_text("#vtext")); s.click("#vstang")
        s.locator("#topp a").nth(2).click(); s.wait_for_timeout(900); print("PROV vald",s.locator(".vald h3").inner_text())
