import pytest
from vigil.schemas.profile import UserProfile
from vigil.schemas.opportunity import (
    ClassificationFeatures,
    SkillFeatures,
    EligibilityRequirements,
    CompensationFeatures,
    QualityFeatures,
    SenderInformation,
    DeadlineFeatures,
    ExtractedFeatures,
)
from vigil.schemas.scoring import EligibilityAssessment, FeatureRatings, ScoreBreakdown

def test_user_profile_validation():
    profile = UserProfile(
        degree="B.Tech",
        branch="Computer Science",
        graduation_year=2027,
        cgpa=8.5,
        technical_skills=["Python", "FastAPI"],
        programming_languages=["Python"],
        frameworks=["FastAPI"],
        preferred_domains=["AI/ML"],
        preferred_categories=["internship"],
    )
    assert profile.degree == "B.Tech"
    assert profile.cgpa == 8.5
    assert profile.graduation_year == 2027

def test_compensation_range_validation():
    # Valid range
    comp = CompensationFeatures(min_amount=1000, max_amount=5000)
    assert comp.min_amount == 1000

    # Invalid range: min > max
    with pytest.raises(ValueError, match="min_amount cannot exceed max_amount"):
        CompensationFeatures(min_amount=5000, max_amount=1000)

def test_feature_ratings_boundaries():
    with pytest.raises(Exception):
        FeatureRatings(
            skills_relevance=1.5, # Out of bounds (> 1.0)
            opportunity_quality=0.5,
            eligibility=0.5,
            category_preference=0.5,
            financial_reward=0.5,
            sender_trust=0.5,
        )

def test_score_breakdown_boundaries():
    assessment = EligibilityAssessment(state="ELIGIBLE", reasons=["Degree matches"])
    ratings = FeatureRatings(
        skills_relevance=1.0,
        opportunity_quality=1.0,
        eligibility=1.0,
        category_preference=1.0,
        financial_reward=1.0,
        sender_trust=1.0,
    )
    breakdown = ScoreBreakdown(
        base_score=90.0,
        urgency_adjustment=10.0,
        final_score=100.0,
        eligibility_assessment=assessment,
        feature_ratings=ratings,
        explanations=["Top score"],
    )
    assert breakdown.final_score == 100.0
