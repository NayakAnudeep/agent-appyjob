"""Smart form filler - uploads resume first, then DOM fills, then AI fills remaining fields."""
import time
import base64
from typing import Dict, List, Optional
from playwright.sync_api import Page
from pathlib import Path

from anthropic import Anthropic
from src.config import UserProfile, settings
from src.utils.logger import setup_logger

logger = setup_logger(__name__)


class FormFiller:
    """Smart form filling: resume upload → DOM fill → AI fill → submit."""

    def __init__(self, page: Page, user_profile: UserProfile):
        self.page = page
        self.profile = user_profile
        self.client = Anthropic(api_key=settings.anthropic_api_key)

    def upload_resume_if_present(self) -> bool:
        """
        Step 1: Upload resume first - many forms auto-parse and fill fields.
        Returns True if resume was uploaded, False otherwise.
        """
        logger.info("Looking for resume upload field...")
        logger.info(f"Current URL: {self.page.url}")

        # Wait a bit for the form to fully load
        logger.info("Waiting 2 seconds for form to fully load...")
        time.sleep(2)

        try:
            # Log all input elements on the page
            all_inputs = self.page.locator('input')
            all_count = all_inputs.count()
            logger.info(f"Found {all_count} total input elements on page")

            # Check resume path first
            resume_path = Path(self.profile.resume_path)
            if not resume_path.exists():
                logger.error(f"Resume not found at {resume_path}")
                return False

            # Try multiple strategies to find file upload

            # Strategy 1: Standard file input
            file_inputs = self.page.locator('input[type="file"]')
            count = file_inputs.count()
            logger.info(f"Strategy 1 - Found {count} standard file input fields")

            if count > 0:
                logger.info(f"Uploading resume from {resume_path}")
                file_inputs.first.set_input_files(str(resume_path.absolute()))
                logger.info("Resume uploaded successfully via standard input")
                time.sleep(3)
                return True

            # Strategy 2: Look for "Attach" button
            logger.info("Strategy 2 - Looking for 'Attach' button...")
            attach_button = self.page.locator('button[data-source="attach"]')
            if attach_button.count() > 0:
                logger.info("Found 'Attach' button, clicking...")
                attach_button.click()
                time.sleep(1)
                # Now look for the file input that appeared
                file_inputs = self.page.locator('input[type="file"]')
                if file_inputs.count() > 0:
                    logger.info(f"Uploading resume from {resume_path}")
                    file_inputs.first.set_input_files(str(resume_path.absolute()))
                    logger.info("Resume uploaded successfully via Attach button")
                    time.sleep(3)
                    return True

            # Strategy 3: Look for "Upload File" button
            logger.info("Strategy 3 - Looking for 'Upload File' button...")
            upload_button = self.page.get_by_role("button", name="Upload File", exact=False)
            if upload_button.count() > 0:
                logger.info("Found 'Upload File' button, clicking...")
                upload_button.first.click()
                time.sleep(1)
                # Now look for the file input that appeared
                file_inputs = self.page.locator('input[type="file"]')
                if file_inputs.count() > 0:
                    logger.info(f"Uploading resume from {resume_path}")
                    file_inputs.first.set_input_files(str(resume_path.absolute()))
                    logger.info("Resume uploaded successfully via Upload File button")
                    time.sleep(3)
                    return True

            logger.warning("No file upload method found with any strategy")
            return False

        except Exception as e:
            logger.error(f"Error uploading resume: {e}")
            return False

    def fill_with_dom(self) -> Dict:
        """
        Step 2: Fill form fields using traditional DOM approach.
        Returns dict with filled fields and unfilled fields.
        """
        logger.info("Starting DOM-based form filling...")
        filled_fields = []
        unfilled_fields = []

        # Common field patterns and their values
        full_name = f"{self.profile.first_name} {self.profile.last_name}"
        field_mappings = {
            # Name fields
            'name': full_name,
            'full_name': full_name,
            'fullname': full_name,
            'first_name': self.profile.first_name,
            'firstname': self.profile.first_name,
            'last_name': self.profile.last_name,
            'lastname': self.profile.last_name,

            # Contact fields
            'email': self.profile.email,
            'phone': self.profile.phone,
            'telephone': self.profile.phone,
            'mobile': self.profile.phone,

            # Location fields
            'location': self.profile.location,
            'city': self.profile.location,
            'address': self.profile.location,

            # LinkedIn
            'linkedin': self.profile.linkedin_url,
            'linkedin_url': self.profile.linkedin_url,

            # Website/Portfolio
            'website': self.profile.portfolio_url,
            'portfolio': self.profile.portfolio_url,
            'github': self.profile.github_url,
            'github_url': self.profile.github_url,
        }

        # Try to fill all visible input fields
        try:
            inputs = self.page.locator('input[type="text"], input[type="email"], input[type="tel"], input:not([type])')
            input_count = inputs.count()
            logger.info(f"Found {input_count} text input fields")

            for i in range(input_count):
                try:
                    input_field = inputs.nth(i)

                    # Skip if not visible
                    if not input_field.is_visible():
                        continue

                    # Get field attributes
                    field_name = input_field.get_attribute('name') or ''
                    field_id = input_field.get_attribute('id') or ''
                    field_placeholder = input_field.get_attribute('placeholder') or ''

                    # Check if already filled
                    current_value = input_field.input_value()
                    if current_value:
                        logger.info(f"Field '{field_name or field_id}' already filled with: {current_value[:50]}")
                        filled_fields.append({
                            'name': field_name or field_id,
                            'value': current_value,
                            'method': 'pre-filled'
                        })
                        continue

                    # Try to match field and fill
                    field_key = (field_name or field_id or field_placeholder).lower()
                    filled = False

                    for key, value in field_mappings.items():
                        if key in field_key and value:
                            logger.info(f"Filling '{field_name or field_id}' with {key}: {value}")
                            input_field.fill(value)
                            filled_fields.append({
                                'name': field_name or field_id,
                                'value': value,
                                'method': 'dom'
                            })
                            filled = True
                            break

                    if not filled:
                        logger.warning(f"Could not match field: {field_name or field_id} ({field_placeholder})")
                        unfilled_fields.append({
                            'name': field_name or field_id,
                            'placeholder': field_placeholder,
                            'type': 'text'
                        })

                except Exception as e:
                    logger.error(f"Error filling input {i}: {e}")

        except Exception as e:
            logger.error(f"Error during DOM fill: {e}")

        logger.info(f"DOM fill complete: {len(filled_fields)} filled, {len(unfilled_fields)} unfilled")
        return {
            'filled_fields': filled_fields,
            'unfilled_fields': unfilled_fields
        }

    def fill_remaining_with_ai(self, unfilled_fields: List[Dict]) -> int:
        """
        Step 3: Use AI to fill any remaining unfilled fields.
        Returns number of fields filled by AI.
        """
        if not unfilled_fields:
            logger.info("No unfilled fields to process with AI")
            return 0

        logger.info(f"Using AI to fill {len(unfilled_fields)} remaining fields...")

        try:
            # Take screenshot
            screenshot = self.page.screenshot()
            screenshot_b64 = base64.standard_b64encode(screenshot).decode("utf-8")

            # Build prompt with unfilled fields
            fields_list = "\n".join([
                f"- Field: {f.get('name', 'unknown')} (placeholder: {f.get('placeholder', 'none')})"
                for f in unfilled_fields
            ])

            prompt = f"""Analyze this job application form and help fill the remaining unfilled fields.

User Profile:
- Name: {self.profile.first_name} {self.profile.last_name}
- Email: {self.profile.email}
- Phone: {self.profile.phone}
- Location: {self.profile.location}

Unfilled fields:
{fields_list}

For each unfilled field, provide:
1. The field selector (use the name/id from the list above)
2. What value to fill it with

Respond with a JSON array of objects:
[
  {{"selector": "field_name_or_id", "value": "value to fill"}},
  ...
]

If you cannot determine what to fill, skip that field."""

            response = self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=1000,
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

            response_text = response.content[0].text
            logger.info(f"AI response: {response_text}")

            # Parse JSON response
            import re
            json_match = re.search(r'\[.*\]', response_text, re.DOTALL)
            if not json_match:
                logger.warning("No valid JSON found in AI response")
                return 0

            import json
            instructions = json.loads(json_match.group())

            # Execute AI instructions
            filled_count = 0
            for instruction in instructions:
                try:
                    selector = instruction.get('selector')
                    value = instruction.get('value')

                    if not selector or not value:
                        continue

                    # Try to find and fill the field
                    field = self.page.locator(f'[name="{selector}"], [id="{selector}"]').first
                    if field.is_visible():
                        field.fill(value)
                        logger.info(f"AI filled '{selector}' with: {value}")
                        filled_count += 1

                except Exception as e:
                    logger.error(f"Error executing AI instruction: {e}")

            logger.info(f"AI filled {filled_count} fields")
            return filled_count

        except Exception as e:
            logger.error(f"Error in AI fill: {e}")
            return 0

    def submit_form(self) -> bool:
        """
        Step 4: Submit the form.
        Returns True if submitted successfully.
        """
        logger.info("Looking for submit button...")
        try:
            # Common submit button patterns
            submit_selectors = [
                'button[type="submit"]',
                'input[type="submit"]',
                'button:has-text("Submit")',
                'button:has-text("Apply")',
                'button:has-text("Send")',
            ]

            for selector in submit_selectors:
                try:
                    button = self.page.locator(selector).first
                    if button.is_visible(timeout=1000):
                        logger.info(f"Found submit button with selector: {selector}")
                        button.click()
                        logger.info("Submit button clicked")
                        time.sleep(2)  # Wait for submission
                        return True
                except:
                    continue

            logger.warning("No submit button found")
            return False

        except Exception as e:
            logger.error(f"Error submitting form: {e}")
            return False

    def fill_and_submit(self) -> Dict:
        """
        Complete workflow: upload resume → DOM fill → AI fill → submit.
        Returns dict with results.
        """
        logger.info("Starting smart form fill workflow...")

        # Step 1: Upload resume
        resume_uploaded = self.upload_resume_if_present()

        # Step 2: Fill with DOM
        dom_result = self.fill_with_dom()

        # # Step 3: Fill remaining with AI (COMMENTED OUT FOR NOW)
        # ai_filled_count = 0
        # if dom_result['unfilled_fields']:
        #     ai_filled_count = self.fill_remaining_with_ai(dom_result['unfilled_fields'])

        # # Step 4: Submit (COMMENTED OUT FOR NOW)
        # submitted = self.submit_form()

        return {
            'resume_uploaded': resume_uploaded,
            'dom_filled': len(dom_result['filled_fields']),
            'ai_filled': 0,  # ai_filled_count,
            'submitted': False,  # submitted,
            'total_filled': len(dom_result['filled_fields'])  # + ai_filled_count
        }
