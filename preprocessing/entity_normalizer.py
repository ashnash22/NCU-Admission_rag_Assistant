"""
Entity Normalizer for NCU Admission Assistant RAG Pipeline.
Normalizes:
- University canonical name
- School canonical name
- Programme canonical name, level, duration using CourseAliasResolver
- Admission category (General, Haryana General, SC, OBC, Kashmiri Migrant, NRI)
- Fee category (Tuition, Development, Caution Money, Semester, Annual)
- Scholarship category (Merit, Haryana Domicile, Sibling, Alumnus)
- Entrance examination (JEE Mains, CUET-UG, CLAT, CAT, GATE, etc.)
"""

import re
from typing import Dict, List, Optional, Tuple, Any
from preprocessing.course_aliases import CourseAliasResolver, CANONICAL_PROGRAMMES

CANONICAL_UNIVERSITY = "The NorthCap University"

SCHOOL_MAPPINGS = {
    "School of Engineering and Technology": [
        "soet", "school of engineering & technology", "school of engineering and technology",
        "engineering", "school of engineering"
    ],
    "School of Business": [
        "sob", "school of business", "business school", "management"
    ],
    "School of Law": [
        "sol", "school of law", "law school", "faculty of law"
    ],
    "School of Management and Liberal Studies": [
        "som", "som&ls", "somls", "school of management", "school of management and liberal studies",
        "school of management & liberal studies", "liberal studies", "centre for language learning", "cll"
    ],
    "Centre for Multidisciplinary Education": [
        "cme", "centre for multidisciplinary education", "center for multidisciplinary education",
        "multidisciplinary education"
    ],
    "University Wide": [
        "university wide", "phd", "doctoral", "central", "all schools"
    ]
}

ADMISSION_CATEGORY_MAPPINGS = {
    "General": [
        "general", "all india", "open", "aic", "all india category"
    ],
    "Haryana General (25% Quota)": [
        "haryana general", "haryana general (25% quota)", "haryana quota", "haryana domicile",
        "haryana resident", "haryana category"
    ],
    "Kashmiri Migrant": [
        "kashmiri migrant", "kashmiri migrants", "km"
    ],
    "NRI / International": [
        "nri", "international", "foreign national", "foreign students", "pio", "oci", "nri/international"
    ],
    "Scheduled Caste (SC)": [
        "sc", "scheduled caste"
    ],
    "Other Backward Class (OBC)": [
        "obc", "other backward class"
    ]
}

ENTRANCE_EXAM_MAPPINGS = {
    "JEE Mains": [
        "jee main", "jee mains", "jee (main)", "jee-main", "jee", "iit jee"
    ],
    "CUET-UG": [
        "cuet-ug", "cuet ug", "cuet (ug)", "cuet", "common university entrance test"
    ],
    "CUET-PG": [
        "cuet-pg", "cuet pg", "cuet (pg)"
    ],
    "CLAT": [
        "clat", "common law admission test"
    ],
    "LSAT-India": [
        "lsat", "lsat-india", "lsat india"
    ],
    "CAT": [
        "cat", "common admission test"
    ],
    "MAT": [
        "mat", "management aptitude test"
    ],
    "XAT": [
        "xat", "xavier aptitude test"
    ],
    "CMAT": [
        "cmat", "common management admission test"
    ],
    "NMAT": [
        "nmat"
    ],
    "GATE": [
        "gate", "graduate aptitude test in engineering"
    ],
    "NIMCET": [
        "nimcet"
    ],
    "NCU Entrance Test": [
        "ncu entrance test", "ncu test", "npat", "npet", "ncu entrance examination",
        "university entrance test", "ncu's test", "university test"
    ],
    "NEET": [
        "neet", "national eligibility cum entrance test"
    ]
}

FEE_CATEGORY_MAPPINGS = {
    "Tuition Fee": ["tuition fee", "tuition", "academic fee"],
    "Development Fee": ["development fee", "development charges", "development"],
    "Caution Money (Refundable)": ["caution money", "refundable security", "security deposit", "caution deposit", "caution money deposit"],
    "Annual Fee": ["annual fee", "total fee per annum", "total annual fee", "yearly fee"],
    "Semester Fee": ["semester fee", "sem fee", "per semester"],
    "Alumni Association Fee": ["alumni fee", "alumni association fee"],
    "Medical Insurance Fee": ["medical insurance", "insurance fee"],
    "Hostel Fee": ["hostel fee", "accommodation fee", "boarding"],
    "NRI / International Fee": ["nri fee", "international fee", "foreign student fee", "annual fee (us$)"]
}

SCHOLARSHIP_CATEGORY_MAPPINGS = {
    "Merit Scholarship": ["merit", "merit scholarship", "academic merit", "academic scholarship"],
    "Haryana Domicile Fee Concession": ["haryana domicile", "haryana resident concession", "haryana concession", "fee concession for haryana residents"],
    "Sibling Concession": ["sibling", "sibling concession"],
    "NCU Alumnus Concession": ["alumnus", "alumni", "ncu alumnus concession", "alumni concession"],
    "Girl Child Concession": ["girl child", "female concession", "single girl child"]
}

class EntityNormalizer:
    def __init__(self):
        self.course_resolver = CourseAliasResolver()

    def normalize_university(self, raw_name: Optional[str] = None) -> str:
        return CANONICAL_UNIVERSITY

    def normalize_school(self, raw_school: str) -> Optional[str]:
        if not raw_school:
            return None
        clean = raw_school.strip().lower()
        for canonical, aliases in SCHOOL_MAPPINGS.items():
            if clean == canonical.lower():
                return canonical
            for alias in aliases:
                if alias in clean or clean in alias:
                    return canonical
        return raw_school.strip()

    def normalize_programme(self, raw_programme: str) -> Tuple[Optional[str], Optional[dict]]:
        """
        Resolves programme name to canonical name and returns canonical info.
        Returns: (canonical_name, programme_metadata_dict)
        """
        if not raw_programme:
            return None, None
        canon = self.course_resolver.resolve(raw_programme)
        if canon:
            info = self.course_resolver.get_canonical_info(canon)
            return canon, info
        return None, None

    def normalize_admission_category(self, raw_cat: str) -> Optional[str]:
        if not raw_cat:
            return "General"
        clean = raw_cat.strip().lower()
        for canonical, aliases in ADMISSION_CATEGORY_MAPPINGS.items():
            for alias in aliases:
                if alias in clean:
                    return canonical
        return raw_cat.strip()

    def normalize_entrance_exams(self, text: str) -> List[str]:
        """
        Extracts and normalizes all entrance examinations mentioned in a text.
        """
        found = set()
        clean = text.lower()
        for canonical, aliases in ENTRANCE_EXAM_MAPPINGS.items():
            for alias in aliases:
                # Use word boundary search
                pattern = r"\b" + re.escape(alias) + r"\b"
                if re.search(pattern, clean):
                    found.add(canonical)
                    break
        return sorted(list(found))

    def normalize_fee_category(self, raw_fee_cat: str) -> Optional[str]:
        if not raw_fee_cat:
            return None
        clean = raw_fee_cat.strip().lower()
        for canonical, aliases in FEE_CATEGORY_MAPPINGS.items():
            for alias in aliases:
                if alias in clean:
                    return canonical
        return raw_fee_cat.strip()

    def normalize_scholarship_category(self, raw_sch: str) -> Optional[str]:
        if not raw_sch:
            return None
        clean = raw_sch.strip().lower()
        for canonical, aliases in SCHOLARSHIP_CATEGORY_MAPPINGS.items():
            for alias in aliases:
                if alias in clean:
                    return canonical
        return raw_sch.strip()

