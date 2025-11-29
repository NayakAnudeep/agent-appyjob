"""Browser automation utilities using Playwright."""
from playwright.sync_api import sync_playwright, Browser, Page, BrowserContext
from typing import Optional
import time
from ..config import settings
from .logger import setup_logger

logger = setup_logger(__name__)


class BrowserManager:
    """Manages browser instance and pages for automation."""

    def __init__(self, headless: bool = False):
        self.headless = headless
        self.playwright = None
        self.browser: Optional[Browser] = None
        self.context: Optional[BrowserContext] = None
        self.page: Optional[Page] = None

    def __enter__(self):
        """Context manager entry."""
        self.start()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        self.stop()

    def start(self):
        """Start the browser."""
        logger.info("Starting browser (chromium)...")
        self.playwright = sync_playwright().start()

        # Launch browser with common settings
        launch_args = [
            "--disable-blink-features=AutomationControlled",
            "--disable-dev-shm-usage",
            "--no-sandbox",
            "--disable-crash-reporter",  # avoid writing crashpad outside workspace
        ]
        self.browser = self.playwright.chromium.launch(
            headless=self.headless,
            args=launch_args,
            env={"CHROME_CRASHPAD_PIPE_NAME": ""},
        )
        logger.info("Browser launch call complete")

        # Create context with realistic viewport and user agent
        self.context = self.browser.new_context(
            viewport={"width": 1920, "height": 1080},
            user_agent="Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
        )
        logger.info("Context created")

        # Create page
        self.page = self.context.new_page()
        logger.info("Page created; browser started successfully")

    def stop(self):
        """Stop the browser and cleanup."""
        logger.info("Stopping browser...")
        if self.page:
            self.page.close()
        if self.context:
            self.context.close()
        if self.browser:
            self.browser.close()
        if self.playwright:
            self.playwright.stop()
        logger.info("Browser stopped")

    def navigate(self, url: str, wait_until: str = "domcontentloaded"):
        """Navigate to a URL."""
        logger.info(f"Navigating to {url}")
        self.page.goto(url, wait_until=wait_until)
        time.sleep(2)  # Additional wait for dynamic content

    def take_screenshot(self, path: str = None) -> bytes:
        """Take a screenshot of the current page."""
        if path is None:
            path = f"logs/screenshot_{int(time.time())}.png"

        logger.info(f"Taking screenshot: {path}")
        screenshot = self.page.screenshot(path=path, full_page=True)
        return screenshot

    def get_page_html(self) -> str:
        """Get the current page HTML."""
        return self.page.content()

    def wait_for_selector(self, selector: str, timeout: int = 30000):
        """Wait for a selector to appear."""
        try:
            self.page.wait_for_selector(selector, timeout=timeout)
            return True
        except Exception as e:
            logger.error(f"Timeout waiting for selector {selector}: {e}")
            return False
