"""Membuat data produksi sawit sintetis (untuk latihan) -> data/produksi_kebun.csv"""
from data_utils import generate_production_csv


def main():
    out, count = generate_production_csv()
    print(f"Tersimpan {count} baris -> {out}")


if __name__ == "__main__":
    main()
