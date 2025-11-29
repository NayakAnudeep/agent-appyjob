"""User profile and resume information."""
from typing import Optional, List
from pydantic import BaseModel, EmailStr
from datetime import date
import json
from pathlib import Path


class Education(BaseModel):
    """Education details."""
    institution: str
    degree: str
    field_of_study: str
    start_date: date
    end_date: Optional[date] = None
    gpa: Optional[str] = None
    is_current: bool = False


class WorkExperience(BaseModel):
    """Work experience details."""
    company: str
    title: str
    location: str
    start_date: date
    end_date: Optional[date] = None
    is_current: bool = False
    description: List[str] = []


class Skill(BaseModel):
    """Skill with optional proficiency level."""
    name: str
    proficiency: Optional[str] = None  # e.g., "Expert", "Intermediate", "Beginner"


class EEOInformation(BaseModel):
    """Equal Employment Opportunity demographic information."""
    gender: Optional[str] = None  # "Male", "Female", "Non-binary", "Prefer not to say"
    sexual_orientation: Optional[str] = None
    veteran_status: Optional[str] = None  # "Veteran", "Not a Veteran", "Prefer not to say"
    disability_status: Optional[str] = None  # "Yes", "No", "Prefer not to say"
    race_ethnicity: Optional[str] = None  # "Asian", "White", "Black", "Hispanic", etc.
    hispanic_latino: Optional[str] = None  # "Yes", "No", "Prefer not to say"


class UserProfile(BaseModel):
    """Complete user profile for job applications."""

    # Personal Information
    first_name: str
    last_name: str
    email: EmailStr
    phone: str
    location: str
    linkedin_url: Optional[str] = None
    portfolio_url: Optional[str] = None
    github_url: Optional[str] = None

    # Resume Information
    resume_path: str  # Path to PDF resume
    summary: Optional[str] = None

    # Experience and Education
    work_experience: List[WorkExperience] = []
    education: List[Education] = []

    # Skills
    skills: List[Skill] = []

    # Job Preferences
    desired_job_titles: List[str] = []
    desired_locations: List[str] = []
    remote_preference: Optional[str] = None  # "Remote", "Hybrid", "On-site", "Any"
    minimum_salary: Optional[int] = None

    # Additional Information
    work_authorization: Optional[str] = None  # e.g., "US Citizen", "Green Card", "H1B", etc.
    require_sponsorship: bool = False
    willing_to_relocate: bool = False

    # EEO Information (Optional - for demographic questions)
    eeo_information: Optional[EEOInformation] = None

    @classmethod
    def load_from_file(cls, filepath: str = "data/user_profile.json") -> "UserProfile":
        """Load user profile from JSON file."""
        path = Path(filepath)
        if not path.exists():
            raise FileNotFoundError(f"User profile not found at {filepath}")

        with open(path, "r") as f:
            data = json.load(f)
        return cls(**data)

    def save_to_file(self, filepath: str = "data/user_profile.json"):
        """Save user profile to JSON file."""
        path = Path(filepath)
        path.parent.mkdir(parents=True, exist_ok=True)

        with open(path, "w") as f:
            json.dump(self.model_dump(mode="json"), f, indent=2, default=str)

    def get_years_of_experience(self) -> int:
        """Calculate total years of work experience."""
        total_days = 0
        today = date.today()

        for exp in self.work_experience:
            end = exp.end_date if exp.end_date else today
            days = (end - exp.start_date).days
            total_days += days

        return total_days // 365
