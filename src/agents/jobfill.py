"""Coordinator for filling application forms using DOM and vision agents."""
from typing import Dict, Any
import time

from src.config import settings
from src.utils.logger import setup_logger
from .dom_agent import DOMFormFiller
from .vision_agent import VisionFormFiller

logger = setup_logger(__name__)


class JobFiller:
    """Encapsulates form filling strategy: vision-first on Jobright, DOM fallback elsewhere."""

    def __init__(self, dom_agent: DOMFormFiller, vision_agent: VisionFormFiller, page):
        self.dom_agent = dom_agent
        self.vision_agent = vision_agent
        self.page = page

    def fill_and_submit(self) -> Dict[str, Any]:
        """Fill the form using vision on Jobright and DOM otherwise; attempt submission."""
        current_url = self.page.url.lower()
        on_jobright = "jobright.ai" in current_url

        if settings.vision_only or on_jobright:
            logger.info("Using vision-only filling on Jobright page...")
            instructions = self.vision_agent.fill_form_vision_only()
            filled = self.vision_agent.execute_vision_instructions(instructions)
            logger.info(f"Vision-only filled {filled} fields")

            submit_selector = instructions.get("submit_selector")
            if submit_selector:
                try:
                    self.page.click(submit_selector, timeout=5000)
                    logger.info("Clicked submit via vision selector")
                except Exception as exc:
                    logger.warning(f"Vision submit click failed: {exc}")

            if "jobright.ai" in self.page.url.lower():
                logger.info("Still on Jobright after vision-only attempt; skipping DOM filler on this page.")
                return {"filled": filled, "submitted": False}

        logger.info("Attempting DOM-based form filling...")
        dom_results = self.dom_agent.fill_form()
        if dom_results.get("should_skip"):
            skip_reason = dom_results.get("skip_reason", "Unknown reason")
            logger.warning(f"Skipping application: {skip_reason}")
            return {"skip": True, "reason": skip_reason}

        unfilled = dom_results.get("unfilled_fields", [])
        if unfilled:
            logger.info("Using vision agent for unfilled fields...")
            vision_instructions = self.vision_agent.get_filling_instructions(unfilled)
            vision_filled = self.vision_agent.execute_vision_instructions(vision_instructions)
            logger.info(f"Vision agent filled {vision_filled} additional fields")

        logger.info("Attempting to submit application via DOM agent...")
        submitted = self.dom_agent.click_submit_button()
        if submitted:
            logger.info("Application submitted successfully!")
            time.sleep(3)
        else:
            logger.error("Failed to submit application")

        return {"filled": dom_results.get("filled_count", 0), "submitted": submitted}
