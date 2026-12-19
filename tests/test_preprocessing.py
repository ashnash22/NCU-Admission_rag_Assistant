"""
Unit and Integration Test Suite for NCU Admission Assistant Preprocessing Pipeline.
Tests:
- Text cleaner (Unicode NFC, ligatures, HTML entities, hyphenation, broken sentences)
- Text normalizer (Currency, academic year, percentage ranges)
- Course alias resolver & entity normalizer
- Safe loader sandboxing
- Duplicate detector
- Consistency validator & conflict tracking
- Quality checker & mathematical scoring
"""

import pytest
from pathlib import Path

from preprocessing.text_cleaner import TextCleaner
from preprocessing.text_normalizer import TextNormalizer
from preprocessing.course_aliases import CourseAliasResolver
from preprocessing.entity_normalizer import EntityNormalizer
from preprocessing.loader import DatasetLoader
from preprocessing.metadata_extractor import MetadataExtractor, NormalizedRecord
from preprocessing.duplicate_detector import DuplicateDetector
from preprocessing.consistency_validator import ConsistencyValidator
from preprocessing.quality_checker import QualityChecker

# ------------------------------------------------------------------------------
# 1. Text Cleaner Tests
# ------------------------------------------------------------------------------
class TestTextCleaner:
    @pytest.fixture
    def cleaner(self):
        return TextCleaner()

    def test_unicode_nfc_normalization(self, cleaner):
        # Combining character vs precomposed
        decomposed = "e\u0301"  # é decomposed
        normalized = cleaner.normalize_unicode(decomposed)
        assert normalized == "é"
        assert len(normalized) == 1

    def test_ligature_expansion(self, cleaner):
        raw_text = "The eﬀort was made for oﬃcial aﬃliation and ﬂexibility."
        cleaned = cleaner.replace_ligatures(raw_text)
        assert "effort" in cleaned
        assert "official" in cleaned
        assert "affiliation" in cleaned
        assert "flexibility" in cleaned
        assert "ﬀ" not in cleaned

    def test_html_entity_decoding(self, cleaner):
        raw = "Tuition &amp; Fees &quot;Approved&quot; &lt;2026&gt;"
        cleaned = cleaner.decode_html_entities(raw)
        assert cleaned == 'Tuition & Fees "Approved" <2026>'

    def test_hyphenated_line_break_repair(self, cleaner):
        raw = "This rule is appli-\ncable to all candidates."
        repaired = cleaner.repair_hyphenated_breaks(raw)
        assert "applicable to all candidates." in repaired

    def test_broken_sentence_repair(self, cleaner):
        raw = "Candidates must have completed their Class 12\nexamination from a recognized board."
        repaired = cleaner.repair_broken_sentences(raw)
        assert "Class 12 examination from a recognized board." in repaired

    def test_isolated_page_number_cleaning(self, cleaner):
        lines = [
            "--- PAGE 2 OF 30 ---",
            "2",
            "# Admission Policy"
        ]
        cleaned = cleaner.clean_isolated_page_artifacts(lines)
        assert "2" not in cleaned
        assert "# Admission Policy" in cleaned

# ------------------------------------------------------------------------------
# 2. Text Normalizer Tests
# ------------------------------------------------------------------------------
class TestTextNormalizer:
    @pytest.fixture
    def normalizer(self):
        return TextNormalizer()

    def test_currency_parsing_formats(self, normalizer):
        # INR 1,00,000
        res1 = normalizer.parse_currency("INR 1,00,000")
        assert res1["amount"] == 100000
        assert res1["canonical_display"] == "100000 INR"

        # Rs. 2,62,000/-
        res2 = normalizer.parse_currency("Rs. 2,62,000/-")
        assert res2["amount"] == 262000

        # ₹ 65,500
        res3 = normalizer.parse_currency("₹ 65,500")
        assert res3["amount"] == 65500

    def test_academic_year_normalization(self, normalizer):
        res1 = normalizer.parse_academic_year("2026-27")
        assert res1["canonical_year"] == "2026-27"

        res2 = normalizer.parse_academic_year("Academic Year 2026–2027")
        assert res2["canonical_year"] == "2026-27"

    def test_percentage_range_preservation(self, normalizer):
        # Exact range preservation: 90%–94.99% must NOT become 90%-95%
        res = normalizer.parse_percentage_range("90%–94.99%")
        assert res is not None
        assert res["min_percentage"] == 90.0
        assert res["max_percentage"] == 94.99
        assert res["canonical_range"] == "90%-94.99%"

        # 95% and above
        res_above = normalizer.parse_percentage_range("95% and above")
        assert res_above["min_percentage"] == 95.0
        assert res_above["max_percentage"] == 100.0

# ------------------------------------------------------------------------------
# 3. Course Alias Resolver Tests
# ------------------------------------------------------------------------------
class TestCourseAliases:
    @pytest.fixture
    def resolver(self):
        return CourseAliasResolver()

    def test_btech_cse_alias_resolution(self, resolver):
        assert resolver.resolve("B.Tech CSE") == "BTech CSE"
        assert resolver.resolve("B Tech Computer Science and Engineering") == "BTech CSE"
        assert resolver.resolve("Bachelor of Technology (BTech) in Computer Science and Engineering (CSE)") == "BTech CSE"

    def test_btech_ece_alias_resolution(self, resolver):
        assert resolver.resolve("B.Tech ECE") == "BTech ECE"
        assert resolver.resolve("BTech ECE (Semiconductor)") == "BTech ECE"

    def test_law_and_mgmt_alias_resolution(self, resolver):
        assert resolver.resolve("BBA-LL.B (Hons)") == "BBA-LL.B (Hons)"
        assert resolver.resolve("MBA") == "MBA"

    def test_alias_export(self, resolver):
        mapping = resolver.export_alias_json()
        assert "BTech CSE" in mapping
        assert len(mapping["BTech CSE"]) > 5

# ------------------------------------------------------------------------------
# 4. Safe Loader Sandboxing Tests
# ------------------------------------------------------------------------------
class TestSafeLoader:
    def test_sandboxing_rejects_forbidden_sources(self):
        loader = DatasetLoader("data/ncu_raw")
        with pytest.raises(PermissionError):
            loader._validate_path_safety(Path("sources/brochure.pdf"))

        with pytest.raises(PermissionError):
            loader._validate_path_safety(Path("data/ncu_raw/sample.html"))

    def test_sandboxing_rejects_invalid_category(self):
        loader = DatasetLoader("data/ncu_raw")
        with pytest.raises(ValueError):
            loader.load_category("unauthorized_category")

# ------------------------------------------------------------------------------
# 5. Duplicate Detector Tests
# ------------------------------------------------------------------------------
class TestDuplicateDetector:
    @pytest.fixture
    def detector(self):
        return DuplicateDetector(near_duplicate_threshold=0.85)

    def test_near_duplicate_detection(self, detector):
        rec1 = NormalizedRecord(
            document_id="doc_1",
            category="ADMISSION_POLICIES",
            source_file="source_policy_soet.txt",
            source_section="Refund Rules",
            content_type="policy_refund",
            original_content="Refund of fees is governed strictly by UGC notification norms. In case of withdrawal 15 days before deadline, 100% refund is issued minus deduction of Rs 1000.",
            normalized_content="Refund of fees is governed strictly by UGC notification norms. In case of withdrawal 15 days before deadline, 100% refund is issued minus deduction of Rs 1000."
        )
        rec2 = NormalizedRecord(
            document_id="doc_2",
            category="ADMISSION_POLICIES",
            source_file="source_policy_sob.txt",
            source_section="Refund Schedule",
            content_type="policy_refund",
            original_content="Refund of fees is governed strictly by UGC notification rules. In case of withdrawal 15 days before deadline, 100% refund is issued minus processing deduction of Rs 1000.",
            normalized_content="Refund of fees is governed strictly by UGC notification rules. In case of withdrawal 15 days before deadline, 100% refund is issued minus processing deduction of Rs 1000."
        )
        near_dups = detector.detect_near_duplicates([rec1, rec2])
        assert len(near_dups) == 1
        assert near_dups[0].similarity_score >= 0.85
        assert near_dups[0].recommended_action == "shared_institutional_clause"

# ------------------------------------------------------------------------------
# 6. Consistency Validator Tests
# ------------------------------------------------------------------------------
class TestConsistencyValidator:
    @pytest.fixture
    def validator(self):
        return ConsistencyValidator()

    def test_fee_arithmetic_validation(self, validator):
        # Arithmetically mismatched record
        rec_bad = NormalizedRecord(
            document_id="fee_bad_01",
            category="FEE_STRUCTURE",
            source_file="test_fees.txt",
            source_section="Engineering Fees",
            content_type="fee_selector_item",
            original_content="...",
            normalized_content="...",
            attributes={
                "tuition_fee_inr": 200000,
                "development_fee_inr": 50000,
                "total_annual_fee_inr": 300000  # Error: 200k + 50k != 300k
            }
        )
        conflicts = validator.validate_fee_arithmetic([rec_bad])
        assert len(conflicts) == 1
        assert conflicts[0].conflict_type == "arithmetic_error"

    def test_cross_document_fee_conflict_retains_both(self, validator):
        rec_policy = NormalizedRecord(
            document_id="policy_soet_01",
            category="ADMISSION_POLICIES",
            programme="BTech CSE",
            source_file="source_policy_soet.txt",
            source_section="Table 15.1",
            content_type="policy_fee_structure",
            original_content="...",
            normalized_content="...",
            attributes={
                "extracted_fees": {"BTech CSE": 295000}
            }
        )
        rec_fee_main = NormalizedRecord(
            document_id="fee_selector_01",
            category="FEE_STRUCTURE",
            programme="BTech CSE",
            source_file="source_fee_structure_main.txt",
            source_section="BTech CSE Fee",
            content_type="fee_selector_item",
            original_content="...",
            normalized_content="...",
            attributes={
                "total_annual_fee_inr": 327500
            }
        )
        conflicts = validator.validate_cross_document_fee_conflicts([rec_policy, rec_fee_main])
        assert len(conflicts) == 1
        assert conflicts[0].conflict_type == "fee_mismatch"
        assert len(conflicts[0].sources_involved) == 2  # Both sources retained!

# ------------------------------------------------------------------------------
# 7. Quality Checker Tests
# ------------------------------------------------------------------------------
class TestQualityChecker:
    @pytest.fixture
    def checker(self):
        return QualityChecker()

    def test_perfect_record_passes(self, checker):
        rec = NormalizedRecord(
            document_id="perfect_01",
            category="ELIGIBILITY",
            school="School of Engineering and Technology",
            programme="BTech CSE",
            academic_year="2026-27",
            source_file="source_eligibility_main.txt",
            source_section="BTech CSE Criteria",
            content_type="eligibility_rule",
            original_content="Candidates must have passed 10+2 from CBSE or recognized board.",
            normalized_content="Candidates must have passed 10+2 from CBSE or recognized board."
        )
        res = checker.check_record(rec, known_conflicts=[], known_duplicates=[])
        assert res.quality_score >= 95.0
        assert res.status == "PASSED"

    def test_missing_metadata_deduction(self, checker):
        rec = NormalizedRecord(
            document_id="incomplete_01",
            category="ELIGIBILITY",
            school=None,
            programme=None,
            academic_year="",
            source_file="test.txt",
            source_section="",
            content_type="eligibility_rule",
            original_content="Some rule text.",
            normalized_content="Some rule text."
        )
        res = checker.check_record(rec, known_conflicts=[], known_duplicates=[])
        assert res.quality_score < 70.0
        assert res.status == "FAILED"
        assert "missing_metadata" in res.deductions

