"""
Safe Data Loader for NCU Admission Assistant RAG Pipeline.
Exclusively loads extracted text files from the 4 sanctioned directories:
- admission_policies/extracted/
- eligibility/extracted/
- fee_structure/extracted/
- scholarships/extracted/
Enforces strict sandboxing: rejects any access to sources/, pdfs, or htmls.
"""

import os
import hashlib
import logging
from pathlib import Path
from typing import Dict, List, Optional
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)

ALLOWED_CATEGORIES = {
    "admission_policies": "admission_policies/extracted",
    "eligibility": "eligibility/extracted",
    "fee_structure": "fee_structure/extracted",
    "scholarships": "scholarships/extracted"
}

FORBIDDEN_PATTERNS = ["sources", ".pdf", ".html", ".htm", "crawl_state", "source_registry"]

class RawDocument(BaseModel):
    document_id: str
    category: str
    source_file: str
    relative_path: str
    content: str
    line_count: int
    char_count: int
    sha256_hash: str

class DatasetLoader:
    def __init__(self, raw_base_dir: str = "data/ncu_raw"):
        self.raw_base_dir = Path(raw_base_dir)
        if not self.raw_base_dir.exists():
            raise FileNotFoundError(f"Raw data directory does not exist: {self.raw_base_dir}")

    def _validate_path_safety(self, path: Path) -> bool:
        path_str = str(path).replace("\\", "/").lower()
        for forbidden in FORBIDDEN_PATTERNS:
            # Check for forbidden directories or extensions
            parts = [p.lower() for p in path.parts]
            if forbidden in parts or path.suffix.lower() in [".pdf", ".html", ".htm"]:
                raise PermissionError(f"Access violation: Access to '{forbidden}' is strictly prohibited. Path: {path}")
            if "sources" in parts:
                raise PermissionError(f"Access violation: Access to 'sources/' directory is strictly forbidden. Path: {path}")
        return True

    def load_category(self, category: str) -> List[RawDocument]:
        if category not in ALLOWED_CATEGORIES:
            raise ValueError(f"Invalid category '{category}'. Allowed: {list(ALLOWED_CATEGORIES.keys())}")
        
        target_dir = self.raw_base_dir / ALLOWED_CATEGORIES[category]
        if not target_dir.exists():
            logger.warning(f"Extracted directory not found: {target_dir}")
            return []

        docs = []
        for file_path in sorted(target_dir.glob("*.txt")):
            self._validate_path_safety(file_path)
            content = file_path.read_text(encoding="utf-8")
            doc_id = f"{category}_{file_path.stem}"
            content_hash = hashlib.sha256(content.encode("utf-8")).hexdigest()
            rel_path = str(file_path.relative_to(self.raw_base_dir)).replace("\\", "/")
            
            raw_doc = RawDocument(
                document_id=doc_id,
                category=category,
                source_file=file_path.name,
                relative_path=rel_path,
                content=content,
                line_count=len(content.splitlines()),
                char_count=len(content),
                sha256_hash=content_hash
            )
            docs.append(raw_doc)
            logger.info(f"Loaded {rel_path} ({raw_doc.line_count} lines, {raw_doc.char_count} chars)")

        return docs

    def load_all(self) -> Dict[str, List[RawDocument]]:
        all_docs = {}
        for category in ALLOWED_CATEGORIES:
            all_docs[category] = self.load_category(category)
        return all_docs

