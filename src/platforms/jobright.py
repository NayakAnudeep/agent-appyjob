"""Jobright platform navigation workflow - microservice style."""
import time
from typing import List, Dict, Optional
from playwright.sync_api import Page

from src.config import UserProfile
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class JobrightPlatform:
    """Microservice-style navigation for Jobright after login."""

    def __init__(self, page: Page, user_profile: UserProfile):
        self.page = page
        self.profile = user_profile
        self.is_logged_in = False

    def close_modal_if_present(self) -> bool:
        """Close any popup modal that appears after login."""
        logger.info("Waiting for modal to appear...")
        try:
            # Wait for the modal content to appear
            modal = self.page.locator('.ant-modal-content')
            modal.wait_for(state="visible", timeout=5000)
            logger.info("Modal detected!")

            # Click the close button
            logger.info("Clicking close button...")
            close_button = self.page.locator('button.ant-modal-close')
            close_button.click()
            logger.info("Modal closed successfully")
            time.sleep(1)
            return True
        except Exception as e:
            logger.info(f"No modal to close or already closed: {e}")
            return False

    def click_first_apply_now_button(self) -> bool:
        """Click the first APPLY NOW button on the page."""
        logger.info("Looking for APPLY NOW buttons...")
        try:
            # Wait for APPLY NOW buttons to appear and click the first one
            apply_button = self.page.get_by_role("button", name="APPLY NOW").first
            apply_button.wait_for(state="visible", timeout=5000)
            logger.info("First APPLY NOW button found, clicking...")
            apply_button.click()
            logger.info("APPLY NOW button clicked successfully")
            time.sleep(2)
            return True
        except Exception as e:
            logger.error(f"Failed to click APPLY NOW button: {e}")
            return False

    def click_apply_without_customizing(self) -> bool:
        """Click 'Apply without Customizing' button in the resume modal."""
        logger.info("Waiting for resume customization modal...")
        try:
            # Wait for the modal to appear
            modal = self.page.locator('.ant-modal-content')
            modal.wait_for(state="visible", timeout=5000)
            logger.info("Resume customization modal detected")

            # Click "Apply without Customizing" button
            logger.info("Clicking 'Apply without Customizing' button...")
            apply_without_customizing = self.page.get_by_text("Apply without Customizing")
            apply_without_customizing.click()
            logger.info("'Apply without Customizing' clicked successfully")
            time.sleep(2)
            return True
        except Exception as e:
            logger.error(f"Failed to click 'Apply without Customizing': {e}")
            return False
