"""Jobright auth helper: open login, click sign-in, and fill email/password."""
from playwright.sync_api import Page

from src.utils.logger import setup_logger
from src.config import settings

logger = setup_logger(__name__)


class JobrightAuth:
    """Encapsulates minimal Jobright auth using DOM selectors."""

    LOGIN_URL = "https://jobright.ai/"

    def __init__(self, page: Page):
        self.page = page

    def login(self):
        logger.info("Opening Jobright login page...")
        self.page.goto(self.LOGIN_URL, wait_until="domcontentloaded")

        logger.info("Waiting for SIGN IN button...")
        # Click top header SIGN IN button by text
        self.page.get_by_text("SIGN IN", exact=True).first.click()

        logger.info("Waiting for login form...")
        # Wait for the email field to appear
        self.page.wait_for_selector("#basic_email", state="visible", timeout=10000)

        # Fill form
        logger.info("Filling email and password...")
        self.page.locator("#basic_email").fill(settings.jobright_email)
        self.page.locator("#basic_password").fill(settings.jobright_password)

        # Submit - use role-based selector for exact button
        logger.info("Clicking submit...")
        self.page.get_by_role("button", name="SIGN IN", exact=True).click()

        return True



