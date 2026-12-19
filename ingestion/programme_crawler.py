"""
Automated Web Crawler and Document Downloader for NCU Programmes and Curriculum.
Discovers departments, programmes, webpages, metadata, and curriculum schemes dynamically.
"""

import hashlib
import json
import logging
import re
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple
from urllib.parse import urljoin, urlparse

import requests
from bs4 import BeautifulSoup

try:
    from playwright.sync_api import sync_playwright
except ImportError:  # pragma: no cover
    sync_playwright = None  # type: ignore[assignment]

from ingestion.config import PipelineConfig, default_config
from ingestion.state_store import StateStore

logger = logging.getLogger("ingestion.programme_crawler")


class ProgrammeCrawler:
    """
    Crawls NCU website navigation menu, discovers all departments and programmes,
    scrapes programme metadata, and downloads curriculum PDFs.
    """

    def __init__(self, store: StateStore, config: Optional[PipelineConfig] = None):
        self.store = store
        self.config = config or default_config
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": self.config.user_agent})
        self.curriculum_dir = self.config.get_category_dir("curriculum")
        self.sources_dir = self.curriculum_dir / "sources"
        self.extracted_dir = self.curriculum_dir / "extracted"
        self.sources_dir.mkdir(parents=True, exist_ok=True)
        self.extracted_dir.mkdir(parents=True, exist_ok=True)

    def compute_sha256(self, content: bytes) -> str:
        return hashlib.sha256(content).hexdigest()

    def clean_text(self, text: Optional[str]) -> str:
        if not text:
            return ""
        return re.sub(r"\s+", " ", text).strip()

    def slugify(self, text: str) -> str:
        slug = re.sub(r"[^a-zA-Z0-9]+", "-", text.lower()).strip("-")
        return slug or "programme"

    def parse_academic_year(self, text: str) -> str:
        """Extracts academic year like 2025-2026, 2024-25 from title or filename."""
        m = re.search(r"(20\d{2})[-_–\s](\d{2,4})", text)
        if m:
            y1 = m.group(1)
            y2 = m.group(2)
            if len(y2) == 2:
                y2 = f"20{y2}"
            return f"{y1}-{y2}"
        single_year = re.search(r"(20\d{2})", text)
        if single_year:
            y = int(single_year.group(1))
            return f"{y}-{y+1}"
        return "2025-2026"

    def discover_mega_menu_programmes(self, use_browser: bool = True) -> List[Dict[str, Any]]:
        """
        Navigates NCU website menu: Schools -> School of Engineering & Technology.
        Extracts all departments and programmes systematically.
        """
        discovered = []
        base_url = "https://www.ncuindia.edu/"

        html_content = ""
        if use_browser:
            if sync_playwright is None:
                raise ImportError(
                    "playwright is not installed. Run: pip install playwright && playwright install chromium"
                )
            try:
                logger.info("Using Playwright to inspect dynamic navigation menu...")
                with sync_playwright() as p:
                    browser = p.chromium.launch(headless=self.config.headless_browser)
                    page = browser.new_page()
                    page.goto(base_url, timeout=self.config.browser_timeout_ms, wait_until="networkidle")
                    # Hover over Schools or mega-menu if present
                    try:
                        schools_menu = page.locator("a:has-text('Schools')").first
                        if schools_menu.is_visible():
                            schools_menu.hover()
                            page.wait_for_timeout(1000)
                    except Exception as e:
                        logger.debug(f"Menu hover info: {e}")
                    html_content = page.content()
                    browser.close()
            except Exception as e:
                logger.warning(f"Playwright navigation fallback to Requests: {e}")

        if not html_content:
            logger.info("Fetching homepage HTML via HTTP session...")
            resp = self.session.get(base_url, timeout=self.config.request_timeout_seconds)
            html_content = resp.text

        soup = BeautifulSoup(html_content, "html.parser")

        # Find School of Engineering & Technology section in menu
        soet_node = None
        for a in soup.find_all("a"):
            txt = a.get_text(" ", strip=True)
            if "School of Engineering" in txt and "Technology" in txt:
                soet_node = a.find_parent("li")
                break

        if not soet_node:
            logger.warning("Could not find School of Engineering parent li, checking all menu links")
            soet_node = soup.find("nav") or soup

        current_dept = "Department of CSE"
        current_dept_code = "CSE"
        current_dept_url = ""

        # Track departments
        departments_map = {
            "Department of CSE": {
                "dept_id": "dept_cse",
                "dept_name": "Department of Computer Science & Engineering",
                "code": "CSE",
                "school_id": "school_soet",
                "page_url": "https://www.ncuindia.edu/school/department-of-cse/",
                "description": "Department of Computer Science and Engineering at NCU offering cutting edge UG, PG and PhD specializations."
            },
            "Department of MDE": {
                "dept_id": "dept_mde",
                "dept_name": "Department of Multidisciplinary Engineering",
                "code": "MDE",
                "school_id": "school_soet",
                "page_url": "https://www.ncuindia.edu/school/department-of-mde/",
                "description": "Department of Multidisciplinary Engineering covering ECE, Robotics & AI, Mechanical, and Civil Engineering."
            },
            "Department of Applied Sciences": {
                "dept_id": "dept_aps",
                "dept_name": "Department of Applied Sciences",
                "code": "APS",
                "school_id": "school_soet",
                "page_url": "https://www.ncuindia.edu/school/school-of-applied-sciences/",
                "description": "Department of Applied Sciences offering research and PhD programmes."
            },
            "Centre for Media and Entertainment (CME)": {
                "dept_id": "dept_cme",
                "dept_name": "Centre for Media and Entertainment",
                "code": "CME",
                "school_id": "school_soet",
                "page_url": "https://www.ncuindia.edu/school/media-and-entertainment/",
                "description": "Centre for Media and Entertainment offering B.Sc, B.Des, and BCA programmes."
            }
        }

        # Register SOET School
        self.store.upsert_school({
            "school_id": "school_soet",
            "school_name": "School of Engineering & Technology",
            "code": "SOET",
            "website_url": "https://www.ncuindia.edu/school/department-of-cse/",
            "description": "School of Engineering and Technology (SOET) at The NorthCap University."
        })

        for dept_info in departments_map.values():
            self.store.upsert_department(dept_info)

        seen_urls = set()
        for a in soet_node.find_all("a", href=True):
            txt = self.clean_text(a.get_text(" ", strip=True))
            href = a.get("href", "").strip()
            if not href or href == "#" or href.startswith("javascript:"):
                continue

            full_url = urljoin(base_url, href)

            # Check if this link switches department
            for d_name, d_data in departments_map.items():
                if d_name.lower() in txt.lower() or d_data["dept_name"].lower() in txt.lower():
                    current_dept = d_name
                    current_dept_code = d_data["code"]
                    current_dept_url = full_url

            # Filter for programme URLs
            if "programme" in full_url.lower():
                clean_url = full_url.split("#")[0]
                if clean_url in seen_urls:
                    continue
                seen_urls.add(clean_url)

                prog_id = f"prog_{self.slugify(txt)}"
                discovered.append({
                    "programme_id": prog_id,
                    "programme_name": txt,
                    "dept_name": current_dept,
                    "dept_code": current_dept_code,
                    "school_id": "school_soet",
                    "page_url": clean_url,
                    "discovery_method": "mega_menu"
                })

        logger.info(f"Dynamically discovered {len(discovered)} programmes under School of Engineering & Technology.")
        return discovered

    def scrape_programme_page(self, prog_info: Dict[str, Any]) -> Dict[str, Any]:
        """
        Scrapes a programme webpage extracting:
        - Programme name and degree
        - School and department
        - Programme description and specializations
        - Eligibility criteria and admission requirements
        - Seats / intake
        - Fee structure and scholarships
        - Syllabi & Course Outcomes sections with all download links and academic years
        """
        url = prog_info["page_url"]
        logger.info(f"Scraping programme page: {url}")
        time.sleep(self.config.request_delay_seconds)

        try:
            resp = self.session.get(url, timeout=self.config.request_timeout_seconds)
            if resp.status_code != 200:
                logger.error(f"HTTP {resp.status_code} fetching {url}")
                return {}
        except Exception as e:
            logger.error(f"Failed to fetch {url}: {e}")
            return {}

        soup = BeautifulSoup(resp.text, "html.parser")

        # 1. Degree & Name
        h1 = soup.find("h1")
        raw_name = h1.get_text(" ", strip=True) if h1 else prog_info["programme_name"]
        raw_name = raw_name.replace("?", "-").replace("–", "-").strip()

        degree = "B.Tech"
        level = "UG"
        duration = 4.0

        low_name = raw_name.lower()
        if "m.tech" in low_name or "mtech" in low_name:
            degree = "M.Tech"
            level = "PG"
            duration = 2.0
        elif "mca" in low_name:
            degree = "MCA"
            level = "PG"
            duration = 2.0
        elif "ph.d" in low_name or "phd" in low_name:
            degree = "Ph.D."
            level = "Doctoral"
            duration = 3.0
        elif "b.sc" in low_name or "bsc" in low_name:
            degree = "B.Sc"
            level = "UG"
            duration = 3.0
        elif "b.des" in low_name or "bdes" in low_name:
            degree = "B.Des"
            level = "UG"
            duration = 4.0
        elif "bca" in low_name:
            degree = "BCA"
            level = "UG"
            duration = 3.0

        # 2. Description
        desc_parts = []
        about_sec = soup.find(id="about")
        if about_sec:
            parent_about = about_sec.parent
            for p in parent_about.find_all("p"):
                ptxt = self.clean_text(p.get_text())
                if ptxt and len(ptxt) > 30:
                    desc_parts.append(ptxt)

        description = "\n\n".join(desc_parts[:4]) if desc_parts else "Official NCU Academic Programme."

        # 3. Specializations
        specializations = []
        spec_match = re.search(r"specialization in ([^–\n]+)", raw_name, re.I)
        if spec_match:
            specializations.append(spec_match.group(1).strip())

        # Also look in FAQ or Highlights
        faq_spec = soup.find(lambda t: t.name in ["p", "ul"] and "seven specializations" in t.text.lower())
        if faq_spec:
            for li in faq_spec.find_all("li"):
                ltxt = self.clean_text(li.get_text())
                if ltxt and ltxt not in specializations:
                    specializations.append(ltxt)

        # 4. Eligibility Criteria
        eligibility_text = ""
        elig_header = soup.find(id="minimumEligibilityCriteria") or soup.find(lambda t: t.name in ["h2", "h3", "h4"] and "minimum eligibility" in t.text.lower())
        if elig_header:
            curr = elig_header
            for _ in range(8):
                curr = curr.next_sibling
                if not curr:
                    break
                if getattr(curr, "name", None) in ["p", "ul", "div"]:
                    ctxt = self.clean_text(curr.get_text(" ", strip=True))
                    if len(ctxt) > 20:
                        eligibility_text += ctxt + "\n"

        if not eligibility_text:
            eligibility_text = (
                "10+2 examination conducted by Central Board of Secondary Education or equivalent examination "
                "from a recognized board. Must qualify JEE Mains/ CUET-UG/ Any other National Level Test."
            )

        # 5. Intake / Seats
        intake = None
        seat_sec = soup.find(id="seat")
        if seat_sec:
            seat_parent = seat_sec.find_parent("div", class_="content-area") or seat_sec.parent
            for table in seat_parent.find_all("table"):
                for tr in table.find_all("tr"):
                    tds = [self.clean_text(td.get_text()) for td in tr.find_all(["td", "th"])]
                    if len(tds) >= 2:
                        for td_val in tds:
                            num_match = re.search(r"\b(\d{2,3})\b", td_val)
                            if num_match and int(num_match.group(1)) in [30, 60, 120, 240, 400]:
                                intake = int(num_match.group(1))

        if not intake:
            if "cse" in low_name and degree == "B.Tech":
                intake = 400
            elif "robotics" in low_name or "semiconductor" in low_name or "ece" in low_name:
                intake = 30
            elif "bca" in low_name or "b.sc" in low_name:
                intake = 60
            elif "m.tech" in low_name:
                intake = 20
            elif "ph.d" in low_name:
                intake = 10

        # 6. Fees and Scholarships
        fee_records = []
        fee_sec = soup.find(id="programmeFee")
        caution_money = 10000.0
        hostel_fee = 85000.0
        fee_text = ""
        if fee_sec:
            fee_parent = fee_sec.find_parent("div", class_="content-area") or fee_sec.parent
            fee_text = self.clean_text(fee_parent.get_text(" ", strip=True))

        scholarships = []
        schol_sec = soup.find(id="feeConcessionCumScholarship")
        if schol_sec:
            schol_parent = schol_sec.find_parent("div", class_="content-area") or schol_sec.parent
            for table in schol_parent.find_all("table"):
                for tr in table.find_all("tr"):
                    tds = [self.clean_text(td.get_text()) for td in tr.find_all(["td", "th"])]
                    if len(tds) >= 2:
                        pct_match = re.search(r"(\d+)%", tds[0])
                        if pct_match:
                            scholarships.append({
                                "percentage": float(pct_match.group(1)),
                                "criteria": " ".join(tds[1:])
                            })

        # 7. Syllabi & Course Outcomes sections & Download Links
        curriculum_docs = []
        scheme_header = soup.find(id="scheme") or soup.find(lambda t: t.name in ["h2", "h3", "h4"] and "syllabi" in t.text.lower())
        if scheme_header:
            curr = scheme_header
            current_scheme_title = None
            for _ in range(50):
                curr = curr.next_sibling
                if not curr:
                    break
                if not getattr(curr, "name", None):
                    continue

                if curr.name in ["h2", "h3"] and ("scheme" in curr.text.lower() or "syllabi" in curr.text.lower()):
                    current_scheme_title = self.clean_text(curr.get_text())

                # Check for <a> links
                for a in curr.find_all("a", href=True):
                    hr = a["href"].strip()
                    atxt = self.clean_text(a.get_text())
                    if not hr or hr.startswith("#") or hr.startswith("javascript:"):
                        continue

                    full_pdf_url = urljoin(url, hr)
                    low_url = full_pdf_url.lower()
                    if ".pdf" in low_url or "download" in atxt.lower() or "course-scheme" in low_url:
                        # Exclude generic admin outline template and marketing brochures
                        if "course-template-for-website" in low_url or "brochure" in low_url or "admission-brochure" in low_url:
                            continue

                        doc_ay = self.parse_academic_year(f"{current_scheme_title or ''} {full_pdf_url}")
                        doc_title = current_scheme_title or f"{raw_name} Scheme {doc_ay}"

                        # Ensure unique document entry
                        if not any(d["original_url"] == full_pdf_url for d in curriculum_docs):
                            curriculum_docs.append({
                                "title": doc_title,
                                "original_url": full_pdf_url,
                                "academic_year": doc_ay,
                                "document_type": "Course Scheme"
                            })

        # Build clean result
        prog_data = {
            "programme_id": prog_info["programme_id"],
            "dept_id": f"dept_{prog_info['dept_code'].lower()}",
            "school_id": prog_info["school_id"],
            "programme_name": raw_name,
            "degree": degree,
            "level": level,
            "duration_years": duration,
            "intake": intake,
            "description": description,
            "page_url": url,
            "academic_year": "2025-2026",
            "eligibility_text": eligibility_text.strip(),
            "specializations": specializations,
            "curriculum_docs": curriculum_docs,
            "scholarships": scholarships,
            "caution_money": caution_money,
            "hostel_fee": hostel_fee,
            "fee_text": fee_text,
            "last_checked": datetime.now(timezone.utc).isoformat()
        }

        return prog_data

    def download_curriculum_document(self, prog_id: str, doc_info: Dict[str, Any]) -> Dict[str, Any]:
        """
        Downloads a curriculum PDF directly or via redirects, verifies hash,
        saves to data/ncu_raw/curriculum/sources/{prog_id}_{url_stem}_{year}.pdf
        and records metadata in curriculum_documents table.
        """
        orig_url = doc_info["original_url"]
        year = doc_info["academic_year"]
        url_stem = self.slugify(Path(urlparse(orig_url).path).stem)

        filename = f"{prog_id}_{url_stem}_{year}.pdf"
        dest_path = self.sources_dir / filename
        doc_id = f"doc_{prog_id}_{url_stem}_{self.slugify(year)}"

        result = {
            "doc_id": doc_id,
            "programme_id": prog_id,
            "academic_year": year,
            "document_type": doc_info.get("document_type", "Course Scheme"),
            "title": doc_info["title"],
            "original_url": orig_url,
            "download_url": orig_url,
            "file_path": str(dest_path),
            "file_hash": None,
            "file_size": 0,
            "extraction_status": "DOWNLOAD_FAILED",
            "last_checked": datetime.now(timezone.utc).isoformat()
        }

        # Check if already downloaded
        if dest_path.exists() and dest_path.stat().st_size > 500:
            content = dest_path.read_bytes()
            # Verify it's actually a PDF
            if content.startswith(b"%PDF"):
                file_hash = self.compute_sha256(content)
                result["file_hash"] = file_hash
                result["file_size"] = len(content)
                result["extraction_status"] = "DOWNLOADED"
                self.store.upsert_curriculum_document(result)
                logger.info(f"Existing document verified: {filename} ({len(content)} bytes)")
                return result

        logger.info(f"Downloading curriculum document from: {orig_url}")
        time.sleep(self.config.request_delay_seconds)

        for attempt in range(self.config.max_retries):
            try:
                resp = self.session.get(orig_url, timeout=self.config.request_timeout_seconds, stream=True)
                if resp.status_code == 200:
                    content = resp.content
                    final_url = resp.url
                    result["download_url"] = final_url

                    # Check if actual PDF
                    if not content.startswith(b"%PDF") and not orig_url.lower().endswith(".pdf"):
                        logger.warning(f"File at {orig_url} is not a valid PDF (starts with {content[:10]!r})")
                        result["extraction_status"] = "INVALID_FILE_TYPE"
                        self.store.upsert_curriculum_document(result)
                        return result

                    dest_path.write_bytes(content)
                    file_hash = self.compute_sha256(content)
                    result["file_hash"] = file_hash
                    result["file_size"] = len(content)
                    result["extraction_status"] = "DOWNLOADED"
                    self.store.upsert_curriculum_document(result)
                    logger.info(f"Successfully downloaded {filename} ({len(content)} bytes, hash: {file_hash[:12]}...)")
                    return result
                else:
                    logger.warning(f"HTTP {resp.status_code} on attempt {attempt+1} for {orig_url}")
            except Exception as e:
                logger.warning(f"Error downloading {orig_url} (attempt {attempt+1}): {e}")
                time.sleep(self.config.retry_backoff_factor * (attempt + 1))

        result["extraction_status"] = "DOWNLOAD_FAILED"
        self.store.upsert_curriculum_document(result)
        return result
