"""DOM-based form filling agent."""
from typing import Dict, List, Optional, Any
from playwright.sync_api import Page, ElementHandle
import re
import time
from ..config import UserProfile
from ..utils.logger import setup_logger

logger = setup_logger(__name__)


class DOMFormFiller:
    """Fill forms using DOM manipulation and intelligent field detection."""

    def __init__(self, page: Page, user_profile: UserProfile):
        self.page = page
        self.profile = user_profile

    def identify_field_type(self, element: ElementHandle) -> Optional[str]:
        """Identify what type of information a form field expects."""
        try:
            # Get element attributes
            input_type = element.get_attribute("type") or "text"
            name = (element.get_attribute("name") or "").lower()
            id_attr = (element.get_attribute("id") or "").lower()
            placeholder = (element.get_attribute("placeholder") or "").lower()
            label = self._get_field_label(element).lower()

            # Combine all text for analysis
            field_text = f"{name} {id_attr} {placeholder} {label}"

            # Field type mapping based on common patterns
            field_patterns = {
                "first_name": ["first", "fname", "given", "forename"],
                "last_name": ["last", "lname", "surname", "family"],
                "full_name": ["full name", "fullname", "name"],
                "email": ["email", "e-mail"],
                "phone": ["phone", "mobile", "telephone", "tel"],
                "location": ["location", "city", "address"],
                "linkedin": ["linkedin", "linked in"],
                "github": ["github"],
                "portfolio": ["portfolio", "website", "personal site"],
                "resume": ["resume", "cv", "curriculum"],
                "cover_letter": ["cover", "letter"],
                "years_experience": ["years", "experience", "yoe"],
                "work_authorization": ["authorization", "work auth", "visa"],
                "sponsorship": ["sponsor", "visa sponsor"],
                "relocation": ["relocate", "relocation"],
                "salary": ["salary", "compensation", "expected salary"],
                # EEO Fields
                "gender": ["gender", "sex"],
                "sexual_orientation": ["sexual orientation", "orientation"],
                "veteran": ["veteran", "military", "armed forces"],
                "disability": ["disability", "disabled", "accommodation"],
                "race": ["race", "ethnicity", "ethnic"],
                "hispanic": ["hispanic", "latino", "latina", "latinx"],
            }

            # Check each pattern
            for field_type, patterns in field_patterns.items():
                if any(pattern in field_text for pattern in patterns):
                    return field_type

            # Check input type
            if input_type == "email":
                return "email"
            elif input_type == "tel":
                return "phone"
            elif input_type == "file":
                return "file"
            elif input_type == "number":
                if "salary" in field_text:
                    return "salary"
                elif "year" in field_text:
                    return "years_experience"

            return None

        except Exception as e:
            logger.error(f"Error identifying field type: {e}")
            return None

    def _get_field_label(self, element: ElementHandle) -> str:
        """Try to find the label associated with a form field."""
        try:
            # Try to find label by 'for' attribute
            element_id = element.get_attribute("id")
            if element_id:
                label = self.page.query_selector(f'label[for="{element_id}"]')
                if label:
                    return label.inner_text()

            # Try to find parent label
            parent = element.evaluate("el => el.closest('label')")
            if parent:
                return str(parent)

            # Try to find preceding label
            preceding = element.evaluate(
                "el => el.previousElementSibling?.tagName === 'LABEL' ? el.previousElementSibling.innerText : ''"
            )
            if preceding:
                return str(preceding)

        except Exception as e:
            logger.debug(f"Could not find label: {e}")

        return ""

    def get_field_value(self, field_type: str) -> Optional[Any]:
        """Get the appropriate value from user profile for a field type."""
        mapping = {
            "first_name": self.profile.first_name,
            "last_name": self.profile.last_name,
            "full_name": f"{self.profile.first_name} {self.profile.last_name}",
            "email": self.profile.email,
            "phone": self.profile.phone,
            "location": self.profile.location,
            "linkedin": self.profile.linkedin_url,
            "github": self.profile.github_url,
            "portfolio": self.profile.portfolio_url,
            "resume": self.profile.resume_path,
            "years_experience": str(self.profile.get_years_of_experience()),
            "work_authorization": self.profile.work_authorization,
            "sponsorship": "Yes" if self.profile.require_sponsorship else "No",
            "relocation": "Yes" if self.profile.willing_to_relocate else "No",
            "salary": str(self.profile.minimum_salary) if self.profile.minimum_salary else None,
        }

        # Add EEO fields if available
        if self.profile.eeo_information:
            eeo = self.profile.eeo_information
            eeo_mapping = {
                "gender": eeo.gender,
                "sexual_orientation": eeo.sexual_orientation,
                "veteran": eeo.veteran_status,
                "disability": eeo.disability_status,
                "race": eeo.race_ethnicity,
                "hispanic": eeo.hispanic_latino,
            }
            mapping.update(eeo_mapping)

        return mapping.get(field_type)

    def fill_input_field(self, element: ElementHandle, value: Any) -> bool:
        """Fill an input field with a value."""
        try:
            input_type = element.get_attribute("type") or "text"

            if input_type == "file" and value:
                # Handle file upload
                element.set_input_files(value)
                logger.info(f"Uploaded file: {value}")
                return True

            elif input_type in ["text", "email", "tel", "number"]:
                # Clear and fill text input
                element.fill(str(value))
                logger.info(f"Filled text field with: {value}")
                return True

            elif input_type in ["checkbox", "radio"]:
                # Handle checkbox/radio
                if value in ["Yes", True, "yes", "true"]:
                    element.check()
                    logger.info("Checked checkbox/radio")
                    return True

            return False

        except Exception as e:
            logger.error(f"Error filling field: {e}")
            return False

    def fill_select_field(self, element: ElementHandle, field_type: str, value: Any) -> bool:
        """Fill a select/dropdown field."""
        try:
            # Try to select by value
            options = element.query_selector_all("option")

            # For boolean fields, look for Yes/No
            if field_type in ["sponsorship", "relocation"]:
                for option in options:
                    text = (option.inner_text() or "").lower()
                    if (value.lower() == "yes" and text in ["yes", "true", "1"]) or \
                       (value.lower() == "no" and text in ["no", "false", "0"]):
                        element.select_option(value=option.get_attribute("value"))
                        logger.info(f"Selected dropdown option: {text}")
                        return True

            # Try direct value match
            element.select_option(value=str(value))
            logger.info(f"Selected dropdown: {value}")
            return True

        except Exception as e:
            logger.error(f"Error filling select field: {e}")
            return False

    def detect_multi_page_form(self) -> bool:
        """
        Detect if this is a multi-page/multi-step application form.
        Returns True if multi-page indicators are found.
        """
        try:
            # Look for step indicators
            multi_page_indicators = [
                # Step indicators
                '[class*="step"]',
                '[class*="progress"]',
                '[class*="wizard"]',
                # Text like "Step 1 of 3", "Page 1/3", etc.
                'text=/step\\s+\\d+\\s+of\\s+\\d+/i',
                'text=/page\\s+\\d+\\s+of\\s+\\d+/i',
                'text=/\\d+\\s*\\/\\s*\\d+/',
                # Next/Continue buttons (common in multi-step forms)
                'button:has-text("Next")',
                'button:has-text("Continue")',
                'button:has-text("Back")',
                'button:has-text("Previous")',
            ]

            for selector in multi_page_indicators:
                try:
                    elements = self.page.query_selector_all(selector)
                    if len(elements) > 0:
                        logger.info(f"Multi-page form detected: {selector}")
                        return True
                except:
                    continue

            return False

        except Exception as e:
            logger.error(f"Error detecting multi-page form: {e}")
            return False

    def detect_verification_or_password(self) -> bool:
        """
        Detect if the form requires verification or password fields.
        Returns True if verification/password requirements are found.
        """
        try:
            # Look for password fields
            password_fields = self.page.query_selector_all('input[type="password"]')
            if len(password_fields) > 0:
                logger.info("Password field detected - skipping application")
                return True

            # Look for verification/captcha indicators
            verification_indicators = [
                'text=/verify/i',
                'text=/verification/i',
                'text=/captcha/i',
                'text=/security check/i',
                '[class*="captcha"]',
                '[id*="captcha"]',
                '[class*="recaptcha"]',
                'iframe[src*="recaptcha"]',
                'iframe[src*="captcha"]',
                'text=/enter the code/i',
                'text=/verification code/i',
                'text=/phone verification/i',
                'text=/email verification/i',
            ]

            for selector in verification_indicators:
                try:
                    elements = self.page.query_selector_all(selector)
                    if len(elements) > 0:
                        logger.info(f"Verification detected: {selector}")
                        return True
                except:
                    continue

            return False

        except Exception as e:
            logger.error(f"Error detecting verification: {e}")
            return False

    def fill_form(self) -> Dict[str, Any]:
        """
        Attempt to fill all form fields on the current page.
        Returns a dict with success status and unfilled fields.
        """
        logger.info("Starting DOM-based form filling...")
        results = {
            "filled_count": 0,
            "unfilled_fields": [],
            "errors": [],
            "should_skip": False,
            "skip_reason": None,
        }

        # Check if this is a multi-page form
        if self.detect_multi_page_form():
            results["should_skip"] = True
            results["skip_reason"] = "Multi-page application detected"
            logger.warning("Skipping multi-page application")
            return results

        # Check for verification or password requirements
        if self.detect_verification_or_password():
            results["should_skip"] = True
            results["skip_reason"] = "Verification or password required"
            logger.warning("Skipping application with verification/password")
            return results

        try:
            # Find all input fields
            inputs = self.page.query_selector_all("input, textarea, select")
            logger.info(f"Found {len(inputs)} form fields")

            for element in inputs:
                try:
                    # Skip hidden and disabled fields
                    if not element.is_visible() or element.is_disabled():
                        continue

                    # Identify field type
                    field_type = self.identify_field_type(element)
                    if not field_type:
                        field_name = element.get_attribute("name") or element.get_attribute("id") or "unknown"
                        results["unfilled_fields"].append({
                            "field": field_name,
                            "reason": "Could not identify field type"
                        })
                        continue

                    # Get value from profile
                    value = self.get_field_value(field_type)
                    if value is None:
                        results["unfilled_fields"].append({
                            "field": field_type,
                            "reason": "No value in user profile"
                        })
                        continue

                    # Fill the field based on element type
                    tag_name = element.evaluate("el => el.tagName").lower()

                    if tag_name == "select":
                        success = self.fill_select_field(element, field_type, value)
                    else:
                        success = self.fill_input_field(element, value)

                    if success:
                        results["filled_count"] += 1
                        time.sleep(0.5)  # Small delay to mimic human behavior

                except Exception as e:
                    error_msg = f"Error processing field: {e}"
                    logger.error(error_msg)
                    results["errors"].append(error_msg)

            logger.info(f"Form filling complete. Filled {results['filled_count']} fields")

        except Exception as e:
            error_msg = f"Error during form filling: {e}"
            logger.error(error_msg)
            results["errors"].append(error_msg)

        return results

    def click_submit_button(self) -> bool:
        """Find and click the submit button."""
        try:
            # Common submit button patterns
            submit_selectors = [
                'button[type="submit"]',
                'input[type="submit"]',
                'button:has-text("Submit")',
                'button:has-text("Apply")',
                'button:has-text("Send")',
                'button:has-text("Continue")',
                'button:has-text("Next")',
                'a:has-text("Submit Application")',
            ]

            for selector in submit_selectors:
                try:
                    button = self.page.query_selector(selector)
                    if button and button.is_visible():
                        logger.info(f"Found submit button with selector: {selector}")
                        button.click()
                        time.sleep(2)
                        return True
                except:
                    continue

            logger.warning("Could not find submit button")
            return False

        except Exception as e:
            logger.error(f"Error clicking submit button: {e}")
            return False
