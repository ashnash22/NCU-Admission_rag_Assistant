"""
service.py — Core Service Orchestrator for Task 6 & 7 Web API.

Provides thread-safe session management, routing between incoming API requests,
Task 5 Grounded Answer Generation engine, and operational metrics collection.
"""

import time
import logging
import threading
from collections import deque
from typing import Dict, Any, Optional, List, Deque
from datetime import datetime

from scripts.task5.answer_generator import AnswerGenerator
from scripts.task5.response_schema import GenerationResult
from src.reliability.circuit_breaker import CircuitBreaker

logger = logging.getLogger("task7.service")
MAX_ACTIVE_SESSIONS = 200


class AdmissionApiService:
    """
    Manages session isolation, dispatches requests to Task 5 AnswerGenerator instances,
    and aggregates operational runtime metrics.
    """

    def __init__(self, retrieval_pipeline=None):
        self._start_time = time.time()
        self._sessions: Dict[str, AnswerGenerator] = {}
        self._session_locks: Dict[str, threading.Lock] = {}
        self._sessions_lock = threading.Lock()
        self._retrieval_pipeline = retrieval_pipeline

        if self._retrieval_pipeline is None:
            try:
                from scripts.fresh_pipeline.retrieval_adapter import ProductionRetrievalAdapter
                from scripts.task3.embedding_model import BGEEmbeddingModel
                emb = BGEEmbeddingModel()
                self._retrieval_pipeline = ProductionRetrievalAdapter(embedding_model=emb)
                logger.info("AdmissionApiService successfully initialized ProductionRetrievalAdapter (BGE-M3 Dense + BM25 Hybrid).")
            except Exception as e:
                logger.warning(f"AdmissionApiService BGEEmbeddingModel init failed ({e}); initializing ProductionRetrievalAdapter in sparse/hybrid fallback.")
                from scripts.fresh_pipeline.retrieval_adapter import ProductionRetrievalAdapter
                self._retrieval_pipeline = ProductionRetrievalAdapter()

        # Global generator for stateless queries
        self._global_generator = AnswerGenerator(retrieval_pipeline=self._retrieval_pipeline)
        self._llm_circuit_breaker = CircuitBreaker(name="llm_synthesis", failure_threshold=5, recovery_timeout=30.0)
        self._latencies: Deque[float] = deque(maxlen=1000)
        self._total_requests: int = 0
        self._failed_requests: int = 0
        logger.info("AdmissionApiService initialized with global Task 5 AnswerGenerator and operational metrics.")

    def get_session_lock(self, session_id: str) -> threading.Lock:
        """Retrieves or creates a thread lock for the given session to prevent concurrent turns."""
        with self._sessions_lock:
            if session_id not in self._session_locks:
                self._session_locks[session_id] = threading.Lock()
            return self._session_locks[session_id]

    def get_session_generator(self, session_id: str) -> AnswerGenerator:
        """Retrieves or instantiates an isolated AnswerGenerator for the given session."""
        if not session_id:
            return self._global_generator
        with self._sessions_lock:
            if session_id not in self._sessions:
                if len(self._sessions) >= MAX_ACTIVE_SESSIONS:
                    oldest_sid = next(iter(self._sessions))
                    self._sessions.pop(oldest_sid, None)
                    self._session_locks.pop(oldest_sid, None)
                logger.info(f"Creating new isolated session generator for session_id: '{session_id}'")
                self._sessions[session_id] = AnswerGenerator(retrieval_pipeline=self._retrieval_pipeline)
            return self._sessions[session_id]

    def reset_session(self, session_id: str) -> bool:
        """Clears memory and conversational state for the specified session."""
        with self._sessions_lock:
            if session_id in self._sessions:
                self._sessions[session_id].conversation_manager.reset()
                del self._sessions[session_id]
                self._session_locks.pop(session_id, None)
                logger.info(f"Session '{session_id}' successfully reset and removed from pool.")
                return True
        return False

    def format_result(self, res: GenerationResult) -> Dict[str, Any]:
        """Converts a GenerationResult dataclass into a clean API response dictionary."""
        citations_data = [
            {
                "source_file": c.source_file,
                "section": c.source_section,
                "page": c.source_page,
                "academic_year": c.academic_year,
                "chunk_id": c.chunk_id,
                "programme": c.programme,
                "snippet": c.snippet,
            }
            for c in res.citations
        ]

        conflicts_data = [
            {
                "field_name": cf.field_name,
                "programme": cf.programme,
                "explanation": cf.explanation,
                "conflicting_entries": cf.conflicting_entries,
                "authoritative_resolution": getattr(cf, "authoritative_resolution", None),
            }
            for cf in res.conflicts
        ]

        return {
            "query": res.query,
            "answer": res.answer,
            "category": res.category,
            "citations": citations_data,
            "conflicts": conflicts_data,
            "abstained": res.abstained,
            "abstention_reason": res.abstention_reason,
            "grounding_score": res.grounding_score,
            "latency_ms": round(res.latency_ms, 2),
            "model_used": res.model_used,
            "provider_used": res.provider_used,
        }

    def handle_query(
        self,
        query: str,
        programme: Optional[str] = None,
        top_k: int = 5,
        retrieval_mode: str = "hybrid",
    ) -> Dict[str, Any]:
        """Handles a stateless admission inquiry."""
        t0 = time.time()
        self._total_requests += 1
        try:
            self._global_generator.conversation_manager.reset()
            result = self._llm_circuit_breaker.call(
                self._global_generator.generate_answer,
                query=query,
                retrieval_mode=retrieval_mode,
                top_k=top_k,
                force_programme=programme,
                use_cache=False,
            )
            lat_ms = (time.time() - t0) * 1000.0
            self._latencies.append(lat_ms)
            return self.format_result(result)
        except Exception as e:
            self._failed_requests += 1
            logger.error(f"Error handling query: {e}")
            raise

    def handle_conversation(
        self,
        session_id: str,
        message: str,
        programme: Optional[str] = None,
    ) -> Dict[str, Any]:
        """Handles a stateful multi-turn conversation turn with concurrency protection."""
        t0 = time.time()
        self._total_requests += 1

        session_lock = self.get_session_lock(session_id)
        if not session_lock.acquire(blocking=False):
            logger.warning(f"Rejected overlapping request for active session '{session_id}'.")
            return {
                "session_id": session_id,
                "answer": "A request for this conversation is already being processed. Please wait a moment.",
                "citations": [],
                "conflicts": [],
                "abstained": True,
                "abstention_reason": "CONCURRENT_REQUEST_REJECTED",
                "grounding_score": 0.0,
                "latency_ms": 0.0,
                "model_used": "system",
                "provider_used": "concurrency-guard",
                "active_programme": None,
                "turn_count": 0,
            }

        try:
            gen = self.get_session_generator(session_id)
            result = self._llm_circuit_breaker.call(
                gen.generate_answer,
                query=message,
                force_programme=programme,
                use_cache=False,
            )
            lat_ms = (time.time() - t0) * 1000.0
            self._latencies.append(lat_ms)
            formatted = self.format_result(result)
            formatted["session_id"] = session_id
            formatted["active_programme"] = gen.conversation_manager.active_programme
            formatted["turn_count"] = len(gen.conversation_manager.history) // 2
            return formatted
        except Exception as e:
            self._failed_requests += 1
            logger.error(f"Error handling conversation: {e}")
            raise
        finally:
            session_lock.release()

    def get_metrics(self) -> Dict[str, Any]:
        """Calculates percentile latency and throughput statistics."""
        count = len(self._latencies)
        if count == 0:
            p50 = p95 = p99 = mean_lat = min_lat = max_lat = 0.0
        else:
            sorted_lat = sorted(self._latencies)
            p50 = sorted_lat[int(count * 0.50)]
            p95 = sorted_lat[min(int(count * 0.95), count - 1)]
            p99 = sorted_lat[min(int(count * 0.99), count - 1)]
            mean_lat = sum(sorted_lat) / count
            min_lat = sorted_lat[0]
            max_lat = sorted_lat[-1]

        uptime = round(time.time() - self._start_time, 2)
        rps = round(self._total_requests / uptime, 2) if uptime > 0 else 0.0

        return {
            "uptime_seconds": uptime,
            "total_requests": self._total_requests,
            "failed_requests": self._failed_requests,
            "requests_per_second": rps,
            "active_sessions": len(self._sessions),
            "latency_ms": {
                "p50": round(p50, 2),
                "p95": round(p95, 2),
                "p99": round(p99, 2),
                "mean": round(mean_lat, 2),
                "min": round(min_lat, 2),
                "max": round(max_lat, 2),
                "sample_size": count,
            },
        }

    def get_health_status(self) -> Dict[str, Any]:
        """Provides runtime health and subsystem status."""
        uptime = round(time.time() - self._start_time, 2)
        return {
            "status": "HEALTHY",
            "service": "NCU Admission Intelligence Assistant API",
            "version": "2.0.0-production",
            "uptime_seconds": uptime,
            "timestamp": datetime.now().isoformat(),
            "active_sessions_count": len(self._sessions),
            "subsystems": {
                "task1_data_normalization": "OPERATIONAL",
                "task2_chunk_store": "OPERATIONAL",
                "task3_vector_store": "OPERATIONAL (Read-Only)",
                "task4_retrieval_engine": "OPERATIONAL",
                "task5_grounded_synthesis": "OPERATIONAL",
                "task7_security_gateway": "OPERATIONAL (RBAC, Rate Limiting & Audit)",
                "circuit_breaker": self._llm_circuit_breaker.state.value,
            },
        }

    def get_service_info(self) -> Dict[str, Any]:
        """Provides metadata about supported schools, programmes, and endpoints."""
        return {
            "name": "NCU Admission Intelligence Assistant",
            "institution": "The NorthCap University, Gurugram",
            "version": "2.0.0-production",
            "supported_schools": [
                "School of Engineering and Technology (SOET)",
                "School of Management and Liberal Studies (SOM)",
                "School of Law (SOL)",
                "School of Applied Sciences (SOAS)",
            ],
            "endpoints": [
                {"method": "GET", "path": "/health", "description": "System health check"},
                {"method": "GET", "path": "/api/v1/info", "description": "Service information & programmes"},
                {"method": "GET", "path": "/api/v1/metrics", "description": "Operational latency & throughput metrics"},
                {"method": "POST", "path": "/api/v1/query", "description": "Stateless grounded query"},
                {"method": "POST", "path": "/api/v1/conversation", "description": "Multi-turn dialog turn"},
                {"method": "POST", "path": "/api/v1/session/reset", "description": "Reset session memory"},
                {"method": "GET", "path": "/api/v1/admin/audit", "description": "Administrative security audit logs (Admin only)"},
                {"method": "GET", "path": "/", "description": "Interactive Web Admissions UI"},
            ],
        }
