---
name: word-feb-unj-layout
description: Standar pemformatan dokumen skripsi Microsoft Word (.docx) mengikuti Pedoman Penulisan Skripsi FEB UNJ dan pola native Word UI (penomoran halaman bertingkat & Section Breaks, Multilevel Heading BAB I–V & 1.1/1.1.1, persamaan matematika OMML, tabel proporsional AutoFit Contents -> AutoFit Window bergaris tiga akademis, Caption + SEQ per bab + Table of Figures satu paragraf, dan kutipan langsung indent spasi satu). Gunakan saat memformat layout menyeluruh dokumen skripsi Word (.docx).
---

# SKILL: WORD FEB UNJ ACADEMIC LAYOUT & OOXML FORMATTER

Skill ini melengkapi `skripsi-architect-playbook` dan `skripsi-mendeley-architect` dengan standar lengkap tata letak OOXML Microsoft Word yang kompatibel 100% dengan **UI Native Word** (*Page Number*, *Multilevel List*, *Insert Equation*, *Insert Caption*, *AutoFit*, *Table of Figures*, dan *Update Field*) sesuai **Pedoman Penulisan Skripsi FEB UNJ**.

---

## 1. PENOMORAN HALAMAN, SECTION BREAKS & MULTILEVEL HEADING

Jalankan `scripts/docx_layout_formatter.py <input.docx> <output.docx>` (diadaptasi dari `skripsi-docx-layout`) untuk menegakkan aturan halaman dan penomoran bab:

1. **Penomoran Halaman per Section:**
   - **Section 1 (Cover, Halaman Pengesahan, Pernyataan):** kosong tanpa nomor halaman.
   - **Section 2 (`KATA PENGANTAR` / `PRAKATA`, `DAFTAR ISI`, `DAFTAR TABEL`, `DAFTAR GAMBAR`):** Romawi kecil mulai `i` (`lowerRoman`, `start="1"`), *footer* rata tengah (`PAGE`).
   - **Section 3 (mulai `BAB I`):** angka Arab mulai `1` (`decimal`, `start="1"`), **`<w:titlePg/>` (Different First Page)** aktif: halaman awal bab di **bawah-tengah**, halaman lanjutan di **kanan-atas**.
   - **Section 4+ (`BAB II`–`BAB V`, `DAFTAR PUSTAKA`, `LAMPIRAN`):** *Next Page Section Break* ditempatkan di paragraf terakhir section sebelumnya (pastikan tidak ada paragraf kosong berstyle `Heading1`), mewarisi pola *Different First Page* (`titlePg=True`) tanpa mereset nomor halaman.
2. **Multilevel Heading (`BAB I` + `1.1` / `1.1.1` / `1.1.1.1`):**
   - `Heading1` (`ilvl=0`): `upperRoman`, `lvlText="BAB %1"`, `left=0, firstLine=0` agar `BAB I` dan judul bab simetris rata tengah (dipisah `<w:br/>`). Non-BAB `Heading1` (`DAFTAR ISI`, `DAFTAR TABEL`, `DAFTAR GAMBAR`, `DAFTAR PUSTAKA`) memakai `numId=0` untuk menekan nomor `BAB`.
   - `Heading2`–`Heading4`: `decimal` dengan **`<w:isLgl/>` aktif** agar `%1` Romawi otomatis tampil sebagai angka Arab (`1.1`, `2.1`, `4.1.1`).

---

## 2. PERSAMAAN MATEMATIKA / STATISTIK (`Insert -> Equation` / OMML)

1. **Display Equation (`<m:oMathPara>`):**
   - Semua persamaan struktural dan rumus matematis multi-variabel (seperti persamaan Sub-struktur 1 & 2, rumus pecahan/akar Uji Sobel, dan model hasil regresi) **wajib berdiri pada baris tersendiri di tengah halaman** menggunakan `<m:oMathPara><m:oMath>...</m:oMath></m:oMathPara>` dengan font **Cambria Math** serta struktur OMML asli (`<m:sSub>`, `<m:sSup>`, `<m:f>`, `<m:rad>`).
   - Pisahkan kalimat pengantar sebelum persamaan (diakhiri tanda titik dua `:`) dan kalimat penjelas setelah persamaan menjadi paragraf terpisah yang bersih.
2. **Simbol Inline:**
   - Simbol tunggal atau pertidaksamaan singkat dalam teks maupun daftar hipotesis statistik (`H01`, `t`, `p < 0,05`, `Beta`) tetap ditulis menyatu di dalam kalimat (*italic* untuk huruf statistik) agar tidak memutus alur baca paragraf.

---

## 3. FORMAT TABEL AKADEMIS (AUTOFIT PROPORTIONAL + 3-LINE BORDERS)

1. **Properti Tabel (`<w:tblPr>`):**
   - `<w:tblW w:w="5000" w:type="pct"/>`, `<w:jc w:val="center"/>`, tanpa `<w:tblStyle w:val="TableGrid"/>` dan tanpa `tblLayout="fixed"`.
2. **Proporsi Kolom (`<w:tblGrid>` & `<w:tcW>`):**
   - Hitung lebar proporsional dari gabungan kata terpanjang, panjang header, dan akar kuadrat panjang isi kolom; skalakan ke `7937` twips (`gridCol`) dan `5000` (`tcW type="pct"`).
3. **Garis Tiga Akademis FEB UNJ & Repeat Header:**
   - **Row 0:** garis atas + bawah (`single`, `sz="8"`), `<w:tblHeader/>` + `<w:cantSplit/>`.
   - **Row `1..N-2`:** tanpa garis batas + `<w:cantSplit/>`.
   - **Row `N-1`:** hanya garis bawah (`single`, `sz="8"`).
   - Isi sel `Times New Roman 10 pt`, spasi `1.0`.

---

## 4. CAPTION (`Caption` + `SEQ`) & DAFTAR TABEL/GAMBAR SATU PARAGRAF

1. **Caption (`Style = Caption`, `11 pt Bold Centered`, `keepNext`):**
   - Format `Tabel {bab}. { SEQ Tabel_{bab}. \* ARABIC } <Judul>` dan `Gambar {bab}. { SEQ Gambar_{bab}. \* ARABIC } <Judul>`.
2. **Daftar Tabel & Daftar Gambar Tanpa Jarak Antar-Bab:**
   - Di bawah `DAFTAR TABEL` / `DAFTAR GAMBAR`, gabungkan seluruh field `TOC \h \z \c "Tabel {bab}."` (atau `"Gambar {bab}."`) **di dalam SATU paragraf `<w:p>` yang sama** (style `TableofFigures`, `spacing before=0 after=0`, tab stop kanan bertitik `7927` twips) agar tidak muncul enteran kosong antar-bab sesudah menekan **`Ctrl+A -> F9`**.
   - Aktifkan `<w:updateFields w:val="true"/>` di `word/settings.xml`.

---

## 5. KUTIPAN LANGSUNG vs TIDAK LANGSUNG (PEDOMAN FEB UNJ)

- **Tidak langsung (parafrasa):** tanpa nomor halaman; 2 penulis di luar kurung memakai kata **`dan`** (*suppress-author* `(Tahun)`).
- **Langsung <= 40 kata:** pakai tanda kutip ganda dalam paragraf + `(Penulis, Tahun, hlm. X)`.
- **Langsung 41–80 kata:** paragraf blok menjorok kanan (`left_indent = 1,27 cm`), spasi `1,0`, tanpa tanda kutip + `(Penulis, Tahun, hlm. X)`.
