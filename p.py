import json,subprocess,sys,time
from playwright.sync_api import sync_playwright
subprocess.Popen([sys.executable,"-m","http.server","8000","-d","docs"],stderr=subprocess.DEVNULL); time.sleep(1)
v=sys.argv[1]
if v=="gammal": open("docs/index.html","w").write(subprocess.check_output(["git","show","HEAD~1:docs/index.html"],text=True))
ok=0
with sync_playwright() as p:
    if v=="bilder":
        s=p.webkit.launch().new_page(); s.goto("http://localhost:8000/")
        B=json.load(open("docs/bostader.json")); u=[]
        for w in {b["vard"] for b in B}: u+= [next((b["bilder"][0] for b in B if b["vard"]==w and b["bilder"]),None)]
        vh=[x for x in u if x and "victoriahem" in x][0]; u+=[vh.replace("/0/0/false","/900/675/false"),vh.replace("/0/0/false","/900/0/false")]
        for x in filter(None,u): print("PROV",x[:60],x[-22:],s.evaluate("u=>new Promise(k=>{const i=new Image;i.referrerPolicy='no-referrer';i.onload=()=>k([i.naturalWidth,i.naturalHeight]);i.onerror=()=>k('fel');i.src=u})",x))
        raise SystemExit
    for n in range(4):
        b=p.webkit.launch(); s=b.new_context(**p.devices["iPhone 14"]).new_page(); krasch=[]; s.on("crash",lambda _:krasch.append(1))
        try:
            s.goto("http://localhost:8000/?till=olivia"); s.wait_for_timeout(1800)
            for _ in range(3): s.click("#ruta",force=True); s.wait_for_timeout(600)
            s.wait_for_timeout(9500)
            for y in range(0,16000,1000): s.evaluate(f"scrollTo(0,{y})"); s.wait_for_timeout(120)
            assert s.is_hidden("#paket"); ok+=1
        except Exception as e: print("PROV",v,n,"krasch",bool(krasch),str(e)[:100].replace("\n"," "))
        try: b.close()
        except Exception: pass
print("PROV",v,"klarade",ok,"av 4")
