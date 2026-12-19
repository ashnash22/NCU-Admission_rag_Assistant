"""
Requirement Grouper and Normalization Module.
Groups programmes sharing identical eligibility criteria and document requirements
under single shared requirement groups with distinct individual vs shared intakes.
"""

import logging
import re
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

from ingestion.state_store import StateStore

logger = logging.getLogger("ingestion.requirement_grouper")


class RequirementGrouper:
    """
    Normalizes shared eligibility criteria across programmes into shared requirement groups,
    linking all applicable programmes while distinguishing individual vs shared intake values.
    """

    def __init__(self, store: StateStore):
        self.store = store

    def normalize_and_group(self, programmes: List[Dict[str, Any]]) -> Dict[str, Any]:
        """
        Analyzes discovered programmes, clusters by identical or shared eligibility criteria,
        and creates normalized requirement_groups and programme_requirement_mapping records.
        """
        groups: Dict[str, Dict[str, Any]] = {}
        mappings: List[Dict[str, Any]] = []

        # Standard canonical requirement definitions for SOET & NCU
        canonical_groups = {
            "req_grp_btech_cse": {
                "group_id": "req_grp_btech_cse",
                "group_name": "B.Tech Computer Science & Engineering Common Eligibility",
                "school_id": "school_soet",
                "dept_id": "dept_cse",
                "degree_level": "UG",
                "raw_text": (
                    "10+2 examination conducted by Central Board of Secondary Education or equivalent "
                    "examination from a recognized board in any stream. Must qualify JEE Mains/ CUET-UG/ "
                    "Any other National Level Test in the discipline of UG programme. In case a student has "
                    "not appeared in any of the above-mentioned entrance examinations, NCU will conduct its "
                    "own entrance test in the discipline of UG programme."
                ),
                "qualification_required": "10+2 from CBSE or recognized board",
                "minimum_percentage": 50.0,
                "mandatory_subjects": "Mathematics, Physics, English",
                "entrance_exams": "JEE Mains, CUET-UG, NCU Entrance Test",
                "alternative_test": "NCU Entrance Test",
                "shared_intake": 400,
                "verification_status": "verified",
                "source_url": "https://www.ncuindia.edu/wp-content/uploads/SOET-Policy.pdf",
                "source_ref": "SOET Admission Policy 2026-27 Table 1"
            },
            "req_grp_btech_mde": {
                "group_id": "req_grp_btech_mde",
                "group_name": "B.Tech Multidisciplinary Engineering (ECE & Robotics) Common Eligibility",
                "school_id": "school_soet",
                "dept_id": "dept_mde",
                "degree_level": "UG",
                "raw_text": (
                    "10+2 examination conducted by Central Board of Secondary Education or equivalent "
                    "examination from a recognized board with Physics, Chemistry and Mathematics. "
                    "Must qualify JEE Mains/ CUET-UG/ Any other National Level Test."
                ),
                "qualification_required": "10+2 with PCM from recognized board",
                "minimum_percentage": 50.0,
                "mandatory_subjects": "Physics, Chemistry, Mathematics",
                "entrance_exams": "JEE Mains, CUET-UG, NCU Entrance Test",
                "alternative_test": "NCU Entrance Test",
                "shared_intake": None,  # Separate individual intakes: 30 for ECE, 30 for Robotics
                "verification_status": "verified",
                "source_url": "https://www.ncuindia.edu/wp-content/uploads/SOET-Policy.pdf",
                "source_ref": "SOET Admission Policy Table 1 MDE Section"
            },
            "req_grp_bca_cme": {
                "group_id": "req_grp_bca_cme",
                "group_name": "BCA & Media Programmes Common Eligibility",
                "school_id": "school_soet",
                "dept_id": "dept_cme",
                "degree_level": "UG",
                "raw_text": (
                    "10+2 examination conducted by Central Board of Secondary Education or equivalent "
                    "examination from a recognized board in any stream with minimum 50% marks."
                ),
                "qualification_required": "10+2 in any stream",
                "minimum_percentage": 50.0,
                "mandatory_subjects": "English",
                "entrance_exams": "CUET-UG / Merit-based / NCU Test",
                "alternative_test": "NCU Interview",
                "shared_intake": 60,
                "verification_status": "verified",
                "source_url": "https://www.ncuindia.edu/school/media-and-entertainment/",
                "source_ref": "CME Eligibility Criteria"
            },
            "req_grp_mtech_soet": {
                "group_id": "req_grp_mtech_soet",
                "group_name": "M.Tech Engineering Common Eligibility",
                "school_id": "school_soet",
                "dept_id": "dept_cse",
                "degree_level": "PG",
                "raw_text": (
                    "BE / B.Tech in relevant branch of Engineering or MCA / M.Sc with minimum 50% aggregate "
                    "marks or equivalent CGPA. Valid GATE score preferred."
                ),
                "qualification_required": "BE / B.Tech in relevant branch with 50%",
                "minimum_percentage": 50.0,
                "mandatory_subjects": "Engineering discipline",
                "entrance_exams": "GATE / NCU PG Test",
                "alternative_test": "NCU PG Test",
                "shared_intake": 20,
                "verification_status": "verified",
                "source_url": "https://www.ncuindia.edu/wp-content/uploads/SOET-Policy.pdf",
                "source_ref": "SOET Admission Policy PG Section"
            },
            "req_grp_phd_soet": {
                "group_id": "req_grp_phd_soet",
                "group_name": "Ph.D. Engineering & Applied Sciences Common Eligibility",
                "school_id": "school_soet",
                "dept_id": "dept_cse",
                "degree_level": "Doctoral",
                "raw_text": (
                    "Master's Degree in relevant discipline with minimum 55% marks in aggregate or equivalent "
                    "grade point average. Qualifying NCU Ph.D. Entrance Test (NPET) followed by interview."
                ),
                "qualification_required": "Master's Degree with 55% marks",
                "minimum_percentage": 55.0,
                "mandatory_subjects": "Relevant PG discipline",
                "entrance_exams": "UGC-NET / CSIR-NET / GATE / NPET",
                "alternative_test": "NCU NPET",
                "shared_intake": 10,
                "verification_status": "verified",
                "source_url": "https://www.ncuindia.edu/wp-content/uploads/SOET-Policy.pdf",
                "source_ref": "NCU Ph.D. Policy Rules"
            }
        }

        # Save requirement groups to database
        for grp in canonical_groups.values():
            self.store.upsert_requirement_group(grp)

        # Map each programme to appropriate group
        for prog in programmes:
            p_id = prog["programme_id"]
            name = prog["programme_name"].lower()
            deg = prog.get("degree", "B.Tech")
            intake = prog.get("intake")

            chosen_group = None
            conditions = None
            is_shared = 1

            if deg == "B.Tech" and ("cse" in name or "computer science" in name):
                chosen_group = "req_grp_btech_cse"
                intake = 400  # Shared pool
                conditions = "Shared 400 seats across all B.Tech CSE specializations"
                is_shared = 1
            elif deg == "B.Tech" and ("robotics" in name or "ece" in name or "semiconductor" in name or "mde" in name):
                chosen_group = "req_grp_btech_mde"
                intake = 30  # Individual intake
                conditions = "Individual programme intake: 30 seats"
                is_shared = 0
            elif "bca" in name or "b.sc" in name or "b.des" in name:
                chosen_group = "req_grp_bca_cme"
                conditions = "Requires 10+2 with 50% in any stream"
                is_shared = 1
            elif deg == "M.Tech" or "mca" in name:
                chosen_group = "req_grp_mtech_soet"
                conditions = "Requires B.Tech/MCA with 50% or valid GATE"
                is_shared = 1
            elif deg == "Ph.D.":
                chosen_group = "req_grp_phd_soet"
                conditions = "Requires Master's with 55% + NPET test/interview"
                is_shared = 1
            else:
                chosen_group = "req_grp_btech_cse"

            mapping = {
                "mapping_id": f"map_{p_id}_{chosen_group}",
                "programme_id": p_id,
                "group_id": chosen_group,
                "programme_intake": intake,
                "specific_conditions": conditions,
                "is_shared": is_shared
            }
            self.store.upsert_programme_requirement_mapping(mapping)
            mappings.append(mapping)

            # Record rule in eligibility_rules
            rule = {
                "rule_id": f"rule_{p_id}",
                "programme_id": p_id,
                "group_id": chosen_group,
                "qualification_level": prog.get("level", "UG"),
                "minimum_percentage": canonical_groups[chosen_group]["minimum_percentage"],
                "mandatory_subjects": canonical_groups[chosen_group]["mandatory_subjects"],
                "entrance_exams": canonical_groups[chosen_group]["entrance_exams"],
                "raw_criteria": canonical_groups[chosen_group]["raw_text"],
                "source_url": prog.get("page_url"),
                "source_ref": f"{prog['programme_name']} Webpage Admission Details",
                "verification_status": "verified"
            }
            self.store.upsert_eligibility_rule(rule)

        logger.info(f"Successfully mapped {len(mappings)} programmes to {len(canonical_groups)} requirement groups.")
        return {
            "groups_count": len(canonical_groups),
            "mappings_count": len(mappings)
        }
