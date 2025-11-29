"""Apply decision maker - determines if a job is worth applying to."""
import json
import base64
from pathlib import Path
from typing import Dict, Optional
from playwright.sync_api import Page

from anthropic import Anthropic
from src.config import settings
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class ApplyDecisionMaker:
    """AI-powered decision maker to determine if jobs are worth applying to."""

    DECISIONS_FILE = "data/apply_decisions.json"

    def __init__(self, page: Page):
        self.page = page
        self.client = Anthropic(api_key=settings.anthropic_api_key)
        self.decisions = self._load_decisions()

    def _load_decisions(self) -> Dict[str, Dict]:
        """Load cached decisions from JSON file."""
        decisions_path = Path(self.DECISIONS_FILE)
        if decisions_path.exists():
            with open(decisions_path, "r") as f:
                return json.load(f)
        return {}

    def _save_decisions(self):
        """Save decisions to JSON file."""
        decisions_path = Path(self.DECISIONS_FILE)
        decisions_path.parent.mkdir(parents=True, exist_ok=True)
        with open(decisions_path, "w") as f:
            json.dump(self.decisions, f, indent=2)

    def _click_apply_button_if_ashby(self) -> bool:
        """
        Special handling for Ashby jobs: click Apply button if on job description page.
        Returns True if we clicked and should continue, False if no button found.
        """
        current_url = self.page.url.lower()
        if "jobs.ashbyhq.com" not in current_url:
            return True  # Not Ashby, continue normally

        logger.info("Detected Ashby job, checking for Apply button...")
        try:
            # Look for Apply button on job description page
            apply_button = self.page.get_by_role("button", name="Apply", exact=False)
            if apply_button.is_visible(timeout=2000):
                logger.info("Found Apply button on Ashby job page, clicking...")
                apply_button.click()
                logger.info("Clicked Apply button, waiting for form to load...")
                import time
                time.sleep(5)  # Wait longer for form to fully load
                logger.info(f"Form loaded, current URL: {self.page.url}")
                return True
            else:
                logger.info("No Apply button found, assuming already on application page")
                return True
        except Exception as e:
            logger.info(f"No Apply button to click (might already be on form): {e}")
            return True

    def should_apply(self, company_name: str) -> Dict:
        """
        Determine if we should apply to this job.
        Returns dict with 'apply' (bool) and 'reason' (str).
        """
        # Check cache first
        if company_name in self.decisions:
            logger.info(f"Found cached decision for {company_name}")
            return self.decisions[company_name]

        # Special handling for Ashby: click Apply button first
        if not self._click_apply_button_if_ashby():
            return {
                "apply": False,
                "reason": "Could not find Apply button on Ashby job page"
            }

        # Take screenshot and analyze
        logger.info(f"Analyzing application page for {company_name}...")
        screenshot = self.page.screenshot()
        screenshot_b64 = base64.standard_b64encode(screenshot).decode("utf-8")

        # Ask Claude to analyze
        prompt = """Analyze this job application page and determine if we should apply.

We should ONLY apply if ALL of these conditions are met:
1. The application does NOT require authentication to an external site (like Workday, Greenhouse, etc.)
2. The application is a single-page form (not multi-step)
3. The form looks simple and straightforward to fill

Respond with a JSON object:
{
  "apply": true/false,
  "reason": "brief explanation of why"
}"""

        try:
            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=500,
                messages=[
                    {
                        "role": "user",
                        "content": [
                            {
                                "type": "image",
                                "source": {
                                    "type": "base64",
                                    "media_type": "image/png",
                                    "data": screenshot_b64,
                                },
                            },
                            {"type": "text", "text": prompt},
                        ],
                    }
                ],
            )

            # Parse response
            response_text = response.content[0].text
            logger.info(f"Claude response: {response_text}")

            # Extract JSON from response
            import re
            json_match = re.search(r'\{[^}]+\}', response_text, re.DOTALL)
            if json_match:
                decision = json.loads(json_match.group())
            else:
                # Fallback if no JSON found
                decision = {
                    "apply": False,
                    "reason": "Could not parse AI response"
                }

            # Cache the decision
            self.decisions[company_name] = decision
            self._save_decisions()
            logger.info(f"Decision for {company_name}: {decision}")

            return decision

        except Exception as e:
            logger.error(f"Error analyzing page: {e}")
            return {
                "apply": False,
                "reason": f"Error during analysis: {str(e)}"
            }
