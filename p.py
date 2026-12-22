from playwright.sync_api import sync_playwright
U="https://linusryde-oss.github.io/bostadsletare/"
with sync_playwright() as p:
    b=p.webkit.launch()
    for namn,enhet in [("mac",{}),("ipad",p.devices["iPad Pro 11"]),("iphone",p.devices["iPhone 14"])]:
        for slut in ["?till=olivia","#olivia"]:
            s=b.new_context(**enhet).new_page(); s.on("pageerror",lambda e:print("SAFARI FEL",e))
            s.goto(U+slut); s.wait_for_timeout(700); a=s.is_visible("#paket"); t=s.inner_text("#paket b")
            s.click("#paket",force=True); s.wait_for_timeout(4200)
            print("SAFARI",namn,slut,"paket",a,t,"| öppnat",s.is_hidden("#paket"),s.inner_text("#hej"),"|",s.inner_text("#count"))
