"""Minimal Playwright smoke test to isolate browser launch issues."""
import sys
import traceback
from playwright.sync_api import sync_playwright


def main():
    print("Starting Playwright smoke test (chromium)...")
    try:
        with sync_playwright() as p:
            exe_path = p.chromium.executable_path
            print(f"Chromium executable: {exe_path}")
            browser = p.chromium.launch(headless=True)
            page = browser.new_page()
            page.goto("https://example.com", wait_until="domcontentloaded")
            print(f"Page title: {page.title()}")
            browser.close()
            print("Smoke test completed successfully.")
            return 0
    except Exception as exc:
        print("Smoke test FAILED.")
        print(f"{type(exc).__name__}: {exc}")
        traceback.print_exc()
        return 1


if __name__ == "__main__":
    sys.exit(main())
