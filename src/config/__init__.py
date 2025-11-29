"""Configuration module."""
from .settings import settings
from .user_profile import UserProfile, Education, WorkExperience, Skill

__all__ = ["settings", "UserProfile", "Education", "WorkExperience", "Skill"]
