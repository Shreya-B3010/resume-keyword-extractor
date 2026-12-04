"""Text cleaning, sentence splitting, tokenisation, stop-word removal, lemmatisation."""
import re
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS

# Words that appear in almost every resume and carry no meaning as keywords
RESUME_STOPWORDS = {
    "resume", "curriculum", "vitae", "email", "phone", "mobile", "address", "name",
    "objective", "summary", "profile", "declaration", "hereby", "date", "place",
    "january", "february", "march", "april", "may", "june", "july", "august",
    "september", "october", "november", "december", "jan", "feb", "mar", "apr",
    "jun", "jul", "aug", "sep", "oct", "nov", "dec", "present", "year", "years",
    "month", "months", "using", "used", "work", "worked", "working", "good",
    "knowledge", "skills", "skill", "experience", "education", "projects", "project",
    "linkedin", "github", "com", "www", "http", "https", "gmail", "etc",
    "required", "requirements", "looking", "candidate", "role", "ability",
    "strong", "plus", "preferred", "responsibilities", "job", "hiring",
}
STOPWORDS = set(ENGLISH_STOP_WORDS) | RESUME_STOPWORDS

TOKEN_RE = re.compile(r"[a-z][a-z0-9]*(?:[.\-/][a-z0-9]+)*(?:\+\+|#)?")
EMAIL_RE = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
URL_RE = re.compile(r"(?:https?://|www\.)\S+|(?:linkedin|github)\.com/\S+", re.I)


def clean_text(text):
    text = text.replace("\r", "\n").replace("•", "\n").replace("▪", "\n")
    text = re.sub(r"[ \t]+", " ", text)
    return re.sub(r"\n\s*\n+", "\n", text).strip()


def strip_contacts(text):
    """Remove e-mails, links and long numbers so they never become keywords."""
    text = EMAIL_RE.sub(" . ", text)
    text = URL_RE.sub(" . ", text)
    return re.sub(r"\+?\d[\d\s\-()]{8,}\d", " . ", text)


def split_sentences(text):
    parts = re.split(r"\n+|(?<=[.!?;])\s+", text)
    return [p.strip() for p in parts if p.strip()]


def tokenize(sentence):
    return TOKEN_RE.findall(sentence.lower())


def lemmatize(word):
    """Small rule-based lemmatiser: reduces plural nouns to singular."""
    keep = {"analysis", "aws", "pandas", "keras", "redis", "kubernetes", "jenkins",
            "statistics", "analytics", "business", "process", "css", "js", "status"}
    if word in keep or len(word) <= 3 or "." in word:
        return word
    if word.endswith("ies") and len(word) > 4:
        return word[:-3] + "y"
    if word.endswith(("sses", "xes", "ches", "shes")):
        return word[:-2]
    if word.endswith("s") and not word.endswith(("ss", "us", "is")):
        return word[:-1]
    return word


def is_content_word(word):
    return word not in STOPWORDS and len(word) > 1


def process(text):
    """Return one list of lemmatised tokens per sentence (stop words kept)."""
    sentences = split_sentences(strip_contacts(clean_text(text)))
    result = []
    for s in sentences:
        # commas, pipes, colons and brackets break phrases
        for chunk in re.split(r"[,|:()\[\]]+", s):
            tokens = [lemmatize(t) for t in tokenize(chunk)]
            if tokens:
                result.append(tokens)
    return result
