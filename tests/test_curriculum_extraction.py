"""
Unit tests for NCU programme crawling, curriculum PDF table extraction,
course cell parsing, requirement grouping, and output exports.
"""

import json
from pathlib import Path
import pytest

from ingestion.config import PipelineConfig
from ingestion.curriculum_extractor import CurriculumExtractor
from ingestion.output_exporter import OutputExporter
from ingestion.programme_crawler import ProgrammeCrawler
from ingestion.requirement_grouper import RequirementGrouper
from ingestion.state_store import StateStore


@pytest.fixture
def temp_store(tmp_path):
    db_path = tmp_path / "test_crawl.sqlite"
    return StateStore(db_path)


def test_academic_year_parsing(temp_store):
    crawler = ProgrammeCrawler(temp_store)
    assert crawler.parse_academic_year("BTech CSE Scheme 2025-2026") == "2025-2026"
    assert crawler.parse_academic_year("BTech CSE Scheme 2024 2025") == "2024-2025"
    assert crawler.parse_academic_year("BTech-CSE_Scheme_2024-25.pdf") == "2024-2025"
    assert crawler.parse_academic_year("Scheme_B.Tech-Robotics-AI.pdf") == "2025-2026"


def test_course_cell_parsing(temp_store):
    extractor = CurriculumExtractor(temp_store)

    # 1. Standard course with (L-T-P)Credits
    res = extractor.parse_course_cell("MAL151 Engg. Maths-I (3-0-2)4", current_semester="1")
    assert res is not None
    assert res["course_code"] == "MAL151"
    assert "Engg. Maths-I" in res["course_name"]
    assert res["lecture"] == 3.0
    assert res["tutorial"] == 0.0
    assert res["practical"] == 2.0
    assert res["credits"] == 4.0
    assert res["category"] == "Mandatory"
    assert res["is_elective"] == 0

    # 2. Lab/FOCP course
    res2 = extractor.parse_course_cell("CSL106N FOCP-I (2-1-4)5", current_semester="1")
    assert res2 is not None
    assert res2["course_code"] == "CSL106N"
    assert res2["lecture"] == 2.0
    assert res2["tutorial"] == 1.0
    assert res2["practical"] == 4.0
    assert res2["credits"] == 5.0

    # 3. General Proficiency (GP)
    res_gp = extractor.parse_course_cell("CSR118 GP 1 Credit", current_semester="1")
    assert res_gp is not None
    assert res_gp["course_code"] == "CSR118"
    assert res_gp["category"] == "General Proficiency"
    assert res_gp["credits"] == 1.0

    # 4. Community Service
    res_cs = extractor.parse_course_cell("CSS101 CS-I", current_semester="1")
    assert res_cs is not None
    assert res_cs["course_code"] == "CSS101"
    assert res_cs["category"] == "Community Services"

    # 5. Program Elective
    res_pe = extractor.parse_course_cell("Program Elective - I (2-0-4)4", current_semester="3")
    assert res_pe is not None
    assert res_pe["category"] == "Program Elective"
    assert res_pe["is_elective"] == 1
    assert res_pe["credits"] == 4.0

    # 6. Industrial Training / Internship
    res_intern = extractor.parse_course_cell("CST201 Industrial Training/internship 2", current_semester="Summer")
    assert res_intern is not None
    assert res_intern["course_code"] == "CST201"
    assert res_intern["category"] == "Internship"
    assert res_intern["credits"] == 2.0


def test_pdf_extraction_sample_scheme(temp_store):
    sample_pdf = Path("scratch/sample_scheme.pdf")
    if not sample_pdf.exists():
        pytest.skip("sample_scheme.pdf not present in scratch")

    extractor = CurriculumExtractor(temp_store)
    doc_rec = {
        "doc_id": "test_doc_ds",
        "programme_id": "prog_btech_cse_data_science",
        "academic_year": "2025-2026",
        "title": "BTech CSE Scheme 2025-2026 Data Science"
    }

    tpls, courses = extractor.extract_from_pdf(sample_pdf, doc_rec)
    assert len(tpls) > 0, "Should extract semester templates"
    assert len(courses) > 0, "Should extract courses"

    # Verify courses contain MAL151 and CSL106N
    codes = [c["course_code"] for c in courses]
    assert "MAL151" in codes
    assert "CSL106N" in codes


def test_requirement_grouper(temp_store):
    grouper = RequirementGrouper(temp_store)

    progs = [
        {"programme_id": "prog_btech_cse_ds", "programme_name": "B.Tech CSE - Data Science", "degree": "B.Tech", "level": "UG", "intake": 400},
        {"programme_id": "prog_btech_cse_aiml", "programme_name": "B.Tech CSE - Artificial Intelligence", "degree": "B.Tech", "level": "UG", "intake": 400},
        {"programme_id": "prog_btech_robotics", "programme_name": "*B.Tech in Robotics and AI", "degree": "B.Tech", "level": "UG", "intake": 30},
        {"programme_id": "prog_bca", "programme_name": "BCA Game Development", "degree": "BCA", "level": "UG", "intake": 60},
    ]

    res = grouper.normalize_and_group(progs)
    assert res["groups_count"] >= 5
    assert res["mappings_count"] == 4

    groups = temp_store.get_all_requirement_groups()
    assert any(g["group_id"] == "req_grp_btech_cse" for g in groups)
    assert any(g["group_id"] == "req_grp_btech_mde" for g in groups)


def test_output_exporter(temp_store, tmp_path):
    config = PipelineConfig(
        data_dir=tmp_path / "data",
        shared_dir=tmp_path / "shared"
    )
    config.ensure_directories()
    exporter = OutputExporter(temp_store, config)

    # Insert dummy programme and course
    temp_store.upsert_school({"school_id": "school_soet", "school_name": "SOET"})
    temp_store.upsert_programme({
        "programme_id": "prog_test",
        "school_id": "school_soet",
        "programme_name": "B.Tech Test",
        "page_url": "https://example.com"
    })
    temp_store.upsert_curriculum_document({
        "doc_id": "doc_test",
        "programme_id": "prog_test",
        "academic_year": "2025-2026",
        "title": "Test Scheme",
        "original_url": "https://example.com/test.pdf"
    })
    temp_store.upsert_course_template({
        "template_id": "tpl_test",
        "doc_id": "doc_test",
        "programme_id": "prog_test",
        "academic_year": "2025-2026",
        "semester": "1"
    })
    temp_store.upsert_course({
        "course_id": "crs_test_1",
        "template_id": "tpl_test",
        "programme_id": "prog_test",
        "academic_year": "2025-2026",
        "semester": "1",
        "course_code": "CS101",
        "course_name": "Intro to CS",
        "credits": 4.0
    })

    files = exporter.export_all()
    assert Path(files["programmes_json"]).exists()
    assert Path(files["courses_json"]).exists()
    assert Path(files["courses_csv"]).exists()
