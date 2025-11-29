"""Main orchestrator for the job application agent."""
import time
from typing import Dict, List, Optional
from pathlib import Path

from .utils import BrowserManager, setup_logger
from .config import UserProfile, settings
from .agents import DOMFormFiller, VisionFormFiller
from .agents.jobfill import JobFiller
from .platforms import JobrightPlatform

logger = setup_logger(__name__)


class JobApplicationOrchestrator:
    """
    Main orchestrator that coordinates the job application process.
    Uses DOM agent first, falls back to vision agent when needed.
    """

    def __init__(self, user_profile: UserProfile, headless: bool = False, status_callback=None):
        self.profile = user_profile
        self.headless = headless
        self.status_callback = status_callback
        self.browser: Optional[BrowserManager] = None
        self.platform: Optional[JobrightPlatform] = None
        self.dom_agent: Optional[DOMFormFiller] = None
        self.vision_agent: Optional[VisionFormFiller] = None
        self.job_filler: Optional[JobFiller] = None

        self.stats = {
            "jobs_viewed": 0,
            "applications_started": 0,
            "applications_completed": 0,
            "applications_failed": 0,
            "applications_skipped": 0,
        }
        self._stop_requested = False

    def initialize(self):
        """Initialize browser and agents."""
        logger.info("Initializing job application orchestrator...")
        self._notify_status("Starting browser and preparing agents...")

        # Start browser
        self.browser = BrowserManager(headless=self.headless)
        self.browser.start()
        logger.info("Browser started in orchestrator")

        # Initialize platform
        self.platform = JobrightPlatform(self.browser.page, self.profile)
        logger.info("Platform initialized")

        # Initialize agents
        self.dom_agent = DOMFormFiller(self.browser.page, self.profile)
        self.vision_agent = VisionFormFiller(self.browser.page, self.profile)
        self.job_filler = JobFiller(self.dom_agent, self.vision_agent, self.browser.page)
        logger.info("Agents initialized")

        logger.info("Initialization complete")

    def cleanup(self):
        """Cleanup resources."""
        logger.info("Cleaning up...")
        self._notify_status("Shutting down...")
        if self.browser:
            self.browser.stop()
        logger.info(f"Session stats: {self.stats}")

    def request_stop(self):
        """Signal the orchestrator to stop after the current step."""
        logger.info("Stop requested by user")
        self._notify_status("Stop requested. Finishing current action...")
        self._stop_requested = True

    def _notify_status(self, message: str):
        """Send status updates to optional UI callback."""
        if self.status_callback:
            try:
                self.status_callback(message)
            except Exception:
                logger.debug("Status callback failed", exc_info=True)

    def run(self, max_applications: int = None):
        """
        Main execution loop.
        """
        try:
            logger.info("Orchestrator.run() starting")
            self._stop_requested = False
            self.initialize()
            logger.info("Initialization complete, entering main loop")

            # Use settings default if max not specified
            max_apps = max_applications or settings.max_applications_per_session

            logger.info(f"Starting job application session (max {max_apps} applications)")
            self._notify_status(f"Session started (max {max_apps} applications)")

            # Step 1: Login to Jobright
            if not self.platform.login():
                logger.error("Failed to login. Aborting.")
                self._notify_status("Login failed. Stopping.")
                return

            # Step 2: Search for jobs
            if not self.platform.search_jobs():
                logger.error("Failed to search for jobs. Aborting.")
                self._notify_status("Search failed. Stopping.")
                return

            # Step 3: Get job listings
            jobs = self.platform.get_job_listings(max_jobs=max_apps * 2)  # Get more than we need
            if not jobs:
                logger.error("No job listings found. Aborting.")
                self._notify_status("No job listings found.")
                return

            logger.info(f"Found {len(jobs)} job listings")
            self._notify_status(f"Found {len(jobs)} job listings")

            # Step 4: Apply to jobs
            for job in jobs:
                if self._stop_requested:
                    logger.info("Stop requested. Ending session.")
                    break

                if self.stats["applications_completed"] >= max_apps:
                    logger.info(f"Reached maximum applications ({max_apps}). Stopping.")
                    self._notify_status("Reached maximum applications for this session.")
                    break

                try:
                    self.apply_to_job(job)

                    if self._stop_requested:
                        logger.info("Stop requested after job application.")
                        break

                    # Delay between applications
                    delay = settings.application_delay_seconds
                    logger.info(f"Waiting {delay} seconds before next application...")
                    for _ in range(delay):
                        if self._stop_requested:
                            logger.info("Stop requested during delay.")
                            break
                        time.sleep(1)

                except Exception as e:
                    logger.error(f"Error applying to job: {e}")
                    self.stats["applications_failed"] += 1

            logger.info("Job application session complete")
            logger.info(f"Final stats: {self.stats}")

        except Exception as e:
            logger.error(f"Error in main execution: {e}")
            self._notify_status(f"Fatal error in run: {e}")
            raise

        finally:
            self.cleanup()

    def apply_to_job(self, job_data: Dict) -> bool:
        """
        Apply to a single job using DOM and vision agents.
        """
        job_title = job_data.get("title", "Unknown")
        job_company = job_data.get("company", "Unknown")

        if self._stop_requested:
            logger.info("Stop requested before starting next job.")
            return False

        logger.info(f"Starting application for: {job_title} at {job_company}")
        self._notify_status(f"Applying to: {job_title} at {job_company}")
        self.stats["jobs_viewed"] += 1

        try:
            # Click on job and find apply button
            if not self.platform.click_job_and_apply(job_data):
                logger.warning("Could not start application for this job")
                return False

            self.stats["applications_started"] += 1

            # Check if we're on an application page
            if not self.platform.is_on_application_page():
                logger.warning("Not on an application page")
                return False

            if self._stop_requested:
                logger.info("Stop requested before filling application.")
                return False

            # Delegate filling to JobFiller
            result = self.job_filler.fill_and_submit()

            if result.get("skip"):
                self.stats["applications_skipped"] += 1
                return False

            if result.get("submitted"):
                logger.info("Application submitted successfully!")
                self.stats["applications_completed"] += 1
                self._notify_status("Application submitted successfully")
                self.browser.take_screenshot(
                    f"logs/confirmation_{job_company.replace(' ', '_')}_{int(time.time())}.png"
                )
                return True

            logger.error("Application not submitted; marking as failed.")
            self.stats["applications_failed"] += 1
            return False

        except Exception as e:
            logger.error(f"Error applying to job: {e}")
            self.stats["applications_failed"] += 1
            return False
