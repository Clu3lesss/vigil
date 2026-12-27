from typing import Dict, Any
from vigil.utils.logging_config import get_logger
from vigil.schemas.features import ExtractedFeatures, UserProfile

logger = get_logger(__name__)

class RuleBasedScorer:
    def __init__(self, weights: Dict[str, float]):
        self.weights = weights

    def calculate_score(self, features: ExtractedFeatures, profile: UserProfile) -> float:
        logger.info("Calculating score for features")
        # Simplified scoring logic for now as per requirements
        score = 0.0
        # Placeholder for real logic
        return min(score, 90.0)
