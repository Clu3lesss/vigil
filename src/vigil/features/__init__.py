"""
Vigil Feature Extraction Layer.

Modular extractors for opportunity features from raw email content.

Package Contents:
  - classification: Opportunity category, organization, role, technical domain
  - skills: Programming languages, frameworks, required/preferred skills
  - eligibility: Degree, branch, graduation year, CGPA, experience requirements
  - compensation: Stipend/salary amounts, currency, fees
  - quality: Duration, work mode, mentorship, projects, certifications, red flags
  - sender: Sender domain, identity, authentication, application link domains
  - deadline: Application deadline, links, urgency detection
  - patterns: Centralized regex patterns and keyword dictionaries
  - extractor: Main entry point - extract_features() producing ExtractedFeatures
"""

from vigil.features.classification import extract_classification
from vigil.features.skills import extract_skills
from vigil.features.eligibility import extract_eligibility
from vigil.features.compensation import extract_compensation
from vigil.features.quality import extract_quality
from vigil.features.sender import extract_sender
from vigil.features.deadline import extract_deadline
from vigil.features.extractor import extract_features
from vigil.features.patterns import *

__all__ = [
    "extract_features",
    "extract_classification",
    "extract_skills",
    "extract_eligibility",
    "extract_compensation",
    "extract_quality",
    "extract_sender",
    "extract_deadline",
    "extract_classification",
    "extract_skills",
    "extract_eligibility",
    "extract_compensation",
    "extract_quality",
    "extract_sender",
    "extract_deadline",
    "extract_classification",
    "extract_skills",
    "extract_eligibility",
    "extract_compensation",
    "extract_quality",
    "extract_sender",
    "extract_deadline",
]