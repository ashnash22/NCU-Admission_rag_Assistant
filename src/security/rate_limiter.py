"""
rate_limiter.py — Thread-safe In-Memory Sliding-Window Rate Limiter for Task 7 API.

Limits:
- APPLICANT: 60 requests / minute
- ADMISSIONS_OFFICER: 300 requests / minute
- ADMINISTRATOR: 1000 requests / minute
- REVIEWER: 120 requests / minute
"""

import os
import time
import threading
from typing import Dict, List
from collections import defaultdict
from flask import request, jsonify

from src.security.rbac import get_current_role, Role


def _get_role_limit(role: Role) -> int:
    env_map = {
        Role.APPLICANT: ("RATE_LIMIT_APPLICANT", 60),
        Role.ADMISSIONS_OFFICER: ("RATE_LIMIT_OFFICER", 300),
        Role.ADMINISTRATOR: ("RATE_LIMIT_ADMIN", 1000),
        Role.REVIEWER: ("RATE_LIMIT_REVIEWER", 120),
    }
    env_var, default_val = env_map.get(role, ("RATE_LIMIT_APPLICANT", 60))
    try:
        return max(1, int(os.environ.get(env_var, default_val)))
    except ValueError:
        return default_val


class SlidingWindowRateLimiter:
    def __init__(self, window_seconds: int = 60, max_tracked_keys: int = 10000):
        self.window_seconds = window_seconds
        self.max_tracked_keys = max_tracked_keys
        self._history: Dict[str, List[float]] = defaultdict(list)
        self._lock = threading.Lock()

    def is_allowed(self, client_key: str, role: Role) -> bool:
        max_requests = _get_role_limit(role)
        now = time.time()
        window_start = now - self.window_seconds

        with self._lock:
            # Prune stale keys periodically to prevent unbounded memory growth
            if len(self._history) > self.max_tracked_keys:
                stale_keys = [
                    k for k, ts_list in self._history.items()
                    if not ts_list or ts_list[-1] <= window_start
                ]
                for k in stale_keys:
                    del self._history[k]

            timestamps = [t for t in self._history[client_key] if t > window_start]
            if len(timestamps) >= max_requests:
                self._history[client_key] = timestamps
                return False
            timestamps.append(now)
            self._history[client_key] = timestamps
            return True

    def reset(self):
        with self._lock:
            self._history.clear()


limiter = SlidingWindowRateLimiter()


def rate_limit_middleware(req):
    """Checks rate limit for current client IP / API key. Returns None if allowed, or (response, 429) if exceeded."""
    role = get_current_role(req)
    client_ip = req.remote_addr or "127.0.0.1"
    key = req.headers.get("X-API-Key") or client_ip
    
    if not limiter.is_allowed(key, role):
        return jsonify({
            "error": "Too Many Requests",
            "message": f"Rate limit exceeded for role '{role.value}'. Please retry in a moment.",
            "retry_after_seconds": 60,
        }), 429
    return None

