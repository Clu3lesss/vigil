"""Scoring policy module for Vigil."""

from typing import Dict, Any, Optional

from vigil.core.logging import get_logger
from vigil.schemas.opportunity import ExtractedFeatures, ClassificationFeatures, SkillFeatures, CompensationFeatures, QualityFeatures
from vigil.schemas.profile import UserProfile

logger = get_logger(__name__)


class ScoringPolicy:
    """
    Abstract base class for scoring policies.

    Subclasses should implement the calculate_score method to evaluate
    extracted features against a user profile and return a ScoreBreakdown.
    """

    def calculate_score(self, features: ExtractedFeatures, profile: UserProfile) -> Dict[str, Any]:
        """
        Calculate a score for the given features and profile.

        Args:
            features: The extracted opportunity features.
            profile: The user's profile for matching.

        Returns:
            A dictionary containing the score breakdown with keys like:
            - base_score: float
            - urgency_adjustment: float
            - final_score: float
            - feature_ratings: dict
            - eligibility_assessment: str
            - explanations: list[str]
        """
        logger.info("Using default scoring policy - overriding in subclass")
        return self._default_score(features, profile)

    def _default_score(self, features: ExtractedFeatures, profile: UserProfile) -> Dict[str, Any]:
        """Default placeholder scoring implementation."""
        # Extract key features for scoring
        cat = features.classification.category
        tech_domains = features.classification.technical_domain or ""
        compensation = features.compensation
        skills = features.skills.required_skills
        eligibility = features.eligibility

        # Base score components
        base_score = 0.5  # Neutral base

        # Category preference adjustment
        if hasattr(profile, 'preferred_categories') and cat in profile.preferred_categories:
            base_score += 0.1

        # Compensation assessment
        if compensation.min_amount is not None:
            min_comp = compensation.min_amount
            if hasattr(profile, 'min_stipend') and profile.min_stipend is not None:
                if min_comp >= profile.min_stipend:
                    base_score += 0.1

        # Skill relevance
        if hasattr(profile, 'programming_languages') and profile.programming_languages:
            matched_skills = set(skills) & set(profile.programming_languages)
            if matched_skills:
                base_score += 0.1 * min(len(matched_skills) / len(profile.programming_languages), 1.0)

        # Eligibility check
        eligibility_state = "ELIGIBLE"
        if hasattr(eligibility, 'min_cgpa') and eligibility.min_cgpa is not None:
            if hasattr(profile, 'cgpa') and profile.cgpa is not None:
                if profile.cgpa < eligibility.min_cgpa:
                    eligibility_state = "INELIGIBLE_CGPA"

        # Final score
        final_score = min(max(base_score, 0.0), 1.0)

        return {
            "base_score": round(base_score, 2),
            "urgency_adjustment": 0.0,
            "final_score": round(final_score, 2),
            "eligibility_assessment": eligibility_state,
            "feature_ratings": {
                "skills_relevance": min(len(matched_skills) / max(len(profile.programming_languages) if hasattr(profile, 'programming_languages') else 1, 1), 1.0) if hasattr(profile, 'programming_languages') else 0.5,
                "opportunity_quality": 0.5,
                "eligibility": min(float(profile.cgpa or 0) / max(eligibility.min_cgpa or 1, 1), 1.0) if hasattr(profile, 'cgpa') and eligibility.min_cgpa else 0.5,
                "category_preference": 0.5,
                "financial_reward": 0.5,
                "sender_trust": 0.5,
            },
            "explanions": ["Default scoring policy applied"],
        }
