"""
Technical Skills feature extractor.

Extracts: programming languages, frameworks and tools, required and preferred skills.
"""

import re
from typing import List

from vigil.schemas.opportunity import SkillFeatures
from vigil.features.patterns import (
    PROGRAMMING_LANGUAGES, FRAMEWORKS, TOOLS, FRAMEWORK_TOOLS,
    LANG_PATTERN, FRAMEWORK_PATTERN,
)

logger = __import__("vigil.utils.logging_config", fromlist=["get_logger"]).get_logger(__name__)


# ---------------------------------------------------------------------------
# Skill extraction helpers
# ---------------------------------------------------------------------------
def _extract_programming_languages(text: str) -> List[str]:
    """
    Extract programming languages mentioned in the text using regex pattern
    and keyword dictionary matching.
    """
    lowered = text.lower()
    found: set = set()

    # Use regex pattern for core languages
    for match in LANG_PATTERN.finditer(text):
        lang = match.group(1).lower()
        # Normalize common variants
        if lang in {"c++", "c#", "csharp"}:
            normalized = {"c++": "c++", "c#": "c#", "csharp": "c++"}.get(lang, lang)
        elif lang == "javascript":
            normalized = "javascript"
        elif lang == "typescript":
            normalized = "typescript"
        else:
            normalized = lang
        found.add(normalized)

    # Also check keyword dictionary
    for lang in PROGRAMMING_LANGUAGES:
        if lang in lowered and lang not in found:
            found.add(lang)

    # Normalize py/pypy to python
    if "py" in found or "pypy" in found:
        found.discard("py")
        found.discard("pypy")
        found.add("python")

    # Normalize js/node to javascript
    for js_variant in ["js", "node", "nodejs", "npm"]:
        if js_variant in found:
            found.discard(js_variant)
            found.add("javascript")

    # Normalize ts/tsx to typescript
    for ts_variant in ["ts", "tsx"]:
        if ts_variant in found:
            found.discard(ts_variant)
            found.add("typescript")

    result = sorted(found)
    logger.debug("Extracted programming languages: %s", result)
    return result


def _extract_frameworks_tools(text: str) -> List[str]:
    """
    Extract frameworks and tools mentioned in the text.
    """
    lowered = text.lower()
    found: set = set()

    # Use regex pattern
    for match in FRAMEWORK_PATTERN.finditer(text):
        fw = match.group(1).lower()
        found.add(fw)

    # Also check keyword dictionary
    for fw in FRAMEWORK_TOOLS:
        if fw in lowered and fw not in found:
            found.add(fw)

    # Normalize framework names
    normalized = set()
    for f in found:
        f_lower = f.lower()
        # Map common variants
        if f_lower in {"js", "node", "nodejs"}:
            normalized.add("javascript")
        elif f_lower in {"ts", "tsx"}:
            normalized.add("typescript")
        elif f_lower == "express":
            normalized.add("express")
        elif f_lower == "django":
            normalized.add("django")
        elif f_lower == "flask":
            normalized.add("flask")
        elif f_lower == "fastapi":
            normalized.add("fastapi")
        elif f_lower == "react":
            normalized.add("react")
        elif f_lower == "angular":
            normalized.add("angular")
        elif f_lower == "vue":
            normalized.add("vue")
        elif f_lower == "next.js" or f_lower == "nextjs" or f_lower == "nuxt":
            normalized.add("next.js")
        elif f_lower == "svelte":
            normalized.add("svelte")
        elif f_lower == "docker":
            normalized.add("docker")
        elif f_lower == "kubernetes":
            normalized.add("kubernetes")
        elif f_lower == "git":
            normalized.add("git")
        elif f_lower == "jenkins":
            normalized.add("jenkins")
        elif f_lower == "pytest":
            normalized.add("pytest")
        elif f_lower == "terraform":
            normalized.add("terraform")
        elif f_lower == "ansible":
            normalized.add("ansible")
        else:
            normalized.add(f_lower)

    result = sorted(normalized)
    logger.debug("Extracted frameworks/tools: %s", result)
    return result


def _extract_required_vs_preferred(
    text: str,
    is_required: bool = True,
) -> List[str]:
    """
    Extract required or preferred skills from text.
    Uses keyword proximity patterns: "required:", "must have", "preferred:",
    "nice to have", etc. Also extracts skills from general text.
    """
    lowered = text.lower()
    found: set = set()

    # Split text into sentences/phrases looking for skill cues
    # Patterns for required skills
    required_prefixes = [
        r"(?:required|must|essential|mandatory|need to|required\s+skills?)",
        r"(?:position requires|role requires|applicant must)",
    ]

    # Patterns for preferred skills
    preferred_prefixes = [
        r"(?:preferred|nice to have|plus|bonus|desirable|wanted)",
        r"(?:good to have|a plus|added advantage)",
    ]

    # Track if we found any prefix markers with trailing skill text
    found_prefix_with_skills = False

    # Extract skills near required markers
    for prefix in required_prefixes:
        for match in re.finditer(prefix, lowered):
            # Grab the next few words after the marker
            start = match.end()
            end = min(start + 200, len(text))
            segment = text[start:end]
            # Extract programming languages and frameworks from segment
            langs = _extract_programming_languages(segment)
            frameworks = _extract_frameworks_tools(segment)
            # Only count if we actually found skills in the segment
            if langs or frameworks:
                found_prefix_with_skills = True
            found.update(langs)
            found.update(frameworks)

    # Extract skills near preferred markers
    for prefix in preferred_prefixes:
        for match in re.finditer(prefix, lowered):
            start = match.end()
            end = min(start + 200, len(text))
            segment = text[start:end]
            langs = _extract_programming_languages(segment)
            frameworks = _extract_frameworks_tools(segment)
            # Only count if we actually found skills in the segment
            if langs or frameworks:
                found_prefix_with_skills = True
            found.update(langs)
            found.update(frameworks)

    # If no prefix markers with skills were found, or if the text
    # contains skill-related keywords without explicit prefixes,
    # extract skills from the full text to ensure coverage
    all_langs = _extract_programming_languages(text)
    all_frameworks = _extract_frameworks_tools(text)
    found.update(all_langs)
    found.update(all_frameworks)

    # If we found skills via prefixes, still keep the full-text extraction
    # results as a complement (union of both approaches)
    result = sorted(found)
    logger.debug("Extracted %s skills: %s", "required" if is_required else "preferred", result)
    return result


# ---------------------------------------------------------------------------
# Main extraction function
# ---------------------------------------------------------------------------
def extract_skills(
    email_text: str,
    raw_body: str = "",
) -> SkillFeatures:
    """
    Extract technical skills features from email text.

    Args:
        email_text: The main email body text.
        raw_body: Optional raw body for additional pattern matching.

    Returns:
        SkillFeatures Pydantic instance.
    """
    combined = f"{email_text} {raw_body}"

    required_skills = _extract_required_vs_preferred(combined, is_required=True)
    preferred_skills = _extract_required_vs_preferred(combined, is_required=False)

    logger.info(
        "Skills extracted: required=%d, preferred=%d",
        len(required_skills), len(preferred_skills),
    )

    return SkillFeatures(
        required_skills=required_skills,
        preferred_skills=preferred_skills,
    )