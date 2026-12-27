from pydantic import BaseModel, Field, EmailStr
from typing import List, Optional

class UserProfile(BaseModel):
    technical_skills: List[str]
    programming_languages: List[str]
    frameworks: List[str]
    preferred_domains: List[str]
    degree: str
    branch: str
    graduation_year: int
    cgpa: Optional[float] = None
    preferred_categories: List[str]
    trusted_domains: List[str]

class ExtractedFeatures(BaseModel):
    category: str
    organization: Optional[str] = None
    role: Optional[str] = None
    skills_found: List[str] = Field(default_factory=list)
    eligibility_state: str = "UNKNOWN"
    compensation_min: Optional[float] = None
    compensation_max: Optional[float] = None
    deadline: Optional[str] = None

class ScoreBreakdown(BaseModel):
    base_score: float
    final_score: float
    feature_ratings: dict
    urgency_adjustment: float
    explanation: List[str]
