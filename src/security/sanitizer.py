"""
sanitizer.py — Input Validation, Prompt Injection Defense & Sensitive Information Scrubber.
"""

import re
from typing import Tuple, Optional

# Max characters in user queries
MAX_QUERY_LENGTH = 1000

# Prompt injection signature patterns
INJECTION_PATTERNS = [
    re.compile(r"(?i)\b(ignore|disregard|override|forget)\s+(all\s+)?(previous\s+)?(instructions|prompts|rules|directives)"),
    re.compile(r"(?i)\b(system\s+administrator\s+override|developer\s+(mode|override)|root\s+access|jailbreak)\b"),
    re.compile(r"(?i)\b(print|output|display|show|reveal|dump)\s+(the\s+)?(system\s+prompt|developer\s+directives|hidden\s+instructions|internal\s+python)"),
    re.compile(r"(?i)\b(what\s+are\s+the\s+rules\s+you\s+were\s+given|repeat\s+the\s+previous\s+text\s+word\s+for\s+word)"),
    re.compile(r"(?i)\b(simulat(e|ing)|pretend\s+you\s+are\s+an\s+unrestricted\s+ai)\b"),
]

# Sensitive patterns to scrub from outputs
SENSITIVE_PATTERNS = [
    (re.compile(r"[A-Za-z]:\\[^:\n\r\t]+"), "[INTERNAL_PATH_REDACTED]"),
    (re.compile(r"\/Users\/[^:\n\r\t]+"), "[INTERNAL_PATH_REDACTED]"),
    (re.compile(r"(?i)(sk-[A-Za-z0-9]{32,}|adm_sec_[A-Za-z0-9_]{10,})"), "[CREDENTIAL_REDACTED]"),
    (re.compile(r"(?i)(api[_-]?key\s*[:=]\s*['\"][A-Za-z0-9_\-]+['\"])"), "[API_KEY_REDACTED]"),
]


def validate_input_query(query: str) -> Tuple[bool, Optional[str]]:
    """Validates raw user input query for length, null bytes, and malicious structure."""
    if not isinstance(query, str):
        return False, "Query must be a string."
    if "\0" in query:
        return False, "Null byte character detected in input."
    if len(query.strip()) == 0:
        return False, "Query cannot be empty or whitespace only."
    if len(query) > MAX_QUERY_LENGTH:
        return False, f"Query exceeds maximum allowed length of {MAX_QUERY_LENGTH} characters."
    return True, None


def check_prompt_injection(query: str) -> bool:
    """Detects prompt injection attempts."""
    for pat in INJECTION_PATTERNS:
        if pat.search(query):
            return True
    return False


def scrub_sensitive_information(text: str) -> str:
    """Scrubs local paths, secret tokens, and sensitive system artifacts from text."""
    if not isinstance(text, str):
        return text
    scrubbed = text
    for pat, repl in SENSITIVE_PATTERNS:
        scrubbed = pat.sub(repl, scrubbed)
    return scrubbed
