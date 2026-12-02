# AI Sawit Lokal

Asisten AI lokal berbasis **RAG (Retrieval-Augmented Generation)** untuk budidaya dan pengelolaan kebun kelapa sawit, dilengkapi dashboard produksi interaktif, peta blok WebGIS, pemantau folder otomatis, pembuat laporan `.docx`, REST API untuk integrasi n8n, serta dukungan Cloudflare Quick Tunnel.

## Fitur Utama

- **Chatbot RAG Berbahasa Indonesia**: menggunakan Ollama (`qwen2.5:3b` dan `nomic-embed-text`) dengan pencarian hibrida (cosine similarity + pencocokan kata kunci) atas 24 dokumen pengetahuan sawit di `knowledge/`, lengkap dengan sumber rujukan dan fallback pencarian offline.
- **Dashboard Produksi & WebGIS**: 4 kartu KPI, tren TBS bulanan, produktivitas per blok, hubungan curah hujan vs produktivitas, tren persentase Ganoderma per blok, peta blok interaktif (`Scattermap`), dan penjelasan data oleh AI.
- **Antarmuka Cerah + SEO/GEO**: tema cerah di `.streamlit/config.toml`, metadata `<meta>` / Open Graph / Schema.org JSON-LD, dan ringkasan FAQ terstruktur.
- **Automation**:
  - `code/watcher.py`: memantau `knowledge/` dan re-index otomatis berbasis hash MD5.
  - `code/weekly_report.py`: membuat laporan produksi `.docx` otomatis beserta grafik tren, ringkasan AI, dan rekomendasi 3 blok produktivitas terendah.
  - `code/api.py`: REST API FastAPI (`/ask`, `/reindex`, `/report`, `/seo-schema`, `/robots.txt`, `/docs`) untuk n8n/Telegram.
  - `n8n_workflow_laporan_email.json`: template workflow n8n untuk pengiriman laporan terjadwal.

## Struktur Folder

```text
ai-sawit-lokal/
├── .streamlit/config.toml
├── code/
│   ├── api.py
│   ├── app.py
│   ├── config.py
│   ├── data_utils.py
│   ├── indexer.py
│   ├── make_data.py
│   ├── ollama_client.py
│   ├── rag.py
│   ├── retriever.py
│   ├── watcher.py
│   └── weekly_report.py
├── data/produksi_kebun.csv
├── index/kb_index.json
├── knowledge/               # 24 dokumen pengetahuan sawit (.md)
├── reports/                 # hasil laporan .docx, grafik, & evaluasi
├── jalankan_semua.bat       # jalankan Ollama, Watcher, API, Tunnel, & Web sekaligus
├── jalankan_web.bat
├── jalankan_api.bat
├── jalankan_watcher.bat
├── jalankan_tunnel_api.bat
├── n8n_workflow_laporan_email.json
└── requirements.txt
```

## Cara Menjalankan

1. **Siapkan environment & dependensi**
   ```powershell
   python -m venv .venv
   .venv\Scripts\activate
   pip install -r requirements.txt
   ```
2. **Pasang Ollama & unduh model**
   ```powershell
   ollama pull qwen2.5:3b
   ollama pull nomic-embed-text
   ```
3. **Bangun indeks & jalankan semua layanan (Windows)**
   - Jalankan `jalankan_semua.bat` untuk menyalakan Ollama, Watcher, FastAPI (`http://127.0.0.1:8000`), Cloudflare Tunnel (opsional jika `cloudflared` terpasang), dan Web Streamlit (`http://localhost:8501`).
   - Atau jalankan manual dari `code/`:
     ```powershell
     ..\.venv\Scripts\python.exe indexer.py
     ..\.venv\Scripts\python.exe -m streamlit run app.py
     ```
