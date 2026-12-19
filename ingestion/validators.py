"""
Validation and data-quality auditor for extraction integrity and cross-source checks.
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional
from ingestion.state_store import StateStore


class DataValidator:
    def __init__(self, state_store: StateStore):
        self.store = state_store

    def validate_source(self, source: Dict[str, Any]) -> Dict[str, Any]:
        issues = []
        ext_status = source.get("extraction_status", "DISCOVERED")

        if ext_status == "DISCOVERED":
            return {
                "source_id": source.get("source_id"),
                "status": "PENDING",
                "issues": ["Awaiting execution"]
            }

        status = "VALIDATED"
        if ext_status in ("EXTRACTED", "VALIDATED"):
            if not source.get("download_path") and source.get("source_type") == "PDF":
                issues.append("PDF source has no recorded download path.")
                status = "FAILED"
        elif ext_status == "FAILED":
            issues.append(f"Extraction failed: {source.get('last_error')}")
            status = "FAILED"
        elif ext_status == "NEEDS_REVIEW":
            issues.append(f"Requires manual review: {source.get('last_error')}")
            status = "NEEDS_REVIEW"

        return {
            "source_id": source.get("source_id"),
            "status": status,
            "issues": issues
        }

    def validate_tables(self, tables: List[Dict[str, Any]]) -> Dict[str, Any]:
        issues = []
        for tbl in tables:
            matrix = tbl.get("matrix", [])
            headers = tbl.get("headers", [])
            if not matrix and not headers:
                issues.append(f"Table {tbl.get('table_id')} is completely empty.")
                continue

            num_cols = len(headers) if headers else (len(matrix[0]) if matrix else 0)
            for r_idx, row in enumerate(matrix):
                if len(row) != num_cols:
                    issues.append(f"Table {tbl.get('table_id')} row {r_idx} has {len(row)} columns, expected {num_cols}.")

        return {
            "total_tables_checked": len(tables),
            "table_issues": issues
        }

    def validate_fee_records(self, records: List[Dict[str, Any]]) -> Dict[str, Any]:
        issues = []
        checked = 0
        for rec in records:
            if rec.get("category") != "fee":
                continue
            checked += 1
            if not rec.get("programme"):
                issues.append(f"Fee record {rec.get('record_id')} is missing programme.")
            if not rec.get("fee_component"):
                issues.append(f"Fee record {rec.get('record_id')} is missing fee component.")
            if rec.get("amount_numeric") is not None and rec.get("amount_numeric") < 0:
                issues.append(f"Fee record {rec.get('record_id')} has negative amount.")

        return {
            "fee_records_checked": checked,
            "issues": issues
        }

    def generate_full_report(self) -> Dict[str, Any]:
        status_counts = self.store.get_status_counts()
        sources = self.store.get_sources_by_category("all")

        source_issues = []
        needs_review_count = 0
        failed_count = 0
        validated_count = 0

        for src in sources:
            res = self.validate_source(src)
            if res["issues"]:
                source_issues.append(res)
            if res["status"] == "NEEDS_REVIEW":
                needs_review_count += 1
            elif res["status"] == "FAILED":
                failed_count += 1
            elif res["status"] == "VALIDATED":
                validated_count += 1

        report = {
            "generated_at": self.store.now_iso(),
            "total_discovered_sources": status_counts["total_sources"],
            "sources_validated": validated_count,
            "sources_needing_review": needs_review_count,
            "sources_failed": failed_count,
            "total_records": status_counts["total_records"],
            "total_tables": status_counts["total_tables"],
            "total_pages": status_counts["total_pages"],
            "ocr_pages_processed": status_counts["ocr_pages"],
            "scanned_pages_detected": status_counts["scanned_pages"],
            "category_breakdown": status_counts["by_category"],
            "source_issues": source_issues,
            "is_complete": failed_count == 0 and needs_review_count == 0 and status_counts["total_sources"] > 0
        }
        return report
