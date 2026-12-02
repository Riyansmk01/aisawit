"""Antarmuka web: Chatbot + Dashboard + Geospasial + Kelola Pengetahuan.
Jalankan: streamlit run app.py
"""
import json
import plotly.graph_objects as go
import streamlit as st
from config import KB_DIR, DATA_DIR, INDEX_FILE, LLM_MODEL
from data_utils import format_table, load_production_rows, monthly_tbs, summarize_by_block
import ollama_client
import indexer
from rag import ask

st.set_page_config(
    page_title="AI Sawit Lokal | Chatbot RAG & Dashboard Kelapa Sawit",
    page_icon="🌴",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Koordinat ilustratif blok kebun untuk visualisasi peta (simulasi WebGIS)
BLOCK_COORDS = {
    "A01": {"lat": 0.5180, "lon": 101.4420, "zona": "Afdeling A"},
    "A02": {"lat": 0.5180, "lon": 101.4510, "zona": "Afdeling A"},
    "B01": {"lat": 0.5110, "lon": 101.4420, "zona": "Afdeling B"},
    "B02": {"lat": 0.5110, "lon": 101.4510, "zona": "Afdeling B"},
    "C01": {"lat": 0.5040, "lon": 101.4420, "zona": "Afdeling C"},
    "C02": {"lat": 0.5040, "lon": 101.4510, "zona": "Afdeling C"},
}

FAQ_GEO = [
    (
        "Kapan tanaman kelapa sawit mulai berbuah?",
        "Kelapa sawit memasuki fase Tanaman Menghasilkan (TM) dan mulai berbuah komersial sekitar 30–36 bulan setelah tanam.",
        "01_budidaya_dan_umur.md",
    ),
    (
        "Apa ciri serangan penyakit Ganoderma pada sawit?",
        "Daun tombak menumpuk tidak membuka, tajuk menguning, dan muncul tubuh buah berbentuk kipas (basidiokarp) di pangkal batang.",
        "03_hama_penyakit.md",
    ),
    (
        "Apa perbedaan fraksi 2, fraksi 3, dan fraksi 4 saat panen?",
        "Fraksi 2 tergolong kurang matang, fraksi 3 merupakan matang panen optimal (25–50% brondolan luar lepas), dan fraksi 4 sudah lewat matang.",
        "04_panen_dan_mutu.md",
    ),
    (
        "Apa itu rendemen CPO (OER)?",
        "Rendemen CPO adalah persentase berat minyak sawit mentah (Crude Palm Oil) yang dihasilkan terhadap total berat TBS olahan di pabrik.",
        "05_istilah_dan_kpi.md",
    ),
]


def inject_bright_styles():
    """Terapkan tema cerah dengan kontras tinggi dan struktur tipografi bersih."""
    st.html(
        """
        <style>
        .stApp {
            background: linear-gradient(180deg, #F7FBF8 0%, #FFFFFF 45%, #F4FAF6 100%);
            color: #132A1B;
        }
        section[data-testid="stSidebar"] {
            background-color: #EDF6F0;
            border-right: 1px solid #D3E7DA;
        }
        .hero-card {
            background: linear-gradient(135deg, #FFFFFF 0%, #EBF8EF 60%, #FEF8E6 100%);
            border: 1px solid #CBE5D4;
            border-radius: 16px;
            padding: 1.25rem 1.5rem;
            margin-bottom: 1.1rem;
            box-shadow: 0 6px 18px rgba(21, 128, 61, 0.06);
        }
        .hero-card h1 {
            margin: 0 0 0.35rem 0;
            font-size: 1.75rem;
            font-weight: 700;
            color: #0F3D22;
            letter-spacing: -0.02em;
        }
        .hero-card p {
            margin: 0;
            color: #355240;
            font-size: 0.98rem;
            line-height: 1.5;
        }
        .pill-row {
            display: flex;
            flex-wrap: wrap;
            gap: 0.5rem;
            margin-top: 0.85rem;
        }
        .pill {
            display: inline-block;
            padding: 0.25rem 0.7rem;
            border-radius: 999px;
            font-size: 0.8rem;
            font-weight: 600;
            background: #FFFFFF;
            border: 1px solid #CBE5D4;
            color: #15803D;
        }
        .pill-amber {
            color: #B45309;
            border-color: #FCD34D;
            background: #FFFBEB;
        }
        div[data-testid="stMetric"] {
            background-color: #FFFFFF;
            border: 1px solid #D7EAE0;
            border-top: 3px solid #15803D;
            border-radius: 12px;
            padding: 0.85rem 1rem;
            box-shadow: 0 2px 10px rgba(19, 42, 27, 0.04);
        }
        .geo-faq-card {
            background: #FFFFFF;
            border: 1px solid #D7EAE0;
            border-left: 4px solid #15803D;
            border-radius: 10px;
            padding: 0.85rem 1rem;
            margin-bottom: 0.65rem;
        }
        .geo-faq-card h3 {
            margin: 0 0 0.3rem 0;
            font-size: 1rem;
            color: #0F3D22;
        }
        .geo-faq-card p {
            margin: 0;
            font-size: 0.92rem;
            color: #2E4738;
        }
        .geo-faq-src {
            display: inline-block;
            margin-top: 0.35rem;
            font-size: 0.78rem;
            color: #15803D;
            font-weight: 600;
        }
        iframe[height="1"] {
            display: none;
        }
        </style>
        """
    )


def inject_seo_geo_schema():
    """Sematkan metadata SEO & Schema.org JSON-LD untuk optimasi mesin pencari dan AI (GEO)."""
    schema = {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebApplication",
                "name": "AI Sawit Lokal",
                "applicationCategory": "BusinessApplication",
                "operatingSystem": "Windows, Linux, macOS",
                "inLanguage": "id",
                "description": (
                    "Asisten AI lokal berbasis RAG untuk budidaya kelapa sawit, "
                    "dashboard KPI produksi TBS, peta blok WebGIS, dan automasi laporan kebun."
                ),
            },
            {
                "@type": "FAQPage",
                "mainEntity": [
                    {
                        "@type": "Question",
                        "name": q,
                        "acceptedAnswer": {"@type": "Answer", "text": f"{a} (Sumber: {src})"},
                    }
                    for q, a, src in FAQ_GEO
                ],
            },
        ],
    }
    st.iframe(
        f"""
        <meta name="description" content="AI Sawit Lokal: Chatbot RAG kelapa sawit berbahasa Indonesia, dashboard produksi TBS, peta blok kebun, dan manajemen basis pengetahuan.">
        <meta property="og:title" content="AI Sawit Lokal | Chatbot RAG & Dashboard Kelapa Sawit">
        <meta property="og:type" content="website">
        <script type="application/ld+json">{json.dumps(schema, ensure_ascii=False)}</script>
        """,
        height=1,
    )


def render_stream(stream) -> str:
    """Tampilkan streaming teks bertahap tanpa memicu impor pandas di st.write_stream."""
    box = st.empty()
    parts = []
    for chunk in stream:
        parts.append(chunk)
        box.markdown("".join(parts))
    return "".join(parts)


@st.cache_data
def load_data() -> list[dict]:
    return load_production_rows(DATA_DIR / "produksi_kebun.csv")


def get_index_stats() -> tuple[int, int]:
    if not INDEX_FILE.exists():
        return 0, 0
    idx = indexer.load_index()
    return len(idx.get("files", {})), len(idx.get("chunks", []))


def render_hero(alive: bool, rows: list[dict] | None):
    n_files, n_chunks = get_index_stats()
    status_pill = "🟢 Ollama Aktif" if alive else "🟡 Mode Dokumen Lokal (Ollama Belum Aktif)"
    if rows:
        months = sorted({r["bulan"] for r in rows})
        periode = f"{months[0]} s.d. {months[-1]}"
    else:
        periode = "Belum ada data"
    kb_count = len(list(KB_DIR.glob("*.md")) + list(KB_DIR.glob("*.txt")))
    index_text = f"{n_files} terindeks / {n_chunks} potongan" if n_chunks else f"{kb_count} berkas siap diindeks"
    st.html(
        f"""
        <header class="hero-card">
            <h1>🌴 AI Sawit Lokal — Asisten RAG &amp; Dashboard Produksi Kebun</h1>
            <p>
                Sistem tanya-jawab budidaya kelapa sawit berbasis dokumen internal (100% lokal),
                monitoring produktivitas TBS per blok, pemetaan geospasial kebun, dan automasi laporan.
            </p>
            <div class="pill-row">
                <span class="pill">{status_pill}</span>
                <span class="pill">🤖 Model: {LLM_MODEL}</span>
                <span class="pill">📚 Basis Pengetahuan: {index_text}</span>
                <span class="pill pill-amber">📅 Data Produksi: {periode}</span>
            </div>
        </header>
        """
    )


def render_faq_geo_section():
    """Tampilkan ringkasan FAQ terstruktur agar mudah dibaca manusia, SEO, dan GEO."""
    with st.expander("📖 Ringkasan Pengetahuan & FAQ Sawit (Terstruktur untuk Pencarian & AI)", expanded=False):
        cards = "".join(
            f"""
            <article class="geo-faq-card">
                <h3>{q}</h3>
                <p>{a}</p>
                <span class="geo-faq-src">Rujukan: {src}</span>
            </article>
            """
            for q, a, src in FAQ_GEO
        )
        st.html(f"<section aria-label='FAQ Kelapa Sawit'>{cards}</section>")


inject_bright_styles()
inject_seo_geo_schema()

csv_path = DATA_DIR / "produksi_kebun.csv"
all_rows = load_data() if csv_path.exists() else None
alive = ollama_client.is_alive()

# ---------- Sidebar ----------
st.sidebar.title("🌴 AI Sawit Lokal")
st.sidebar.caption("Asisten Kebun Kelapa Sawit · Mode Cerah")
menu = st.sidebar.radio("Navigasi", ["💬 Tanya AI", "📊 Dashboard & Peta", "📚 Basis Pengetahuan"])
st.sidebar.divider()
st.sidebar.markdown(f"**Status Ollama:** {'🟢 Aktif' if alive else '🟡 Offline (Fallback Aktif)'}")
st.sidebar.caption(f"Model LLM: `{LLM_MODEL}`")
if not alive:
    st.sidebar.info("Chatbot tetap dapat mencari kutipan langsung dari `knowledge/`. Jalankan `ollama serve` untuk jawaban generatif penuh.")

render_hero(alive, all_rows)

# ---------- 1. Chat ----------
if menu == "💬 Tanya AI":
    st.subheader("Tanya Asisten Sawit Berbasis Dokumen Kebun")
    st.session_state.setdefault("history", [])

    quick_questions = [
        "Apa ciri serangan Ganoderma?",
        "Kapan sebaiknya memupuk sawit?",
        "Apa beda fraksi 2 dan fraksi 4?",
        "Apa itu rendemen CPO?",
    ]
    cols = st.columns(len(quick_questions))
    picked = None
    for col, text in zip(cols, quick_questions):
        if col.button(text, width="stretch"):
            picked = text

    for m in st.session_state.history:
        with st.chat_message(m["role"]):
            st.markdown(m["content"])
            if m.get("sources"):
                with st.expander("Sumber rujukan"):
                    for s in m["sources"]:
                        st.caption(f"{s['source']} · skor {s['score']:.2f}")
                        st.write(s["text"])

    q = st.chat_input("Contoh: Apa ciri serangan Ganoderma?") or picked
    if q:
        st.chat_message("user").markdown(q)
        hist = [{"role": m["role"], "content": m["content"]} for m in st.session_state.history]
        with st.chat_message("assistant"):
            stream, srcs = ask(q, history=hist, stream=True)
            answer = render_stream(stream)
            with st.expander("Sumber rujukan"):
                if not srcs:
                    st.info("Tidak ada potongan dokumen yang melewati batas kemiripan minimum.")
                for s in srcs:
                    st.caption(f"{s['source']} · skor {s['score']:.2f}")
                    st.write(s["text"])
        st.session_state.history += [
            {"role": "user", "content": q},
            {"role": "assistant", "content": answer, "sources": srcs},
        ]

    render_faq_geo_section()

# ---------- 2. Dashboard & Peta Geospasial ----------
elif menu == "📊 Dashboard & Peta":
    st.subheader("Dashboard Produksi & Pemetaan Blok Kebun")
    if all_rows is None:
        st.warning("Berkas `data/produksi_kebun.csv` belum tersedia. Jalankan `python make_data.py`.")
        st.stop()

    all_blocks = sorted({r["blok"] for r in all_rows})
    selected_blocks = st.multiselect("Filter blok kebun", all_blocks, default=all_blocks)
    d = [r for r in all_rows if r["blok"] in selected_blocks]
    if not d:
        st.warning("Pilih minimal satu blok kebun untuk menampilkan statistik dan grafik.")
        st.stop()

    blok_summary = summarize_by_block(d)
    best_block = max(blok_summary, key=lambda x: x["ton_per_ha"])["blok"]
    total_tbs = sum(r["tbs_ton"] for r in d)
    avg_ton_ha = sum(r["ton_per_ha"] for r in d) / len(d)
    avg_gano = sum(r["ganoderma_pct"] for r in d) / len(d)

    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Total TBS (ton)", f"{total_tbs:,.0f}")
    c2.metric("Rata-rata ton/ha/bulan", f"{avg_ton_ha:.2f}")
    c3.metric("Blok terbaik", best_block)
    c4.metric("Rata-rata Ganoderma (%)", f"{avg_gano:.2f}%")

    months, tbs_totals = monthly_tbs(d)
    fig_line = go.Figure(
        go.Scatter(
            x=months,
            y=tbs_totals,
            mode="lines+markers",
            line=dict(color="#15803D", width=2.5),
            marker=dict(size=6, color="#16A34A"),
            name="TBS (ton)",
        )
    )
    fig_line.update_layout(
        title="Tren Produksi TBS Bulanan (ton)",
        xaxis_title="Bulan",
        yaxis_title="TBS (ton)",
        template="plotly_white",
        margin=dict(l=10, r=10, t=45, b=10),
    )
    st.plotly_chart(fig_line, width="stretch")

    a, b = st.columns(2)
    fig_bar = go.Figure(
        go.Bar(
            x=[r["blok"] for r in blok_summary],
            y=[r["ton_per_ha"] for r in blok_summary],
            marker=dict(
                color=[r["ton_per_ha"] for r in blok_summary],
                colorscale=[[0, "#FDE68A"], [0.5, "#22C55E"], [1, "#15803D"]],
            ),
            text=[f"{r['ton_per_ha']:.2f}" for r in blok_summary],
            textposition="outside",
        )
    )
    fig_bar.update_layout(
        title="Produktivitas Rata-rata per Blok (ton/ha)",
        xaxis_title="Blok",
        yaxis_title="ton/ha/bulan",
        template="plotly_white",
        margin=dict(l=10, r=10, t=45, b=10),
    )
    a.plotly_chart(fig_bar, width="stretch")

    palette = ["#15803D", "#0284C7", "#D97706", "#7C3AED", "#DC2626", "#0D9488"]
    fig_scatter = go.Figure()
    for idx_b, blk in enumerate(sorted({r["blok"] for r in d})):
        sub = [r for r in d if r["blok"] == blk]
        fig_scatter.add_trace(
            go.Scatter(
                x=[r["curah_hujan_mm"] for r in sub],
                y=[r["ton_per_ha"] for r in sub],
                mode="markers",
                name=blk,
                marker=dict(size=7, opacity=0.8, color=palette[idx_b % len(palette)]),
            )
        )
    fig_scatter.update_layout(
        title="Hubungan Curah Hujan vs Produktivitas",
        xaxis_title="Curah Hujan (mm/bulan)",
        yaxis_title="ton/ha",
        template="plotly_white",
        margin=dict(l=10, r=10, t=45, b=10),
    )
    b.plotly_chart(fig_scatter, width="stretch")

    # Latihan 4: Grafik persentase Ganoderma per blok sepanjang waktu
    fig_gano = go.Figure()
    for idx_b, blk in enumerate(sorted({r["blok"] for r in d})):
        sub = sorted([r for r in d if r["blok"] == blk], key=lambda x: x["bulan"])
        fig_gano.add_trace(
            go.Scatter(
                x=[r["bulan"] for r in sub],
                y=[r["ganoderma_pct"] for r in sub],
                mode="lines+markers",
                name=blk,
                line=dict(width=2, color=palette[idx_b % len(palette)]),
                marker=dict(size=5),
            )
        )
    fig_gano.update_layout(
        title="Tren Persentase Serangan Ganoderma per Blok (%)",
        xaxis_title="Bulan",
        yaxis_title="Ganoderma (%)",
        template="plotly_white",
        margin=dict(l=10, r=10, t=45, b=10),
    )
    st.plotly_chart(fig_gano, width="stretch")

    # Peta Geospasial Blok Kebun (WebGIS)
    st.markdown("### 🗺️ Peta Geospasial Blok Kebun (Simulasi WebGIS)")
    map_metric = st.radio(
        "Indikator warna peta",
        ["ton_per_ha", "ganoderma_pct"],
        horizontal=True,
        format_func=lambda x: "Produktivitas (ton/ha)" if x == "ton_per_ha" else "Serangan Ganoderma (%)",
    )
    lats = [BLOCK_COORDS.get(r["blok"], {}).get("lat", 0.51) for r in blok_summary]
    lons = [BLOCK_COORDS.get(r["blok"], {}).get("lon", 101.445) for r in blok_summary]
    hovers = [
        (
            f"<b>Blok {r['blok']}</b> ({BLOCK_COORDS.get(r['blok'], {}).get('zona', 'Kebun')})<br>"
            f"Umur: {r['umur_th']} th · Luas: {r['luas_ha']:.0f} ha<br>"
            f"Produktivitas: {r['ton_per_ha']:.2f} ton/ha<br>"
            f"Ganoderma: {r['ganoderma_pct']:.2f}%<br>"
            f"Total TBS: {r['tbs_ton']:,.1f} ton"
        )
        for r in blok_summary
    ]
    metric_vals = [r[map_metric] for r in blok_summary]
    fig_map = go.Figure(
        go.Scattermap(
            lat=lats,
            lon=lons,
            mode="markers+text",
            text=[r["blok"] for r in blok_summary],
            textposition="top center",
            hovertext=hovers,
            hoverinfo="text",
            marker=dict(
                size=[max(14, r["luas_ha"] * 0.7) for r in blok_summary],
                color=metric_vals,
                colorscale="Greens" if map_metric == "ton_per_ha" else "YlOrRd",
                showscale=True,
                colorbar=dict(title="ton/ha" if map_metric == "ton_per_ha" else "Ganoderma %"),
            ),
        )
    )
    fig_map.update_layout(
        title="Sebaran Lokasi, Produktivitas & Kesehatan Blok Kebun",
        map=dict(
            style="carto-positron",
            center=dict(lat=sum(lats) / len(lats), lon=sum(lons) / len(lons)),
            zoom=13.3,
        ),
        margin=dict(l=10, r=10, t=45, b=10),
        height=420,
    )
    st.plotly_chart(fig_map, width="stretch")
    st.caption(
        "Catatan: Koordinat blok di atas merupakan koordinat contoh untuk simulasi WebGIS; "
        "ganti `BLOCK_COORDS` atau hubungkan shapefile blok untuk lokasi kebun aktual."
    )

    if st.button("🤖 Minta AI menjelaskan data ini"):
        ringkas = format_table(blok_summary, ["blok", "umur_th", "ton_per_ha", "ganoderma_pct"])
        if not alive:
            tertinggi = max(blok_summary, key=lambda x: x["ton_per_ha"])
            terendah = min(blok_summary, key=lambda x: x["ton_per_ha"])
            gano_max = max(blok_summary, key=lambda x: x["ganoderma_pct"])
            st.info(
                f"**Ringkasan Otomatis (Mode Offline — Ollama belum aktif):**\n"
                f"- Produktivitas tertinggi pada blok **{tertinggi['blok']}** ({tertinggi['ton_per_ha']:.2f} ton/ha).\n"
                f"- Produktivitas terendah pada blok **{terendah['blok']}** ({terendah['ton_per_ha']:.2f} ton/ha).\n"
                f"- Tingkat Ganoderma tertinggi pada blok **{gano_max['blok']}** ({gano_max['ganoderma_pct']:.2f}%).\n\n"
                "Jalankan `ollama serve` untuk mendapatkan analisis narasi lengkap dari LLM lokal."
            )
        else:
            prompt = (
                "Berikut ringkasan produktivitas per blok kebun sawit:\n"
                + ringkas
                + "\n\nBuat 3 temuan penting dan 2 rekomendasi tindakan, singkat, bahasa Indonesia."
            )
            render_stream(ollama_client.chat([{"role": "user", "content": prompt}], stream=True))

# ---------- 3. Basis Pengetahuan ----------
else:
    st.subheader("Kelola Basis Pengetahuan Kebun")
    kb_files = sorted(list(KB_DIR.glob("*.md")) + list(KB_DIR.glob("*.txt")))
    for f in kb_files:
        st.write(f"📄 `{f.name}` ({f.stat().st_size:,} byte)")
    up = st.file_uploader("Tambah dokumen pengetahuan (.md / .txt)", type=["md", "txt"])
    if up:
        (KB_DIR / up.name).write_bytes(up.getvalue())
        st.success(f"{up.name} disimpan ke `knowledge/`.")
    if st.button("🔄 Perbarui indeks"):
        if not alive:
            st.error("Ollama belum berjalan. Jalankan `ollama serve` terlebih dahulu untuk membuat vektor embedding.")
        else:
            with st.spinner("Membuat embedding..."):
                idx = indexer.build_index(verbose=False)
            st.success(f"Selesai. Total {len(idx['chunks'])} potongan teks terindeks.")

    render_faq_geo_section()
