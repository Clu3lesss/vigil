from pydantic import BaseModel, Field, ConfigDict, model_validator
from typing import List, Optional, Literal
from datetime import datetime

class ClassificationFeatures(BaseModel):
    category: Literal["internship", "placement", "hackathon", "scholarship", "other"]
    subtype: Optional[str] = None
    organization: Optional[str] = None
    role: Optional[str] = None
    technical_domain: Optional[str] = None
    location: Optional[str] = None
    work_mode: Optional[Literal["remote", "in-office", "hybrid"]] = None
    duration: Optional[str] = None

class SkillFeatures(BaseModel):
    required_skills: List[str] = Field(default_factory=list)
    preferred_skills: List[str] = Field(default_factory=list)

class EligibilityRequirements(BaseModel):
    degrees: List[str] = Field(default_factory=list)
    branches: List[str] = Field(default_factory=list)
    academic_years: List[int] = Field(default_factory=list)
    graduation_batches: List[int] = Field(default_factory=list)
    min_cgpa: Optional[float] = Field(None, ge=0.0, le=10.0)
    min_experience_months: Optional[int] = Field(None, ge=0)
    target_institutions: List[str] = Field(default_factory=list)
    location_restrictions: List[str] = Field(default_factory=list)
    original_text: Optional[str] = None

class CompensationFeatures(BaseModel):
    type: Optional[Literal["stipend", "salary", "prize", "other"]] = None
    min_amount: Optional[float] = Field(None, ge=0)
    max_amount: Optional[float] = Field(None, ge=0)
    currency: str = "INR"
    frequency: Optional[Literal["one-time", "monthly", "yearly"]] = None
    is_guaranteed: Optional[bool] = None
    original_text: Optional[str] = None
    registration_fees: Optional[float] = Field(None, ge=0)
    training_fees: Optional[float] = Field(None, ge=0)
    deposits: Optional[float] = Field(None, ge=0)

    @model_validator(mode="after")
    def validate_range(self) -> "CompensationFeatures":
        if self.min_amount is not None and self.max_amount is not None:
            if self.min_amount > self.max_amount:
                raise ValueError("min_amount cannot exceed max_amount")
        return self

class QualityFeatures(BaseModel):
    description: Optional[str] = None
    responsibilities: List[str] = Field(default_factory=list)
    project_details: Optional[str] = None
    has_training: bool = False
    has_certifications: bool = False
    has_placement_assistance: bool = False
    has_mentorship: bool = False
    duration: Optional[str] = None
    has_project_involvement: bool = False
    is_direct_recruitment: bool = False
    is_promotional: bool = False

class SenderInformation(BaseModel):
    domain: Optional[str] = None
    claimed_partnerships: List[str] = Field(default_factory=list)
    link_domains: List[str] = Field(default_factory=list)
    auth_results: Dict[str, str] = Field(default_factory=dict)
    spam_score: Optional[float] = None

from typing import Dict # Added missing import

class DeadlineFeatures(BaseModel):
    deadline: Optional[datetime] = None
    original_text: Optional[str] = None
    apply_links: List[str] = Field(default_factory=list)

class ExtractedFeatures(BaseModel):
    """
    Complete set of features extracted from an email.
    """
    classification: ClassificationFeatures
    skills: SkillFeatures
    eligibility: EligibilityRequirements
    compensation: CompensationFeatures
    quality: QualityFeatures
    sender: SenderInformation
    deadline: DeadlineFeatures
