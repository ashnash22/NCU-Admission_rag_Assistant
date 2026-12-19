"""
Command-line interface and orchestrator for NCU data ingestion pipeline.
"""

import argparse
import json
import logging
import sys
import time
from pathlib import Path
from typing import Any, Dict, List, Optional
from urllib.parse import urlparse

import requests

from ingestion.checkpoint_manager import CheckpointManager
from ingestion.config import PipelineConfig, default_config
from ingestion.curriculum_extractor import CurriculumExtractor
from ingestion.html_extractor import HTMLExtractor
from ingestion.ocr_processor import OCRProcessor
from ingestion.output_exporter import OutputExporter
from ingestion.output_writer import OutputWriter
from ingestion.pdf_extractor import PDFExtractor
from ingestion.programme_crawler import ProgrammeCrawler
from ingestion.requirement_grouper import RequirementGrouper
from ingestion.source_discovery import SourceDiscovery
from ingestion.state_store import StateStore
from ingestion.validators import DataValidator

logging.basicConfig(
    level=logging.INFO,
    format="[%(asctime)s] [%(levelname)s] %(name)s: %(message)s"
)
logger = logging.getLogger("ingestion")


class IngestionEngine:
    def __init__(self, config: Optional[PipelineConfig] = None):
        self.config = config or default_config
        self.config.ensure_directories()
        self.store = StateStore(self.config.db_path)
        self.checkpoint = CheckpointManager(self.store)
        self.discovery = SourceDiscovery(self.checkpoint, self.config)
        self.ocr = OCRProcessor(self.config.tesseract_cmd, self.config.min_ocr_confidence)
        self.html_extractor = HTMLExtractor()
        self.pdf_extractor = PDFExtractor(self.ocr)
        self.writer = OutputWriter(self.config)
        self.validator = DataValidator(self.store)
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": self.config.user_agent})
        self.programme_crawler = ProgrammeCrawler(self.store, self.config)
        self.curriculum_extractor = CurriculumExtractor(self.store, self.ocr)
        self.requirement_grouper = RequirementGrouper(self.store)
        self.exporter = OutputExporter(self.store, self.config)

    def run_dry_run(self, category: str) -> None:
        logger.info(f"--- RUNNING DRY-RUN INVENTORY FOR CATEGORY: {category} ---")
        discovered = self.discovery.discover_all(category)
        print(f"\nDiscovered {len(discovered)} sources for category '{category}':\n")
        print(f"{'Source ID':<30} | {'Type':<6} | {'Title / Target':<40}")
        print("-" * 80)
        for s in discovered:
            title = s.get("source_title") or s.get("original_url")
            print(f"{s['source_id']:<30} | {s['source_type']:<6} | {title[:38]:<40}")
        print("\nDry-run complete. No data extracted or written.")

    def run_status(self) -> None:
        summary = self.checkpoint.get_summary()
        print("\n================= NCU-GUIDE PIPELINE STATUS =================")
        print(f"Total Sources Discovered : {summary['total_sources']}")
        print(f"Total Records Extracted  : {summary['total_records']}")
        print(f"Total Tables Extracted   : {summary['total_tables']}")
        print(f"Total PDF Pages          : {summary['total_pages']} (Scanned: {summary['scanned_pages']}, OCR: {summary['ocr_pages']})")
        print(f"Total Errors Recorded    : {summary['total_errors']}")
        print("-------------------------------------------------------------")
        print("Breakdown by Category & Extraction Status:")
        for cat, statuses in summary["by_category"].items():
            status_str = ", ".join(f"{st}: {count}" for st, count in statuses.items())
            print(f"  * {cat:<22}: {status_str}")
        print("=============================================================\n")

    def run_validate(self) -> None:
        logger.info("Running validation checks across all sources and tables...")
        report = self.validator.generate_full_report()
        self.writer.atomic_write_json(self.config.validation_report_path, report)
        print("\n================= VALIDATION REPORT =================")
        print(f"Generated at            : {report['generated_at']}")
        print(f"Discovered Sources      : {report['total_discovered_sources']}")
        print(f"Validated Sources       : {report['sources_validated']}")
        print(f"Needs Review            : {report['sources_needing_review']}")
        print(f"Failed Sources          : {report['sources_failed']}")
        print(f"Is Dataset Complete     : {'YES' if report['is_complete'] else 'NO (Pending items remain)'}")
        if report["source_issues"]:
            print("\nIssues Identified:")
            for issue in report["source_issues"][:10]:
                print(f"  - [{issue['status']}] {issue['source_id']}: {', '.join(issue['issues'])}")
        print(f"\nFull report written to: {self.config.validation_report_path}")
        print("=====================================================\n")

    def process_html_source(self, source: Dict[str, Any], resume: bool = True) -> bool:
        source_id = source["source_id"]
        category = source["category"]
        url = source["original_url"]

        try:
            resp = self.session.get(url, timeout=self.config.request_timeout_seconds)
            if resp.status_code != 200:
                self.checkpoint.mark_failed(source_id, f"HTTP {resp.status_code}", category, "fetch")
                return False

            html_text = resp.text
            content_hash = self.checkpoint.compute_hash(resp.content)

            should_proc, reason = self.checkpoint.should_process_source(source_id, content_hash, resume)
            if not should_proc:
                logger.info(f"Skipping HTML source {source_id}: {reason}")
                return True

            self.checkpoint.mark_extracting(source_id)

            # Route by category
            if category == "eligibility":
                records, tables, content_txt = self.html_extractor.extract_eligibility(html_text, source_id, url)
            elif category == "fee_structure":
                records, tables, content_txt = self.html_extractor.extract_fee_structure(html_text, source_id, url)
            elif category == "scholarships":
                records, tables, content_txt = self.html_extractor.extract_scholarships(html_text, source_id, url)
            else:
                content_txt, tables = self.html_extractor.parse_document_flow(BeautifulSoup(html_text, "html.parser"), source_id)
                records = []

            # Save records into state store
            for r in records:
                self.store.record_extracted_item(r)
            for t in tables:
                self.store.record_table(t.to_dict())

            # Save source TXT
            source["retrieved_at"] = self.store.now_iso()
            source["extraction_method"] = "html_parser"
            self.writer.save_source_output(category, source_id, source, content_txt, records, tables)

            # Update status in DB
            self.checkpoint.mark_downloaded(source_id, "", content_hash, resp.status_code, "text/html", resp.url)
            self.checkpoint.mark_extracted(source_id, validation_status="VALIDATED")
            logger.info(f"Extracted HTML source {source_id}: {len(records)} records, {len(tables)} tables")
            return True

        except Exception as e:
            logger.error(f"Failed processing HTML source {source_id}: {e}")
            self.checkpoint.mark_failed(source_id, str(e), category, "html_extract")
            return False

    def process_pdf_source(self, source: Dict[str, Any], resume: bool = True) -> bool:
        source_id = source["source_id"]
        category = source["category"]
        url = source["original_url"]
        cat_dir = self.config.get_category_dir(category)

        # Determine download path
        filename = Path(urlparse(url).path).name or f"{source_id}.pdf"
        download_path = cat_dir / "sources" / filename

        try:
            # Download file
            resp = self.session.get(url, timeout=self.config.request_timeout_seconds, stream=True)
            if resp.status_code != 200:
                # If SOB policy 404, try relocation link
                if "SOB-Policy" in url and resp.status_code == 404:
                    alt_url = "https://schoolofbusiness.ncuindia.edu/wp-content/uploads/2026/09/Admission-Policy-SOB-2026.pdf"
                    logger.info(f"Attempting relocated SOB policy at {alt_url}")
                    resp = self.session.get(alt_url, timeout=self.config.request_timeout_seconds, stream=True)
                    if resp.status_code == 200:
                        url = alt_url

                if resp.status_code != 200:
                    self.checkpoint.mark_failed(source_id, f"HTTP {resp.status_code} on download", category, "pdf_download")
                    return False

            content_bytes = resp.content
            content_hash = self.checkpoint.compute_hash(content_bytes)

            should_proc, reason = self.checkpoint.should_process_source(source_id, content_hash, resume)
            if not should_proc:
                logger.info(f"Skipping PDF source {source_id}: {reason}")
                return True

            # Save file atomically
            tmp_download = download_path.with_suffix(".tmp")
            with open(tmp_download, "wb") as f:
                f.write(content_bytes)
            import os
            os.replace(tmp_download, download_path)

            self.checkpoint.mark_downloaded(
                source_id=source_id,
                download_path=str(download_path),
                content_hash=content_hash,
                http_status=resp.status_code,
                content_type=resp.headers.get("content-type", "application/pdf"),
                final_url=resp.url
            )
            self.checkpoint.mark_extracting(source_id)

            # Extract PDF content
            page_results, tables, content_txt = self.pdf_extractor.extract_pdf(download_path, source_id, category)

            # Clear any previously extracted records/tables/pages for this source to ensure clean state
            self.store.clear_source_data(source_id)

            # Record pages and tables into SQLite
            any_review = False
            for pr in page_results:
                page_data = {
                    "page_id": f"{source_id}_p{pr.page_number}",
                    "source_id": source_id,
                    "page_number": pr.page_number,
                    "extraction_status": "NEEDS_REVIEW" if pr.needs_review else "EXTRACTED",
                    "has_text": 1 if pr.has_text else 0,
                    "is_scanned": 1 if pr.is_scanned else 0,
                    "ocr_applied": 1 if pr.ocr_applied else 0,
                    "ocr_status": pr.ocr_status,
                    "confidence": pr.confidence,
                    "error_message": pr.error,
                    "extracted_text_path": None
                }
                self.store.record_page(page_data)
                if pr.needs_review:
                    any_review = True

            for t in tables:
                self.store.record_table(t.to_dict())

            # Extract structured granular records from PDF tables (e.g. fee components per semester)
            pdf_records = self.pdf_extractor.extract_table_records(tables, source_id, category)
            for r in pdf_records:
                self.store.record_extracted_item(r)

            # Save source TXT
            source["retrieved_at"] = self.store.now_iso()
            source["extraction_method"] = "pymupdf_pdf_parser"
            self.writer.save_source_output(category, source_id, source, content_txt, pdf_records, tables)

            if any_review:
                self.checkpoint.mark_needs_review(source_id, "Scanned page or uncertain OCR values", category)
            else:
                self.checkpoint.mark_extracted(source_id, validation_status="VALIDATED")

            logger.info(f"Extracted PDF source {source_id}: {len(page_results)} pages, {len(tables)} tables, {len(pdf_records)} records")
            return True

        except Exception as e:
            logger.error(f"Failed processing PDF source {source_id}: {e}")
            self.checkpoint.mark_failed(source_id, str(e), category, "pdf_extract")
            return False

    def execute_curriculum_pipeline(self, resume: bool = True) -> None:
        logger.info("=== STARTING NCU PROGRAMMES & CURRICULUM PIPELINE ===")
        # 1. Discover programmes from navigation mega-menu
        discovered_progs = self.programme_crawler.discover_mega_menu_programmes(use_browser=True)
        logger.info(f"Discovered {len(discovered_progs)} programmes under School of Engineering & Technology")

        scraped_programmes = []
        # 2. Scrape each programme webpage
        for p_info in discovered_progs:
            p_data = self.programme_crawler.scrape_programme_page(p_info)
            if p_data:
                scraped_programmes.append(p_data)
                self.store.upsert_programme(p_data)
                for spec in p_data.get("specializations", []):
                    self.store.upsert_specialization({
                        "spec_id": f"spec_{p_data['programme_id']}_{self.programme_crawler.slugify(spec)}",
                        "programme_id": p_data["programme_id"],
                        "specialization_name": spec,
                        "description": f"Specialization track in {spec}"
                    })
                if p_data.get("fee_text"):
                    self.store.upsert_fee_record({
                        "fee_id": f"fee_{p_data['programme_id']}",
                        "programme_id": p_data["programme_id"],
                        "school_id": p_data["school_id"],
                        "academic_year": "2026-27",
                        "caution_money": p_data.get("caution_money", 10000.0),
                        "hostel_fee": p_data.get("hostel_fee", 85000.0),
                        "raw_text": p_data.get("fee_text"),
                        "source_url": p_data["page_url"]
                    })
                for s_idx, schol in enumerate(p_data.get("scholarships", [])):
                    self.store.upsert_scholarship_rule({
                        "scholarship_id": f"schol_{p_data['programme_id']}_{s_idx+1}",
                        "programme_id": p_data["programme_id"],
                        "school_id": p_data["school_id"],
                        "scholarship_type": "Merit / Score Based",
                        "percentage_discount": schol["percentage"],
                        "eligibility_criteria": schol["criteria"],
                        "raw_text": f"{schol['percentage']}% discount for {schol['criteria']}",
                        "source_url": p_data["page_url"]
                    })

        # 3. Normalize requirement groups and programme mappings
        self.requirement_grouper.normalize_and_group(scraped_programmes)

        # 4. Download curriculum documents and extract course-template tables
        downloaded_count = 0
        extracted_tables_count = 0
        extracted_courses_count = 0

        for p_data in scraped_programmes:
            p_id = p_data["programme_id"]
            docs = p_data.get("curriculum_docs", [])
            for doc in docs:
                doc_rec = self.programme_crawler.download_curriculum_document(p_id, doc)
                if doc_rec.get("extraction_status") == "DOWNLOADED" and doc_rec.get("file_path"):
                    downloaded_count += 1
                    pdf_file = Path(doc_rec["file_path"])
                    if pdf_file.exists():
                        tpls, courses = self.curriculum_extractor.extract_from_pdf(pdf_file, doc_rec)
                        extracted_tables_count += len(tpls)
                        extracted_courses_count += len(courses)
                        doc_rec["extraction_status"] = "EXTRACTED"
                        self.store.upsert_curriculum_document(doc_rec)

        # 5. Export structured JSON and CSV datasets
        export_files = self.exporter.export_all()
        logger.info(f"Exported curriculum datasets: {export_files}")
        logger.info(
            f"Pipeline complete: {len(scraped_programmes)} programmes scraped, "
            f"{downloaded_count} PDFs downloaded, {extracted_tables_count} semester templates, "
            f"{extracted_courses_count} courses extracted."
        )

    def execute_category(self, category: str, resume: bool = True) -> None:
        if category in ("curriculum", "programmes"):
            self.execute_curriculum_pipeline(resume=resume)
            return

        logger.info(f"=== STARTING INGESTION FOR CATEGORY: {category.upper()} (Resume={resume}) ===")

        # 1. Discover sources
        discovered = self.discovery.discover_all(category)
        logger.info(f"Found {len(discovered)} sources for {category}")

        # 2. Process each source
        for src in discovered:
            stype = src.get("source_type")
            sid = src["source_id"]
            logger.info(f"Processing source [{stype}]: {sid}")

            if stype == "HTML":
                self.process_html_source(src, resume=resume)
            elif stype == "PDF":
                self.process_pdf_source(src, resume=resume)
            else:
                logger.warning(f"Unknown source type {stype} for {sid}")

            time.sleep(self.config.request_delay_seconds)

        # 3. Assemble category outputs
        cat_sources = self.store.get_sources_by_category(category)
        cat_records = self.store.get_records_by_category(category)
        cat_tables = []
        for s in cat_sources:
            cat_tables.extend(self.store.get_tables_by_source(s["source_id"]))

        out_files = self.writer.assemble_category_outputs(category, cat_sources, cat_records, cat_tables)

        # Assemble dedicated structured JSON for admission policies
        if category == "admission_policies":
            combined_structured = {
                "metadata": {
                    "category": "admission_policies",
                    "generated_at": self.store.now_iso(),
                    "total_sources": len(cat_sources),
                    "total_programmes": len(cat_records)
                },
                "shared_requirement_groups": [],
                "programmes": cat_records,
                "reconciliations": [],
                "uncertainty_flags": []
            }
            seen_groups = set()
            for pdata in getattr(self.pdf_extractor, "_last_policy_data", {}).values():
                for grp in pdata.get("shared_requirement_groups", []):
                    if grp["group_id"] not in seen_groups:
                        seen_groups.add(grp["group_id"])
                        combined_structured["shared_requirement_groups"].append(grp)
                combined_structured["reconciliations"].extend(pdata.get("reconciliations", []))
                combined_structured["uncertainty_flags"].extend(pdata.get("uncertainty_flags", []))

            structured_file = self.config.get_category_dir("admission_policies") / "admission_policies_structured.json"
            self.writer.atomic_write_json(structured_file, combined_structured)
            out_files["structured_json"] = structured_file

        logger.info(f"Generated category outputs for {category}:")
        for k, v in out_files.items():
            logger.info(f"  {k}: {v}")

        # 4. Update source registry in shared dir
        all_sources = self.store.get_sources_by_category("all")
        self.writer.atomic_write_jsonl(self.config.registry_path, all_sources)

    def execute(self, category: str, resume: bool = True, source_id: Optional[str] = None) -> None:
        cats = [category] if category != "all" else ["eligibility", "admission_policies", "fee_structure", "scholarships", "curriculum"]

        for cat in cats:
            if source_id:
                src = self.store.get_source(source_id)
                if src:
                    stype = src.get("source_type")
                    if stype == "HTML":
                        self.process_html_source(src, resume=resume)
                    elif stype == "PDF":
                        self.process_pdf_source(src, resume=resume)
            else:
                self.execute_category(cat, resume=resume)

        # Run validation and summary
        self.run_validate()
        self.run_status()


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="NCU-Guide Data Ingestion & Extraction Engine")
    parser.add_argument(
        "--category",
        choices=["eligibility", "admission_policies", "fee_structure", "scholarships", "programmes", "curriculum", "all"],
        help="Category to execute"
    )
    parser.add_argument("--source-id", type=str, help="Optional specific source ID to execute")
    parser.add_argument("--resume", action="store_true", help="Resume from last checkpoint, skipping unchanged items")
    parser.add_argument("--dry-run", action="store_true", help="Discover and inventory sources without extracting")
    parser.add_argument("--status", action="store_true", help="Print current pipeline status and summary")
    parser.add_argument("--validate", action="store_true", help="Run validation checks and generate validation report")
    return parser


def main() -> None:
    parser = build_parser()
    args = parser.parse_args()

    engine = IngestionEngine()

    if args.status:
        engine.run_status()
        sys.exit(0)

    if args.validate:
        engine.run_validate()
        sys.exit(0)

    if not args.category:
        parser.print_help()
        sys.exit(1)

    if args.dry_run:
        engine.run_dry_run(args.category)
        sys.exit(0)

    engine.execute(args.category, resume=args.resume, source_id=args.source_id)


if __name__ == "__main__":
    main()
