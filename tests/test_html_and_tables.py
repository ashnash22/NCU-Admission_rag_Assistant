"""
Unit tests for HTML extraction, table parsing, grouped headers, merged cells, and semantic mapping.
"""

import pytest
from bs4 import BeautifulSoup
from ingestion.html_extractor import HTMLExtractor
from ingestion.table_extractor import TableExtractor, ExtractedTable


def test_html_document_flow():
    html = """
    <html>
      <body>
        <h1>School of Engineering & Technology</h1>
        <p>Welcome to the School of Engineering.</p>
        <h2>Programmes Offered</h2>
        <ul>
          <li>BTech CSE</li>
          <li>BTech ECE</li>
        </ul>
        <h3>Eligibility</h3>
        <p>Minimum 50% in 10+2 with Physics and Mathematics.</p>
      </body>
    </html>
    """
    extractor = HTMLExtractor()
    soup = BeautifulSoup(html, "html.parser")
    text, tables = extractor.parse_document_flow(soup, "test_source")

    assert "SECTION 1: School of Engineering & Technology" in text
    assert "Welcome to the School of Engineering." in text
    assert "SECTION 2: Programmes Offered" in text
    assert "- BTech CSE" in text
    assert "SECTION 3: Eligibility" in text
    assert "Minimum 50% in 10+2" in text


def test_table_merged_cells_and_empty_cells():
    """Tests that colspan and rowspan do not cause column shift."""
    html = """
    <table>
      <thead>
        <tr>
          <th rowspan="2">Programme</th>
          <th colspan="2">Indian National</th>
          <th rowspan="2">NRI Annual</th>
        </tr>
        <tr>
          <th>Tuition</th>
          <th>Development</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td>BTech CSE</td>
          <td>2,62,000</td>
          <td>65,500</td>
          <td>4,68,000</td>
        </tr>
        <tr>
          <td>BDes</td>
          <td>1,50,000</td>
          <td></td>
          <td>3,00,000</td>
        </tr>
      </tbody>
    </table>
    """
    soup = BeautifulSoup(html, "html.parser")
    tbl_tag = soup.find("table")
    table = TableExtractor.parse_html_table(tbl_tag, "src_tbl_test")

    # Header hierarchy should have 2 rows
    assert len(table.header_hierarchy) == 2
    assert table.matrix[0][0] == "BTech CSE"
    assert table.matrix[0][1] == "2,62,000"
    assert table.matrix[0][2] == "65,500"
    assert table.matrix[0][3] == "4,68,000"

    # Empty cell preservation on row 2 col 2
    assert table.matrix[1][0] == "BDes"
    assert table.matrix[1][1] == "1,50,000"
    assert table.matrix[1][2] == ""  # Empty cell preserved, no shift!
    assert table.matrix[1][3] == "3,00,000"

    # Markdown export check
    md = table.to_markdown()
    assert "| BTech CSE" in md
    assert "| BDes" in md


def test_eligibility_extractor():
    html = """
    <div class="nav nav-pills">
      <a class="nav-link active" id="pills-pills-home-tab" href="#pills-pills-home">SCHOOL OF ENGINEERING & TECHNOLOGY</a>
    </div>
    <div class="tab-content">
      <div class="tab-pane active" id="pills-pills-home">
        <a class="nav-link active" href="#v-pills-home">BTech CSE</a>
        <div class="tab-pane active" id="v-pills-home">
          <p>Duration (4 Years)</p>
          <p>10+2 with 50% marks. Must qualify JEE Mains or CUET-UG.</p>
        </div>
      </div>
    </div>
    """
    extractor = HTMLExtractor()
    records, tables, text = extractor.extract_eligibility(html, "test_elig", "http://example.com/eligibility")

    assert len(records) >= 1
    rec = records[0]
    assert rec["school"] == "School of Engineering & Technology"
    assert rec["programme"] == "BTech CSE"
    assert rec["duration"] == "4 Years"
    assert rec["minimum_marks"] == "50%"
    assert "JEE Mains" in rec["entrance_exam"]
    assert "CUET-UG" in rec["entrance_exam"]


def test_fee_structure_extractor_and_arithmetic_check():
    html = """
    <select id="ddlstproduct">
      <option value="cse">BTech CSE</option>
      <option value="mca">MCA</option>
    </select>
    <div class="chilware1" id="cse">
      <div class="persemers1">2,62,000</div>
      <div class="persemers1">65,500</div>
      <div class="persemers1">3,27,500</div>
    </div>
    <div class="chilware1" id="mca">
      <div class="persemers1">1,00,000</div>
      <div class="persemers1">25,000</div>
      <div class="persemers1">1,25,000</div>
    </div>
    """
    extractor = HTMLExtractor()
    records, tables, text = extractor.extract_fee_structure(html, "test_fee", "http://example.com/fee")

    assert len(tables) == 1
    tbl = tables[0]
    # Check 2 rows in matrix
    assert len(tbl.matrix) == 2

    # Check tuition, dev, total annual
    cse_tuition = next(r for r in records if r["programme_code"] == "cse" and r["fee_component"] == "Tuition")
    cse_dev = next(r for r in records if r["programme_code"] == "cse" and r["fee_component"] == "Development")
    cse_tot = next(r for r in records if r["programme_code"] == "cse" and r["fee_component"] == "Total Annual")

    assert cse_tuition["amount_numeric"] == 262000
    assert cse_dev["amount_numeric"] == 65500
    assert cse_tot["amount_numeric"] == 327500
    assert cse_tot["verification_status"] == "verified"


def test_scholarship_conditions_association():
    """Test 12: Scholarship conditions associated with the correct award."""
    html = """
    <h2>Merit Scholarship Criteria</h2>
    <p>Eligible candidates for Academic Year 2026-27 receive fee concessions as per merit brackets.</p>
    <table>
      <thead>
        <tr>
          <th>Award Category</th>
          <th>CBSE 12th Board %</th>
          <th>Scholarship %</th>
          <th>Continuation Condition</th>
        </tr>
      </thead>
      <tbody>
        <tr>
          <td>Category A</td>
          <td>>= 95%</td>
          <td>100%</td>
          <td>Maintain CGPA >= 8.5 with no backlogs</td>
        </tr>
        <tr>
          <td>Category B</td>
          <td>90% - 94.9%</td>
          <td>50%</td>
          <td>Maintain CGPA >= 8.0 with no backlogs</td>
        </tr>
      </tbody>
    </table>
    """
    extractor = HTMLExtractor()
    records, tables, text = extractor.extract_scholarships(html, "test_scholarship_src", "http://example.com/scholarships")

    assert len(tables) == 1
    tbl = tables[0]
    assert len(tbl.matrix) == 2

    # Check that conditions and awards remain bound together in each record
    assert len(records) == 2
    rec_a = records[0]["row_data"]
    assert rec_a["Award Category"] == "Category A"
    assert rec_a["CBSE 12th Board %"] == ">= 95%"
    assert rec_a["Scholarship %"] == "100%"
    assert "Maintain CGPA >= 8.5" in rec_a["Continuation Condition"]

    rec_b = records[1]["row_data"]
    assert rec_b["Award Category"] == "Category B"
    assert rec_b["CBSE 12th Board %"] == "90% - 94.9%"
    assert rec_b["Scholarship %"] == "50%"
    assert "Maintain CGPA >= 8.0" in rec_b["Continuation Condition"]


def test_fee_structure_source_discovery(tmp_path):
    from ingestion.source_discovery import SourceDiscovery
    from ingestion.checkpoint_manager import CheckpointManager
    from ingestion.state_store import StateStore
    from ingestion.config import PipelineConfig

    cfg = PipelineConfig(base_output_dir=tmp_path / "raw")
    store = StateStore(tmp_path / "state.sqlite")
    mgr = CheckpointManager(store)
    discovery = SourceDiscovery(mgr, cfg)

    fee_sources = discovery.discover_fee_structure()
    source_ids = [s["source_id"] for s in fee_sources]

    assert "source_fee_structure_main" in source_ids
    assert "source_fee_pdf_soet" in source_ids
    assert "source_fee_pdf_som_cll" in source_ids
    assert "source_fee_pdf_sob" in source_ids
    assert "source_fee_pdf_sol" in source_ids
    assert "source_fee_pdf_cme" in source_ids
    assert "source_fee_pdf_phd" in source_ids
    assert len(fee_sources) == 7  # Exactly 1 HTML + 6 PDFs
