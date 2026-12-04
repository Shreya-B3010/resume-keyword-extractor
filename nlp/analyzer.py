"""The full NLP pipeline."""
import re

from .entities import (find_contacts, find_education, find_experience_years, find_name,
                       find_sections, find_skills)
from .keywords import extract_keywords
from .matcher import match_job, quality_check
from .preprocess import clean_text, process, is_content_word


def analyze(text, job_description="", top_n=20):
    text = clean_text(text)
    contacts, sections, skills = find_contacts(text), find_sections(text), find_skills(text)
    tokens = [t for s in process(text) for t in s]
    content = [t for t in tokens if is_content_word(t)]
    name = find_name(text)
    # the candidate's own name is not a keyword
    keyword_text = re.sub(re.escape(name), " . ", text, flags=re.I) if name else text
    return {
        "name": name,
        "contacts": contacts,
        "education": find_education(text),
        "experience_years": find_experience_years(text),
        "sections": list(sections),
        "skills": skills,
        "keywords": extract_keywords(keyword_text, top_n),
        "quality": quality_check(text, contacts, sections, skills),
        "match": match_job(text, job_description) if job_description.strip() else None,
        "stats": {"words": len(text.split()), "tokens": len(tokens),
                  "content_tokens": len(content), "unique_terms": len(set(content))},
        "text": text,
    }
