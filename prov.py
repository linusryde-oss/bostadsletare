# Tillfällig koll av hur hyresvärdarnas sidor ser ut
import urllib.request, urllib.robotparser, re, sys
from urllib.parse import urlsplit
UA="bostadsletare/1.0"
def get(u):
    r=urllib.request.Request(u,headers={"User-Agent":UA,"Accept-Language":"sv"})
    with urllib.request.urlopen(r,timeout=30) as f: return f.status,f.read().decode("utf-8","replace")
for u in ["https://www.willhem.se/sok-bostad/Linkoping/","https://www.willhem.se/sok-bostad/Linkoping/fogdegatan-46/",
 "https://heimstaden.com/se/sok-lagenhet/?text=Link%C3%B6ping","https://www.lffastighet.se/ledigt/lagenhet",
 "https://www.stangastaden.se/sokledigt/ledigabostader/","https://www.studentbostader.se/en/find-apartments/search-apartments/",
 "https://www.victoriahem.se/sok-ledigt/ledigt-just-nu/","https://kundsidor.botrygg.se/market/residential"]:
    p=urlsplit(u); print("\n#####",u)
    try: rob=get(f"{p.scheme}://{p.netloc}/robots.txt")[1]; print("ROBOTS",rob[:500])
    except Exception as e: rob=""; print("ROBOTS-FEL",e)
    rp=urllib.robotparser.RobotFileParser(); rp.parse(rob.splitlines())
    if rob and not rp.can_fetch(UA,u): print("EJ TILLÅTEN"); continue
    try: s,h=get(u)
    except Exception as e: print("FEL",e); continue
    print("STATUS",s,len(h)); b=re.sub(r"<style.*?</style>|<svg.*?</svg>","",h,flags=re.S)
    for k in ["fogdegatan-46","7 809","7&nbsp;809","Tillträde","Härnegatan","Sturegatan","{{adress}}"]:
        i=b.find(k)
        if i>=0: print("==",k,"@",i,"\n",b[max(0,i-900):i+900])
    print("SCRIPTS",re.findall(r'<script[^>]+src="([^"]+)',b)[:25])
    print("API",sorted(set(re.findall(r'["\'](/?[^"\'\s]*(?:api|widget|objekt|ajax)[^"\'\s]*)["\']',b)))[:40])
