"""
Course Aliases and Programme Entity Registry for NCU Admission Assistant RAG.
Provides comprehensive canonical mapping across all extracted datasets.
"""

from typing import Dict, List, Optional, Tuple

CANONICAL_PROGRAMMES = {
    # SOET - Engineering Undergraduate
    "BTech CSE": {
        "canonical_name": "BTech CSE",
        "full_title": "Bachelor of Technology in Computer Science and Engineering",
        "school": "School of Engineering and Technology",
        "level": "Undergraduate",
        "duration_years": 4,
        "aliases": [
            "B.Tech CSE",
            "B Tech CSE",
            "BTech - Computer Science and Engineering",
            "BTech – Computer Science and Engineering",
            "BTech Computer Science and Engineering",
            "B Tech Computer Science and Engineering",
            "B.Tech Computer Science and Engineering",
            "BTech in Computer Science and Engineering",
            "B Tech in Computer Science and Engineering",
            "Bachelor of Technology in Computer Science & Engineering",
            "Bachelor of Technology (BTech) in Computer Science and Engineering (CSE)",
            "Bachelor of Technology (BTech) - Computer Science and Engineering (CSE)",
            "BTech-CSE",
            "B.Tech-CSE"
        ]
    },
    "BTech ECE": {
        "canonical_name": "BTech ECE",
        "full_title": "Bachelor of Technology in Electronics and Communication Engineering",
        "school": "School of Engineering and Technology",
        "level": "Undergraduate",
        "duration_years": 4,
        "aliases": [
            "B.Tech ECE",
            "B Tech ECE",
            "BTech ECE (Semiconductor)",
            "BTech ECE (Semiconductor Design and Technology)",
            "BTech - ECE (Semiconductor Design and Technology)",
            "BTech – Electronics and Communication Engineering",
            "BTech Electronics and Communication Engineering",
            "B.Tech Electronics and Communication Engineering",
            "Bachelor of Technology in Electronics and Communication Engineering",
            "Bachelor of Technology (BTech) in Electronics and Communication Engineering (ECE) - Semiconductor",
            "Bachelor of Technology (BTech) in Electronics and Communication Engineering (ECE) – Semiconductor",
            "BTech-ECE"
        ]
    },
    "BTech Robotics & AI": {
        "canonical_name": "BTech Robotics & AI",
        "full_title": "Bachelor of Technology in Robotics and Artificial Intelligence",
        "school": "School of Engineering and Technology",
        "level": "Undergraduate",
        "duration_years": 4,
        "aliases": [
            "B.Tech Robotics & AI",
            "B.Tech Robotics and AI",
            "BTech Robotics & AI",
            "BTech Robotics and Artificial Intelligence",
            "BTech - Robotics & AI",
            "BTech – Robotics and Artificial Intelligence",
            "Bachelor of Technology in Robotics & Artificial Intelligence",
            "Bachelor of Technology (BTech) in Robotics & Artificial Intelligence (AI)",
            "BTech- Robotics & Artificial Intelligence"
        ]
    },

    # CME - Media, Design & IT
    "BCA Game Development": {
        "canonical_name": "BCA Game Development",
        "full_title": "Bachelor of Computer Applications in Game Development",
        "school": "School of Engineering and Technology",
        "level": "Undergraduate",
        "duration_years": 3,
        "aliases": [
            "BCA-GD",
            "BCA (Game Development)",
            "BCA in Game Development",
            "Bachelor of Computer Applications in Game Development",
            "Bachelor of Computer Applications in Game Development (BCA-GD)"
        ]
    },
    "BCA Media & IT": {
        "canonical_name": "BCA Media & IT",
        "full_title": "Bachelor of Computer Applications in Media and Information Technology",
        "school": "School of Engineering and Technology",
        "level": "Undergraduate",
        "duration_years": 3,
        "aliases": [
            "BCA-MIT",
            "BCA (Media & IT)",
            "BCA in Media & IT",
            "Bachelor of Computer Applications in Media & IT",
            "Bachelor of Computer Applications in Media & IT (BCA-MIT)",
            "BCA (Game Development, & Media and IT)"
        ]
    },
    "BSc Sound Engineering": {
        "canonical_name": "BSc Sound Engineering",
        "full_title": "Bachelor of Science in Sound Engineering",
        "school": "School of Engineering and Technology",
        "level": "Undergraduate",
        "duration_years": 3,
        "aliases": [
            "BSc-SE",
            "B.Sc Sound Engineering",
            "BSc in Sound Engineering",
            "Bachelor of Science in Sound Engineering",
            "Bachelor of Science in Sound Engineering (BSc-SE)",
            "BSc (Sound Engineering)"
        ]
    },
    "BSc Visual Effects & Animation": {
        "canonical_name": "BSc Visual Effects & Animation",
        "full_title": "Bachelor of Science in Visual Effects and Animation",
        "school": "School of Engineering and Technology",
        "level": "Undergraduate",
        "duration_years": 3,
        "aliases": [
            "BSc-VEA",
            "B.Sc Visual Effects and Animation",
            "BSc Visual Effects and Animation",
            "Bachelor of Science in Visual Effects and Animation",
            "Bachelor of Science in Visual Effects and Animation (BSc-VEA)",
            "BSc (Visual Effects and Animation)"
        ]
    },
    "BDes Communication Design": {
        "canonical_name": "BDes Communication Design",
        "full_title": "Bachelor of Design in Communication Design",
        "school": "School of Engineering and Technology",
        "level": "Undergraduate",
        "duration_years": 4,
        "aliases": [
            "B.Des",
            "BDes",
            "B.Des Communication Design",
            "B.Des - Communication Design",
            "B.Des – Communication Design",
            "BDes - Communication Design",
            "Bachelor of Design",
            "Bachelor of Design (BDes)",
            "Bachelor of Design in Communication Design",
            "Bachelor of Design (BDes) in Communication Design"
        ]
    },

    # SOET - Engineering & Computing Postgraduate
    "MTech CSE": {
        "canonical_name": "MTech CSE",
        "full_title": "Master of Technology in Computer Science and Engineering",
        "school": "School of Engineering and Technology",
        "level": "Postgraduate",
        "duration_years": 2,
        "aliases": [
            "M.Tech CSE",
            "M Tech CSE",
            "MTech CSE (2 Years)",
            "Master of Technology in Computer Science & Engineering",
            "Master of Technology in Computer Science and Engineering",
            "MTech-CSE",
            "MTech (CSE)"
        ]
    },
    "MTech Civil Engineering": {
        "canonical_name": "MTech Civil Engineering",
        "full_title": "Master of Technology in Civil Engineering",
        "school": "School of Engineering and Technology",
        "level": "Postgraduate",
        "duration_years": 2,
        "aliases": [
            "M.Tech Civil Engineering",
            "MTech Civil Engineering (2 Years)",
            "Master of Technology in Civil Engineering",
            "MTech-CE",
            "MTech (CE)"
        ]
    },
    "MTech Mechanical Engineering": {
        "canonical_name": "MTech Mechanical Engineering",
        "full_title": "Master of Technology in Mechanical Engineering",
        "school": "School of Engineering and Technology",
        "level": "Postgraduate",
        "duration_years": 2,
        "aliases": [
            "M.Tech Mechanical Engineering",
            "MTech ME (2 Years)",
            "Master of Technology in Mechanical Engineering",
            "MTech-ME",
            "MTech (ME)"
        ]
    },
    "MTech ECE": {
        "canonical_name": "MTech ECE",
        "full_title": "Master of Technology in Electronics and Communication Engineering",
        "school": "School of Engineering and Technology",
        "level": "Postgraduate",
        "duration_years": 2,
        "aliases": [
            "M.Tech ECE",
            "MTech ECE (2 Years)",
            "Master of Technology in Electronics & Communication Engineering",
            "MTech-ECE",
            "MTech (ECE)"
        ]
    },
    "MCA": {
        "canonical_name": "MCA",
        "full_title": "Master of Computer Applications",
        "school": "School of Engineering and Technology",
        "level": "Postgraduate",
        "duration_years": 2,
        "aliases": [
            "MCA-CSE",
            "Master of Computer Applications",
            "Master of Computer Applications (MCA)",
            "Master of Computer Applications (MCA-CSE)"
        ]
    },

    # School of Business
    "MBA": {
        "canonical_name": "MBA",
        "full_title": "Master of Business Administration (Finance, Marketing & HR)",
        "school": "School of Business",
        "level": "Postgraduate",
        "duration_years": 2,
        "aliases": [
            "Master of Business Administration",
            "Master of Business Administration (MBA)",
            "MBA (Finance, Marketing & HR)",
            "MBA - Finance, HR, Marketing",
            "MBA (Finanace , Marketing & HR )",
            "MBA General"
        ]
    },
    "MBA Business Analytics": {
        "canonical_name": "MBA Business Analytics",
        "full_title": "Master of Business Administration in Business Analytics",
        "school": "School of Business",
        "level": "Postgraduate",
        "duration_years": 2,
        "aliases": [
            "MBA-BA",
            "MBA - Business Analytics",
            "MBA - Business Analytics (2 Years)",
            "MBA Business Analytics",
            "Master of Business Administration - Business Analytics",
            "Master of Business Administration - Business Analytics (MBA-BA)"
        ]
    },

    # School of Law
    "BBA-LL.B (Hons)": {
        "canonical_name": "BBA-LL.B (Hons)",
        "full_title": "Bachelor of Business Administration and Bachelor of Laws (Hons) Integrated Degree",
        "school": "School of Law",
        "level": "Undergraduate",
        "duration_years": 5,
        "aliases": [
            "BBA-LLB",
            "BBA LLB",
            "BBA-LLB (Hons)",
            "BBA LLB (Hons)",
            "BBA-LL.B",
            "BBA-LL.B (Hons)",
            "BBA-LLB (Hons) (5 Years)",
            "BBA-LL.B (Hons)-Integrated Degree (5 Years)",
            "Bachelor of Business Administration and Bachelor of Laws",
            "Bachelor of Business Administration and Bachelor of Laws (BBA-LL.B (Hons))"
        ]
    },
    "LL.B": {
        "canonical_name": "LL.B",
        "full_title": "Bachelor of Laws (3 Years)",
        "school": "School of Law",
        "level": "Undergraduate",
        "duration_years": 3,
        "aliases": [
            "LLB",
            "LL.B",
            "LLB (3 Years)",
            "LL.B (3 Years)",
            "Bachelor of Laws",
            "Bachelor of Laws (LL.B)",
            "Bachelor of Laws (LL.B) -(3 Years)"
        ]
    },
    "LL.M": {
        "canonical_name": "LL.M",
        "full_title": "Master of Laws (1 Year)",
        "school": "School of Law",
        "level": "Postgraduate",
        "duration_years": 1,
        "aliases": [
            "LLM",
            "LL.M",
            "LLM (1 Year)",
            "LL.M (1 Year)",
            "Master of Laws",
            "Master of Laws (LL.M)",
            "Master of Laws (LL.M) - (1 Year)"
        ]
    },

    # School of Management & Liberal Studies
    "BBA General": {
        "canonical_name": "BBA General",
        "full_title": "Bachelor of Business Administration - General",
        "school": "School of Management and Liberal Studies",
        "level": "Undergraduate",
        "duration_years": 3,
        "aliases": [
            "BBA",
            "BBA-General",
            "BBA - General",
            "Bachelor of Business Administration",
            "Bachelor of Business Administration (BBA)",
            "Bachelor of Business Administration (BBA)-General"
        ]
    },
    "BBA Digital Marketing": {
        "canonical_name": "BBA Digital Marketing",
        "full_title": "Bachelor of Business Administration in Digital Marketing",
        "school": "School of Management and Liberal Studies",
        "level": "Undergraduate",
        "duration_years": 3,
        "aliases": [
            "BBA Digital Marketing",
            "BBA in Digital Marketing",
            "BBA Specialization in Digital Marketing",
            "BBA with Specialisation in Digital Marketing"
        ]
    },
    "BBA Business Analytics": {
        "canonical_name": "BBA Business Analytics",
        "full_title": "Bachelor of Business Administration in Business Analytics",
        "school": "School of Management and Liberal Studies",
        "level": "Undergraduate",
        "duration_years": 3,
        "aliases": [
            "BBA Business Analytics",
            "BBA in Business Analytics",
            "BBA Specialization in Business Analytics",
            "BBA with Specialisation in Business Analytics"
        ]
    },
    "BBA Family Business": {
        "canonical_name": "BBA Family Business",
        "full_title": "Bachelor of Business Administration in Entrepreneurship & Family Business",
        "school": "School of Management and Liberal Studies",
        "level": "Undergraduate",
        "duration_years": 3,
        "aliases": [
            "BBA-E&FB",
            "BBA Entrepreneurship & Family Business",
            "BBA in Family Business & Entrepreneurship",
            "BBA in Entrepreneurship & Family Business",
            "Bachelor of Business Administration in Entrepreneurship & Family Business"
        ]
    },
    "BCom (Hons)": {
        "canonical_name": "BCom (Hons)",
        "full_title": "Bachelor of Commerce (Honours)",
        "school": "School of Management and Liberal Studies",
        "level": "Undergraduate",
        "duration_years": 3,
        "aliases": [
            "BCom (Hons)",
            "B.Com (Hons)",
            "Bachelor of Commerce (Hons)",
            "Bachelor of Commerce (Honours)",
            "BCom (Hons) (All)"
        ]
    },
    "BCom (Hons) Financial Markets": {
        "canonical_name": "BCom (Hons) Financial Markets",
        "full_title": "Bachelor of Commerce (Honours) in Financial Markets",
        "school": "School of Management and Liberal Studies",
        "level": "Undergraduate",
        "duration_years": 3,
        "aliases": [
            "BCom (Hons)-FM",
            "BCom (Hons) Financial Markets",
            "BCom (Hons) in Financial Markets",
            "Bachelor of Commerce (Hons) in Financial Markets",
            "Bachelor of Commerce (Hons) in Financial Markets (BCom (Hons)-FM)"
        ]
    },
    "BA (Hons) Economics": {
        "canonical_name": "BA (Hons) Economics",
        "full_title": "Bachelor of Arts (Honours) in Economics",
        "school": "School of Management and Liberal Studies",
        "level": "Undergraduate",
        "duration_years": 3,
        "aliases": [
            "BA (Hons)-Eco",
            "BA (Hons) Economics",
            "BA (Hons) in Economics",
            "Bachelor of Arts (Hons) in Economics",
            "Bachelor of Arts (Hons) Economics"
        ]
    },
    "BA (Hons) Psychology": {
        "canonical_name": "BA (Hons) Psychology",
        "full_title": "Bachelor of Arts (Honours) in Psychology",
        "school": "School of Management and Liberal Studies",
        "level": "Undergraduate",
        "duration_years": 3,
        "aliases": [
            "BA (Hons)-Psy",
            "BA (Hons) Psychology",
            "BA (Hons) in Psychology",
            "Bachelor of Arts (Hons) in Psychology",
            "Bachelor of Arts (Hons) Psychology"
        ]
    },
    "BA (Hons) English": {
        "canonical_name": "BA (Hons) English",
        "full_title": "Bachelor of Arts (Honours) in English",
        "school": "School of Management and Liberal Studies",
        "level": "Undergraduate",
        "duration_years": 3,
        "aliases": [
            "BA (Hons)-Eng",
            "BA (Hons) English",
            "BA (Hons) in English",
            "Bachelor of Arts (Hons) in English",
            "Bachelor of Arts (Hons) English"
        ]
    },
    "M.Com (BFSI)": {
        "canonical_name": "M.Com (BFSI)",
        "full_title": "Master of Commerce in Banking, Financial Services and Insurance",
        "school": "School of Management and Liberal Studies",
        "level": "Postgraduate",
        "duration_years": 2,
        "aliases": [
            "M. Com (BFSI)",
            "MCom (BFSI)",
            "M.Com-BFSI",
            "Master of Commerce (BFSI)",
            "Master of Commerce- M. Com (BFSI)",
            "Master of Commerce in Banking, Financial Services and Insurance"
        ]
    },
    "MA Psychology": {
        "canonical_name": "MA Psychology",
        "full_title": "Master of Arts in Psychology",
        "school": "School of Management and Liberal Studies",
        "level": "Postgraduate",
        "duration_years": 2,
        "aliases": [
            "MA-Psy",
            "MA in Psychology",
            "Master of Arts in Psychology",
            "Master of Arts in Psychology (MA-Psy)"
        ]
    },
    "MA English": {
        "canonical_name": "MA English",
        "full_title": "Master of Arts in English",
        "school": "School of Management and Liberal Studies",
        "level": "Postgraduate",
        "duration_years": 2,
        "aliases": [
            "MA-Eng",
            "MA in English",
            "Master of Arts in English",
            "Master of Arts in English (MA-Eng)"
        ]
    },

    # Doctoral
    "PhD": {
        "canonical_name": "PhD",
        "full_title": "Doctor of Philosophy",
        "school": "University Wide",
        "level": "Doctoral",
        "duration_years": 3,
        "aliases": [
            "Ph.D",
            "PhD",
            "Doctor of Philosophy",
            "PhD Programme",
            "PhD Fee Structure"
        ]
    }
}

class CourseAliasResolver:
    def __init__(self):
        self._lookup: Dict[str, str] = {}
        for canon, data in CANONICAL_PROGRAMMES.items():
            self._lookup[self._normalize_key(canon)] = canon
            self._lookup[self._normalize_key(data["full_title"])] = canon
            for alias in data["aliases"]:
                self._lookup[self._normalize_key(alias)] = canon

    def _normalize_key(self, text: str) -> str:
        import re
        t = text.lower().replace("&", "and").replace(".", "").replace("-", " ")
        t = re.sub(r"\s+", " ", t).strip()
        return t

    def resolve(self, text: str) -> Optional[str]:
        """Resolves a raw programme string to its canonical programme name."""
        key = self._normalize_key(text)
        if key in self._lookup:
            return self._lookup[key]

        # Fuzzy substring match
        for k, canon in self._lookup.items():
            if k and (k in key or key in k):
                if len(k) > 4:
                    return canon
        return None

    def get_canonical_info(self, canonical_name: str) -> Optional[dict]:
        return CANONICAL_PROGRAMMES.get(canonical_name)

    def export_alias_json(self) -> dict:
        """Exports the central programme alias mapping as specified in Output C."""
        result = {}
        for canon, data in CANONICAL_PROGRAMMES.items():
            result[canon] = sorted(list(set(data["aliases"])))
        return result

