"""Keyword extraction with TF-IDF, TextRank and RAKE, combined into one score."""
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from .preprocess import process, is_content_word

BACKGROUND = (Path(__file__).resolve().parent.parent / "data" / "background.txt").read_text(
    encoding="utf-8").splitlines()


def candidate_phrases(sentences, max_len=3):
    """Runs of consecutive content words; long runs are cut into n-grams."""
    phrases = []
    for tokens in sentences:
        run = []
        for t in tokens + ["the"]:          # sentinel closes the last run
            if is_content_word(t):
                run.append(t)
                continue
            if run:
                if len(run) <= max_len:
                    phrases.append(tuple(run))
                else:
                    phrases += [tuple(run[i:i + 2]) for i in range(0, len(run), 2)]
            run = []
    return phrases


def _analyzer(doc):
    """Unigrams, bigrams and trigrams that never cross a stop word or sentence."""
    grams = []
    for tokens in process(doc):
        for n in (1, 2, 3):
            for i in range(len(tokens) - n + 1):
                g = tokens[i:i + n]
                if all(is_content_word(w) for w in g):
                    grams.append(" ".join(g))
    return grams


def tfidf_scores(text):
    corpus = [d for d in BACKGROUND if d.strip()] + [text]
    vec = TfidfVectorizer(analyzer=_analyzer, sublinear_tf=True)
    matrix = vec.fit_transform(corpus)
    row = matrix[len(corpus) - 1].toarray()[0]
    return {term: float(s) for term, s in zip(vec.get_feature_names_out(), row) if s > 0}


def textrank_scores(sentences, window=4, damping=0.85, iterations=60):
    """PageRank over a word co-occurrence graph."""
    graph = defaultdict(Counter)
    for tokens in sentences:
        words = [t for t in tokens if is_content_word(t)]
        for i, w in enumerate(words):
            for other in words[i + 1:i + window]:
                if other != w:
                    graph[w][other] += 1
                    graph[other][w] += 1
    nodes = list(graph)
    if not nodes:
        return {}
    index = {w: i for i, w in enumerate(nodes)}
    m = np.zeros((len(nodes), len(nodes)))
    for w, links in graph.items():
        total = sum(links.values())
        for other, weight in links.items():
            m[index[other], index[w]] = weight / total
    rank = np.full(len(nodes), 1 / len(nodes))
    for _ in range(iterations):
        rank = (1 - damping) / len(nodes) + damping * m @ rank
    return {w: float(rank[index[w]]) for w in nodes}


def rake_scores(phrases):
    """RAKE: word score = degree / frequency, phrase score = sum of word scores."""
    freq, degree = Counter(), Counter()
    for p in phrases:
        for w in p:
            freq[w] += 1
            degree[w] += len(p)
    return {" ".join(p): sum(degree[w] / freq[w] for w in p) for p in set(phrases)}


def _normalise(scores):
    if not scores:
        return {}
    top = max(scores.values())
    return {k: v / top for k, v in scores.items()}


def extract_keywords(text, top_n=20):
    sentences = process(text)
    phrases = candidate_phrases(sentences)
    if not phrases:
        return []
    counts = Counter(" ".join(p) for p in phrases)
    word_rank = textrank_scores(sentences)
    tfidf = _normalise(tfidf_scores(text))
    textrank = _normalise({
        p: sum(word_rank.get(w, 0) for w in p.split()) / len(p.split()) ** 0.5 for p in counts})
    rake = _normalise(rake_scores(phrases))

    ranked = []
    for phrase in counts:
        t, r, k = tfidf.get(phrase, 0), textrank.get(phrase, 0), rake.get(phrase, 0)
        ranked.append({
            "keyword": phrase,
            "score": round(100 * (0.45 * t + 0.40 * r + 0.15 * k), 1),
            "tfidf": round(t, 3), "textrank": round(r, 3), "rake": round(k, 3),
            "count": counts[phrase],
        })
    ranked.sort(key=lambda x: (-x["score"], x["keyword"]))

    # drop phrases that are contained in (or contain) a better ranked phrase
    chosen = []
    for item in ranked:
        padded = f" {item['keyword']} "
        if any(padded in f" {c['keyword']} " or f" {c['keyword']} " in padded for c in chosen):
            continue
        chosen.append(item)
        if len(chosen) == top_n:
            break
    return chosen
