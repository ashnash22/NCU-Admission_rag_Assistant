"""
Pipeline Configuration for NCU-Guide Data Ingestion
"""

import os
from pathlib import Path
from typing import Dict, List, Optional
from pydantic import BaseModel, Field


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "ncu_raw"
SHARED_DIR = DATA_DIR / "shared"

CATEGORIES: List[str] = [
    "eligibility",
    "admission_policies",
    "fee_structure",
    "scholarships",
    "programmes",
    "curriculum",
]

DEFAULT_URLS = {
    "base": "https://www.ncuindia.edu/",
    "eligibility": "https://www.ncuindia.edu/eligibility-criteria/",
    "admission_policies": [
        "https://www.ncuindia.edu/wp-content/uploads/SOET-Policy.pdf",
        "https://www.ncuindia.edu/wp-content/uploads/SOM-Policy.pdf",
        "https://www.ncuindia.edu/wp-content/uploads/Law-Policy.pdf",
        "https://www.ncuindia.edu/wp-content/uploads/SOB-Policy.pdf",
        "https://schoolofbusiness.ncuindia.edu/wp-content/uploads/2026/09/Admission-Policy-SOB-2026.pdf",
    ],
    "fee_structure": "https://www.ncuindia.edu/fee-structure/",
    "scholarships": "https://www.ncuindia.edu/scholarship/",
}


class PipelineConfig(BaseModel):
    base_dir: Path = BASE_DIR
    data_dir: Path = DATA_DIR
    shared_dir: Path = SHARED_DIR
    db_path: Path = SHARED_DIR / "crawl_state.sqlite"
    registry_path: Path = SHARED_DIR / "source_registry.jsonl"
    errors_path: Path = SHARED_DIR / "extraction_errors.jsonl"
    validation_report_path: Path = SHARED_DIR / "validation_report.json"
    run_summary_path: Path = SHARED_DIR / "run_summary.json"

    user_agent: str = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36 NCU-Guide-Bot/1.0"
    )
    request_timeout_seconds: int = 30
    max_retries: int = 3
    retry_backoff_factor: float = 1.5
    request_delay_seconds: float = 0.5
    headless_browser: bool = True
    browser_timeout_ms: int = 45000

    tesseract_cmd: Optional[str] = None
    min_ocr_confidence: float = 60.0

    def get_category_dir(self, category: str) -> Path:
        cdir = self.data_dir / category
        cdir.mkdir(parents=True, exist_ok=True)
        (cdir / "sources").mkdir(parents=True, exist_ok=True)
        (cdir / "extracted").mkdir(parents=True, exist_ok=True)
        return cdir

    def ensure_directories(self) -> None:
        self.shared_dir.mkdir(parents=True, exist_ok=True)
        for cat in CATEGORIES:
            self.get_category_dir(cat)


default_config = PipelineConfig()
