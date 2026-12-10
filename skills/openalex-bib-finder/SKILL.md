---
name: openalex-bib-finder
description: Cari literatur ilmiah dari OpenAlex API (tanpa API key) berdasarkan topik/kata kunci, filter tahun/sitasi/open-access, lalu ekspor metadata terstruktur menjadi file BibTeX (.bib) yang bersih dan siap diimpor ke Mendeley, Zotero, atau LaTeX.
---

# SKILL: OPENALEX BIBTEX FINDER

Skill ini memandu agen AI untuk mencari paper akademik dari **OpenAlex** (`https://api.openalex.org/works`), menyaring hasil yang relevan dan kredibel, lalu menghasilkan file `.bib` (BibTeX) yang rapi untuk dikirim ke pengguna atau diimpor ke reference manager (Mendeley / Zotero / JabRef / Overleaf).

---

## 1. KAPAN DIGUNAKAN

Gunakan skill ini saat pengguna:
- Meminta pencarian jurnal, artikel ilmiah, atau referensi akademik berdasarkan topik/kata kunci tertentu.
- Meminta hasil pencarian dikirim dalam bentuk file `.bib` (BibTeX) untuk diimpor ke Mendeley, Zotero, atau LaTeX.
- Membutuhkan daftar literatur terbaru (misal 5 tahun terakhir) atau yang paling banyak disitasi beserta tautan DOI / Open Access PDF.

---

## 2. CARA MENJALANKAN SKRIP

Gunakan skrip bawaan `scripts/openalex_to_bib.py` (hanya memakai Python standard library, tanpa dependensi eksternal):

```bash
python scripts/openalex_to_bib.py \
  --query "capital structure firm value" \
  --from-year 2020 \
  --limit 15 \
  --sort cited_by_count:desc \
  --out references.bib
```

### Parameter Utama
- `--query` *(wajib)*: Kata kunci pencarian (lebih efektif dalam bahasa Inggris untuk cakupan internasional, atau bahasa Indonesia untuk studi lokal).
- `--out` *(opsional, default: `openalex_references.bib`)*: Path file `.bib` keluaran.
- `--limit` *(opsional, default: `10`, maks `50`)*: Jumlah paper yang diambil.
- `--from-year` / `--to-year` *(opsional)*: Rentang tahun terbit (misal `--from-year 2020 --to-year 2026`).
- `--sort` *(opsional, default: `relevance_score:desc`)*: Urutan hasil (`relevance_score:desc`, `cited_by_count:desc`, atau `publication_year:desc`).
- `--oa-only` *(opsional)*: Hanya ambil paper yang berstatus Open Access (`is_oa:true`).
- `--type` *(opsional)*: Filter tipe karya OpenAlex, misal `article`, `book`, `preprint`.
- `--include-abstract` *(opsional)*: Sertakan field `abstract` (direkonstruksi dari `abstract_inverted_index`) di dalam file `.bib`.
- `--mailto` *(opsional)*: Email untuk masuk ke *polite pool* OpenAlex agar rate limit lebih longgar.

---

## 3. WORKFLOW EKSEKUSI AGEN

1. **Pahami Kebutuhan Pencarian:**
   - Tangkap topik, rentang tahun (jika disebut), jumlah paper yang diinginkan, dan preferensi urutan (relevansi vs sitasi terbanyak vs terbaru).
   - Jika pengguna meminta topik berbahasa Indonesia namun literatur global lebih relevan, jalankan pencarian bahasa Inggris (atau gabungkan dua query dan gabungkan hasilnya jika perlu).
2. **Jalankan Skrip Pencarian:**
   - Eksekusi `scripts/openalex_to_bib.py` dan simpan file `.bib` di lokasi yang jelas di workspace (atau lokasi yang diminta pengguna).
3. **Verifikasi & Sajikan Hasil:**
   - Periksa output ringkasan dari skrip (pastikan tidak 0 hasil; jika terlalu sempit, longgarkan filter tahun atau ubah kata kunci).
   - Kirimkan ringkasan daftar paper (Citation Key, Penulis, Tahun, Judul, Jurnal, Jumlah Sitasi, DOI/Link OA) beserta path/tautan ke file `.bib` yang sudah dibuat.
   - Ingatkan pengguna bahwa file `.bib` tersebut dapat langsung diimpor ke **Mendeley Reference Manager / Zotero** (atau dipakai langsung bersama `skripsi-mendeley-architect` setelah mendapatkan PDF referensi).
