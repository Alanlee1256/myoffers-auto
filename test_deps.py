import sys
print("Python:", sys.version)
try:
    from playwright.sync_api import sync_playwright
    print("playwright: OK")
except ImportError as e:
    print("playwright MISSING:", e)

try:
    import requests
    print("requests:", requests.__version__)
except ImportError as e:
    print("requests MISSING:", e)