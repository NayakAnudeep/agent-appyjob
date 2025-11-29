"""Simple test script to test auth + jobright workflow step by step."""
import time
from playwright.sync_api import sync_playwright

from src.platforms.auth_login import JobrightAuth
from src.platforms.jobright import JobrightPlatform
from src.config import UserProfile
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


def test_workflow():
    """Test the complete workflow: auth -> navigation -> jobs."""
    logger.info("Starting workflow test...")

    # Start browser
    print("Starting browser...")
    pw = sync_playwright().start()
    browser = pw.chromium.launch(headless=False)
    page = browser.new_page()

    # Step 1: Login using auth_login.py
    print("\n=== STEP 1: LOGIN ===")
    auth = JobrightAuth(page)
    login_result = auth.login()
    print(f"Login result: {login_result}")

    if not login_result:
        print("Login failed. Stopping.")
        browser.close()
        pw.stop()
        return

    # Wait to see what happens after login
    print("\nWaiting 5 seconds after login to see the page...")
    time.sleep(5)
    print(f"Current URL after login: {page.url}")

    # Step 2: Load user profile and initialize JobrightPlatform
    print("\n=== STEP 2: INITIALIZE JOBRIGHT PLATFORM ===")
    user_profile = UserProfile.load_from_file("data/user_profile.json")
    platform = JobrightPlatform(page, user_profile)
    platform.is_logged_in = True  # We already logged in

    # Step 3: Close any modal popup
    print("\n=== STEP 3: CLOSE MODAL IF PRESENT ===")
    modal_closed = platform.close_modal_if_present()
    print(f"Modal closed: {modal_closed}")

    # Step 4: Click first APPLY NOW button
    print("\n=== STEP 4: CLICK FIRST APPLY NOW BUTTON ===")
    apply_clicked = platform.click_first_apply_now_button()
    print(f"Apply button clicked: {apply_clicked}")

    # Step 5: Click "Apply without Customizing" in resume modal
    print("\n=== STEP 5: CLICK APPLY WITHOUT CUSTOMIZING ===")
    skip_customization = platform.click_apply_without_customizing()
    print(f"Skip customization clicked: {skip_customization}")

    # Keep browser open for 30 seconds to inspect
    print("\nBrowser will stay open for 30 seconds...")
    time.sleep(30)

    # Cleanup
    browser.close()
    pw.stop()
    print("Done")


if __name__ == "__main__":
    test_workflow()
