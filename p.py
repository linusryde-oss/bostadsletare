import json,subprocess
from playwright.sync_api import sync_playwright
import re
B=json.load(open('docs/bostader.json'))
g=[b['bilder'][0] for b in B if b['vard'] in('Stångåstaden','Studentbostäder')][:3]
def c(n,u,*a): print("PROV",n,u[:75],subprocess.run(["curl","-sS","-m","15","-o","/tmp/b","-D","-",u,*a],capture_output=True,text=True).stdout.replace("\r\n"," | ")[:700],subprocess.run(["file","-b","/tmp/b"],capture_output=True,text=True).stdout[:80])
for u in g: c("sparad",u)
with sync_playwright() as p:
    b=p.webkit.launch(); s=b.new_page(locale="sv-SE")
    with s.expect_response(lambda r:"/widgets/?" in r.url) as v: s.goto("https://www.stangastaden.se/sokledigt/ledigabostader/")
    f=re.findall(r'https://marknad[^"\\]*fid=[^"\\]+',v.value.text())[0]
    c("färsk",f); c("färsk+referer",f,"-e","https://www.stangastaden.se/")
    r=s.request.get(f); print("PROV med kakor",r.status,r.headers.get("content-type"),len(r.body()))
