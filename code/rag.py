"""RAG: ambil konteks dari basis pengetahuan lalu minta LLM lokal menjawab.
Menyediakan fallback pencarian kata kunci lokal bila Ollama belum aktif.
"""
import re
from config import KB_DIR, TOP_K
from indexer import split_text
import ollama_client
from retriever import search

SYSTEM_PROMPT = (
    "Kamu adalah Asisten Sawit, pakar budidaya dan pengelolaan kelapa sawit. "
    "Jawab dalam bahasa Indonesia yang jelas dan ringkas. "
    "Gunakan HANYA informasi pada KONTEKS. Jika jawabannya tidak ada di KONTEKS, "
    "katakan bahwa informasi belum tersedia di basis pengetahuan dan sarankan "
    "berkonsultasi dengan agronom kebun. Jangan mengarang angka dosis."
)

STOPWORDS = {
    "apa", "itu", "yang", "dan", "di", "ke", "dari", "pada", "untuk", "dengan",
    "bagaimana", "kapan", "berapa", "apakah", "ciri", "beda", "saat", "jika",
    "dalam", "atau", "adalah", "tentang", "ini", "saya", "sawit", "kelapa",
}


def build_messages(question: str, contexts: list[dict], history=None):
    ctx = "\n\n".join(f"[{i+1}] ({c['source']}) {c['text']}" for i, c in enumerate(contexts))
    user = f"KONTEKS:\n{ctx or '(kosong)'}\n\nPERTANYAAN: {question}"
    msgs = [{"role": "system", "content": SYSTEM_PROMPT}]
    msgs += (history or [])[-4:]          # ingatan percakapan singkat
    msgs.append({"role": "user", "content": user})
    return msgs


def _keyword_fallback(question: str, top_k: int = TOP_K) -> tuple[str, list[dict]]:
    """Pencarian langsung ke berkas knowledge/ saat Ollama belum berjalan."""
    tokens = [
        t for t in re.findall(r"[a-z0-9]+", question.lower())
        if len(t) >= 3 and t not in STOPWORDS
    ]
    if not tokens:
        tokens = re.findall(r"[a-z0-9]+", question.lower())

    files = sorted(list(KB_DIR.glob("*.md")) + list(KB_DIR.glob("*.txt")))
    scored = []
    for f in files:
        parts = split_text(f.read_text(encoding="utf-8"))
        for idx, part in enumerate(parts):
            low = part.lower()
            hits = sum(1 for tok in set(tokens) if tok in low)
            if hits > 0:
                score = hits / max(len(set(tokens)), 1)
                scored.append({"score": float(score), "source": f.name, "id": idx, "text": part})

    scored.sort(key=lambda x: -x["score"])
    contexts = scored[:top_k]
    if not contexts:
        answer = (
            "Informasi belum tersedia di basis pengetahuan lokal, silakan konsultasikan dengan agronom kebun.\n\n"
            "*(Mode pencarian dokumen offline — jalankan `ollama serve` agar AI generatif aktif penuh.)*"
        )
        return answer, []

    best_text = contexts[0]["text"]
    answer = (
        f"Berdasarkan dokumen **{contexts[0]['source']}**:\n\n{best_text}\n\n"
        "*(Catatan: Ollama belum berjalan, sehingga jawaban diambil langsung dari potongan dokumen paling relevan. "
        "Jalankan `ollama serve` untuk ringkasan AI generatif.)*"
    )
    return answer, contexts


def ask(question: str, history=None, stream=False):
    """Return (jawaban atau generator, daftar sumber)."""
    if not ollama_client.is_alive():
        answer, contexts = _keyword_fallback(question)
        if stream:
            return iter([answer]), contexts
        return answer, contexts

    contexts = search(question)
    answer = ollama_client.chat(build_messages(question, contexts, history), stream=stream)
    return answer, contexts
