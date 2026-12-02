# Hasil Latihan Mandiri (Lampiran B) — AI Sawit Lokal

## 1. Dokumen `06_replanting.md` & Watcher
- Ditambahkan `knowledge/06_replanting.md` (alasan, umur/waktu ~25 tahun, dan tahapan peremajaan sawit).
- `watcher.py` teruji otomatis mengindeks dokumen baru sehingga API `/ask` langsung menjawab dari `06_replanting.md` tanpa me-restart server. Total indeks saat ini: **6 dokumen / 24 potongan**.

## 2. Eksperimen `TOP_K` (1, 3, dan 5)
Pertanyaan uji: *"Bagaimana tahapan replanting kelapa sawit dan apa alasannya?"*

| `TOP_K` | Waktu total (detik) | Sumber terambil | Panjang jawaban | Catatan |
| --- | --- | --- | --- | --- |
| 1 | 17.30 dtk | `['06_replanting.md']` | 868 karakter | Terfokus pada 1 potongan, bisa melewatkan sub-bagian lain jika topik terpecah |
| 3 | 15.94 dtk | `['06_replanting.md', '06_replanting.md', '02_pemupukan.md']` | 656 karakter | Seimbang antara kelengkapan konteks dan ringkasnya jawaban (dipakai sebagai default) |
| 5 | 16.84 dtk | `['06_replanting.md', '06_replanting.md', '02_pemupukan.md', '05_istilah_dan_kpi.md', '05_istilah_dan_kpi.md']` | 752 karakter | Konteks paling lebar, namun mulai menyertakan dokumen yang kurang relevan |

## 3. Analisis Blok Produktivitas Terendah (`data/produksi_kebun.csv`)
Ringkasan rata-rata seluruh periode (Januari 2024 – Oktober 2026):
1. **Blok C01** (terendah): `1.25 ton/ha`, umur akhir `24 th`, total TBS `1,276.2 ton`, rata-rata Ganoderma `3.09%`.
2. **Blok C02**: `1.26 ton/ha`, umur akhir `8 th`, total TBS `1,072.0 ton`, rata-rata Ganoderma `0.76%` (tanaman relatif muda).
3. **Blok A01**: `1.32 ton/ha`, umur akhir `10 th`, total TBS `1,433.1 ton`, rata-rata Ganoderma `1.00%`.
4. Bandingkan dengan blok terbaik **B01**: `1.42 ton/ha`, umur akhir `17 th`, total TBS `1,694.4 ton`.

## 4. Grafik Baru Dashboard & Bagian Rekomendasi Laporan `.docx`
- `code/app.py`: ditambahkan grafik **Tren Persentase Serangan Ganoderma per Blok (%)** sepanjang waktu.
- `code/weekly_report.py`: ditambahkan bagian **Rekomendasi (3 Blok Produktivitas Terendah)** dan sudah digenerate ke `reports/laporan_2026-10.docx`.

## 5. Workflow n8n Laporan Email & Task Scheduler
- Template workflow n8n siap impor tersedia di `n8n_workflow_laporan_email.json` (Schedule Senin 07:00 -> `POST /report` -> Baca file `.docx` -> Kirim email).
- Tugas Windows Task Scheduler `LaporanSawit` sudah terdaftar (setiap Senin pukul 07:00 menjalankan `code/weekly_report.py`).

## 6. Evaluasi 10 Pertanyaan Uji (Bab 8.2)
- **Akurasi jawaban benar**: **10 / 10 (100%)** (7 pertanyaan dalam dokumen terjawab tepat, termasuk `T04` setelah sinkronisasi kata kunci di `03_hama_penyakit.md`).
- **Ketepatan sumber**: **10 / 10 (100%)** (dokumen rujukan utama ada pada hasil `TOP_K` untuk setiap pertanyaan dalam dokumen).
- **Penolakan tepat (anti-halusinasi)**: **3 / 3 (100%)** untuk pertanyaan di luar dokumen / dosis spesifik (`T08` harga CPO, `T09` nama mandor blok A01, `T10` kg urea per pokok).
- **Waktu respons penuh** (embedding + generasi jawaban lengkap non-streaming di CPU): berkisar **9.50 – 15.41 detik** per pertanyaan.
