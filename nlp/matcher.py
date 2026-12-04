"""Compare a resume with a job description, and rate resume quality."""
import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .entities import find_skills
from .keywords import extract_keywords, _analyzer
from .preprocess import process


def _flat(skills):
    return {s for group in skills.values() for s in group}


def match_job(resume, job):
    try:
        m = TfidfVectorizer(analyzer=_analyzer, sublinear_tf=True).fit_transform([resume, job])
        similarity = float(cosine_similarity(m[0], m[1])[0][0])
    except ValueError:                       # nothing but stop words
        similarity = 0.0
    have, need = _flat(find_skills(resume)), _flat(find_skills(job))
    resume_text = " " + " ".join(" ".join(t) for t in process(resume)) + " "
    keywords = [k["keyword"] for k in extract_keywords(job, 15)]
    present = [k for k in keywords if f" {k} " in resume_text]
    skill_cov = len(have & need) / len(need) if need else None
    kw_cov = len(present) / len(keywords) if keywords else 0.0
    # cosine similarity between two short documents is rarely above 0.5, so rescale
    sim = min(similarity / 0.5, 1.0)
    if skill_cov is None:
        score = 0.5 * sim + 0.5 * kw_cov
    else:
        score = 0.6 * skill_cov + 0.2 * kw_cov + 0.2 * sim
    return {
        "score": round(100 * score),
        "cosine_similarity": round(similarity, 3),
        "skill_coverage": None if skill_cov is None else round(100 * skill_cov),
        "keyword_coverage": round(100 * kw_cov),
        "matched_skills": sorted(have & need),
        "missing_skills": sorted(need - have),
        "matched_keywords": present,
        "missing_keywords": [k for k in keywords if k not in present],
    }


def quality_check(text, contacts, sections, skills):
    words = len(text.split())
    verbs = r"\b(developed|built|designed|created|implemented|led|managed|improved|analy[sz]ed|optimi[sz]ed|achieved|reduced|increased|deployed|trained)\b"
    checks = [
        ("Email address present", bool(contacts["email"]), 10, "Add a professional email address."),
        ("Phone number present", bool(contacts["phone"]), 10, "Add your phone number."),
        ("Skills section", "Skills" in sections, 15, "Add a clearly titled 'Skills' section."),
        ("Education section", "Education" in sections, 10, "Add an 'Education' section."),
        ("Experience or projects section", bool({"Experience", "Projects"} & set(sections)), 15, "Add 'Experience' or 'Projects'."),
        ("At least 6 recognised skills", len(_flat(skills)) >= 6, 15, "List more specific tools and technologies."),
        ("Action verbs used", len(re.findall(verbs, text, re.I)) >= 3, 10, "Start bullet points with verbs like 'Developed' or 'Designed'."),
        ("Measurable results", bool(re.search(r"\d+\s*%|\b\d+\+?\s+(users|clients|students|records|projects)", text, re.I)), 10, "Quantify results, e.g. 'improved accuracy by 12%'."),
        ("Sensible length (150-1000 words)", 150 <= words <= 1000, 5, "Keep the resume between 150 and 1000 words."),
    ]
    return {
        "score": sum(w for _, ok, w, _ in checks if ok),
        "checks": [{"label": l, "passed": ok, "tip": tip} for l, ok, _, tip in checks],
    }
