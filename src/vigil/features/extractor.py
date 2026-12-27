from typing import Protocol, List
from vigil.schemas.profile import UserProfile
from vigil.schemas.opportunity import ExtractedFeatures

class FeatureExtractor(Protocol):
    def extract(self, email_text: str, profile: UserProfile) -> ExtractedFeatures:
        ...

class ScoringEngine(Protocol):
    def calculate(self, features: ExtractedFeatures, profile: UserProfile) -> float:
        ...
