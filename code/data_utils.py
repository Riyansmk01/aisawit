"""Utilitas data produksi sawit berbasis pustaka standar Python + NumPy.
Dipakai bersama oleh make_data.py, app.py, dan weekly_report.py agar berjalan
tanpa bergantung pada ekstensi DLL yang diblokir kebijakan sistem.
"""
import csv
from collections import defaultdict
from pathlib import Path
import numpy as np
from config import DATA_DIR

CSV_FIELDS = [
    "bulan",
    "blok",
    "umur_th",
    "luas_ha",
    "curah_hujan_mm",
    "tbs_ton",
    "ganoderma_pct",
    "ton_per_ha",
]


def generate_production_csv(output_path: Path | None = None) -> tuple[Path, int]:
    """Buat data produksi sintetis (6 blok, Jan 2024 - Okt 2026) ke CSV."""
    rng = np.random.default_rng(42)
    blocks = {"A01": 8, "A02": 12, "B01": 15, "B02": 18, "C01": 22, "C02": 6}
    luas = {"A01": 32, "A02": 30, "B01": 35, "B02": 28, "C01": 30, "C02": 25}
    months = [(y, m) for y in range(2024, 2027) for m in range(1, 13) if (y, m) <= (2026, 10)]

    rows = []
    for y, m in months:
        rain = 190 + 90 * np.sin((m - 2) / 12 * 2 * np.pi) + rng.normal(0, 25)
        for b, age in blocks.items():
            base = 1.45 - abs(age - 14) * 0.025
            seasonal = 1 + 0.12 * np.sin((m - 5) / 12 * 2 * np.pi)
            ton_ha = max(0.3, base * seasonal + rng.normal(0, 0.06))
            tbs_ton = round(ton_ha * luas[b], 1)
            rows.append(
                {
                    "bulan": f"{y:04d}-{m:02d}",
                    "blok": b,
                    "umur_th": age + (y - 2024),
                    "luas_ha": luas[b],
                    "curah_hujan_mm": round(max(rain, 20), 1),
                    "tbs_ton": tbs_ton,
                    "ganoderma_pct": round(max(0, (age / 22) * 3 + rng.normal(0, 0.4)), 2),
                    "ton_per_ha": round(tbs_ton / luas[b], 2),
                }
            )

    target = output_path or (DATA_DIR / "produksi_kebun.csv")
    target.parent.mkdir(parents=True, exist_ok=True)
    with target.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=CSV_FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    return target, len(rows)


def load_production_rows(csv_path: Path | None = None) -> list[dict]:
    """Baca CSV produksi kebun menjadi daftar dict bertipe numerik."""
    target = csv_path or (DATA_DIR / "produksi_kebun.csv")
    rows = []
    with target.open("r", newline="", encoding="utf-8") as f:
        for r in csv.DictReader(f):
            rows.append(
                {
                    "bulan": r["bulan"],
                    "blok": r["blok"],
                    "umur_th": int(float(r["umur_th"])),
                    "luas_ha": float(r["luas_ha"]),
                    "curah_hujan_mm": float(r["curah_hujan_mm"]),
                    "tbs_ton": float(r["tbs_ton"]),
                    "ganoderma_pct": float(r["ganoderma_pct"]),
                    "ton_per_ha": float(r["ton_per_ha"]),
                }
            )
    return rows


def summarize_by_block(rows: list[dict]) -> list[dict]:
    """Agregasi metrik utama per blok kebun."""
    grouped: dict[str, list[dict]] = defaultdict(list)
    for r in rows:
        grouped[r["blok"]].append(r)

    summary = []
    for blok in sorted(grouped):
        items = grouped[blok]
        n = len(items)
        summary.append(
            {
                "blok": blok,
                "umur_th": max(x["umur_th"] for x in items),
                "luas_ha": items[0]["luas_ha"],
                "tbs_ton": round(sum(x["tbs_ton"] for x in items), 1),
                "ton_per_ha": round(sum(x["ton_per_ha"] for x in items) / n, 2),
                "ganoderma_pct": round(sum(x["ganoderma_pct"] for x in items) / n, 2),
            }
        )
    return summary


def monthly_tbs(rows: list[dict]) -> tuple[list[str], list[float]]:
    """Hitung total produksi TBS bulanan terurut."""
    totals: dict[str, float] = defaultdict(float)
    for r in rows:
        totals[r["bulan"]] += r["tbs_ton"]
    months = sorted(totals)
    return months, [round(totals[m], 2) for m in months]


def format_table(rows: list[dict], columns: list[str]) -> str:
    """Format daftar dict menjadi tabel teks rapi untuk prompt LLM."""
    widths = {c: max(len(c), *(len(str(r[c])) for r in rows)) for c in columns}
    header = "  ".join(c.ljust(widths[c]) for c in columns)
    lines = [header]
    for r in rows:
        lines.append("  ".join(str(r[c]).ljust(widths[c]) for c in columns))
    return "\n".join(lines)
