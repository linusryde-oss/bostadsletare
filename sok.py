"""Letar tvåor att hyra i Linköping och skriver docs/bostader.json och docs/status.json.

Varje hyresvärds egen söksida öppnas i en webbläsare. Programmet läser de
svar som sidan själv hämtar, så det behövs inga konton eller lösenord.
"""
import html
import json
import math
import re
import sys
import time
import urllib.parse
import urllib.request
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from pathlib import Path
from urllib.parse import urljoin
from zoneinfo import ZoneInfo

UT = Path(__file__).parent / "docs"
TZ = ZoneInfo("Europe/Stockholm")
MANADER = "januari februari mars april maj juni juli augusti september oktober november december".split()


def tal(s):
    """'7 809 kr' -> 7809, '64.8' -> 64.8, annars 0."""
    m = re.search(r"\d+(?:[.,]\d+)?", re.sub(r"\s", "", str(s if s is not None else "")))
    if not m:
        return 0
    v = float(m[0].replace(",", "."))
    return int(v) if v.is_integer() else v


def text(s):
    return re.sub(r"\s+", " ", html.unescape(re.sub(r"<[^>]+>", " ", s or ""))).strip()


def datum(s):
    """Första datumet i texten som ÅÅÅÅ-MM-DD, annars tom sträng."""
    if m := re.search(r"\d{4}-\d\d-\d\d", s or ""):
        return m[0]
    if m := re.search(r"(\d{1,2}) ([a-z]+),? (\d{4})", (s or "").lower()):
        if m[2] in MANADER:
            return f"{m[3]}-{MANADER.index(m[2]) + 1:02}-{int(m[1]):02}"
    return ""


def bostad(vard, nyckel, adress, omrade, rum, yta, hyra, inflytt, url, ko="", poang=None, info="", bilder=(), fakta=()):
    return dict(id=f"{vard.lower()}-{nyckel}", vard=vard, adress=text(adress), omrade=text(omrade), rum=tal(rum),
                yta=tal(yta), hyra=round(tal(hyra)), inflytt=inflytt, url=url, ko=ko, poang=poang, info=info,
                bilder=[b for b in dict.fromkeys(html.unescape(b) for b in bilder if b) if b.startswith("https://")][:6],
                fakta=[f for f in fakta if f])


# Varje läsare får svarstexten och ger alla annonser den hittar, oavsett storlek.

def willhem(svar):
    for o in json.loads(svar)["data"]["realEstates"]:
        t = o["trackingData"]
        yield bostad("Willhem", t["id"], o["street"], t["city"], o["rooms"], t["area"], o["rentMin"],
                     datum(o.get("access")), urljoin("https://www.willhem.se", o["url"]), "homeq",
                     bilder=o.get("images") or [])


EGENSKAPER = {"elevator": "Hiss", "balcony": "Balkong", "furnished": "Möblerad", "not furnished": "Omöblerad"}


def sokande(poster):
    """Hur många som har anmält intresse, om hyresvärden visar det."""
    m = re.search(r"anmälts av (\d+) person", " ".join(str(p.get("value")) for p in poster or []))
    return f"{m[1]} har sökt" if m else ""


def fast2(vard, bas):
    def las(svar):
        data = json.loads(svar[svar.index("(") + 1:svar.rindex(")")])["data"]
        for o in data["objektlistabilder@lagenheter"] or []:
            poang = re.search(r"\d+", re.sub(r"\s", "", o.get("poang") or ""))
            eg = [text(e.get("beskrivning")) for e in o.get("egenskaper") or []]
            rum = o.get("typOvergripande") or o.get("typ") or ""
            yield bostad(vard, o["objektNr"], o["adress"], o.get("omrade"), rum if re.search(r"\d\s*(rum|room)", rum, re.I) else 0,
                         o.get("yta"), o.get("hyra"), datum(o.get("inflyttningDatum")), urljoin(bas, o["detaljUrl"]), "poang",
                         int(poang[0]) if poang else None,
                         ", ".join(e for e in eg if re.search(r"inkomst|direkt|direct", e, re.I)),
                         [b["url"] + "&width=900&height=675" for b in (o.get("bilder") or [o.get("bild") or {}]) if b.get("url")],
                         [f"Våning {o['vaning']}" if o.get("vaning") else "",
                          *(EGENSKAPER.get(e.lower(), e) for e in eg if not re.search(r"inkomst|direkt|direct|objekt\.", e, re.I)),
                          sokande(o.get("infoItems"))])
    return las


def botrygg(svar):
    for o in json.loads(svar)["items"]:
        ms = re.search(r"\d+", (o.get("availability") or {}).get("availableFrom") or "")
        ort = " ".join(a["displayName"] for a in o["location"].get("areaPath", []))
        yield bostad("Botrygg", o["id"], o["displayName"], ort, o["size"].get("roomsDisplayName"), o["size"].get("area"),
                     o["pricing"]["price"], datetime.fromtimestamp(int(ms[0]) / 1000, TZ).date().isoformat() if ms else "",
                     "https://kundsidor.botrygg.se/market/residential", "egen")


def victoriahem(svar):
    delar = re.split(r'(?=<a href="https://minasidor\.victoriahem\.se/ledigt/detalj)', json.loads(svar)["partialView"])
    for d in delar[1:]:
        url = re.match(r'<a href="([^"]+)"', d)[1]
        adress = re.search(r'alt="([^"]*)"', d)
        t = text(d)
        ort = re.search(r"([A-ZÅÄÖ][\wåäöÅÄÖ ]+ - [\wåäöÅÄÖ/ .-]+?)\s+" + re.escape(text(adress[1])), t) if adress else None
        falt = lambda n, slut: (m[1] if (m := re.search(n + r":?\s*(.*?)\s*" + slut, t)) else "")
        yield bostad("Victoriahem", url.rsplit("/", 1)[1], adress[1] if adress else "", ort[1] if ort else t[:60],
                     falt("Antal rum", "Storlek"), falt("Storlek", "m"), falt("Hyra", "kr"), datum(t), url, "utan",
                     bilder=re.findall(r'<img src="([^"]+)"', d)[:1])


def heimstaden(svar):
    delar = svar.split('class="object-card__info"')
    for fore, d in zip(delar, delar[1:]):
        falt = lambda k: text(m[1]) if (m := re.search(rf'class="object-card__{k}">(.*?)</', d, re.S)) else ""
        nr = re.search(r'data-heim-object-id="([^"]+)"', d)
        if nr:
            yield bostad("Heimstaden", nr[1], falt("address"), falt("location"), falt("data-rooms"), falt("data-size"),
                         falt("data-prize"), datum(falt("availability")),
                         "https://heimstaden.com/se/sok-lagenhet/?text=Link%C3%B6ping", "egen",
                         bilder=re.findall(r'https://[^"\s]+/rental-object-attachments/' + re.escape(nr[1]) + r'/md/[^"\s]+', fore))


def lansforsakringar(svar):
    for d in re.split(r'data-cy="rentalobject-card-', svar)[1:]:
        nr, t = d[:d.index('"')], text(d)
        rubrik = re.search(r"<h2[^>]*>(.*?)</h2>", d, re.S)
        yield bostad("Länsförsäkringar", nr, rubrik[1], "Linköping", (re.search(r"(\d+) rum", t) or [0, 0])[1],
                     (re.search(r"([\d,.]+)\s*m", t[t.find("•"):]) or [0, 0])[1], (re.search(r"([\d\s]+) kr", t) or [0, 0])[1],
                     datum(t), "https://www.lffastighet.se/ledigt/detalj/id/" + nr, "egen")


def lundbergs(svar):
    def sok(x):
        if isinstance(x, dict):
            if "adjustedRent" in x and "address" in x:
                yield x
            else:
                for v in x.values():
                    yield from sok(v)
        elif isinstance(x, list):
            for v in x:
                yield from sok(v)
    for o in sok(json.loads(svar)):
        rum = next((o[k] for k in ("numberOfRooms", "rooms", "roomCount", "noOfRooms") if o.get(k)), 0)
        nr = o.get("id") or o.get("objectNumber") or re.sub(r"\W+", "-", f"{o['address']}-{o.get('area')}".lower())
        yield bostad("Lundbergs", nr, o["address"], o.get("addressCity"), rum, o.get("area"), o["adjustedRent"],
                     datum(str(o.get("availableFrom") or o.get("moveInDate") or "")),
                     "https://www.lundbergsfastigheter.se/", "egen")


# namn: (söksida, vilket svar som ska läsas, läsare, om noll annonser är rimligt)
KALLOR = {
    "Victoriahem": ("https://www.victoriahem.se/sok-ledigt/ledigt-just-nu/", r"FilterObjects", victoriahem, False),
    "Willhem": ("https://www.willhem.se/sok-bostad/Linkoping/", r"region-container/search", willhem, False),
    "Stångåstaden": ("https://www.stangastaden.se/sokledigt/ledigabostader/?paginationantal=200", r"/widgets/\?",
                     fast2("Stångåstaden", "https://www.stangastaden.se"), False),
    "Studentbostäder": ("https://www.studentbostader.se/en/find-apartments/search-apartments/?paginationantal=200", r"/widgets/\?",
                        fast2("Studentbostäder", "https://www.studentbostader.se"), False),
    "Botrygg": ("https://kundsidor.botrygg.se/market/residential", r"market/objects\?", botrygg, False),
    "Heimstaden": ("https://heimstaden.com/se/sok-lagenhet/?text=Link%C3%B6ping", r"sok-lagenhet/\?text", heimstaden, True),
    "Länsförsäkringar": ("https://www.lffastighet.se/ledigt/lagenhet", r"ledigt/lagenhet$", lansforsakringar, True),
    "Lundbergs": ("https://www.lundbergsfastigheter.se/", r"lediga-lagenheter\.json", lundbergs, False),
}
HELA_LANDET = {"Victoriahem", "Botrygg", "Heimstaden", "Lundbergs"}


def hamta(namn):
    from playwright.sync_api import sync_playwright
    url, svarsmonster, lasare, noll_ok = KALLOR[namn]
    try:
        with sync_playwright() as p:
            lasaren = p.chromium.launch()
            sida = lasaren.new_page(locale="sv-SE")
            sida.route(re.compile(r"\.(png|jpe?g|webp|woff2?|mp4)(\?|$)|googletagmanager|cookiebot"), lambda r: r.abort())
            if namn == "Victoriahem":
                # Sidan visar tolv åt gången för hela landet. Hämta allt i ett svar i stället för hundra.
                sida.route("**/FilterObjects/", lambda r: r.continue_(
                    post_data=re.sub(r"pageSize=\d+", "pageSize=2000", r.request.post_data or "")))
            with sida.expect_response(lambda r: re.search(svarsmonster, r.url) and r.status == 200, timeout=50000) as vantar:
                sida.goto(url, wait_until="commit", timeout=50000)
            alla = list(lasare(vantar.value.text()))
            lasaren.close()
    except Exception as e:
        return namn, None, f"{type(e).__name__}: {str(e)[:200]}"
    if not alla and not noll_ok:
        return namn, None, "inga annonser alls, sidan kan ha ändrats"
    return namn, alla, ""


def passar(b, namn):
    return (b["rum"] == 2 and b["hyra"] > 0 and b["adress"]
            and (namn not in HELA_LANDET or "linköping" in b["omrade"].lower()))


def slaihop(resultat, gamla, status, nu):
    """Nya listan. En källa som inte gick att läsa behåller sina gamla annonser."""
    sedda = {b["id"]: b["sedd"] for b in gamla}
    kallor = status.get("kallor", {})
    ut, nya_kallor = {}, {}
    for namn, alla, _ in resultat:
        if alla is None:
            for b in gamla:
                if b["vard"] == namn:
                    ut[b["id"]] = b
            nya_kallor[namn] = {"ok": kallor.get(namn, {}).get("ok", ""), "fel": True}
        else:
            for b in alla:
                if passar(b, namn):
                    omr = re.sub(r"^Linköping( - |$)", "", b["omrade"]) or "Linköping"
                    ut[b["id"]] = {**b, "omrade": omr, "sedd": sedda.get(b["id"], nu[:10])}
            nya_kallor[namn] = {"ok": nu, "fel": False}
    bostader = sorted(ut.values(), key=lambda b: (b["hyra"], b["id"]))
    return bostader, {"kontrollerad": nu, "start": status.get("start", nu[:10]), "kallor": nya_kallor}


CAMPUS = (58.3978, 15.5765)  # Campus Valla


def avstand(a, b):
    """Fågelvägen i kilometer."""
    la, lo, lb, lp = map(math.radians, (*a, *b))
    return 12742 * math.asin(math.sqrt(math.sin((lb - la) / 2) ** 2 + math.cos(la) * math.cos(lb) * math.sin((lp - lo) / 2) ** 2))


def platser(bostader, cache):
    """Lägger till läge på kartan. Varje adress slås bara upp en gång hos OpenStreetMap."""
    for b in bostader:
        gata = re.sub(r"(\d+)\s*-?\s*([A-Za-z])?\b.*", r"\1", b["adress"])
        if gata not in cache:
            q = urllib.parse.urlencode({"street": gata, "county": "Linköpings kommun", "country": "Sverige", "format": "json", "limit": 1})
            try:
                f = urllib.request.Request("https://nominatim.openstreetmap.org/search?" + q, headers={"User-Agent": "bostadsletare/1.0"})
                svar = json.load(urllib.request.urlopen(f, timeout=20))
                cache[gata] = [round(float(svar[0]["lat"]), 5), round(float(svar[0]["lon"]), 5)] if svar else None
            except OSError as e:
                print("Kartan:", gata, e)
            time.sleep(1.1)
        if cache.get(gata) and avstand(CAMPUS, cache[gata]) < 40:
            b["plats"], b["km"] = cache[gata], round(avstand(CAMPUS, cache[gata]), 1)
    return cache


def las_json(fil, annars):
    return json.loads(fil.read_text("utf-8")) if fil.exists() else annars


def main():
    nu = datetime.now(TZ).isoformat(timespec="minutes")
    with ThreadPoolExecutor(4) as pool:
        resultat = list(pool.map(hamta, KALLOR))
    # En sida som inte svarade får ett försök till.
    resultat = [hamta(r[0]) if r[1] is None else r for r in resultat]
    for namn, alla, fel in resultat:
        antal = "FEL " + fel if alla is None else f"{len(alla)} annonser, {sum(bool(passar(b, namn)) for b in alla)} passar"
        print(f"{namn}: {antal}, antal rum {dict(Counter(b['rum'] for b in alla or []))}")
    if all(alla is None for _, alla, _ in resultat):
        sys.exit("Ingen hyresvärd gick att läsa. Behåller den gamla listan.")
    UT.mkdir(exist_ok=True)
    bostader, status = slaihop(resultat, las_json(UT / "bostader.json", []), las_json(UT / "status.json", {}), nu)
    kanda = platser(bostader, las_json(UT / "platser.json", {}))
    (UT / "platser.json").write_text(json.dumps(kanda, ensure_ascii=False, indent=0) + "\n", "utf-8")
    (UT / "bostader.json").write_text("[\n" + ",\n".join(json.dumps(b, ensure_ascii=False) for b in bostader) + "\n]\n", "utf-8")
    (UT / "status.json").write_text(json.dumps(status, ensure_ascii=False, indent=1) + "\n", "utf-8")
    print(f"Totalt {len(bostader)} tvåor")


if __name__ == "__main__":
    main()
