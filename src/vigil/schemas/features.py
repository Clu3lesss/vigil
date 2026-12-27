"""
Legacy features schema file, re-exporting new schemas for compatibility.
"""
from vigil.schemas.profile import UserProfile
from vigil.schemas.opportunity import (
    ExtractedFeatures,
    ClassificationFeatures,
    SkillFeatures,
    EligibilityRequirements,
    CompensationFeatures,
    QualityFeatures,
    SenderInformation,
    DeadlineFeatures,
)
from vigil.schemas.scoring import (
    EligibilityAssessment,
    FeatureRatings,
    ScoreBreakdown,
)

__all__ = [
    "UserProfile",
    "ExtractedFeatures",
    "ClassificationFeatures",
    "SkillFeatures",
    "EligibilityRequirements",
    "CompensationFeatures",
    "QualityFeatures",
    "SenderInformation",
    "DeadlineFeatures",
    "EligibilityAssessment",
    "FeatureRatings",
    "ScoreBreakdown",
]
