"""
MyOffers CDP Sprint — Uses authenticated CDP browser to extract comp URLs then enter them
Breakthrough: comp URLs are hidden in social share links (Facebook sharer.php?u=...)
Extract from share links → navigate → enter
"""
import time, json
from playwright.sync_api import sync_playwright

EMAIL = "alanlee1296@gmail.com"
PASSWORD = "Sund4nce#"
BASE = "https://www.myoffers.co.uk"
CATS = ["lifestyle", "electronic", "car", "cash", "holiday", "household"]

def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

def extract_comp_urls(page, cat):
    """Extract real comp URLs from social share links in the page"""
    time.sleep(2)
    urls = page.evaluate("""() => {
        var allLinks = [...document.querySelectorAll('a')];
        var comps = [];
        allLinks.forEach(function(a) {
            var href = a.href || '';
            // Facebook share links have u= param with the real URL
            if (href.includes('facebook.com/sharer.php')) {
                try {
                    var url = new URL(href);
                    var u = url.searchParams.get('u');
                    if (u && u.includes('myoffers.co.uk') && u.match(/\\/(Win|Try|Taste|Review|Product)/)) {
                        comps.push(u);
                    }
                } catch(e) {}
            }
        });
        return [...new Set(comps)];
    }""")
    log(f"  Extracted {len(urls)} comp URLs from {cat}")
    return urls

def login(page):
    log("Loading login...")
    page.goto(f"{BASE}/login")
    page.wait_for_load_state("networkidle")
    time.sleep(3)

    try:
        page.click("button:has-text('YES')", timeout=2000, no_wait_after=True)
        time.sleep(1)
    except:
        pass

    time.sleep(2)
    log("Injecting email...")
    page.evaluate("""
        var em = document.querySelector('input#username') || document.querySelector('input[type="email"]');
        if (em) {
            em.value = 'alanlee1296@gmail.com';
            em.dispatchEvent(new Event('input', {bubbles: true}));
            em.dispatchEvent(new Event('blur', {bubbles: true}));
        }
    """)
    time.sleep(3)

    try:
        page.click("#nextBtn", timeout=5000, no_wait_after=True)
        log("Clicked NEXT")
    except Exception as e:
        log(f"NEXT: {e}")

    time.sleep(3)
    log("Injecting password...")
    page.evaluate("""
        var pw = document.querySelector('input#password');
        if (pw) {
            pw.value = 'Sund4nce#';
            pw.dispatchEvent(new Event('input', {bubbles: true}));
            pw.dispatchEvent(new Event('change', {bubbles: true}));
        }
    """)
    time.sleep(1)
    page.keyboard.press("Enter")
    time.sleep(5)
    log(f"URL: {page.url}")

def enter_comp(page, comp_url):
    """Navigate to comp page and click SUBMIT"""
    try:
        page.goto(comp_url, timeout=15000)
        page.wait_for_load_state("domcontentloaded")
        time.sleep(2)

        # Scroll to reveal submit button
        page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
        time.sleep(2)

        # Try all button variants
        for selector in [
            "button:has-text('SUBMIT')",
            "button:has-text('CONTINUE')",
            "button:has-text('BECOME A PRODUCT TESTER')",
            "a:has-text('SUBMIT')",
        ]:
            try:
                page.click(selector, timeout=2000, no_wait_after=True)
                time.sleep(2)
                return True
            except:
                pass

        return False
    except Exception as e:
        return False

def main():
    entries = 0
    skipped = 0

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()

        # Login
        login(page)

        # Save cookies for next time
        cookies = context.cookies()
        with open("myoffers_session.json", "w") as f:
            json.dump(cookies, f)
        log("Session saved")

        # Scrape and enter all categories
        for cat in CATS:
            cat_url = f"{BASE}/{cat}-competitions"
            log(f"\n=== {cat} ===")
            page.goto(cat_url, timeout=30000)
            page.wait_for_load_state("networkidle")
            time.sleep(2)

            comp_urls = extract_comp_urls(page, cat)
            log(f"Entering {len(comp_urls)} comps...")

            for url in comp_urls:
                success = enter_comp(page, url)
                if success:
                    entries += 1
                    short = url.split('/')[-1][:50]
                    log(f"  [{entries}] ENTERED: {short}")
                else:
                    skipped += 1
                time.sleep(1)

            log(f"{cat} done: {entries} entries, {skipped} skipped")

        log(f"\n=== COMPLETE: {entries} entries made ===")
        browser.close()

if __name__ == "__main__":
    main()