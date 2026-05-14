"""
MyOffers Auto Entry — Using PATCHRIGHT (stealth Playwright)
This bypasses bot detection that blocks normal Playwright
"""
import time, json, os
from patchright.sync_api import sync_playwright

EMAIL = "alanlee1296@gmail.com"
PASSWORD = "Sund4nce#"
BASE = "https://www.myoffers.co.uk"
CATS = ["lifestyle", "electronic", "car", "cash", "holiday", "household"]
DATA_FILE = r"C:\Users\alanl\competition-runner\myoffers_data.json"

def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

def login(page):
    """Login using patchright stealth"""
    log("Navigating to login...")
    page.goto("https://www.myoffers.co.uk/login", wait_until="networkidle")
    time.sleep(5)  # Let AngularJS fully hydrate
    
    # Accept cookies
    try:
        page.click("button:has-text('YES')", timeout=3000)
        time.sleep(1)
    except:
        pass
    
    # Wait for and fill email
    log("Filling email...")
    page.wait_for_selector("input#username", timeout=15000)
    page.fill("input#username", EMAIL)
    time.sleep(2)
    
    # Click NEXT - wait for button to appear
    log("Clicking NEXT...")
    page.wait_for_selector("#nextBtn", timeout=15000)
    page.click("#nextBtn")
    time.sleep(3)
    
    # Wait for password field
    log("Waiting for password...")
    page.wait_for_selector("input#password", timeout=15000)
    page.fill("input#password", PASSWORD)
    time.sleep(1)
    
    # Submit
    log("Submitting...")
    page.press("input#password", "Enter")
    time.sleep(5)
    
    url = page.url
    log(f"URL after login: {url}")
    return "login" not in url.lower()

def extract_urls(page, cat):
    """Extract comp URLs from social share links"""
    cat_url = f"{BASE}/{cat}-competitions"
    log(f"Navigating to {cat_url}...")
    page.goto(cat_url, wait_until="networkidle")
    time.sleep(3)
    
    urls = page.evaluate("""() => {
        var comps = [];
        document.querySelectorAll('a').forEach(function(a) {
            var href = a.href || '';
            if (href.includes('facebook.com/sharer.php')) {
                try {
                    var u = new URL(href).searchParams.get('u');
                    if (u && u.includes('myoffers') && u.match(/\/(Win|Try|Taste|Review|Product)/) && !comps.includes(u)) {
                        comps.push(u);
                    }
                } catch(e) {}
            }
        });
        return comps;
    }""")
    return urls

def enter_comp(page, url):
    """Enter a single competition"""
    try:
        page.goto(url, wait_until="networkidle")
        time.sleep(2)
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        time.sleep(2)
        
        # Click any submit/continue/become button
        page.evaluate("""() => {
            var btns = [...document.querySelectorAll('button')].filter(b => {
                var txt = (b.textContent || '').trim().toUpperCase();
                return txt.includes('SUBMIT') || txt.includes('CONTINUE') || txt.includes('BECOME') || txt.includes('TESTER');
            });
            if (btns.length > 0) btns[0].click();
        }""")
        time.sleep(2)
        return True
    except:
        return False

def main():
    data = {"entries": [], "urls": {}}
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, 'r') as f:
                data = json.load(f)
        except:
            pass
    
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            viewport={"width": 1366, "height": 768},
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )
        page = context.new_page()
        
        if login(page):
            log("Login successful!")
            entries_made = 0
            
            for cat in CATS:
                log(f"\n=== {cat.upper()} ===")
                urls = extract_urls(page, cat)
                log(f"Found {len(urls)} comps")
                
                for url in urls:
                    if url not in data["entries"]:
                        log(f"Entering: {url.split('/')[-1][:50]}")
                        if enter_comp(page, url):
                            data["entries"].append(url)
                            entries_made += 1
                            log(f"  ✓ Entered")
                        else:
                            log(f"  ✗ Failed")
                    else:
                        log(f"  Already entered: {url.split('/')[-1][:50]}")
                
                data["urls"][cat] = urls
            
            log(f"\n=== DONE: {entries_made} new entries ===")
        else:
            log("Login FAILED")
        
        browser.close()
    
    with open(DATA_FILE, 'w') as f:
        json.dump(data, f, indent=2)
    log(f"Data saved to {DATA_FILE}")

if __name__ == "__main__":
    main()
