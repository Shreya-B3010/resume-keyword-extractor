"""Rule-based information extraction: contacts, name, sections, education, skills."""
import json
import re
from pathlib import Path

from .preprocess import clean_text, EMAIL_RE

SKILLS = json.loads((Path(__file__).resolve().parent.parent / "data" / "skills.json").read_text(
    encoding="utf-8"))

SECTION_HEADINGS = {
    "Summary": ["summary", "objective", "career objective", "profile", "about me", "professional summary"],
    "Skills": ["skills", "technical skills", "key skills", "core competencies"],
    "Experience": ["experience", "work experience", "employment history", "internship", "internships", "professional experience"],
    "Education": ["education", "academic details", "qualifications", "academics"],
    "Projects": ["projects", "academic projects", "personal projects"],
    "Certifications": ["certifications", "certificates", "courses"],
    "Achievements": ["achievements", "awards", "accomplishments"],
}

DEGREE_RE = re.compile(
    r"(?<![A-Za-z])(b\.?\s?tech|m\.?\s?tech|b\.e\.|m\.e\.|b\.?\s?sc|m\.?\s?sc|bca|mca|mba|bba|"
    r"b\.?\s?com|m\.?\s?com|ph\.?d|bachelor(?:'s)?|master(?:'s)?|diploma|higher secondary|"
    r"intermediate|class (?:x|xii|10|12)(?:th)?)(?![A-Za-z])", re.I)


def find_skills(text):
    """Dictionary (gazetteer) matching with word boundaries, so 'java' != 'javascript'."""
    low = re.sub(r"\s+", " ", text.lower())
    found = {}
    for category, skills in SKILLS.items():
        for skill, aliases in skills.items():
            for alias in aliases:
                if re.search(rf"(?<![a-z0-9]){re.escape(alias)}(?![a-z0-9+#])", low):
                    found.setdefault(category, []).append(skill)
                    break
    # single letter language "C" listed on its own, e.g. "Languages: C, C++"
    if re.search(r"(?:languages?|skills)\s*:[^\n]*?(?<![\w+#.])C(?=\s*(?:,|\||$))", text, re.I | re.M):
        langs = found.setdefault("Programming Languages", [])
        if "C" not in langs:
            langs.append("C")
    return found


def find_contacts(text):
    email = EMAIL_RE.search(text)
    phone = None
    for m in re.finditer(r"\+?\d[\d \-()]{8,}\d", text):
        if 10 <= len(re.sub(r"\D", "", m.group())) <= 13:
            phone = m.group().strip()
            break
    linkedin = re.search(r"linkedin\.com/in/[\w\-%]+", text, re.I)
    github = re.search(r"github\.com/[\w\-]+", text, re.I)
    return {
        "email": email.group().rstrip(".") if email else None,
        "phone": phone,
        "linkedin": linkedin.group() if linkedin else None,
        "github": github.group() if github else None,
    }


def find_name(text):
    """Heuristic: the first short line made only of alphabetic words."""
    headings = {h for hs in SECTION_HEADINGS.values() for h in hs} | {"resume", "curriculum vitae"}
    for line in clean_text(text).split("\n")[:6]:
        line = line.strip()
        words = line.split()
        if 1 < len(words) <= 4 and line.lower() not in headings and all(
                re.fullmatch(r"[A-Za-z][A-Za-z.'\-]*", w) for w in words):
            return line.title()
    return None


def find_sections(text):
    sections, current = {}, None
    for line in clean_text(text).split("\n"):
        key = line.strip().lower().rstrip(":").strip()
        match = next((s for s, names in SECTION_HEADINGS.items() if key in names), None)
        if match:
            current = match
            sections.setdefault(current, [])
        elif current:
            sections[current].append(line.strip())
    return sections


def find_education(text):
    return [l.strip() for l in clean_text(text).split("\n") if DEGREE_RE.search(l)][:6]


def find_experience_years(text):
    values = [float(v) for v in re.findall(
        r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)(?:\s+of)?(?:\s+\w+)?\s+experience", text, re.I)]
    return max(values) if values else None
