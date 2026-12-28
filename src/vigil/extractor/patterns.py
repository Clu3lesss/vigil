"""
Centralized configurable patterns and keyword dictionaries for feature extraction.

All patterns are case-insensitive where applicable. Keywords are lowercased
for matching against pre-normalized (lowered) text.
"""

import re
from typing import Dict, List, Set

# ---------------------------------------------------------------------------
# Programming Languages
# ---------------------------------------------------------------------------
PROGRAMMING_LANGUAGES: Set[str] = {
    "python", "javascript", "typescript", "java", "c", "c++", "c#", "go", "rust",
    "ruby", "php", "swift", "kotlin", "scala", "r", "matlab", "perl", "sql",
    "shell", "bash", "powershell", "r", "dart", "clojure", "haskell",
}

PYTHON_LIKE = {"py", "pypy"}
JAVASCRIPT_LIKE = {"js", "node", "nodejs", "npm"}
TYPESCRIPT_LIKE = {"ts", "tsx"}

# ---------------------------------------------------------------------------
# Frameworks and Tools
# ---------------------------------------------------------------------------
FRAMEWORKS: Set[str] = {
    "fastapi", "flask", "django", "express", "spring", "spring boot",
    "react", "angular", "vue", "next.js", "nuxt", "svelte", "angularjs",
    "dotenv", "pytest", "unittest", "jenkins", "git", "docker", "kubernetes",
    "aws", "gcp", "azure", "github actions", "ci/cd", "pytest",
}

TOOLS: Set[str] = {
    "git", "github", "gitlab", "bitbucket", "jira", "confluence",
    "postman", "swagger", "openapi", "jwt", "oauth", "docker-compose",
    "kubectl", "helm", "terraform", "ansible", "jenkins", "gitlab ci",
    "circleci", "aws cli", "gcloud", "az cli",
}

# Combined framework/tools set
FRAMEWORK_TOOLS: Set[str] = FRAMEWORKS | TOOLS

# ---------------------------------------------------------------------------
# Degree and Branch Keywords
# ---------------------------------------------------------------------------
DEGREE_KEYWORDS: Set[str] = {
    "b.tech", "btech", "be", "bs", "ba", "b.s.", "b.s", "master", "m.s.",
    "ms", "ma", "mba", "phd", "ph.d", "doctorate", "diploma", "associate",
}

BRANCH_KEYWORDS: Dict[str, Set[str]] = {
    "computer science": {"cse", "cs", "computer science", "computing"},
    "information technology": {"it", "information technology"},
    "electrical": {"ee", "elec", "electrical", "electronics"},
    "mechanical": {"me", "mech", "mechanical"},
    "electronics": {"ec", "electronics", "electronics and communication"},
    "physics": {"physics"},
    "mathematics": {"math", "mathematics"},
    "data science": {"ds", "data science"},
    "ai/ml": {"ai", "artificial intelligence", "ml", "machine learning", "deep learning"},
    "cybersecurity": {"cyber", "cybersecurity", "information security"},
}

# ---------------------------------------------------------------------------
# Compensation Patterns
# ---------------------------------------------------------------------------
COMPENSATION_CURRENCIES: Set[str] = {
    "inr", "rs", "₹", "usd", "$", "eur", "₽", "gbp", "£", "cad", "aud",
    "jpy", "₩", "cny", "cn¥",
}

STIPEND_KEYWORDS: Set[str] = {
    "stipend", "allowance", "incentive", "bonus", "performance-based",
    "fixed", "guaranteed", "paid", "per month", "per semester",
}

REGISTRATION_FEE_KEYWORDS: Set[str] = {
    "registration fee", "application fee", "processing fee", "admin fee",
    "training fee", "certification fee", "deposit",
}

# ---------------------------------------------------------------------------
# Quality / Red Flag Patterns
# ---------------------------------------------------------------------------
QUALITY_RED_FLAG_PATTERNS: List[str] = [
    r"(pay to get|pay for|pay in order to)",
    r"(registration|certification|training)\s+fee\s+required",
    r"(guaranteed\s+job|job\s+guarantee|interview\s+guarantee)",
    r"(urgent|immediate|asap|time-sensitive|limited\s+time)",
    r"(click.*link|apply now|click here)",
    r"(too good to be true|best offer|highest paying)",
]

DURATION_PATTERNS: List[str] = [
    r"(\d+)\s*(?:months?|m[o]nths?|yr(?:ear)?s?|y[e]ars?)\b",
    r"(full\s?time|part\s?time|internship)\s*(?:of\s*)?(\d+)\s*(?:months?|m[o]nths?|yr(?:ear)?s?|y[e]ars?)",
]

WORK_MODE_PATTERNS: Dict[str, List[str]] = {
    "remote": [r"\bremote\b", r"\bwork from home\b", r"\bwork\.?\s?home\b"],
    "in-office": [r"\b(on\s?)?office\b", r"\bon-site\b", r"\bin-person\b"],
    "hybrid": [r"\bhybrid\b", r"\b2\s?days\s?from\s?office\b", r"\bflexible\b"],
}

# ---------------------------------------------------------------------------
# Deadline Patterns
# ---------------------------------------------------------------------------
DEADLINE_PATTERNS: List[str] = [
    r"deadline[:\s]+([^\n\r]*)",
    r"apply by[:\s]+([^\n\r]*)",
    r"application deadline[:\s]+([^\n\r]*)",
    r"last date[:\s]+([^\n\r]*)",
    r"last date to apply[:\s]+([^\n\r]*)",
    r"\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})\b",
    r"\b(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\s+\d{2,4}\b",
    r"\b\d{2,4}\s+(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b",
]

# ---------------------------------------------------------------------------
# Programming language patterns (for skill extraction)
# ----
LANG_PATTERN = re.compile(
    r"\b(python|javascript|typescript|java|c(\+\+)?|c#|go|rust|ruby|php"
    r"|swift|kotlin|scala|r|matlab|perl|sql|bash|shell)\b",
    re.IGNORECASE,
)

FRAMEWORK_PATTERN = re.compile(
    r"\b(react|angular|vue|next\.?nuxt|svelte|express|django|flask"
    r"|fastapi|spring|springboot|jenkins|docker|kubernetes|git"
    r"|postman|swagger|oauth|jwt|terraform|ansible"
    r"|github actions|circleci|gitlab ci)\b",
    re.IGNORECASE,
)

# ---------------------------------------------------------------------------
# Urgency indicators (for deadline/explicit vs vague urgency)
# ---------------------------------------------------------------------------
URGENT_KEYWORDS: Set[str] = {
    "urgent", "asap", "immediately", "time-sensitive", "limited time",
    "closing soon", "last date", "last date to apply", "apply by",
    "expires", "expires on", "deadline", "final date",
}

VAGUE_URGENCY_KEYWORDS: Set[str] = {
    "soon", "shortly", "coming up", "forthcoming",
}

# ---------------------------------------------------------------------------
# Sender / Domain patterns
# ---------------------------------------------------------------------------
FREE_EMAIL_DOMAINS: Set[str] = {
    "gmail.com", "yahoo.com", "outlook.com", "hotmail.com", "aol.com",
    "protonmail.com", "icloud.com",
}

AUTH_RESULT_MAP: Dict[str, str] = {
    "pass": "PASS",
    "fail": "FAIL",
    "none": "NONE",
    "unknown": "UNKNOWN",
}
