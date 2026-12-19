"""
Checkpoint manager for resumable extraction and state transitions.
"""

import hashlib
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from ingestion.state_store import StateStore


class CheckpointManager:
    def __init__(self, state_store: StateStore):
        self.store = state_store

    @staticmethod
    def compute_hash(data: bytes) -> str:
        return hashlib.sha256(data).hexdigest()

    @staticmethod
    def compute_file_hash(path: Path) -> str:
        h = hashlib.sha256()
        with open(path, "rb") as f:
            while chunk := f.read(65536):
                h.update(chunk)
        return h.hexdigest()

    def should_process_source(self, source_id: str, current_hash: Optional[str] = None, resume: bool = True) -> Tuple[bool, str]:
        existing = self.store.get_source(source_id)
        if not existing:
            return True, "new_source"

        status = existing.get("extraction_status")
        old_hash = existing.get("content_hash")

        # If hash changed, must reprocess
        if current_hash and old_hash and current_hash != old_hash:
            return True, "content_hash_changed"

        # If already extracted or validated, skip if resuming
        if resume and status in ("EXTRACTED", "VALIDATED"):
            return False, f"already_{status.lower()}"

        # If permanently failed after retries, skip unless requested
        if status == "FAILED" and existing.get("retry_count", 0) >= 3 and resume:
            return False, "max_retries_exceeded"

        return True, f"status_{status}"

    def register_discovered_source(
        self,
        source_id: str,
        category: str,
        original_url: str,
        source_type: str,
        source_title: Optional[str] = None,
        school: Optional[str] = None,
        programme: Optional[str] = None,
        academic_year: Optional[str] = None,
        discovery_method: str = "crawled",
        discovered_from_url: Optional[str] = None,
    ) -> Dict[str, Any]:
        existing = self.store.get_source(source_id)
        data = {
            "source_id": source_id,
            "category": category,
            "original_url": original_url,
            "final_url": existing.get("final_url") if existing else original_url,
            "source_type": source_type,
            "source_title": source_title or (existing.get("source_title") if existing else ""),
            "school": school or (existing.get("school") if existing else None),
            "programme": programme or (existing.get("programme") if existing else None),
            "academic_year": academic_year or (existing.get("academic_year") if existing else None),
            "discovery_method": discovery_method,
            "retrieved_at": existing.get("retrieved_at") if existing else None,
            "http_status": existing.get("http_status") if existing else None,
            "content_type": existing.get("content_type") if existing else None,
            "content_hash": existing.get("content_hash") if existing else None,
            "download_path": existing.get("download_path") if existing else None,
            "extraction_status": existing.get("extraction_status", "DISCOVERED") if existing else "DISCOVERED",
            "validation_status": existing.get("validation_status", "pending") if existing else "pending",
            "retry_count": existing.get("retry_count", 0) if existing else 0,
            "last_error": existing.get("last_error") if existing else None,
            "discovered_from_url": discovered_from_url,
        }
        self.store.upsert_source(data)
        return self.store.get_source(source_id) or data

    def mark_downloaded(
        self,
        source_id: str,
        download_path: str,
        content_hash: str,
        http_status: int,
        content_type: str,
        final_url: Optional[str] = None
    ) -> None:
        source = self.store.get_source(source_id)
        if not source:
            return
        source["download_path"] = download_path
        source["content_hash"] = content_hash
        source["http_status"] = http_status
        source["content_type"] = content_type
        if final_url:
            source["final_url"] = final_url
        source["retrieved_at"] = self.store.now_iso()
        source["extraction_status"] = "DOWNLOADED"
        self.store.upsert_source(source)

    def mark_extracting(self, source_id: str) -> None:
        self.store.update_source_status(source_id, "EXTRACTING")

    def mark_extracted(self, source_id: str, validation_status: str = "pending") -> None:
        self.store.update_source_status(source_id, "EXTRACTED", validation_status=validation_status)

    def mark_failed(self, source_id: str, error_message: str, category: Optional[str] = None, step: str = "extract") -> None:
        self.store.update_source_status(source_id, "FAILED", last_error=error_message, increment_retry=True)
        self.store.log_error(source_id, category, step, error_message)

    def mark_needs_review(self, source_id: str, reason: str, category: Optional[str] = None) -> None:
        self.store.update_source_status(source_id, "NEEDS_REVIEW", last_error=reason)
        self.store.log_error(source_id, category, "review_required", reason)

    def mark_skipped(self, source_id: str, reason: str) -> None:
        self.store.update_source_status(source_id, "SKIPPED_WITH_REASON", last_error=reason)

    def get_summary(self) -> Dict[str, Any]:
        return self.store.get_status_counts()
