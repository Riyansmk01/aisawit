"""Pencarian semantik hibrida: cosine similarity vektor + pencocokan kata kunci."""
import re
import numpy as np
from config import TOP_K, MIN_SCORE
from indexer import load_index
import ollama_client

STOPWORDS = {
    "apa", "itu", "yang", "dan", "di", "ke", "dari", "pada", "untuk", "dengan",
    "bagaimana", "kapan", "berapa", "apakah", "tentang", "ini", "saya", "sawit", "kelapa",
}


def _keyword_bonus(query: str, text: str) -> float:
    tokens = {
        t for t in re.findall(r"[a-z0-9]+", query.lower())
        if len(t) >= 3 and t not in STOPWORDS
    }
    if not tokens:
        return 0.0
    low = text.lower()
    hits = sum(1 for tok in tokens if tok in low)
    return 0.25 * (hits / len(tokens))


def search(query: str, top_k: int = TOP_K, embed_fn=None, index=None):
    embed_fn = embed_fn or ollama_client.embed
    index = index or load_index()
    if not index["chunks"]:
        return []
    q = np.array(embed_fn([query])[0], dtype=float)
    m = np.array([c["vector"] for c in index["chunks"]], dtype=float)
    vec_scores = m @ q / (np.linalg.norm(m, axis=1) * np.linalg.norm(q) + 1e-9)
    hybrid_scores = np.array(
        [float(vec_scores[i]) + _keyword_bonus(query, c["text"]) for i, c in enumerate(index["chunks"])]
    )
    order = np.argsort(-hybrid_scores)[:top_k]
    return [
        {"score": float(min(1.0, hybrid_scores[i])), **index["chunks"][i]}
        for i in order
        if vec_scores[i] >= MIN_SCORE
    ]
