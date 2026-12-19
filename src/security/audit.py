"""
audit.py — Structured JSON Security Audit Logger for Task 7.

Logs all security-relevant events (authentication failures, rate limiting, prompt injection detections,
admin actions, session resets) to a dedicated JSON-lines audit log:
`reports/task7/security_audit.jsonl`
"""

import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Dict, Any, Optional

PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent
AUDIT_LOG_FILE = PROJECT_ROOT / "reports" / "task7" / "security_audit.jsonl"
AUDIT_LOG_FILE.parent.mkdir(parents=True, exist_ok=True)

logger = logging.getLogger("task7.security_audit")


def log_security_event(
    event_type: str,
    client_ip: str,
    role: str,
    endpoint: str,
    details: Optional[Dict[str, Any]] = None,
    status: str = "FLAGGED",
):
    entry = {
        "timestamp": datetime.now().isoformat(),
        "event_type": event_type,
        "client_ip": client_ip,
        "role": role,
        "endpoint": endpoint,
        "status": status,
        "details": details or {},
    }
    try:
        with open(AUDIT_LOG_FILE, "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
    except Exception as e:
        logger.error(f"Failed to write security audit log: {e}")

