from pydantic import BaseModel, Field, ConfigDict
from typing import List, Optional, Literal
from datetime import datetime


class UserProfile(BaseModel):
    """
    Comprehensive user profile for opportunity matching.
    """
    model_config = ConfigDict(frozen=True)

    # Education
    degree: str = Field(..., description="E.g., B.Tech, M.S., etc.")
    branch: str = Field(..., description="Field of study")
    institution: Optional[str] = None
    graduation_year: int = Field(..., ge=2000, le=2100)
    academic_year: Optional[int] = Field(None, ge=1, le=5, description="Current year of study")
    cgpa: Optional[float] = Field(None, ge=0.0, le=10.0)

    # Technical Skills
    technical_skills: List[str] = Field(default_factory=list)
    programming_languages: List[str] = Field(default_factory=list)
    frameworks: List[str] = Field(default_factory=list)
    preferred_domains: List[str] = Field(default_factory=list, description="E.g., AI/ML, Web Dev")

    # Experience
    work_experience_months: int = Field(0, ge=0)
    past_roles: List[str] = Field(default_factory=list)

    # Preferences
    preferred_categories: List[Literal["internship", "placement", "hackathon", "scholarship", "other"]] = Field(
        default_factory=list
    )
    preferred_subtypes: List[str] = Field(default_factory=list)
    preferred_locations: List[str] = Field(default_factory=list)
    preferred_work_modes: List[Literal["remote", "in-office", "hybrid"]] = Field(default_factory=list)
    min_stipend: Optional[float] = Field(None, ge=0)

    # Trust
    trusted_organizations: List[str] = Field(default_factory=list)
    trusted_domains: List[str] = Field(default_factory=list)
