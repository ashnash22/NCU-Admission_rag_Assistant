"""
circuit_breaker.py — Circuit Breaker Pattern Implementation for External Services.

Protects against cascade failures when Vector Database (Qdrant) or LLM Provider (OpenAI/Ollama) fails.
States:
- CLOSED: Requests pass through normally.
- OPEN: Fast-fail or fallback activated after failure_threshold consecutive errors.
- HALF_OPEN: Test request allowed through after recovery_timeout.
"""

import time
import logging
from enum import Enum
from typing import Callable, Any, Optional

logger = logging.getLogger("task7.circuit_breaker")


class CircuitState(str, Enum):
    CLOSED = "CLOSED"
    OPEN = "OPEN"
    HALF_OPEN = "HALF_OPEN"


class CircuitBreakerOpenException(Exception):
    pass


class CircuitBreaker:
    def __init__(
        self,
        name: str,
        failure_threshold: int = 5,
        recovery_timeout: float = 30.0,
        fallback_fn: Optional[Callable] = None,
    ):
        self.name = name
        self.failure_threshold = failure_threshold
        self.recovery_timeout = recovery_timeout
        self.fallback_fn = fallback_fn

        self.state = CircuitState.CLOSED
        self.failure_count = 0
        self.last_failure_time = 0.0

    def call(self, fn: Callable, *args, **kwargs) -> Any:
        now = time.time()

        if self.state == CircuitState.OPEN:
            if now - self.last_failure_time > self.recovery_timeout:
                logger.info(f"CircuitBreaker '{self.name}': Transitioning from OPEN to HALF_OPEN (probing)")
                self.state = CircuitState.HALF_OPEN
            else:
                logger.warning(f"CircuitBreaker '{self.name}' is OPEN. Triggering fast-fail or fallback.")
                if self.fallback_fn:
                    return self.fallback_fn(*args, **kwargs)
                raise CircuitBreakerOpenException(f"Circuit breaker '{self.name}' is OPEN.")

        try:
            result = fn(*args, **kwargs)
            if self.state == CircuitState.HALF_OPEN:
                logger.info(f"CircuitBreaker '{self.name}': Recovery confirmed. Transitioning to CLOSED.")
                self.state = CircuitState.CLOSED
                self.failure_count = 0
            return result
        except Exception as e:
            self.failure_count += 1
            self.last_failure_time = now
            logger.error(f"CircuitBreaker '{self.name}' call failed ({self.failure_count}/{self.failure_threshold}): {e}")
            if self.failure_count >= self.failure_threshold:
                self.state = CircuitState.OPEN
                logger.error(f"CircuitBreaker '{self.name}': Tripped OPEN after {self.failure_count} failures.")
            if self.fallback_fn:
                return self.fallback_fn(*args, **kwargs)
            raise

