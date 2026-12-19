"""
Pydantic data models for typed validation of NCU-Guide records.
"""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class EligibilityRecord(BaseModel):
    record_id: str
    source_id: str
    category: str = "eligibility"
    school: str
    programme: str
    duration: Optional[str] = None
    eligibility_requirement: str
    required_subjects: List[str] = Field(default_factory=list)
    minimum_marks: Optional[str] = None
    entrance_exam: Optional[List[str]] = None
    additional_conditions: List[str] = Field(default_factory=list)
    academic_year: Optional[str] = "2026-27"
    source_url: str
    source_heading: Optional[str] = None
    extraction_method: str = "html_parser"
    verification_status: str = "verified"


class FeeRecord(BaseModel):
    record_id: str
    source_id: str
    category: str = "fee"
    programme: str
    programme_code: Optional[str] = None
    school: Optional[str] = None
    academic_year: Optional[str] = "2026-27"
    student_category: str = "Indian National"
    fee_component: str
    fee_type: str = "component"  # 'component' or 'total'
    amount_original: str
    amount_numeric: Optional[int] = None
    currency: str = "INR"
    frequency: str = "annual"
    source_url: str
    page_number: Optional[int] = None
    source_table_id: Optional[str] = None
    verification_status: str = "pending"


class ScholarshipRecord(BaseModel):
    record_id: str
    source_id: str
    category: str = "scholarship"
    scholarship_name: Optional[str] = None
    academic_year: Optional[str] = "2026-27"
    programme_scope: List[str] = Field(default_factory=list)
    student_category: Optional[str] = None
    eligibility_conditions: List[str] = Field(default_factory=list)
    award_type: Optional[str] = None
    award_value_original: Optional[str] = None
    award_percentage: Optional[float] = None
    fee_component_applicable: Optional[str] = None
    renewal_conditions: List[str] = Field(default_factory=list)
    exceptions: List[str] = Field(default_factory=list)
    source_url: str
    table_id: Optional[str] = None
    verification_status: str = "extracted"


class SourceRecord(BaseModel):
    source_id: str
    category: str
    original_url: str
    final_url: Optional[str] = None
    source_type: str
    source_title: Optional[str] = None
    school: Optional[str] = None
    programme: Optional[str] = None
    academic_year: Optional[str] = None
    discovery_method: str = "crawled"
    retrieved_at: Optional[str] = None
    http_status: Optional[int] = None
    content_type: Optional[str] = None
    content_hash: Optional[str] = None
    download_path: Optional[str] = None
    extraction_status: str = "DISCOVERED"
    validation_status: str = "pending"
    retry_count: int = 0
    last_error: Optional[str] = None
    discovered_from_url: Optional[str] = None
