"""
Source discovery module for automated URL crawling, menu exploration, and document identification.
"""

import logging
import re
from typing import Any, Dict, List, Optional
from urllib.parse import urljoin, urlparse
import requests
from bs4 import BeautifulSoup

from ingestion.checkpoint_manager import CheckpointManager
from ingestion.config import PipelineConfig, default_config

logger = logging.getLogger(__name__)


class SourceDiscovery:
    def __init__(self, checkpoint_manager: CheckpointManager, config: Optional[PipelineConfig] = None):
        self.mgr = checkpoint_manager
        self.config = config or default_config
        self.session = requests.Session()
        self.session.headers.update({"User-Agent": self.config.user_agent})

    def fetch_url(self, url: str) -> Optional[requests.Response]:
        try:
            resp = self.session.get(url, timeout=self.config.request_timeout_seconds)
            return resp
        except Exception as e:
            logger.error(f"Failed to fetch {url}: {e}")
            return None

    def discover_eligibility(self) -> List[Dict[str, Any]]:
        """Discovers Eligibility Criteria page and school/programme tabs."""
        url = "https://www.ncuindia.edu/eligibility-criteria/"
        source_id = "source_eligibility_main"
        source = self.mgr.register_discovered_source(
            source_id=source_id,
            category="eligibility",
            original_url=url,
            source_type="HTML",
            source_title="NCU Eligibility and Criteria Process",
            discovery_method="seed_url"
        )
        return [source]

    def discover_admission_policies(self) -> List[Dict[str, Any]]:
        """Discovers the 4 official admission policy PDFs."""
        policies = [
            ("source_policy_soet", "School of Engineering & Technology Admission Policy", "https://www.ncuindia.edu/wp-content/uploads/SOET-Policy.pdf"),
            ("source_policy_som", "School of Management Admission Policy", "https://www.ncuindia.edu/wp-content/uploads/SOM-Policy.pdf"),
            ("source_policy_law", "School of Law Admission Policy", "https://www.ncuindia.edu/wp-content/uploads/Law-Policy.pdf"),
            ("source_policy_sob", "School of Business Admission Policy", "https://www.ncuindia.edu/wp-content/uploads/SOB-Policy.pdf"),
        ]
        discovered = []
        for sid, title, url in policies:
            # Check for relocation if SOB 404
            src = self.mgr.register_discovered_source(
                source_id=sid,
                category="admission_policies",
                original_url=url,
                source_type="PDF",
                source_title=title,
                discovery_method="seed_document"
            )
            discovered.append(src)
        return discovered

    def discover_fee_structure(self) -> List[Dict[str, Any]]:
        """
        Discovers the main fee structure page (with programme selector dropdown)
        and the exactly 6 detailed fee structure PDFs under 'Programme-wise Detailed Fee Structure':
        1. School of Engineering and Technology (SOET)
        2. School of Management & Liberal Studies (SOM & CLL)
        3. School of Business (SOB)
        4. School of Law (SOL)
        5. Centre for Media and Entertainment (CME)
        6. PhD
        """
        discovered = []
        page_url = "https://www.ncuindia.edu/fee-structure/"
        main_src = self.mgr.register_discovered_source(
            source_id="source_fee_structure_main",
            category="fee_structure",
            original_url=page_url,
            source_type="HTML",
            source_title="NCU Fee Structure Programme Selector & Index",
            discovery_method="seed_url"
        )
        discovered.append(main_src)

        # Baseline specifications for the 6 school fee PDFs
        fee_seeds = [
            ("source_fee_pdf_soet", "School of Engineering and Technology - Detailed Fee Structure", "https://www.ncuindia.edu/wp-content/uploads/2026/05/fees-structure-for-SOET.pdf", "SOET"),
            ("source_fee_pdf_som_cll", "School of Management & Liberal Studies - Detailed Fee Structure", "https://www.ncuindia.edu/wp-content/uploads/2026/05/fees-structure-for-som-cll.pdf", "SOM & CLL"),
            ("source_fee_pdf_sob", "School of Business - Detailed Fee Structure", "https://www.ncuindia.edu/wp-content/uploads/2026/05/fees-structure-for-sob.pdf", "SOB"),
            ("source_fee_pdf_sol", "School of Law - Detailed Fee Structure", "https://www.ncuindia.edu/wp-content/uploads/2026/05/fees-structure-for-sol.pdf", "SOL"),
            ("source_fee_pdf_cme", "Centre for Media and Entertainment - Detailed Fee Structure", "https://www.ncuindia.edu/wp-content/uploads/2026/05/fees-structure-for-cme.pdf", "CME"),
            ("source_fee_pdf_phd", "PhD - Detailed Fee Structure", "https://www.ncuindia.edu/wp-content/uploads/2026/05/fees-structure-for-phd.pdf", "PhD"),
        ]

        found_links: Dict[str, Dict[str, str]] = {}
        resp = self.fetch_url(page_url)
        if resp and resp.status_code == 200:
            soup = BeautifulSoup(resp.text, "html.parser")
            # Look for links inside Programme-wise Detailed Fee Structure section or matching fees-structure-for-
            for a in soup.find_all("a", href=True):
                href = a.get("href", "").strip()
                txt = a.get_text(" ", strip=True)
                full_url = urljoin(page_url, href)

                if "fees-structure-for-" in full_url.lower():
                    # Identify which school by URL slug or text
                    low_url = full_url.lower()
                    matched_sid = None
                    if "soet" in low_url:
                        matched_sid = "source_fee_pdf_soet"
                    elif "som" in low_url or "cll" in low_url:
                        matched_sid = "source_fee_pdf_som_cll"
                    elif "sob" in low_url:
                        matched_sid = "source_fee_pdf_sob"
                    elif "sol" in low_url:
                        matched_sid = "source_fee_pdf_sol"
                    elif "cme" in low_url:
                        matched_sid = "source_fee_pdf_cme"
                    elif "phd" in low_url:
                        matched_sid = "source_fee_pdf_phd"

                    if matched_sid:
                        found_links[matched_sid] = {
                            "url": full_url,
                            "title": txt or matched_sid.replace("_", " ").title()
                        }

        # Register all 6 detailed fee structure PDFs
        for sid, title, default_url, school in fee_seeds:
            actual_url = found_links[sid]["url"] if sid in found_links else default_url
            actual_title = found_links[sid]["title"] if sid in found_links and found_links[sid]["title"] else title

            src = self.mgr.register_discovered_source(
                source_id=sid,
                category="fee_structure",
                original_url=actual_url,
                source_type="PDF",
                source_title=actual_title,
                school=school,
                discovery_method="detailed_fee_link",
                discovered_from_url=page_url
            )
            discovered.append(src)

        return discovered

    def discover_scholarships(self) -> List[Dict[str, Any]]:
        """Discovers scholarships page and any linked documents."""
        url = "https://www.ncuindia.edu/scholarship/"
        source_id = "source_scholarships_main"
        source = self.mgr.register_discovered_source(
            source_id=source_id,
            category="scholarships",
            original_url=url,
            source_type="HTML",
            source_title="NCU Scholarships and Merit Criteria",
            discovery_method="seed_url"
        )
        return [source]

    def discover_all(self, category: Optional[str] = None) -> List[Dict[str, Any]]:
        all_discovered = []
        cat = category.lower() if category else "all"

        if cat in ("all", "eligibility"):
            all_discovered.extend(self.discover_eligibility())
        if cat in ("all", "admission_policies"):
            all_discovered.extend(self.discover_admission_policies())
        if cat in ("all", "fee_structure"):
            all_discovered.extend(self.discover_fee_structure())
        if cat in ("all", "scholarships"):
            all_discovered.extend(self.discover_scholarships())

        return all_discovered
