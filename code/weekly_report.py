"""Automation 2: buat laporan produksi otomatis (.docx) lengkap grafik + ringkasan AI.
Jalankan: python weekly_report.py   (dijadwalkan dengan cron / Task Scheduler)
"""
from datetime import date
from pathlib import Path
import zipfile
from xml.sax.saxutils import escape
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from config import DATA_DIR, REPORT_DIR
from data_utils import format_table, load_production_rows, monthly_tbs
import ollama_client

DOCX_COLS = ["blok", "umur_th", "tbs_ton", "ton_per_ha", "ganoderma_pct"]


def low_productivity_recommendations(per_blok: list[dict], limit: int = 3) -> list[str]:
    """Susun daftar rekomendasi untuk tiga blok dengan produktivitas terendah."""
    lowest = sorted(per_blok, key=lambda x: x["ton_per_ha"])[:limit]
    lines = []
    for idx, r in enumerate(lowest, 1):
        note = (
            "prioritaskan evaluasi replanting & pengendalian Ganoderma"
            if r["umur_th"] >= 20 or r["ganoderma_pct"] >= 2.0
            else "audit pemupukan, analisis daun (LSU), dan rotasi panen"
        )
        lines.append(
            f"{idx}. Blok {r['blok']} ({r['ton_per_ha']:.2f} ton/ha, umur {r['umur_th']} th, "
            f"Ganoderma {r['ganoderma_pct']:.2f}%): {note}."
        )
    return lines


def ai_summary(table: str) -> str:
    if not ollama_client.is_alive():
        return "(Ringkasan AI tidak tersedia karena Ollama tidak berjalan.)"
    prompt = (
        "Data produktivitas per blok kebun sawit:\n"
        + table
        + "\n\nTulis ringkasan eksekutif 1 paragraf dan 3 rekomendasi tindakan, bahasa Indonesia."
    )
    return ollama_client.chat([{"role": "user", "content": prompt}])


def _write_docx_fallback(
    out: Path,
    last_month: str,
    summary_text: str,
    png_path: Path,
    per_blok: list[dict],
):
    """Buat berkas .docx OpenXML standar tanpa bergantung pada lxml/python-docx."""
    def p_xml(text: str, bold: bool = False, size_half_pt: int = 22) -> str:
        rpr = f"<w:rPr>{'<w:b/>' if bold else ''}<w:sz w:val=\"{size_half_pt}\"/></w:rPr>"
        return f"<w:p><w:r>{rpr}<w:t xml:space=\"preserve\">{escape(str(text))}</w:t></w:r></w:p>"

    # 6 inches = 5486400 EMU, aspect 7x3 -> ~2351314 EMU
    cx, cy = 5486400, 2351314
    pic_xml = (
        "<w:p><w:r><w:drawing><wp:inline xmlns:wp=\"http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing\">"
        f"<wp:extent cx=\"{cx}\" cy=\"{cy}\"/><wp:docPr id=\"1\" name=\"Tren Produksi\"/>"
        "<a:graphic xmlns:a=\"http://schemas.openxmlformats.org/drawingml/2006/main\">"
        "<a:graphicData uri=\"http://schemas.openxmlformats.org/drawingml/2006/picture\">"
        "<pic:pic xmlns:pic=\"http://schemas.openxmlformats.org/drawingml/2006/picture\">"
        "<pic:nvPicPr><pic:cNvPr id=\"0\" name=\"tren.png\"/><pic:cNvPicPr/></pic:nvPicPr>"
        "<pic:blipFill><a:blip r:embed=\"rId1\" xmlns:r=\"http://schemas.openxmlformats.org/officeDocument/2006/relationships\"/>"
        "<a:stretch><a:fillRect/></a:stretch></pic:blipFill>"
        f"<pic:spPr><a:xfrm><a:off x=\"0\" y=\"0\"/><a:ext cx=\"{cx}\" cy=\"{cy}\"/></a:xfrm>"
        "<a:prstGeom prst=\"rect\"><a:avLst/></a:prstGeom></pic:spPr>"
        "</pic:pic></a:graphicData></a:graphic></wp:inline></w:drawing></w:r></w:p>"
    )

    def cell_xml(text: str, header: bool = False) -> str:
        shd = "<w:shd w:val=\"clear\" w:color=\"auto\" w:fill=\"E8F5E9\"/>" if header else ""
        return (
            f"<w:tc><w:tcPr>{shd}</w:tcPr>"
            f"{p_xml(text, bold=header, size_half_pt=20)}</w:tc>"
        )

    table_rows = [
        "<w:tr>" + "".join(cell_xml(c, header=True) for c in DOCX_COLS) + "</w:tr>"
    ]
    for r in per_blok:
        table_rows.append("<w:tr>" + "".join(cell_xml(r[c]) for c in DOCX_COLS) + "</w:tr>")
    table_xml = (
        "<w:tbl><w:tblPr><w:tblBorders>"
        "<w:top w:val=\"single\" w:sz=\"4\" w:space=\"0\" w:color=\"CBD5E1\"/>"
        "<w:left w:val=\"single\" w:sz=\"4\" w:space=\"0\" w:color=\"CBD5E1\"/>"
        "<w:bottom w:val=\"single\" w:sz=\"4\" w:space=\"0\" w:color=\"CBD5E1\"/>"
        "<w:right w:val=\"single\" w:sz=\"4\" w:space=\"0\" w:color=\"CBD5E1\"/>"
        "<w:insideH w:val=\"single\" w:sz=\"4\" w:space=\"0\" w:color=\"CBD5E1\"/>"
        "<w:insideV w:val=\"single\" w:sz=\"4\" w:space=\"0\" w:color=\"CBD5E1\"/>"
        "</w:tblBorders></w:tblPr>"
        + "".join(table_rows)
        + "</w:tbl>"
    )

    body = "".join(
        [
            p_xml(f"Laporan Produksi Kebun Sawit - {last_month}", bold=True, size_half_pt=36),
            p_xml(f"Dibuat otomatis pada {date.today():%d-%m-%Y}.", size_half_pt=20),
            p_xml("Ringkasan AI", bold=True, size_half_pt=28),
            p_xml(summary_text, size_half_pt=22),
            p_xml("Tren Produksi", bold=True, size_half_pt=28),
            pic_xml,
            p_xml(f"Data Per Blok ({last_month})", bold=True, size_half_pt=28),
            table_xml,
            p_xml("Rekomendasi (3 Blok Produktivitas Terendah)", bold=True, size_half_pt=28),
            *[p_xml(line, size_half_pt=22) for line in low_productivity_recommendations(per_blok)],
        ]
    )
    document_xml = (
        "<?xml version=\"1.0\" encoding=\"UTF-8\" standalone=\"yes\"?>"
        "<w:document xmlns:w=\"http://schemas.openxmlformats.org/wordprocessingml/2006/main\">"
        f"<w:body>{body}<w:sectPr/></w:body></w:document>"
    )
    content_types = (
        "<?xml version=\"1.0\" encoding=\"UTF-8\" standalone=\"yes\"?>"
        "<Types xmlns=\"http://schemas.openxmlformats.org/package/2006/content-types\">"
        "<Default Extension=\"rels\" ContentType=\"application/vnd.openxmlformats-package.relationships+xml\"/>"
        "<Default Extension=\"xml\" ContentType=\"application/xml\"/>"
        "<Default Extension=\"png\" ContentType=\"image/png\"/>"
        "<Override PartName=\"/word/document.xml\" ContentType=\"application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml\"/>"
        "</Types>"
    )
    root_rels = (
        "<?xml version=\"1.0\" encoding=\"UTF-8\" standalone=\"yes\"?>"
        "<Relationships xmlns=\"http://schemas.openxmlformats.org/package/2006/relationships\">"
        "<Relationship Id=\"rId1\" Type=\"http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument\" Target=\"word/document.xml\"/>"
        "</Relationships>"
    )
    doc_rels = (
        "<?xml version=\"1.0\" encoding=\"UTF-8\" standalone=\"yes\"?>"
        "<Relationships xmlns=\"http://schemas.openxmlformats.org/package/2006/relationships\">"
        "<Relationship Id=\"rId1\" Type=\"http://schemas.openxmlformats.org/officeDocument/2006/relationships/image\" Target=\"media/tren.png\"/>"
        "</Relationships>"
    )
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml", content_types)
        zf.writestr("_rels/.rels", root_rels)
        zf.writestr("word/_rels/document.xml.rels", doc_rels)
        zf.writestr("word/document.xml", document_xml)
        zf.write(png_path, "word/media/tren.png")


def main():
    REPORT_DIR.mkdir(exist_ok=True)
    rows = load_production_rows(DATA_DIR / "produksi_kebun.csv")
    last = sorted({r["bulan"] for r in rows})[-1]
    per_blok = sorted([r for r in rows if r["bulan"] == last], key=lambda x: x["blok"])

    months, totals = monthly_tbs(rows)
    fig, ax = plt.subplots(figsize=(7, 3))
    ax.plot(months, totals, marker="o", color="#2e7d32")
    ax.set_ylabel("TBS (ton)")
    ax.set_title("Tren produksi bulanan")
    ax.grid(alpha=0.3)
    plt.xticks(rotation=60, fontsize=7)
    plt.tight_layout()
    png = REPORT_DIR / "tren.png"
    fig.savefig(png, dpi=150)
    plt.close(fig)

    summary_text = ai_summary(format_table(per_blok, DOCX_COLS))
    out = REPORT_DIR / f"laporan_{last}.docx"

    try:
        from docx import Document
        from docx.shared import Inches

        doc = Document()
        doc.add_heading(f"Laporan Produksi Kebun Sawit - {last}", 0)
        doc.add_paragraph(f"Dibuat otomatis pada {date.today():%d-%m-%Y}.")
        doc.add_heading("Ringkasan AI", 1)
        doc.add_paragraph(summary_text)
        doc.add_heading("Tren Produksi", 1)
        doc.add_picture(str(png), width=Inches(6))
        doc.add_heading(f"Data Per Blok ({last})", 1)
        t = doc.add_table(rows=1, cols=len(DOCX_COLS))
        t.style = "Light Grid Accent 1"
        for i, c in enumerate(DOCX_COLS):
            t.rows[0].cells[i].text = c
        for r in per_blok:
            cells = t.add_row().cells
            for i, c in enumerate(DOCX_COLS):
                cells[i].text = str(r[c])
        doc.add_heading("Rekomendasi (3 Blok Produktivitas Terendah)", 1)
        for line in low_productivity_recommendations(per_blok):
            doc.add_paragraph(line)
        doc.save(out)
    except ImportError:
        _write_docx_fallback(out, last, summary_text, png, per_blok)

    print("[report] tersimpan:", out)
    return out


if __name__ == "__main__":
    main()
