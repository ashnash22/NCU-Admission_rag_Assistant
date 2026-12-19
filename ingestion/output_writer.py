"""
Atomic output writer for human-readable TXT files, JSONL records, table matrices, and manifests.
"""

import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from ingestion.config import PipelineConfig, default_config
from ingestion.table_extractor import ExtractedTable


class OutputWriter:
    def __init__(self, config: Optional[PipelineConfig] = None):
        self.config = config or default_config

    @staticmethod
    def atomic_write_text(file_path: Path, content: str) -> None:
        file_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = file_path.with_suffix(file_path.suffix + ".tmp")
        with open(tmp_path, "w", encoding="utf-8") as f:
            f.write(content)
        # Atomically replace destination
        os.replace(tmp_path, file_path)

    @staticmethod
    def atomic_write_jsonl(file_path: Path, items: List[Dict[str, Any]]) -> None:
        file_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = file_path.with_suffix(file_path.suffix + ".tmp")
        with open(tmp_path, "w", encoding="utf-8") as f:
            for item in items:
                f.write(json.dumps(item, ensure_ascii=False) + "\n")
        os.replace(tmp_path, file_path)

    @staticmethod
    def atomic_write_json(file_path: Path, data: Any) -> None:
        file_path.parent.mkdir(parents=True, exist_ok=True)
        tmp_path = file_path.with_suffix(file_path.suffix + ".tmp")
        with open(tmp_path, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2, ensure_ascii=False)
        os.replace(tmp_path, file_path)

    def format_source_txt(
        self,
        source_meta: Dict[str, Any],
        content_body: str,
        tables: Optional[List[ExtractedTable]] = None
    ) -> str:
        """
        Formats text document strictly adhering to prompt Section 11 specifications.
        """
        banner = "=" * 80
        retrieved_at = source_meta.get("retrieved_at") or datetime.now(timezone.utc).isoformat()

        header_lines = [
            banner,
            f"SOURCE: {source_meta.get('source_title') or source_meta.get('source_id')}",
            f"CATEGORY: {source_meta.get('category', '').upper()}",
            f"SCHOOL: {source_meta.get('school') or 'University Wide'}",
            f"PROGRAMME: {source_meta.get('programme') or 'Multiple / General'}",
            f"ACADEMIC YEAR: {source_meta.get('academic_year') or '2026-27'}",
            f"DOCUMENT: {source_meta.get('original_url')}",
            f"PAGE OR SECTION: {source_meta.get('page_or_section') or 'All Sections'}",
            f"RETRIEVED AT: {retrieved_at}",
            f"EXTRACTION METHOD: {source_meta.get('extraction_method') or 'Automated Parser'}",
            f"VERIFICATION STATUS: {source_meta.get('verification_status') or 'Extracted'}",
            banner,
            "",
            content_body.strip(),
            "",
            banner,
            "END OF SOURCE",
            banner,
            ""
        ]
        return "\n".join(header_lines)

    def save_source_output(
        self,
        category: str,
        source_id: str,
        source_meta: Dict[str, Any],
        content_txt: str,
        records: List[Dict[str, Any]],
        tables: List[ExtractedTable]
    ) -> Path:
        cat_dir = self.config.get_category_dir(category)
        formatted_txt = self.format_source_txt(source_meta, content_txt, tables)

        # Write individual source TXT
        src_txt_path = cat_dir / "extracted" / f"{source_id}.txt"
        self.atomic_write_text(src_txt_path, formatted_txt)

        return src_txt_path

    def assemble_category_outputs(
        self,
        category: str,
        sources: List[Dict[str, Any]],
        records: List[Dict[str, Any]],
        tables: List[Dict[str, Any]]
    ) -> Dict[str, Path]:
        """
        Assembles all individual extractions into combined {category}_all.txt,
        {category}_records.jsonl, {category}_tables.jsonl, and {category}_manifest.json.
        """
        cat_dir = self.config.get_category_dir(category)

        # 1. Combined TXT
        combined_txt_parts = []
        for src in sources:
            src_id = src["source_id"]
            src_txt_path = cat_dir / "extracted" / f"{src_id}.txt"
            if src_txt_path.exists():
                combined_txt_parts.append(src_txt_path.read_text(encoding="utf-8"))

        combined_txt_file = cat_dir / f"{category}_all.txt"
        self.atomic_write_text(combined_txt_file, "\n\n".join(combined_txt_parts))

        # 2. Category Records JSONL
        records_file = cat_dir / f"{category}_records.jsonl"
        self.atomic_write_jsonl(records_file, records)

        # 3. Category Tables JSONL
        tables_file = cat_dir / f"{category}_tables.jsonl"
        self.atomic_write_jsonl(tables_file, tables)

        # 4. Category Manifest JSON
        manifest_data = {
            "category": category,
            "generated_at": datetime.now(timezone.utc).isoformat(),
            "total_sources": len(sources),
            "total_records": len(records),
            "total_tables": len(tables),
            "sources": sources
        }
        manifest_file = cat_dir / f"{category}_manifest.json"
        self.atomic_write_json(manifest_file, manifest_data)

        return {
            "combined_txt": combined_txt_file,
            "records_jsonl": records_file,
            "tables_jsonl": tables_file,
            "manifest_json": manifest_file
        }
