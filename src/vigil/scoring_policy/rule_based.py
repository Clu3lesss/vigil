from typing import Dict, Any
from vigil.core.logging import get_logger
from vigil.schemas.opportunity import FeatureRatings, EligibilityAssessment, ScoreBreakdown
from vigil.schemas.profile import UserProfile

logger = get_logger(__name__)


class RuleBasedScorer:
    def __init__(self, weights: Dict[str, float]):
        self.weights = weights

    def calculate_score(self, features: ExtractedFeatures, profile: UserProfile) -> ScoreBreakdown:
        logger.info("Calculating score for features using rule-based policy")
        # Extract feature ratings
        ratings = self._calculate_feature_ratings(features, profile)
        assessment = self._assess_eligibility(features, profile)
        return ScoreBreakdown(
            base_score=0.0,
            urgency_adjustment=0.0,
            final_score=0.0,
            eligibility_assessment=assessment,
            feature_ratings=ratings,
            explanations=["Rule-based scoring applied"],
        )

    def _calculate_feature_ratings(self, features: ExtractedFeatures, profile: UserProfile) -> FeatureRatings:
        # Skills relevance
        skills_match = len(features.skills.required_skills) > 0

        # Opportunity quality
        quality_score = 0.5
        if features.quality.is_promotional is False:
            quality_score = 0.7

        # Eligibility
        eligibility_score = 0.5
        if features.eligibility.min_cgpa is not None and profile.cgpa is not None:
            if profile.cgpa >= features.eligibility.min_cgpa:
                eligibility_score = 1.0

        # Category preference
        category_score = 0.5
        if features.classification.category in getattr(profile, 'preferred_categories', []):
            category_score = 1.0

        # Financial reward
        financial_score = 0.5
        if features.compensation.min_amount is not None:
            if profile.min_stipend is not None and features.compensation.min_amount >= profile.min_stipend:
                financial_score = 1.0

        # Sender trust
        sender_score = 0.5
        if features.sender.domain is not None:
            sender_score = 0.7

        return FeatureRatings(
            skills_relevance=skills_match,
            opportunity_quality=quality_score,
            eligibility=eligibility_score,
            category_preference=category_score,
            financial_reward=financial_score,
            sender_trust=sender_score,
        )

    def _assess_eligibility(self, features: ExtractedFeatures, profile: UserProfile) -> EligibilityAssessment:
        # Check CGPA eligibility
        cgpa_ok = True
        if features.eligibility.min_cgpa is not None and profile.cgpa is not None:
            cgpa_ok = profile.cgpa >= features.eligibility.min_cgpa

        # Check experience eligibility
        exp_ok = True
        if features.eligibility.min_experience_months is not None:
            exp_ok = profile.work_experience_months >= features.eligibility.min_experience_months

        # Determine state
        if cgpa_ok and exp_ok:
            state = "ELIGIBLE"
        elif not cgpa_ok and not exp_ok:
            state = "INELIGIBLE"
        elif not cgpa_ok:
            state = "INELIGIBLE_CGPA"
        else:
            state = "INELIGIBLE_EXPERIENCE"

        return EligibilityAssessment(state=state)