from pydantic import BaseModel, Field, ConfigDict
from typing import List, Literal, Optional

class EligibilityAssessment(BaseModel):
    """
    Result of comparing eligibility requirements against a user profile.
    """
    state: Literal["ELIGIBLE", "INELIGIBLE", "UNKNOWN"]
    reasons: List[str] = Field(default_factory=list)

class FeatureRatings(BaseModel):
    """
    Normalized ratings (0-1) for each scoring dimension.
    """
    skills_relevance: float = Field(..., ge=0.0, le=1.0)
    opportunity_quality: float = Field(..., ge=0.0, le=1.0)
    eligibility: float = Field(..., ge=0.0, le=1.0)
    category_preference: float = Field(..., ge=0.0, le=1.0)
    financial_reward: float = Field(..., ge=0.0, le=1.0)
    sender_trust: float = Field(..., ge=0.0, le=1.0)

class ScoreBreakdown(BaseModel):
    """
    Final calculated scores and explanations.
    """
    base_score: float = Field(..., ge=0.0, le=90.0)
    urgency_adjustment: float = Field(..., ge=0.0, le=10.0)
    final_score: float = Field(..., ge=0.0, le=100.0)
    eligibility_assessment: EligibilityAssessment
    feature_ratings: FeatureRatings
    explanations: List[str] = Field(default_factory=list)
    scorer_version: str = "1.0.0"
