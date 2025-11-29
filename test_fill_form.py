"""Test script for fill_form.py - tests the complete form filling workflow."""
import time
from playwright.sync_api import sync_playwright

from src.platforms.fill_form import FormFiller
from src.platforms.apply_decision import ApplyDecisionMaker
from src.config import UserProfile
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


def test_fill_form():
    """Test the complete form fill workflow with Suno job."""
    logger.info("Starting form fill test...")

    # Start browser
    print("Starting browser...")
    pw = sync_playwright().start()
    browser = pw.chromium.launch(headless=False)
    page = browser.new_page()

    # Newfront job URL - direct application page
    url = 'https://jobs.ashbyhq.com/newfront/6e7a8110-b040-4a99-bc11-25a88727c31f/application?utm_source=jobright'
    company_name = 'Newfront'

    print(f"\n=== STEP 1: NAVIGATE TO JOB ===")
    print(f"Opening: {url}")
    page.goto(url, wait_until='domcontentloaded')
    print(f"Current URL: {page.url}")

    print("\nWaiting 2 seconds for page to load...")
    time.sleep(2)

    # Load user profile
    print("\n=== STEP 2: LOAD USER PROFILE ===")
    user_profile = UserProfile.load_from_file("data/user_profile.json")
    print(f"Loaded profile for: {user_profile.first_name} {user_profile.last_name}")

    # Skip apply_decision since we're already on the application form
    print("\n=== STEP 3: FILL AND SUBMIT FORM ===")
    form_filler = FormFiller(page, user_profile)
    result = form_filler.fill_and_submit()

    print(f"\n{'='*50}")
    print(f"FORM FILL RESULTS:")
    print(f"{'='*50}")
    print(f"Resume uploaded: {result['resume_uploaded']}")
    print(f"DOM filled: {result['dom_filled']} fields")
    print(f"AI filled: {result['ai_filled']} fields")
    print(f"Total filled: {result['total_filled']} fields")
    print(f"Submitted: {result['submitted']}")
    print(f"{'='*50}")

    # Keep browser open to inspect
    print("\nBrowser will stay open for 60 seconds to inspect...")
    time.sleep(60)

    # Cleanup
    browser.close()
    pw.stop()
    print("Done")


if __name__ == "__main__":
    test_fill_form()
