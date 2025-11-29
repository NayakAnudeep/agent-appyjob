"""Test script for apply_decision.py - opens a URL and tests decision making."""
import time
import json
from playwright.sync_api import sync_playwright

from src.platforms.apply_decision import ApplyDecisionMaker
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


def test_apply_decision(url: str, company_name: str):
    """Test the apply decision maker with a specific URL."""
    logger.info("Starting apply decision test...")

    # Start browser
    print("Starting browser...")
    pw = sync_playwright().start()
    browser = pw.chromium.launch(headless=False)
    page = browser.new_page()

    # Navigate to URL
    print(f"\n=== STEP 1: NAVIGATE TO URL ===")
    print(f"Opening: {url}")
    page.goto(url, wait_until="domcontentloaded")
    print(f"Current URL: {page.url}")

    # Wait for page to load
    print("\nWaiting 3 seconds for page to fully load...")
    time.sleep(3)

    # Create decision maker and analyze
    print(f"\n=== STEP 2: ANALYZE PAGE FOR {company_name} ===")
    decision_maker = ApplyDecisionMaker(page)
    decision = decision_maker.should_apply(company_name)

    # Print results
    print(f"\n{'='*50}")
    print(f"DECISION FOR {company_name}:")
    print(f"{'='*50}")
    print(f"Apply: {decision['apply']}")
    print(f"Reason: {decision['reason']}")
    print(f"{'='*50}")

    # Show cached decisions
    print(f"\n=== CACHED DECISIONS ===")
    with open("data/apply_decisions.json", "r") as f:
        cached = json.load(f)
    print(json.dumps(cached, indent=2))

    # Test cache - should return same result without calling AI again
    print(f"\n=== STEP 3: TEST CACHE ===")
    print(f"Calling should_apply again for {company_name}...")
    decision2 = decision_maker.should_apply(company_name)
    print(f"Second call result (should be from cache): {decision2}")

    # Keep browser open for inspection
    print("\nBrowser will stay open for 30 seconds for inspection...")
    time.sleep(30)

    # Cleanup
    browser.close()
    pw.stop()
    print("Done")


if __name__ == "__main__":
    # You can modify these values or pass them as arguments
    test_url = input("Enter the job application URL to test: ").strip()
    test_company = input("Enter the company name: ").strip()

    if test_url and test_company:
        test_apply_decision(test_url, test_company)
    else:
        print("URL and company name are required!")
