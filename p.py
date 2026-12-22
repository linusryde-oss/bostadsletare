from playwright.sync_api import sync_playwright
U="https://linusryde-oss.github.io/bostadsletare/?till=olivia"
with sync_playwright() as p:
    b=p.webkit.launch()
    for namn,enhet in [("mac",{}),("ipad",p.devices["iPad Pro 11"]),("iphone",p.devices["iPhone 14"])]:
        s=b.new_context(**enhet).new_page(); s.on("pageerror",lambda e:print("SAFARI FEL",e))
        s.goto(U); s.wait_for_timeout(2000); steg=[]
        for _ in range(3):
            steg.append(s.inner_text(".tips")); s.click("#ruta",force=True); s.wait_for_timeout(900)
        steg.append(s.inner_text(".namn")); s.wait_for_timeout(7500)
        print("SAFARI",namn,steg,"| öppnat",s.is_hidden("#paket"),s.inner_text("#hej"),"|",s.inner_text("#count"))
