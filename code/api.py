"""Automation 3: REST API agar n8n / aplikasi lain bisa memanggil AI lokal.
Jalankan: uvicorn api:app --port 8000   (dokumentasi otomatis: http://localhost:8000/docs)
"""
from fastapi import FastAPI
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel
from rag import ask
import indexer
import ollama_client
import weekly_report

app = FastAPI(
    title="AI Sawit Lokal API",
    description="REST API lokal untuk tanya-jawab RAG kelapa sawit, pembaruan indeks pengetahuan, dan laporan produksi otomatis.",
    version="1.0.0",
)


class Question(BaseModel):
    question: str


@app.get("/")
def root():
    return {
        "service": "AI Sawit Lokal API",
        "status": "ok",
        "ollama_alive": ollama_client.is_alive(),
        "endpoints": ["/ask", "/reindex", "/report", "/seo-schema", "/robots.txt", "/docs"],
    }


@app.get("/seo-schema")
def seo_schema():
    """Metadata terstruktur Schema.org (SEO & Generative Engine Optimization)."""
    return {
        "@context": "https://schema.org",
        "@type": "WebAPI",
        "name": "AI Sawit Lokal API",
        "inLanguage": "id",
        "description": "API lokal berbasis RAG untuk informasi budidaya, pemupukan, hama penyakit, panen, dan KPI kebun kelapa sawit.",
        "documentation": "/docs",
    }


@app.get("/robots.txt", response_class=PlainTextResponse)
def robots_txt():
    return "User-agent: *\nAllow: /\nAllow: /docs\nAllow: /seo-schema\n"


@app.post("/ask")
def ask_endpoint(body: Question):
    answer, sources = ask(body.question)
    return {
        "answer": answer,
        "mode": "ollama" if ollama_client.is_alive() else "offline-keyword",
        "sources": [{"file": s["source"], "score": round(s["score"], 3)} for s in sources],
    }


@app.post("/reindex")
def reindex():
    if not ollama_client.is_alive():
        return {"error": "Ollama belum berjalan. Jalankan 'ollama serve' terlebih dahulu."}
    idx = indexer.build_index(verbose=False)
    return {"chunks": len(idx["chunks"])}


@app.post("/report")
def report():
    return {"file": str(weekly_report.main())}
