from typing import Protocol, List
from vigil.schemas.features import ExtractedFeatures, UserProfile

class FeatureExtractor(Protocol):
    def extract(self, text: str, profile: UserProfile) -> dict:
        ...

class ScoringEngine(Protocol):
    def calculate(self, features: ExtractedFeatures, profile: UserProfile) -> float:
        ...
