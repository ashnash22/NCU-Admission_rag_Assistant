"""
Tests for PDF processing, page counting, table extraction, multi-page continuation,
OCR fallback, and uncertainty flagging.
"""

from pathlib import Path
from PIL import Image
import pytest

fitz = pytest.importorskip("fitz", reason="PyMuPDF (fitz) not installed — PDF tests skipped")

from ingestion.ocr_processor import OCRProcessor
from ingestion.pdf_extractor import PDFExtractor
from ingestion.table_extractor import ExtractedTable, TableExtractor


@pytest.fixture
def sample_pdf(tmp_path: Path) -> Path:
    """Creates a synthetic multi-page PDF using PyMuPDF."""
    doc = fitz.open()

    # Page 1: Standard text
    p1 = doc.new_page()
    p1.insert_text((50, 50), "NCU Admission Policy 2026-27\nSection 1: General Requirements\nAll applicants must submit transcripts.")

    # Page 2: Table and amounts
    p2 = doc.new_page()
    p2.insert_text((50, 50), "Fee Structure Table\nTuition: 2,62,000 INR (100% merit scholarship available)")

    pdf_file = tmp_path / "test_policy.pdf"
    doc.save(str(pdf_file))
    doc.close()
    return pdf_file


def test_pdf_inspection_and_page_count(sample_pdf: Path):
    """Test 7: PDF page count and page-to-output mapping."""
    extractor = PDFExtractor()
    info = extractor.inspect_pdf(sample_pdf)
    assert info["is_valid"] is True
    assert info["page_count"] == 2


def test_pdf_extraction_reading_order_and_currency_percentage(sample_pdf: Path):
    """Test 7 & 10: Page to output mapping and currency/percentage preservation."""
    extractor = PDFExtractor()
    pages, tables, full_text = extractor.extract_pdf(sample_pdf, "test_pdf_src", "admission_policies")

    assert len(pages) == 2
    assert pages[0].has_text is True
    assert "Section 1: General Requirements" in pages[0].text
    # Currency and percentage preserved exactly
    assert "2,62,000 INR" in pages[1].text
    assert "100%" in pages[1].text
    assert "--- PAGE 1 OF 2 ---" in full_text
    assert "--- PAGE 2 OF 2 ---" in full_text


def test_multi_page_table_continuation():
    """Test 6: Multi-page table continuation merging."""
    # Page 1 Table fragment
    t1 = ExtractedTable(
        table_id="tbl_1",
        source_id="src_policy",
        page_number=1,
        table_index=1,
        title="Tuition Fees",
        headers=["Programme", "Tuition", "Total"],
        matrix=[["BTech CSE", "2,62,000", "3,27,500"]],
        normalized_rows=[{"Programme": "BTech CSE", "Tuition": "2,62,000", "Total": "3,27,500"}],
        footnotes=["Note 1: Non-refundable"]
    )

    # Page 2 Continuation fragment
    t2 = ExtractedTable(
        table_id="tbl_1_cont",
        source_id="src_policy",
        page_number=2,
        table_index=1,
        title="Tuition Fees (Contd.)",
        headers=["Programme", "Tuition", "Total"],
        matrix=[
            ["Programme", "Tuition", "Total"],  # Repeated header on page 2
            ["MCA", "1,52,400", "1,90,500"]
        ],
        normalized_rows=[{"Programme": "MCA", "Tuition": "1,52,400", "Total": "1,90,500"}],
        footnotes=["Note 2: Applicable for 2026-27"]
    )

    merged = TableExtractor.merge_continuation_tables(t1, t2)
    assert len(merged.matrix) == 2  # Repeated header discarded, only data rows
    assert merged.matrix[0][0] == "BTech CSE"
    assert merged.matrix[1][0] == "MCA"
    assert len(merged.footnotes) == 2
    assert "Note 1: Non-refundable" in merged.footnotes
    assert "Note 2: Applicable for 2026-27" in merged.footnotes



def test_scanned_page_ocr_fallback():
    """Test 8: Scanned-page OCR fallback when binary is absent."""
    from unittest.mock import patch

    with patch("shutil.which", return_value=None):
        ocr = OCRProcessor(tesseract_cmd="non_existent_binary_xyz_123")

        assert ocr.is_available is False

        img = Image.new("RGB", (100, 100), color=(255, 255, 255))
        res = ocr.process_image(img)

        assert res["status"] == "UNAVAILABLE"
        assert "Tesseract OCR binary not found" in res["error"]



def test_ocr_uncertainty_flags():
    """Test 9: OCR uncertainty flags for low-confidence numbers or tokens."""
    ocr = OCRProcessor(min_confidence=75.0)

    # Mock pytesseract response with low confidence on currency number
    from unittest.mock import patch, MagicMock
    with patch("pytesseract.image_to_data") as mock_data, \
         patch("pytesseract.image_to_string") as mock_str:

        ocr._is_available = True
        mock_data.return_value = {
            "text": ["Fee:", "2,62,000", "INR"],
            "conf": ["95", "45", "90"],  # "2,62,000" has low confidence 45 < 75
            "left": [0, 50, 100],
            "top": [0, 0, 0],
            "width": [40, 40, 40],
            "height": [15, 15, 15]
        }
        mock_str.return_value = "Fee: 2,62,000 INR"

        img = Image.new("RGB", (100, 100), color=(255, 255, 255))
        res = ocr.process_image(img)

        assert res["status"] == "SUCCESS"
        assert res["needs_review"] is True
        assert len(res["ambiguous_tokens"]) >= 1
        assert res["ambiguous_tokens"][0]["token"] == "2,62,000"
        assert res["ambiguous_tokens"][0]["reason"] == "low_confidence_numeric"


def test_pdf_fee_table_and_record_extraction(tmp_path: Path):
    """Test PDF table extraction for detailed fee structure and structured record generation."""
    extractor = PDFExtractor()

    # Create synthetic PDF with fee table
    doc = fitz.open()
    page = doc.new_page()

    # Table text
    table_lines = [
        "School of Engineering and Technology",
        "Fee Structure for 4 years of BTech CSE",
        "2026-2030",
        "Fee Break-up | Semester-1 | Semester-2",
        "Tuition fee | 131000 | 131000",
        "Development Fee | 32750 | 32750",
        "Refundable Caution Money deposit | 10000 | 0",
        "Total Fee (Semester-wise) | 173750 | 163750",
        "Total Annual Fee | 337500 | "
    ]
    page.insert_text((50, 50), "\n".join(table_lines))
    pdf_path = tmp_path / "test_soet_fee.pdf"
    doc.save(str(pdf_path))
    doc.close()

    # Synthetic mock of table structure
    from ingestion.table_extractor import ExtractedTable
    tbl = ExtractedTable(
        table_id="source_fee_pdf_soet_p1_tbl_1",
        source_id="source_fee_pdf_soet",
        page_number=1,
        table_index=1,
        title="School of Engineering and Technology - Fee Structure for 4 years of BTech CSE - 2026-2030",
        headers=["Fee Break-up", "Semester-1", "Semester-2"],
        matrix=[
            ["Tuition fee", "131000", "131000"],
            ["Development Fee", "32750", "32750"],
            ["Refundable Caution Money deposit", "10000", "0"],
            ["Total Fee (Semester-wise)", "173750", "163750"],
            ["Total Annual Fee", "337500", ""]
        ],
        normalized_rows=[
            {"Fee Break-up": "Tuition fee", "Semester-1": "131000", "Semester-2": "131000"},
            {"Fee Break-up": "Development Fee", "Semester-1": "32750", "Semester-2": "32750"},
            {"Fee Break-up": "Refundable Caution Money deposit", "Semester-1": "10000", "Semester-2": "0"},
            {"Fee Break-up": "Total Fee (Semester-wise)", "Semester-1": "173750", "Semester-2": "163750"},
            {"Fee Break-up": "Total Annual Fee", "Semester-1": "337500", "Semester-2": ""}
        ]
    )

    records = extractor.extract_table_records([tbl], "source_fee_pdf_soet", "fee_structure")
    assert len(records) > 0

    # Verify Tuition for Semester-1 and Semester-2
    sem1_tuition = next(r for r in records if r["fee_component"] == "Tuition fee" and r["fee_period"] == "Semester-1")
    assert sem1_tuition["amount_numeric"] == 131000
    assert sem1_tuition["programme"] == "4 years of BTech CSE"
    assert sem1_tuition["school"] == "School of Engineering and Technology"

    # Verify Total Annual Fee
    annual_fee = next(r for r in records if r["fee_component"] == "Total Annual Fee" and r["fee_period"] == "Semester-1")
    assert annual_fee["amount_numeric"] == 337500
    assert annual_fee["fee_type"] == "total"

