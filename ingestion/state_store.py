"""
Durable SQLite state store for the NCU-Guide ingestion pipeline.
"""

import json
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple


class StateStore:
    def __init__(self, db_path: Path):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_db()

    def _get_connection(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path), timeout=30.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        conn.execute("PRAGMA synchronous=NORMAL;")
        return conn

    def _init_db(self) -> None:
        with self._get_connection() as conn:
            conn.executescript("""
            CREATE TABLE IF NOT EXISTS sources (
                source_id TEXT PRIMARY KEY,
                category TEXT NOT NULL,
                original_url TEXT NOT NULL,
                final_url TEXT,
                source_type TEXT NOT NULL,
                source_title TEXT,
                school TEXT,
                programme TEXT,
                academic_year TEXT,
                discovery_method TEXT,
                retrieved_at TEXT,
                http_status INTEGER,
                content_type TEXT,
                content_hash TEXT,
                download_path TEXT,
                extraction_status TEXT NOT NULL,
                validation_status TEXT DEFAULT 'pending',
                retry_count INTEGER DEFAULT 0,
                last_error TEXT,
                discovered_from_url TEXT,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE INDEX IF NOT EXISTS idx_sources_category ON sources(category);
            CREATE INDEX IF NOT EXISTS idx_sources_status ON sources(extraction_status);

            CREATE TABLE IF NOT EXISTS pages (
                page_id TEXT PRIMARY KEY,
                source_id TEXT NOT NULL,
                page_number INTEGER NOT NULL,
                extraction_status TEXT NOT NULL,
                has_text INTEGER DEFAULT 1,
                is_scanned INTEGER DEFAULT 0,
                ocr_applied INTEGER DEFAULT 0,
                ocr_status TEXT,
                confidence REAL,
                error_message TEXT,
                extracted_text_path TEXT,
                updated_at TEXT NOT NULL,
                FOREIGN KEY (source_id) REFERENCES sources(source_id)
            );

            CREATE INDEX IF NOT EXISTS idx_pages_source ON pages(source_id);

            CREATE TABLE IF NOT EXISTS tables (
                table_id TEXT PRIMARY KEY,
                source_id TEXT NOT NULL,
                page_number INTEGER,
                table_index INTEGER NOT NULL,
                title TEXT,
                rows_count INTEGER,
                cols_count INTEGER,
                matrix_json TEXT NOT NULL,
                normalized_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (source_id) REFERENCES sources(source_id)
            );

            CREATE INDEX IF NOT EXISTS idx_tables_source ON tables(source_id);

            CREATE TABLE IF NOT EXISTS records (
                record_id TEXT PRIMARY KEY,
                source_id TEXT NOT NULL,
                category TEXT NOT NULL,
                programme TEXT,
                school TEXT,
                data_json TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (source_id) REFERENCES sources(source_id)
            );

            CREATE INDEX IF NOT EXISTS idx_records_cat ON records(category);
            CREATE INDEX IF NOT EXISTS idx_records_source ON records(source_id);

            CREATE TABLE IF NOT EXISTS extraction_errors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                source_id TEXT,
                category TEXT,
                step TEXT,
                error_message TEXT NOT NULL,
                occurred_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS checkpoints (
                key TEXT PRIMARY KEY,
                value TEXT NOT NULL,
                updated_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS schools (
                school_id TEXT PRIMARY KEY,
                school_name TEXT NOT NULL,
                code TEXT,
                website_url TEXT,
                description TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS departments (
                dept_id TEXT PRIMARY KEY,
                school_id TEXT NOT NULL,
                dept_name TEXT NOT NULL,
                code TEXT,
                description TEXT,
                page_url TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (school_id) REFERENCES schools(school_id)
            );

            CREATE TABLE IF NOT EXISTS programmes (
                programme_id TEXT PRIMARY KEY,
                dept_id TEXT,
                school_id TEXT NOT NULL,
                programme_name TEXT NOT NULL,
                degree TEXT,
                level TEXT,
                duration_years REAL,
                intake INTEGER,
                description TEXT,
                page_url TEXT NOT NULL,
                academic_year TEXT,
                verification_status TEXT DEFAULT 'verified',
                last_checked TEXT NOT NULL,
                raw_data_json TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (dept_id) REFERENCES departments(dept_id),
                FOREIGN KEY (school_id) REFERENCES schools(school_id)
            );

            CREATE TABLE IF NOT EXISTS programme_specializations (
                spec_id TEXT PRIMARY KEY,
                programme_id TEXT NOT NULL,
                specialization_name TEXT NOT NULL,
                description TEXT,
                created_at TEXT NOT NULL,
                FOREIGN KEY (programme_id) REFERENCES programmes(programme_id)
            );

            CREATE TABLE IF NOT EXISTS requirement_groups (
                group_id TEXT PRIMARY KEY,
                group_name TEXT NOT NULL,
                school_id TEXT,
                dept_id TEXT,
                degree_level TEXT,
                raw_text TEXT NOT NULL,
                qualification_required TEXT,
                minimum_percentage REAL,
                mandatory_subjects TEXT,
                entrance_exams TEXT,
                alternative_test TEXT,
                shared_intake INTEGER,
                verification_status TEXT DEFAULT 'verified',
                source_url TEXT,
                source_ref TEXT,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS programme_requirement_mapping (
                mapping_id TEXT PRIMARY KEY,
                programme_id TEXT NOT NULL,
                group_id TEXT NOT NULL,
                programme_intake INTEGER,
                specific_conditions TEXT,
                is_shared INTEGER DEFAULT 1,
                created_at TEXT NOT NULL,
                FOREIGN KEY (programme_id) REFERENCES programmes(programme_id),
                FOREIGN KEY (group_id) REFERENCES requirement_groups(group_id)
            );

            CREATE TABLE IF NOT EXISTS eligibility_rules (
                rule_id TEXT PRIMARY KEY,
                programme_id TEXT,
                group_id TEXT,
                qualification_level TEXT,
                minimum_percentage REAL,
                mandatory_subjects TEXT,
                entrance_exams TEXT,
                raw_criteria TEXT NOT NULL,
                source_url TEXT,
                source_ref TEXT,
                verification_status TEXT DEFAULT 'verified',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS fee_records (
                fee_id TEXT PRIMARY KEY,
                programme_id TEXT,
                school_id TEXT,
                academic_year TEXT,
                tuition_fee REAL,
                total_fee REAL,
                caution_money REAL,
                hostel_fee REAL,
                fee_breakdown_json TEXT,
                raw_text TEXT,
                source_url TEXT,
                table_ref TEXT,
                verification_status TEXT DEFAULT 'verified',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS scholarship_rules (
                scholarship_id TEXT PRIMARY KEY,
                school_id TEXT,
                programme_id TEXT,
                scholarship_type TEXT,
                slab_name TEXT,
                percentage_discount REAL,
                eligibility_criteria TEXT,
                raw_text TEXT,
                source_url TEXT,
                verification_status TEXT DEFAULT 'verified',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS curriculum_documents (
                doc_id TEXT PRIMARY KEY,
                programme_id TEXT NOT NULL,
                academic_year TEXT NOT NULL,
                document_type TEXT NOT NULL,
                title TEXT NOT NULL,
                original_url TEXT NOT NULL,
                download_url TEXT,
                file_path TEXT,
                file_hash TEXT,
                file_size INTEGER,
                extraction_status TEXT NOT NULL,
                last_checked TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (programme_id) REFERENCES programmes(programme_id)
            );

            CREATE TABLE IF NOT EXISTS course_templates (
                template_id TEXT PRIMARY KEY,
                doc_id TEXT NOT NULL,
                programme_id TEXT NOT NULL,
                academic_year TEXT NOT NULL,
                semester TEXT NOT NULL,
                track_name TEXT,
                total_credits REAL,
                total_lecture REAL,
                total_tutorial REAL,
                total_practical REAL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (doc_id) REFERENCES curriculum_documents(doc_id)
            );

            CREATE TABLE IF NOT EXISTS courses (
                course_id TEXT PRIMARY KEY,
                template_id TEXT NOT NULL,
                programme_id TEXT NOT NULL,
                academic_year TEXT NOT NULL,
                semester TEXT NOT NULL,
                course_code TEXT NOT NULL,
                course_name TEXT NOT NULL,
                lecture REAL,
                tutorial REAL,
                practical REAL,
                credits REAL,
                grade_points REAL,
                category TEXT,
                is_elective INTEGER DEFAULT 0,
                elective_track TEXT,
                source_ref TEXT,
                page_number INTEGER,
                verification_status TEXT DEFAULT 'verified',
                created_at TEXT NOT NULL,
                FOREIGN KEY (template_id) REFERENCES course_templates(template_id)
            );
            """)

    def now_iso(self) -> str:
        return datetime.now(timezone.utc).isoformat()

    def upsert_source(self, data: Dict[str, Any]) -> None:
        now = self.now_iso()
        fields = [
            "source_id", "category", "original_url", "final_url", "source_type",
            "source_title", "school", "programme", "academic_year", "discovery_method",
            "retrieved_at", "http_status", "content_type", "content_hash", "download_path",
            "extraction_status", "validation_status", "retry_count", "last_error",
            "discovered_from_url"
        ]
        values = [data.get(f) for f in fields]
        placeholders = ", ".join(["?"] * len(fields))
        col_names = ", ".join(fields)
        updates = ", ".join([f"{f}=excluded.{f}" for f in fields if f != "source_id"])

        sql = f"""
        INSERT INTO sources ({col_names}, created_at, updated_at)
        VALUES ({placeholders}, ?, ?)
        ON CONFLICT(source_id) DO UPDATE SET
            {updates},
            updated_at=excluded.updated_at
        """
        with self._get_connection() as conn:
            conn.execute(sql, (*values, now, now))

    def get_source(self, source_id: str) -> Optional[Dict[str, Any]]:
        with self._get_connection() as conn:
            cur = conn.execute("SELECT * FROM sources WHERE source_id = ?", (source_id,))
            row = cur.fetchone()
            return dict(row) if row else None

    def get_sources_by_category(self, category: Optional[str] = None) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            if category and category != "all":
                cur = conn.execute("SELECT * FROM sources WHERE category = ? ORDER BY created_at", (category,))
            else:
                cur = conn.execute("SELECT * FROM sources ORDER BY category, created_at")
            return [dict(r) for r in cur.fetchall()]

    def update_source_status(
        self,
        source_id: str,
        extraction_status: str,
        validation_status: Optional[str] = None,
        last_error: Optional[str] = None,
        increment_retry: bool = False
    ) -> None:
        now = self.now_iso()
        with self._get_connection() as conn:
            query = "UPDATE sources SET extraction_status = ?, updated_at = ?"
            params = [extraction_status, now]

            if validation_status:
                query += ", validation_status = ?"
                params.append(validation_status)
            if last_error is not None:
                query += ", last_error = ?"
                params.append(last_error)
            if increment_retry:
                query += ", retry_count = retry_count + 1"

            query += " WHERE source_id = ?"
            params.append(source_id)
            conn.execute(query, params)

    def log_error(self, source_id: Optional[str], category: Optional[str], step: str, error_message: str) -> None:
        now = self.now_iso()
        with self._get_connection() as conn:
            conn.execute(
                "INSERT INTO extraction_errors (source_id, category, step, error_message, occurred_at) VALUES (?, ?, ?, ?, ?)",
                (source_id, category, step, error_message, now)
            )

    def record_page(self, page_data: Dict[str, Any]) -> None:
        now = self.now_iso()
        with self._get_connection() as conn:
            conn.execute("""
            INSERT INTO pages (
                page_id, source_id, page_number, extraction_status, has_text,
                is_scanned, ocr_applied, ocr_status, confidence, error_message,
                extracted_text_path, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(page_id) DO UPDATE SET
                extraction_status=excluded.extraction_status,
                has_text=excluded.has_text,
                is_scanned=excluded.is_scanned,
                ocr_applied=excluded.ocr_applied,
                ocr_status=excluded.ocr_status,
                confidence=excluded.confidence,
                error_message=excluded.error_message,
                extracted_text_path=excluded.extracted_text_path,
                updated_at=excluded.updated_at
            """, (
                page_data["page_id"],
                page_data["source_id"],
                page_data["page_number"],
                page_data.get("extraction_status", "EXTRACTED"),
                int(page_data.get("has_text", 1)),
                int(page_data.get("is_scanned", 0)),
                int(page_data.get("ocr_applied", 0)),
                page_data.get("ocr_status"),
                page_data.get("confidence"),
                page_data.get("error_message"),
                page_data.get("extracted_text_path"),
                now
            ))

    def record_table(self, table_data: Dict[str, Any]) -> None:
        now = self.now_iso()
        with self._get_connection() as conn:
            conn.execute("""
            INSERT INTO tables (
                table_id, source_id, page_number, table_index, title,
                rows_count, cols_count, matrix_json, normalized_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(table_id) DO UPDATE SET
                matrix_json=excluded.matrix_json,
                normalized_json=excluded.normalized_json
            """, (
                table_data["table_id"],
                table_data["source_id"],
                table_data.get("page_number"),
                table_data.get("table_index", 0),
                table_data.get("title", ""),
                table_data.get("rows_count", 0),
                table_data.get("cols_count", 0),
                json.dumps(table_data.get("matrix", []), ensure_ascii=False),
                json.dumps(table_data.get("normalized", {}), ensure_ascii=False),
                now
            ))

    def record_extracted_item(self, record: Dict[str, Any]) -> None:
        now = self.now_iso()
        with self._get_connection() as conn:
            conn.execute("""
            INSERT INTO records (
                record_id, source_id, category, programme, school, data_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(record_id) DO UPDATE SET
                data_json=excluded.data_json
            """, (
                record["record_id"],
                record["source_id"],
                record["category"],
                record.get("programme"),
                record.get("school"),
                json.dumps(record, ensure_ascii=False),
                now
            ))

    def get_records_by_category(self, category: str) -> List[Dict[str, Any]]:
        alias_map = {
            "scholarship": ["scholarship", "scholarships"],
            "scholarships": ["scholarship", "scholarships"],
            "fee": ["fee", "fee_structure"],
            "fee_structure": ["fee", "fee_structure"],
            "eligibility": ["eligibility"],
            "admission_policies": ["admission_policies", "policy", "policies"],
        }
        cats = alias_map.get(category.lower(), [category.lower()])
        placeholders = ", ".join(["?"] * len(cats))
        with self._get_connection() as conn:
            cur = conn.execute(f"SELECT data_json FROM records WHERE category IN ({placeholders})", tuple(cats))
            return [json.loads(r["data_json"]) for r in cur.fetchall()]

    def get_tables_by_source(self, source_id: str) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            cur = conn.execute("SELECT * FROM tables WHERE source_id = ? ORDER BY page_number, table_index", (source_id,))
            results = []
            for r in cur.fetchall():
                d = dict(r)
                d["matrix"] = json.loads(d["matrix_json"])
                d["normalized"] = json.loads(d["normalized_json"])
                results.append(d)
            return results

    def clear_source_data(self, source_id: str) -> None:
        with self._get_connection() as conn:
            conn.execute("DELETE FROM records WHERE source_id = ?", (source_id,))
            conn.execute("DELETE FROM tables WHERE source_id = ?", (source_id,))
            conn.execute("DELETE FROM pages WHERE source_id = ?", (source_id,))

    def get_status_counts(self) -> Dict[str, Any]:
        with self._get_connection() as conn:
            cur = conn.execute("""
                SELECT category, extraction_status, COUNT(*) as cnt
                FROM sources
                GROUP BY category, extraction_status
            """)
            by_category = {}
            total_sources = 0
            for row in cur.fetchall():
                cat = row["category"]
                status = row["extraction_status"]
                cnt = row["cnt"]
                total_sources += cnt
                if cat not in by_category:
                    by_category[cat] = {}
                by_category[cat][status] = cnt

            cur_tables = conn.execute("SELECT COUNT(*) FROM tables")
            total_tables = cur_tables.fetchone()[0]

            cur_records = conn.execute("SELECT COUNT(*) FROM records")
            total_records = cur_records.fetchone()[0]

            cur_errors = conn.execute("SELECT COUNT(*) FROM extraction_errors")
            total_errors = cur_errors.fetchone()[0]

            cur_pages = conn.execute("""
                SELECT
                    COUNT(*) as total_pages,
                    SUM(ocr_applied) as ocr_pages,
                    SUM(is_scanned) as scanned_pages
                FROM pages
            """)
            page_row = cur_pages.fetchone()
            total_pages = page_row["total_pages"] if page_row else 0
            ocr_pages = page_row["ocr_pages"] or 0
            scanned_pages = page_row["scanned_pages"] or 0

            return {
                "total_sources": total_sources,
                "total_records": total_records,
                "total_tables": total_tables,
                "total_pages": total_pages,
                "ocr_pages": ocr_pages,
                "scanned_pages": scanned_pages,
                "total_errors": total_errors,
                "by_category": by_category,
            }

    def upsert_school(self, data: Dict[str, Any]) -> None:
        now = self.now_iso()
        with self._get_connection() as conn:
            conn.execute("""
            INSERT INTO schools (school_id, school_name, code, website_url, description, created_at)
            VALUES (?, ?, ?, ?, ?, ?)
            ON CONFLICT(school_id) DO UPDATE SET
                school_name=excluded.school_name,
                code=excluded.code,
                website_url=excluded.website_url,
                description=excluded.description
            """, (
                data["school_id"],
                data["school_name"],
                data.get("code"),
                data.get("website_url"),
                data.get("description"),
                now
            ))

    def upsert_department(self, data: Dict[str, Any]) -> None:
        now = self.now_iso()
        with self._get_connection() as conn:
            conn.execute("""
            INSERT INTO departments (dept_id, school_id, dept_name, code, description, page_url, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(dept_id) DO UPDATE SET
                school_id=excluded.school_id,
                dept_name=excluded.dept_name,
                code=excluded.code,
                description=excluded.description,
                page_url=excluded.page_url
            """, (
                data["dept_id"],
                data["school_id"],
                data["dept_name"],
                data.get("code"),
                data.get("description"),
                data.get("page_url"),
                now
            ))

    def upsert_programme(self, data: Dict[str, Any]) -> None:
        now = self.now_iso()
        with self._get_connection() as conn:
            conn.execute("""
            INSERT INTO programmes (
                programme_id, dept_id, school_id, programme_name, degree,
                level, duration_years, intake, description, page_url,
                academic_year, verification_status, last_checked, raw_data_json, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(programme_id) DO UPDATE SET
                dept_id=excluded.dept_id,
                school_id=excluded.school_id,
                programme_name=excluded.programme_name,
                degree=excluded.degree,
                level=excluded.level,
                duration_years=excluded.duration_years,
                intake=excluded.intake,
                description=excluded.description,
                page_url=excluded.page_url,
                academic_year=excluded.academic_year,
                verification_status=excluded.verification_status,
                last_checked=excluded.last_checked,
                raw_data_json=excluded.raw_data_json
            """, (
                data["programme_id"],
                data.get("dept_id"),
                data["school_id"],
                data["programme_name"],
                data.get("degree"),
                data.get("level"),
                data.get("duration_years"),
                data.get("intake"),
                data.get("description"),
                data["page_url"],
                data.get("academic_year"),
                data.get("verification_status", "verified"),
                data.get("last_checked", now),
                json.dumps(data.get("raw_data", {}), ensure_ascii=False) if isinstance(data.get("raw_data"), dict) else data.get("raw_data_json"),
                now
            ))

    def upsert_specialization(self, data: Dict[str, Any]) -> None:
        now = self.now_iso()
        with self._get_connection() as conn:
            conn.execute("""
            INSERT INTO programme_specializations (spec_id, programme_id, specialization_name, description, created_at)
            VALUES (?, ?, ?, ?, ?)
            ON CONFLICT(spec_id) DO UPDATE SET
                specialization_name=excluded.specialization_name,
                description=excluded.description
            """, (
                data["spec_id"],
                data["programme_id"],
                data["specialization_name"],
                data.get("description"),
                now
            ))

    def upsert_requirement_group(self, data: Dict[str, Any]) -> None:
        now = self.now_iso()
        with self._get_connection() as conn:
            conn.execute("""
            INSERT INTO requirement_groups (
                group_id, group_name, school_id, dept_id, degree_level,
                raw_text, qualification_required, minimum_percentage, mandatory_subjects,
                entrance_exams, alternative_test, shared_intake, verification_status,
                source_url, source_ref, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(group_id) DO UPDATE SET
                group_name=excluded.group_name,
                school_id=excluded.school_id,
                dept_id=excluded.dept_id,
                degree_level=excluded.degree_level,
                raw_text=excluded.raw_text,
                qualification_required=excluded.qualification_required,
                minimum_percentage=excluded.minimum_percentage,
                mandatory_subjects=excluded.mandatory_subjects,
                entrance_exams=excluded.entrance_exams,
                alternative_test=excluded.alternative_test,
                shared_intake=excluded.shared_intake,
                verification_status=excluded.verification_status,
                source_url=excluded.source_url,
                source_ref=excluded.source_ref
            """, (
                data["group_id"],
                data["group_name"],
                data.get("school_id"),
                data.get("dept_id"),
                data.get("degree_level"),
                data["raw_text"],
                data.get("qualification_required"),
                data.get("minimum_percentage"),
                data.get("mandatory_subjects"),
                data.get("entrance_exams"),
                data.get("alternative_test"),
                data.get("shared_intake"),
                data.get("verification_status", "verified"),
                data.get("source_url"),
                data.get("source_ref"),
                now
            ))

    def upsert_programme_requirement_mapping(self, data: Dict[str, Any]) -> None:
        now = self.now_iso()
        with self._get_connection() as conn:
            conn.execute("""
            INSERT INTO programme_requirement_mapping (
                mapping_id, programme_id, group_id, programme_intake,
                specific_conditions, is_shared, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(mapping_id) DO UPDATE SET
                programme_intake=excluded.programme_intake,
                specific_conditions=excluded.specific_conditions,
                is_shared=excluded.is_shared
            """, (
                data["mapping_id"],
                data["programme_id"],
                data["group_id"],
                data.get("programme_intake"),
                data.get("specific_conditions"),
                data.get("is_shared", 1),
                now
            ))

    def upsert_eligibility_rule(self, data: Dict[str, Any]) -> None:
        now = self.now_iso()
        with self._get_connection() as conn:
            conn.execute("""
            INSERT INTO eligibility_rules (
                rule_id, programme_id, group_id, qualification_level,
                minimum_percentage, mandatory_subjects, entrance_exams,
                raw_criteria, source_url, source_ref, verification_status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(rule_id) DO UPDATE SET
                qualification_level=excluded.qualification_level,
                minimum_percentage=excluded.minimum_percentage,
                mandatory_subjects=excluded.mandatory_subjects,
                entrance_exams=excluded.entrance_exams,
                raw_criteria=excluded.raw_criteria,
                source_url=excluded.source_url,
                source_ref=excluded.source_ref,
                verification_status=excluded.verification_status
            """, (
                data["rule_id"],
                data.get("programme_id"),
                data.get("group_id"),
                data.get("qualification_level"),
                data.get("minimum_percentage"),
                data.get("mandatory_subjects"),
                data.get("entrance_exams"),
                data["raw_criteria"],
                data.get("source_url"),
                data.get("source_ref"),
                data.get("verification_status", "verified"),
                now
            ))

    def upsert_fee_record(self, data: Dict[str, Any]) -> None:
        now = self.now_iso()
        with self._get_connection() as conn:
            conn.execute("""
            INSERT INTO fee_records (
                fee_id, programme_id, school_id, academic_year,
                tuition_fee, total_fee, caution_money, hostel_fee,
                fee_breakdown_json, raw_text, source_url, table_ref,
                verification_status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(fee_id) DO UPDATE SET
                tuition_fee=excluded.tuition_fee,
                total_fee=excluded.total_fee,
                caution_money=excluded.caution_money,
                hostel_fee=excluded.hostel_fee,
                fee_breakdown_json=excluded.fee_breakdown_json,
                raw_text=excluded.raw_text,
                source_url=excluded.source_url,
                table_ref=excluded.table_ref,
                verification_status=excluded.verification_status
            """, (
                data["fee_id"],
                data.get("programme_id"),
                data.get("school_id"),
                data.get("academic_year"),
                data.get("tuition_fee"),
                data.get("total_fee"),
                data.get("caution_money"),
                data.get("hostel_fee"),
                json.dumps(data.get("breakdown", {}), ensure_ascii=False) if isinstance(data.get("breakdown"), dict) else data.get("fee_breakdown_json"),
                data.get("raw_text"),
                data.get("source_url"),
                data.get("table_ref"),
                data.get("verification_status", "verified"),
                now
            ))

    def upsert_scholarship_rule(self, data: Dict[str, Any]) -> None:
        now = self.now_iso()
        with self._get_connection() as conn:
            conn.execute("""
            INSERT INTO scholarship_rules (
                scholarship_id, school_id, programme_id, scholarship_type,
                slab_name, percentage_discount, eligibility_criteria,
                raw_text, source_url, verification_status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(scholarship_id) DO UPDATE SET
                scholarship_type=excluded.scholarship_type,
                slab_name=excluded.slab_name,
                percentage_discount=excluded.percentage_discount,
                eligibility_criteria=excluded.eligibility_criteria,
                raw_text=excluded.raw_text,
                source_url=excluded.source_url,
                verification_status=excluded.verification_status
            """, (
                data["scholarship_id"],
                data.get("school_id"),
                data.get("programme_id"),
                data.get("scholarship_type"),
                data.get("slab_name"),
                data.get("percentage_discount"),
                data.get("eligibility_criteria"),
                data.get("raw_text"),
                data.get("source_url"),
                data.get("verification_status", "verified"),
                now
            ))

    def upsert_curriculum_document(self, data: Dict[str, Any]) -> None:
        now = self.now_iso()
        with self._get_connection() as conn:
            conn.execute("""
            INSERT INTO curriculum_documents (
                doc_id, programme_id, academic_year, document_type,
                title, original_url, download_url, file_path,
                file_hash, file_size, extraction_status, last_checked, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(doc_id) DO UPDATE SET
                download_url=excluded.download_url,
                file_path=excluded.file_path,
                file_hash=excluded.file_hash,
                file_size=excluded.file_size,
                extraction_status=excluded.extraction_status,
                last_checked=excluded.last_checked
            """, (
                data["doc_id"],
                data["programme_id"],
                data["academic_year"],
                data.get("document_type", "Course Scheme"),
                data["title"],
                data["original_url"],
                data.get("download_url"),
                data.get("file_path"),
                data.get("file_hash"),
                data.get("file_size"),
                data.get("extraction_status", "PENDING"),
                data.get("last_checked", now),
                now
            ))

    def upsert_course_template(self, data: Dict[str, Any]) -> None:
        now = self.now_iso()
        with self._get_connection() as conn:
            conn.execute("""
            INSERT INTO course_templates (
                template_id, doc_id, programme_id, academic_year, semester,
                track_name, total_credits, total_lecture, total_tutorial,
                total_practical, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(template_id) DO UPDATE SET
                track_name=excluded.track_name,
                total_credits=excluded.total_credits,
                total_lecture=excluded.total_lecture,
                total_tutorial=excluded.total_tutorial,
                total_practical=excluded.total_practical
            """, (
                data["template_id"],
                data["doc_id"],
                data["programme_id"],
                data["academic_year"],
                data["semester"],
                data.get("track_name"),
                data.get("total_credits"),
                data.get("total_lecture"),
                data.get("total_tutorial"),
                data.get("total_practical"),
                now
            ))

    def upsert_course(self, data: Dict[str, Any]) -> None:
        now = self.now_iso()
        with self._get_connection() as conn:
            conn.execute("""
            INSERT INTO courses (
                course_id, template_id, programme_id, academic_year, semester,
                course_code, course_name, lecture, tutorial, practical,
                credits, grade_points, category, is_elective, elective_track,
                source_ref, page_number, verification_status, created_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(course_id) DO UPDATE SET
                course_name=excluded.course_name,
                lecture=excluded.lecture,
                tutorial=excluded.tutorial,
                practical=excluded.practical,
                credits=excluded.credits,
                grade_points=excluded.grade_points,
                category=excluded.category,
                is_elective=excluded.is_elective,
                elective_track=excluded.elective_track,
                source_ref=excluded.source_ref,
                page_number=excluded.page_number,
                verification_status=excluded.verification_status
            """, (
                data["course_id"],
                data["template_id"],
                data["programme_id"],
                data["academic_year"],
                data["semester"],
                data["course_code"],
                data["course_name"],
                data.get("lecture", 0.0),
                data.get("tutorial", 0.0),
                data.get("practical", 0.0),
                data.get("credits", 0.0),
                data.get("grade_points"),
                data.get("category", "Mandatory"),
                data.get("is_elective", 0),
                data.get("elective_track"),
                data.get("source_ref"),
                data.get("page_number", 1),
                data.get("verification_status", "verified"),
                now
            ))

    def get_all_programmes(self) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            cur = conn.execute("SELECT * FROM programmes ORDER BY school_id, dept_id, programme_name")
            return [dict(r) for r in cur.fetchall()]

    def get_all_curriculum_documents(self) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            cur = conn.execute("SELECT * FROM curriculum_documents ORDER BY programme_id, academic_year DESC")
            return [dict(r) for r in cur.fetchall()]

    def get_all_courses(self) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            cur = conn.execute("SELECT * FROM courses ORDER BY programme_id, academic_year DESC, semester, course_code")
            return [dict(r) for r in cur.fetchall()]

    def get_all_requirement_groups(self) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            cur = conn.execute("SELECT * FROM requirement_groups ORDER BY school_id, group_name")
            return [dict(r) for r in cur.fetchall()]

    def get_all_fee_records(self) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            cur = conn.execute("SELECT * FROM fee_records ORDER BY programme_id")
            return [dict(r) for r in cur.fetchall()]

    def get_all_scholarship_rules(self) -> List[Dict[str, Any]]:
        with self._get_connection() as conn:
            cur = conn.execute("SELECT * FROM scholarship_rules ORDER BY scholarship_type, percentage_discount DESC")
            return [dict(r) for r in cur.fetchall()]

