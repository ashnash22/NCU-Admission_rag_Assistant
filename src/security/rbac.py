"""
rbac.py — Role-Based Access Control (RBAC) & Authentication for Task 7 API.

Defines roles:
- Administrator: Full access (query, conversation, session reset, config, audit logs, health)
- Admissions Officer: Query, conversation, session reset, health, info
- Student/Applicant: Query, conversation, session reset, health, info (rate-limited)
- Read-Only Reviewer: Health, info, read-only inspection

API Keys / Tokens can be provided via header 'X-API-Key' or 'Authorization: Bearer <key>'.
Public endpoints (UI, health, info) permit Student/Applicant access by default without a key.
"""

import os
from enum import Enum
from typing import Dict, Set
from functools import wraps
from flask import request, jsonify


class Role(str, Enum):
    ADMINISTRATOR = "administrator"
    ADMISSIONS_OFFICER = "admissions_officer"
    APPLICANT = "applicant"
    REVIEWER = "reviewer"


# Role permissions mapping
ROLE_PERMISSIONS: Dict[Role, Set[str]] = {
    Role.ADMINISTRATOR: {"query", "conversation", "session_reset", "admin_audit", "health", "info"},
    Role.ADMISSIONS_OFFICER: {"query", "conversation", "session_reset", "health", "info"},
    Role.APPLICANT: {"query", "conversation", "session_reset", "health", "info"},
    Role.REVIEWER: {"health", "info"},
}


def _load_key_role_map() -> Dict[str, Role]:
    """Loads RBAC API keys from environment variables (comma-separated supported)."""
    mapping: Dict[str, Role] = {}
    env_role_pairs = [
        ("NCU_API_KEY_ADMIN", Role.ADMINISTRATOR),
        ("NCU_API_KEY_OFFICER", Role.ADMISSIONS_OFFICER),
        ("NCU_API_KEY_REVIEWER", Role.REVIEWER),
    ]
    for env_var, role in env_role_pairs:
        raw = os.environ.get(env_var, "").strip()
        if not raw:
            continue
        for token in raw.split(","):
            cleaned = token.strip()
            if cleaned:
                mapping[cleaned] = role
    return mapping


def get_current_role(req) -> Role:
    """Extracts API key or bearer token and determines role. Defaults to APPLICANT."""
    key = req.headers.get("X-API-Key")
    if not key:
        auth_header = req.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            key = auth_header[7:].strip()

    key_map = _load_key_role_map()
    if key and key in key_map:
        return key_map[key]

    # Unauthenticated or unrecognized key defaults to public applicant
    return Role.APPLICANT


def require_permission(permission: str):
    """Decorator to enforce role permissions on API routes."""
    def decorator(fn):
        @wraps(fn)
        def wrapper(*args, **kwargs):
            role = get_current_role(request)
            allowed = ROLE_PERMISSIONS.get(role, set())
            if permission not in allowed:
                return jsonify({
                    "error": "Forbidden: Insufficient privileges",
                    "role": role.value,
                    "required_permission": permission,
                }), 403
            return fn(*args, **kwargs)
        return wrapper
    return decorator

