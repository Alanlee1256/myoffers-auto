
import time, json
from playwright.sync_api import sync_playwright

EMAIL = "alanlee1296@gmail.com"
PASSWORD = "Sund4nce#"
BASE = "https://www.myoffers.co.uk"

def log(msg):
    print(f"[{time.strftime('%H:%M:%S')}] {msg}", flush=True)

# Capture all network requests
captured_requests = []
captured_responses = []

with sync_playwright() as p:
    log("Launching browser with network logging...")
    browser = p.chromium.launch(headless=True)
    context = browser.new_context(viewport={"width": 1280, "height": 720})
    page = context.new_page()

    # Capture requests
    def on_request(req):
        if any(x in req.url for x in ["/api/", "/entry/", "/submit/", "/comp/", "/ajax"]):
            captured_requests.append({"url": req.url, "method": req.method})

    def on_response(resp):
        if any(x in resp.url for x in ["/api/", "/entry/", "/submit/", "/comp/", "/ajax"]):
            captured_responses.append({"url": resp.url, "status": resp.status})

    page.on("request", on_request)
    page.on("response", on_response)

    # Login
    log("Logging in...")
    page.goto(f"{BASE}/login")
    page.wait_for_load_state("networkidle")
    time.sleep(2)

    try:
        page.click("button:has-text('YES')", timeout=2000)
        time.sleep(0.5)
    except:
        pass

    page.fill("#email", EMAIL)
    time.sleep(0.3)
    page.click("#nextBtn")
    time.sleep(1)

    page.evaluate("var pw = document.querySelector('input#password'); if(pw){pw.value='Sund4nce#'; pw.dispatchEvent(new Event('input',{bubbles:true}));}")
    time.sleep(0.3)
    page.press("input#password", "Enter")
    time.sleep(4)

    log(f"Logged in: {'login' not in page.url}")

    # Go to a comp entry page and capture all API calls
    log("Navigating to a competition entry page to capture API calls...")
    page.goto(f"{BASE}/win-a-ninja-max-foodi-30l-air-fryer-8l-2-in-1-17519/")
    page.wait_for_load_state("networkidle")
    time.sleep(3)

    # Try clicking entry
    try:
        page.click("button:has-text('BECOME A PRODUCT TESTER')", timeout=3000)
        time.sleep(3)
        log(f"After entry click URL: {page.url}")
    except Exception as e:
        log(f"Entry click failed: {e}")

    log("Captured API requests:")
    for r in captured_requests[:20]:
        log(f"  {r['method']} {r['url'][:80]}")

    log("Captured API responses:")
    for r in captured_responses[:20]:
        log(f"  {r['status']} {r['url'][:80]}")

    browser.close()

    # Save captured data
    with open("C:/Users/alanl/competition-runner/api_capture.json", "w") as f:
        json.dump({"requests": captured_requests, "responses": captured_responses}, f, indent=2)
    log("Saved api_capture.json")
