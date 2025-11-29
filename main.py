#!/usr/bin/env python3
"""
Job Application Agent - Main Entry Point

Automatically applies to jobs on Jobright using DOM and vision-based agents.
"""
import sys
from pathlib import Path

# Add src to path
sys.path.insert(0, str(Path(__file__).parent))

from src.config import UserProfile, settings
from src.orchestrator import JobApplicationOrchestrator
from src.utils import setup_logger

logger = setup_logger(__name__)


def main():
    """Main entry point."""
    print("=" * 60)
    print("Job Application Agent")
    print("=" * 60)

    try:
        # Load user profile
        profile_path = "data/user_profile.json"
        if not Path(profile_path).exists():
            logger.error(
                f"User profile not found at {profile_path}\n"
                f"Please copy data/user_profile_template.json to {profile_path} "
                f"and fill in your information."
            )
            return

        logger.info(f"Loading user profile from {profile_path}")
        user_profile = UserProfile.load_from_file(profile_path)

        logger.info(f"Profile loaded for: {user_profile.first_name} {user_profile.last_name}")
        logger.info(f"Desired roles: {', '.join(user_profile.desired_job_titles)}")
        logger.info(f"Locations: {', '.join(user_profile.desired_locations)}")

        # Verify resume exists
        if not Path(user_profile.resume_path).exists():
            logger.error(f"Resume not found at {user_profile.resume_path}")
            return

        # Create orchestrator
        orchestrator = JobApplicationOrchestrator(
            user_profile=user_profile,
            headless=settings.headless
        )

        # Run the application process
        print("\nStarting job application process...")
        print(f"Max applications per session: {settings.max_applications_per_session}")
        print(f"Headless mode: {settings.headless}")
        print()

        orchestrator.run()

        print("\n" + "=" * 60)
        print("Session Complete!")
        print("=" * 60)
        print(f"Jobs viewed: {orchestrator.stats['jobs_viewed']}")
        print(f"Applications started: {orchestrator.stats['applications_started']}")
        print(f"Applications completed: {orchestrator.stats['applications_completed']}")
        print(f"Applications skipped: {orchestrator.stats['applications_skipped']}")
        print(f"Applications failed: {orchestrator.stats['applications_failed']}")

    except KeyboardInterrupt:
        logger.info("\nProcess interrupted by user")
        print("\nStopped by user")

    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        print(f"\nError: {e}")
        return 1

    return 0


if __name__ == "__main__":
    sys.exit(main())
