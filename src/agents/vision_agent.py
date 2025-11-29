"""Vision-based agent using Claude API for complex form understanding."""
import base64
from typing import Dict, List, Optional, Any
from anthropic import Anthropic
from playwright.sync_api import Page
import json
import time

from ..config import settings, UserProfile
from ..utils.logger import setup_logger

logger = setup_logger(__name__)


class VisionFormFiller:
    """Use Claude's vision capabilities to understand and fill forms."""

    def __init__(self, page: Page, user_profile: UserProfile):
        self.page = page
        self.profile = user_profile
        self.client = Anthropic(api_key=settings.anthropic_api_key)

    def _encode_screenshot(self, screenshot_bytes: bytes) -> str:
        """Encode screenshot to base64."""
        return base64.b64encode(screenshot_bytes).decode("utf-8")

    def _get_profile_context(self) -> str:
        """Get formatted user profile for Claude."""
        return f"""
User Profile Information:
- Name: {self.profile.first_name} {self.profile.last_name}
- Email: {self.profile.email}
- Phone: {self.profile.phone}
- Location: {self.profile.location}
- LinkedIn: {self.profile.linkedin_url or 'N/A'}
- GitHub: {self.profile.github_url or 'N/A'}
- Portfolio: {self.profile.portfolio_url or 'N/A'}
- Years of Experience: {self.profile.get_years_of_experience()}
- Work Authorization: {self.profile.work_authorization or 'N/A'}
- Requires Sponsorship: {'Yes' if self.profile.require_sponsorship else 'No'}
- Willing to Relocate: {'Yes' if self.profile.willing_to_relocate else 'No'}
- Minimum Salary: {self.profile.minimum_salary or 'N/A'}
- Desired Titles: {', '.join(self.profile.desired_job_titles)}
- Remote Preference: {self.profile.remote_preference or 'N/A'}

Recent Work Experience:
{self._format_work_experience()}

Education:
{self._format_education()}

Skills:
{', '.join([skill.name for skill in self.profile.skills])}
"""

    def _format_work_experience(self) -> str:
        """Format work experience for context."""
        if not self.profile.work_experience:
            return "No work experience provided"

        exp_text = []
        for exp in self.profile.work_experience[:3]:  # Last 3 jobs
            exp_text.append(
                f"- {exp.title} at {exp.company} ({exp.start_date} to {'Present' if exp.is_current else exp.end_date})"
            )
        return "\n".join(exp_text)

    def _format_education(self) -> str:
        """Format education for context."""
        if not self.profile.education:
            return "No education provided"

        edu_text = []
        for edu in self.profile.education:
            edu_text.append(
                f"- {edu.degree} in {edu.field_of_study} from {edu.institution}"
            )
        return "\n".join(edu_text)

    def analyze_form(self, screenshot: bytes) -> Dict[str, Any]:
        """
        Use Claude's vision to analyze a form and suggest how to fill it.
        Returns field mappings and instructions.
        """
        logger.info("Analyzing form with Claude vision...")

        screenshot_b64 = self._encode_screenshot(screenshot)
        profile_context = self._get_profile_context()

        prompt = f"""You are helping to fill out a job application form. Analyze this screenshot and provide instructions.

{profile_context}

Please analyze the form in the image and provide:
1. A list of all visible form fields
2. For each field, suggest what value should be filled based on the user profile
3. Any fields that cannot be filled from the profile (mark as "MANUAL_REQUIRED")
4. The location and text of the submit/continue button

Return your response as a JSON object with this structure:
{{
    "fields": [
        {{
            "field_label": "First Name",
            "field_type": "text",
            "suggested_value": "John",
            "selector_hint": "description of where the field is located",
            "confidence": "high/medium/low"
        }}
    ],
    "submit_button": {{
        "text": "Submit Application",
        "location": "bottom right"
    }},
    "manual_fields": ["List of fields that need manual input"],
    "notes": "Any additional observations or warnings"
}}
"""

        try:
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=4096,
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
                            {
                                "type": "text",
                                "text": prompt,
                            },
                        ],
                    }
                ],
            )

            # Extract JSON from response
            response_text = response.content[0].text

            # Try to parse JSON from response
            # Sometimes Claude wraps JSON in markdown code blocks
            if "```json" in response_text:
                json_start = response_text.find("```json") + 7
                json_end = response_text.find("```", json_start)
                response_text = response_text[json_start:json_end].strip()
            elif "```" in response_text:
                json_start = response_text.find("```") + 3
                json_end = response_text.find("```", json_start)
                response_text = response_text[json_start:json_end].strip()

            analysis = json.loads(response_text)
            logger.info(f"Form analysis complete. Found {len(analysis.get('fields', []))} fields")

            return analysis

        except Exception as e:
            logger.error(f"Error analyzing form with vision: {e}")
            return {
                "fields": [],
                "submit_button": None,
                "manual_fields": [],
                "notes": f"Error: {str(e)}"
            }

    def get_filling_instructions(self, unfilled_fields: List[Dict]) -> Dict[str, Any]:
        """
        For fields that DOM agent couldn't fill, use vision to provide guidance.
        """
        logger.info(f"Getting vision guidance for {len(unfilled_fields)} unfilled fields...")

        # Take a fresh screenshot
        screenshot = self.page.screenshot()
        screenshot_b64 = self._encode_screenshot(screenshot)
        profile_context = self._get_profile_context()

        unfilled_summary = "\n".join([
            f"- {field.get('field', 'unknown')}: {field.get('reason', 'unknown reason')}"
            for field in unfilled_fields
        ])

        prompt = f"""The DOM-based form filler could not fill these fields:

{unfilled_summary}

User Profile:
{profile_context}

Please analyze the screenshot and provide:
1. Identify these unfilled fields in the image
2. Suggest CSS selectors or XPath to locate them
3. Suggest the correct value to fill from the user profile
4. Explain why the field might have been missed (hidden, dynamic, etc.)

Return as JSON:
{{
    "field_instructions": [
        {{
            "field_name": "field name",
            "selector": "CSS selector or XPath",
            "value": "suggested value",
            "filling_method": "click/type/select/upload",
            "notes": "any special instructions"
        }}
    ]
}}
"""

        try:
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=4096,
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
                            {
                                "type": "text",
                                "text": prompt,
                            },
                        ],
                    }
                ],
            )

            response_text = response.content[0].text

            # Parse JSON
            if "```json" in response_text:
                json_start = response_text.find("```json") + 7
                json_end = response_text.find("```", json_start)
                response_text = response_text[json_start:json_end].strip()
            elif "```" in response_text:
                json_start = response_text.find("```") + 3
                json_end = response_text.find("```", json_start)
                response_text = response_text[json_start:json_end].strip()

            instructions = json.loads(response_text)
            logger.info(f"Received instructions for {len(instructions.get('field_instructions', []))} fields")

            return instructions

        except Exception as e:
            logger.error(f"Error getting filling instructions: {e}")
            return {"field_instructions": []}

    def execute_vision_instructions(self, instructions: Dict[str, Any]) -> int:
        """
        Execute the filling instructions provided by vision analysis.
        Returns count of successfully filled fields.
        """
        filled_count = 0
        field_instructions = instructions.get("field_instructions", [])

        logger.info(f"Executing vision-based filling for {len(field_instructions)} fields...")

        for instruction in field_instructions:
            try:
                selector = instruction.get("selector")
                value = instruction.get("value")
                method = instruction.get("filling_method", "type")

                if not selector or value is None:
                    continue

                # Try to find the element
                element = None
                try:
                    element = self.page.wait_for_selector(selector, timeout=5000)
                except:
                    # Try XPath if CSS fails
                    if selector.startswith("//"):
                        element = self.page.wait_for_selector(f"xpath={selector}", timeout=5000)

                if not element:
                    logger.warning(f"Could not find element with selector: {selector}")
                    continue

                # Execute the filling method
                if method == "type":
                    element.fill(str(value))
                    filled_count += 1
                    logger.info(f"Filled field with value: {value}")

                elif method == "click":
                    element.click()
                    filled_count += 1
                    logger.info(f"Clicked element: {selector}")

                elif method == "select":
                    element.select_option(value=str(value))
                    filled_count += 1
                    logger.info(f"Selected option: {value}")

                elif method == "upload":
                    element.set_input_files(value)
                    filled_count += 1
                    logger.info(f"Uploaded file: {value}")

                time.sleep(0.5)  # Human-like delay

            except Exception as e:
                logger.error(f"Error executing instruction: {e}")

        logger.info(f"Vision-based filling complete. Filled {filled_count} fields")
        return filled_count

    def fill_form_vision_only(self) -> Dict[str, Any]:
        """
        Vision-only mode: ask Claude to analyze the current page screenshot and
        return concrete selectors and values to fill without DOM heuristics.
        """
        logger.info("Running vision-only form fill...")
        screenshot = self.page.screenshot()
        screenshot_b64 = self._encode_screenshot(screenshot)
        profile_context = self._get_profile_context()

        prompt = f"""You are filling a job application form using only this screenshot.

{profile_context}

Identify all fillable fields and the submit/continue button. Provide explicit CSS selectors or XPaths that Playwright can use directly, plus the value and method for each field.

Return JSON:
{{
  "field_instructions": [
    {{
      "field_name": "Full Name",
      "selector": "css selector or xpath",
      "value": "string value to type/select/upload",
      "filling_method": "type|select|click|upload",
      "notes": "optional"
    }}
  ],
  "submit_selector": "css selector or xpath for the submit/continue button if visible"
}}
Only include fields you are confident about; mark uploads with method \"upload\" and use the resume path if applicable."""

        try:
            response = self.client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=4096,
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
                            {
                                "type": "text",
                                "text": prompt,
                            },
                        ],
                    }
                ],
            )

            response_text = response.content[0].text
            if "```json" in response_text:
                start = response_text.find("```json") + 7
                end = response_text.find("```", start)
                response_text = response_text[start:end].strip()
            elif "```" in response_text:
                start = response_text.find("```") + 3
                end = response_text.find("```", start)
                response_text = response_text[start:end].strip()

            instructions = json.loads(response_text)
            logger.info(
                f"Vision-only analysis returned {len(instructions.get('field_instructions', []))} instructions"
            )
            return instructions
        except Exception as e:
            logger.error(f"Vision-only analysis failed: {e}")
            return {"field_instructions": [], "submit_selector": None}
