import time, json
from playwright.sync_api import sync_playwright

EMAIL = "alanlee1296@gmail.com"
PASSWORD = "Sund4nce#"
BASE = "https://www.myoffers.co.uk"
CATS = [
    "lifestyle-competitions",
    "electronic-competitions",
    "car-competitions",
    "cash-competitions",
    "holiday-competitions",
    "household-competitions",
]

def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

def login(page):
    log("Loading login page...")
    page.goto(f"{BASE}/login")
    page.wait_for_load_state("networkidle")
    time.sleep(2)

    # Accept cookies
    try:
        page.click("button:has-text('YES')", timeout=2000, no_wait_after=True)
        time.sleep(1)
    except:
        pass

    # Wait for AngularJS to hydrate
    time.sleep(3)

    # Inject email — bypass AngularJS typing restrictions
    log("Injecting email...")
    page.evaluate("""
        var em = document.querySelector('input#username') || document.querySelector('input[type="email"]');
        if (em) {
            em.value = 'alanlee1296@gmail.com';
            em.dispatchEvent(new Event('input', {bubbles: true}));
            em.dispatchEvent(new Event('blur', {bubbles: true}));
            em.dispatchEvent(new Event('change', {bubbles: true}));
        }
    """)
    time.sleep(3)

    # Click NEXT button (AngularJS renders it after validation)
    try:
        page.click("#nextBtn", timeout=5000, no_wait_after=True)
        log("Clicked NEXT")
    except Exception as e:
        log(f"NEXT click failed: {e}")

    time.sleep(3)

    # Inject password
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

    # Submit
    page.keyboard.press("Enter")
    log("Submitted login form")
    time.sleep(5)

    # Verify
    url = page.url
    if "login" not in url:
        log(f"LOGIN SUCCESS — now at {url}")
        return True
    else:
        log(f"Still on login page: {url}")
        return False

def enter_category(page, cat):
    log(f"\n=== {cat} ===")
    page.goto(f"{BASE}/{cat}")
    page.wait_for_load_state("networkidle")
    time.sleep(3)

    # Get comp links — filter on text AND URL pattern
    comp_links = page.evaluate("""(cat) => {
        var links = [...document.querySelectorAll('a')];
        return links
            .filter(a => {
                var txt = (a.textContent || '').trim();
                var href = a.href || '';
                // Must be in category section, no query params
                return href.includes('/' + cat + '/') &&
                       !href.includes('?') &&
                       (txt.match(/^Win /i) ||
                        txt.match(/^Product Test/i) ||
                        txt.match(/^Review /i) ||
                        txt.match(/^Taste test/i) ||
                        txt.match(/^Try /i));
            })
            .map(a => a.href)
            .filter((v,i,self) => self.indexOf(v) === i); // dedupe
    }""", cat.replace("-competitions", ""))

    log(f"Found {len(comp_links)} comps")
    count = 0

    for url in comp_links[:20]:
        try:
            page.goto(url, timeout=15000)
            page.wait_for_load_state("domcontentloaded")
            time.sleep(2)

            # Scroll to bottom to reveal submit
            page.evaluate("window.scrollTo(0, document.body.scrollHeight)")
            time.sleep(2)

            # Try multiple button variants
            for selector in [
                "button:has-text('SUBMIT')",
                "button:has-text('CONTINUE')",
                "button:has-text('BECOME A PRODUCT TESTER')",
            ]:
                try:
                    page.click(selector, timeout=2000, no_wait_after=True)
                    count += 1
                    log(f"  [{count}] ENTERED: {url.split('/').pop()[:50]}")
                    time.sleep(2)
                    break
                except:
                    pass

            # If we're on testerskeepers.co.uk, go back to MyOffers
            if "testerskeepers" in page.url:
                log("  -> Success redirect to testerskeepers")
                page.goto(f"{BASE}/{cat}")
                time.sleep(2)

        except Exception as e:
            log(f"  Error: {str(e)[:60]}")

    return count

def main():
    total = 0

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context()
        page = context.new_page()

        # Try to load saved session
        try:
            with open("myoffers_session.json") as f:
                saved_cookies = json.load(f)
            context.add_cookies(saved_cookies)
            log("Loaded saved session cookies")
            page.goto(f"{BASE}/my-account")
            time.sleep(2)
            if "login" not in page.url:
                log("Session restored — already logged in")
            else:
                log("Session expired — re-logging in")
                login(page)
        except:
            login(page)

        # Save cookies after login
        cookies = context.cookies()
        with open("myoffers_session.json", "w") as f:
            json.dump(cookies, f)
        log("Cookies saved")

        # Enter each category
        for cat in CATS:
            total += enter_category(page, cat)
            log(f"Running total: {total} entries")

        log(f"\n=== COMPLETE: {total} entries ===")

        # Save final cookies
        cookies = context.cookies()
        with open("myoffers_session.json", "w") as f:
            json.dump(cookies, f)

        browser.close()

if __name__ == "__main__":
    main()