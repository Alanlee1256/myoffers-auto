"""
MyOffers Auto Entry System — Repeatable, self-contained
Handles AngularJS login + extracts URLs from social share links + enters comps
"""
import time, json, os
from playwright.sync_api import sync_playwright

EMAIL = "alanlee1296@gmail.com"
PASSWORD = "Sund4nce#"
BASE = "https://www.myoffers.co.uk"
CATS = ["lifestyle", "electronic", "car", "cash", "holiday", "household"]
DATA_FILE = r"C:\Users\alanl\competition-runner\myoffers_data.json"

def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

def wait_for_angular_button(page, selector, timeout=15000):
    """Poll for AngularJS-rendered button"""
    start = time.time()
    while time.time() - start < timeout / 1000:
        visible = page.evaluate("() => { var el = document.querySelector('%s'); return el && el.offsetParent !== null; }" % selector.replace("'", "\\'"))
        if visible:
            return True
        time.sleep(0.5)
    return False

def login(page):
    """Full MyOffers login with AngularJS handling"""
    log("Navigating to login...")
    page.goto("https://www.myoffers.co.uk/login", wait_until="networkidle")
    time.sleep(3)
    
    # Accept cookies if present
    try:
        page.click("button:has-text('YES')", timeout=2000)
        time.sleep(1)
    except:
        pass
    
    # Wait for email field
    log("Waiting for email field...")
    page.wait_for_selector("input#username, input[type='email']", timeout=15000)
    
    # Type email with AngularJS events
    log("Typing email...")
    page.evaluate("""(email) => {
        var em = document.querySelector('input#username, input[type="email"]');
        if (em) {
            em.value = email;
            em.dispatchEvent(new Event('input', {bubbles: true}));
            em.dispatchEvent(new Event('blur', {bubbles: true}));
        }
    }""", EMAIL)
    time.sleep(2)
    
    # Click NEXT — poll for AngularJS button
    log("Clicking NEXT...")
    if wait_for_angular_button(page, "#nextBtn"):
        page.click("#nextBtn")
        time.sleep(3)
    else:
        # Fallback: force click via JS
        page.evaluate("() => { var btn = document.querySelector('#nextBtn'); if(btn) btn.click(); }")
        time.sleep(3)
    
    # Inject password
    log("Injecting password...")
    page.evaluate("""(pw) => {
        var p = document.querySelector('input#password');
        if (p) {
            p.value = pw;
            p.dispatchEvent(new Event('input', {bubbles: true}));
            p.dispatchEvent(new Event('change', {bubbles: true}));
        }
    }""", PASSWORD)
    time.sleep(2)
    
    # Press Enter or click LOGIN
    log("Submitting login...")
    try:
        page.keyboard.press("Enter")
    except:
        page.evaluate("() => { var btn = document.querySelector('button[type=\"submit\"]'); if(btn) btn.click(); }")
    time.sleep(5)
    
    # Check if logged in
    url = page.url
    log(f"URL after login: {url}")
    return "login" not in url.lower()

def extract_comp_urls(page):
    """Extract comp URLs from Facebook share links"""
    log("Extracting comp URLs from share links...")
    urls = page.evaluate("""() => {
        var comps = [];
        document.querySelectorAll('a').forEach(function(a) {
            var href = a.href || '';
            if (href.includes('facebook.com/sharer.php')) {
                try {
                    var u = new URL(href).searchParams.get('u');
                    if (u && u.includes('myoffers') && u.match(/\\/(Win|Try|Taste|Review|Product)/) && !comps.includes(u)) {
                        comps.push(u);
                    }
                } catch(e) {}
            }
        });
        return comps;
    }""")
    return urls

def enter_comp(page, url):
    """Navigate to comp and click SUBMIT"""
    try:
        page.goto(url, wait_until="networkidle")
        time.sleep(2)
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        time.sleep(2)
        
        # Look for submit button
        btns = page.evaluate("""() => {
            return [...document.querySelectorAll('button')].filter(b => {
                var txt = (b.textContent || '').trim().toUpperCase();
                return txt.includes('SUBMIT') || txt.includes('CONTINUE') || txt.includes('BECOME') || txt.includes('TESTER');
            }).map(b => b.textContent.trim());
        }""")
        
        if btns:
            log(f"  Button found: {btns[0]}")
            page.evaluate("""() => {
                var btns = [...document.querySelectorAll('button')].filter(b => {
                    var txt = (b.textContent || '').trim().toUpperCase();
                    return txt.includes('SUBMIT') || txt.includes('CONTINUE') || txt.includes('BECOME') || txt.includes('TESTER');
                });
                if (btns.length > 0) btns[0].click();
            }""")
            time.sleep(2)
            return True
        return False
    except Exception as e:
        log(f"  Error: {e}")
        return False

def main():
    # Load existing data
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
            user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
        )
        page = context.new_page()
        
        # Login
        if login(page):
            log("Login successful!")
            
            entries_made = 0
            for cat in CATS:
                cat_url = f"{BASE}/{cat}-competitions"
                log(f"\n=== {cat.upper()} ===")
                page.goto(cat_url, wait_until="networkidle")
                time.sleep(3)
                
                urls = extract_comp_urls(page)
                log(f"Found {len(urls)} comps")
                
                for url in urls:
                    if url not in data["entries"]:
                        log(f"Entering: {url.split('/')[-1][:40]}")
                        if enter_comp(page, url):
                            data["entries"].append(url)
                            entries_made += 1
                            log(f"  ✓ Entered")
                        else:
                            log(f"  ✗ No button")
                    else:
                        log(f"  Already entered: {url.split('/')[-1][:40]}")
                
                data["urls"][cat] = urls
            
            log(f"\n=== DONE: {entries_made} new entries ===")
        else:
            log("Login FAILED")
        
        browser.close()
    
    # Save data
    with open(DATA_FILE, 'w') as f:
        json.dump(data, f, indent=2)
    log(f"Data saved to {DATA_FILE}")

if __name__ == "__main__":
    main()
