---
name: openalex-bib-finder
description: Cari literatur ilmiah dari OpenAlex API (tanpa API key) berdasarkan judul/topik penelitian, tanyakan batas tahun paling lawas ke user, download & rapikan PDF ke folder _referensi, ekspor file .bib untuk di-drop ke Mendeley/Zotero, lalu sambungkan ke skill skripsi-mendeley-architect untuk injeksi sitasi & sync di Word.
---

# SKILL: OPENALEX BIBTEX FINDER & `_referensi` COLLECTOR

Skill ini memandu agen AI untuk mencari paper akademik dari **OpenAlex** (`https://api.openalex.org/works`), mengunduh PDF Open Access ke dalam folder **`_referensi`**, menghasilkan file `.bib` (BibTeX) yang siap di-drop ke **Mendeley / Zotero**, lalu menyerahkan alur ke **`skripsi-mendeley-architect`** hingga sitasi ter-sync di Microsoft Word.

---

## 1. WORKFLOW INTERAKTIF WAJIB (END-TO-END)

Setiap kali pengguna mengirim **judul penelitian** atau **topik riset** untuk dicarikan referensinya, ikuti urutan langkah ini secara ketat:

### Langkah 1: Tanyakan Batas Tahun Paling Lawas
- Jika pengguna belum menyebutkan batas tahun pada pesan awalnya, **langsung tanyakan terlebih dahulu** sebelum menjalankan pencarian:
  > *"Siap, untuk judul/topik ini mau maksimal tahun penelitiannya paling lawas tahun berapa?"* (Opsional: sekalian konfirmasi jika ada target jumlah artikel, default 10–15 artikel).
- Jika pengguna sudah menyebut tahun (misal *"minimal 2020"* atau *"5 tahun terakhir"*), langsung lanjut ke Langkah 2.

### Langkah 2: Cari Artikel, Download PDF & Rapikan ke Folder `_referensi`
Jalankan skrip `scripts/openalex_to_bib.py` (hanya memakai Python standard library, tanpa dependensi eksternal):

```bash
python scripts/openalex_to_bib.py \
  --query "<kata kunci topik>" \
  --from-year <tahun_paling_lawas> \
  --limit 15 \
  --oa-only \
  --download-dir _referensi \
  --out _referensi/referensi.bib
```

- Semua PDF Open Access yang berhasil diunduh otomatis dirapikan ke dalam satu folder **`_referensi/`** dengan penamaan seragam `<citation_key>.pdf` (sinkron dengan key di `referensi.bib`).
- Jika artikel Open Access sedikit dengan `--oa-only`, jalankan pencarian tambahan tanpa `--oa-only` agar tetap mendapat metadata `.bib` lengkap dan catat artikel mana yang perlu diunduh manual lewat DOI.

### Langkah 3: Kirim `.bib` ke User & Instruksikan Drop ke Mendeley / Zotero
- Sampaikan ringkasan artikel yang berhasil dikumpulkan (Citation Key, Penulis, Tahun, Judul, Jurnal, Jumlah Sitasi, status download PDF di `_referensi/`, serta DOI).
- Berikan tautan langsung ke file `_referensi/referensi.bib` dan instruksikan user dengan jelas:
  1. **Drop** file `_referensi/referensi.bib` (beserta PDF di folder `_referensi/` jika ingin lampiran PDF ikut masuk) ke **Mendeley Reference Manager** atau **Zotero**.
  2. Kabari jika sudah di-drop agar bisa langsung lanjut ke tahap penulisan & injeksi sitasi.

### Langkah 4: Lanjut ke Skill Mendeley Inject (`skripsi-mendeley-architect`)
- Setelah user mengonfirmasi `.bib` sudah di-drop (atau meminta langsung dibuatkan naskah `.docx`), aktifkan workflow **`skripsi-mendeley-architect`** (`scripts/mendeley_injector.py`) memakai file `.bib` dan PDF di `_referensi/` untuk menyuntikkan tag sitasi `MENDELEY_CITATION_v3` aktif ke dalam dokumen `.docx`.

### Langkah 5: Instruksi Sync di Microsoft Word & Verifikasi Akhir
- Setelah `.docx` selesai di-inject, **wajib instruksikan user** untuk melakukan verifikasi di Microsoft Word:
  1. Buka dokumen `.docx` di Microsoft Word dan buka add-in **Mendeley Cite**.
  2. Klik **Sync / Update** (dan **Insert Bibliography** di halaman Daftar Pustaka jika belum muncul).
  3. Pastikan seluruh sitasi naratif/parentetik sudah ter-inject, terhubung ke library Mendeley user, dan daftar pustaka ter-render otomatis tanpa error.

---

## 2. REFERENSI PARAMETER `openalex_to_bib.py`

- `--query`, `-q` *(wajib)*: Kata kunci pencarian (bahasa Inggris disarankan untuk jurnal internasional; bisa digabung dengan pencarian istilah Indonesia).
- `--from-year` / `--to-year` *(opsional)*: Batas tahun terbit paling lawas / terbaru.
- `--limit`, `-n` *(opsional, default: `10`, maks `50`)*: Jumlah artikel yang diambil.
- `--sort` *(opsional, default: `relevance_score:desc`)*: `relevance_score:desc`, `cited_by_count:desc`, atau `publication_year:desc`.
- `--oa-only` *(opsional)*: Filter hanya karya Open Access (`is_oa:true`).
- `--download-dir`, `-d` *(disarankan: `_referensi`)*: Folder tujuan download PDF Open Access (`<citation_key>.pdf`).
- `--out`, `-o` *(disarankan: `_referensi/referensi.bib`)*: Path file `.bib` keluaran.
- `--type` *(opsional)*: Filter tipe karya OpenAlex (misal `article`, `book`, `preprint`).
- `--include-abstract` *(opsional)*: Sertakan field `abstract` di dalam `.bib`.
- `--mailto` *(opsional)*: Email untuk *polite pool* OpenAlex.
