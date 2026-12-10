---
name: skripsi-mendeley-architect
description: Workflow otomatis untuk menyusun draf skripsi akademis yang mengalir, membaca pedoman kampus secara dinamis, memverifikasi halaman PDF referensi, serta menyuntikkan kode XML Mendeley Cite v3 aktif (naratif dan parentetik) langsung ke dalam file Microsoft Word (.docx).
---

# SKILL: SKRIPSI & MENDELEY CITE v3 ARCHITECT

Skill ini memandu agen AI dalam meriset referensi lokal, menyusun naskah skripsi berbahasa Indonesia yang akademis namun ringan dibaca, melakukan audit kata asing, dan menghasilkan dokumen `.docx` dengan sitasi **Mendeley Cite** modern aktif (`MENDELEY_CITATION_v3` Content Control `<w:sdt>` + state `webextension1.xml`).

---

## 1. ATURAN BACA PEDOMAN & RISET REFERENSI (PRE-WRITING)

1. **Sinkronisasi Pedoman Kampus:**
   - Sebelum menulis atau memformat dokumen, cari dan baca file pedoman penulisan skripsi kampus di direktori kerja (misal: `pedoman_skripsi.pdf` atau `.docx`).
   - Terapkan seluruh aturan teknis spesifik kampus (jenis & ukuran font, spasi baris, ukuran margin, format penomoran tabel/gambar, dan gaya sitasi seperti APA 7th edition) secara ketat berdasarkan dokumen pedoman tersebut.
2. **Verifikasi Folder Referensi (Zero-Hallucination):**
   - Pindai folder referensi (`.pdf`) dan file metadata Mendeley (`.bib` atau `.ris`).
   - Ekstrak teks PDF referensi untuk memetakan nomor halaman asli tiap kutipan. **Dilarang keras mengarang referensi atau menebak nomor halaman.**
   - Cocokkan setiap referensi dengan *citation key* dan metadata (judul, penulis, tahun, DOI/URL/ISBN, UUID Mendeley) dari file `.bib` agar injeksi Mendeley Cite sinkron 100%.

---

## 2. ATURAN GAYA PENULISAN & SINTESIS SITASI (DRAFTING)

1. **Gaya Bahasa Akademis Mengalir:**
   - Tulis dengan bahasa Indonesia baku (PUEBI/EYD V) yang akademis, objektif, dan terstruktur, namun mengalir halus sehingga konsep ekonomi/statistik yang kompleks terasa ringan dan mudah dipahami manusia.
   - Hindari klise khas terjemahan AI (seperti *"dalam lanskap yang terus berkembang"*, *"menyelami lebih dalam"*, *"penting untuk dicatat"*).
2. **Larangan Mutlak Tanda Em-Dash (`—`):**
   - **DILARANG KERAS** menggunakan karakter *em-dash* (`—`) maupun *en-dash* (`–`) sebagai pengganti tanda baca jeda kalimat. Gunakan tanda koma (`,`), tanda hubung biasa (`-`) untuk kata ulang, atau pecah menjadi dua kalimat efektif.
3. **Merajut Sitasi Variatif (Weaving Citations):**
   - Dalam satu paragraf yang memiliki lebih dari satu sumber, **dilarang menaruh semua sitasi di akhir kalimat secara monoton**.
   - Kombinasikan secara bergantian pola sitasi berikut dengan kata transisi yang natural:
     - **Pola Naratif / Composite (Awal/Tengah Kalimat):** Gunakan penanda `{{CITE_NAR: citation_key | halaman}}` **tanpa** menulis ulang nama penulis di depannya. Skrip mengaktifkan mode `"composite": true` (`displayAs: "composite"`) sesuai standar Mendeley Cite v3 sehingga otomatis merender `Nama Penulis (Tahun)` atau `Nama Penulis (Tahun, hlm. X)`.
       * *Contoh penulisan:* `Menurut {{CITE_NAR: kasmir2014 | 34}}, lembaga keuangan berperan penting sebagai perantara. Lebih lanjut, {{CITE_NAR: oktaviani2026 | 160}} menegaskan pentingnya infrastruktur adaptif.`
     - **Pola Parentetik (Akhir Kalimat, Tunggal maupun Jamak):** Pernyataan ditulis terlebih dahulu, lalu sitasi diletakkan di akhir kalimat sebelum tanda titik menggunakan `{{CITE_PAR: citation_key | halaman}}` agar Mendeley merender `(Nama Penulis, Tahun)` atau `(Nama Penulis, Tahun, hlm. X)`.
       * Untuk **lebih dari satu sumber** dalam satu kurung, pisahkan dengan titik koma (`;`): `{{CITE_PAR: key1; key2 | 12; key3}}` → otomatis merender satu Content Control berisi `(Penulis1, Tahun1; Penulis2, Tahun2, hlm. 12; Penulis3, Tahun3)`.
       * *Contoh penulisan:* `Hal ini diperkuat oleh temuan empiris yang menyatakan bahwa efisiensi biaya menjaga stabilitas laba perusahaan {{CITE_PAR: ulfi2022investasi | 120; oktaviani2026}}.`
     - **Pola Suppress-Author (Opsional):** Jika nama penulis sudah ditulis manual dalam kalimat (misal untuk variasi sintaksis khusus), gunakan `{{CITE_SUP: citation_key | halaman}}` untuk merender `(Tahun)` saja.

---

## 3. ATURAN PEMFORMATAN & AUDIT PASCA-PENGETIKAN (POST-PROCESSING)

Setelah draf selesai ditulis, agen **wajib** mengeksekusi langkah-langkah verifikasi dan pemrosesan skrip Python (`scripts/mendeley_injector.py`) sebelum menyerahkan hasil akhir:

1. **Perataan Paragraf (Justify):**
   - Seluruh paragraf isi naskah wajib diformat rata kanan-kiri (**Justify**), kecuali judul bab, judul tabel/gambar, dan isi sel tabel tertentu sesuai pedoman kampus.
2. **Audit Kata Asing (*Italicizer*):**
   - Periksa seluruh kata dalam naskah setelah selesai mengetik.
   - Pastikan **seluruh kata/istilah asing** (bahasa Inggris, Latin, istilah statistik/akuntansi yang belum diserap ke dalam KBBI, seperti *going concern*, *purposive sampling*, *outlier*, *et al.*, *ceteris paribus*, *year-to-date*, *operating leverage*) telah diformat cetak miring (**Italic**).
   - Pastikan kata asing yang berada di dalam tanda kurung maupun bagian dari kalimat tidak ada yang terlewat.
3. **Injeksi Content Control Mendeley Cite v3 ke `.docx`:**
   - Buat file cadangan (`.backup.docx`) sebelum menimpa dokumen utama.
   - Jalankan `scripts/mendeley_injector.py` untuk mengonversi seluruh tag `{{CITE_NAR: ...}}`, `{{CITE_PAR: ...}}`, dan `{{CITE_SUP: ...}}` menjadi:
     1. **Content Control (`<w:sdt>`)** di `word/document.xml` dengan `<w:tag w:val="MENDELEY_CITATION_v3_<BASE64_JSON>"/>` dan teks tampilan di `<w:sdtContent>`.
     2. **Web Extension State** di `word/webextensions/webextension1.xml` (memuat `MENDELEY_CITATIONS`, `MENDELEY_CITATIONS_STYLE`, `MENDELEY_CITATIONS_LOCALE_CODE`, dan `MENDELEY_BIBLIOGRAPHY_IS_DIRTY`) beserta `taskpanes.xml`, relasi, dan `[Content_Types].xml`.
   - Dengan struktur ini, dokumen `.docx` yang dihasilkan langsung dikenali oleh *add-in* **Mendeley Cite** di Microsoft Word sehingga pengguna bisa langsung melakukan **Update** / **Insert Bibliography** tanpa pesan *"There are no citations in this document"*.

---

## 4. WORKFLOW EKSEKUSI AGEN

Setiap kali pengguna meminta pengerjaan bagian/bab skripsi, ikuti urutan kerja berikut:
1. **Baca Pedoman & `.bib`:** Pastikan aturan format kampus dan daftar *citation key* dari `.bib` sudah dimuat.
2. **Susun Draf Markdown:** Tulis draf bab menggunakan sintaks penanda `{{CITE_NAR:...}}` / `{{CITE_PAR:...}}`, tandai istilah asing dengan `*italic*`, pastikan nol karakter `—`, dan periksa alur bahasanya.
3. **Konversi & Injeksi `.docx`:** Jalankan `scripts/mendeley_injector.py <draf.md> <referensi.bib> <output.docx>` untuk menghasilkan `.docx` berformat *Justify*, cetak miring kata asing, dan injeksi **Mendeley Cite v3** aktif.
4. **Laporan Audit Singkat:** Sampaikan kepada pengguna daftar sitasi (beserta halaman PDF sumbernya) yang berhasil disuntikkan dan pastikan tidak ada kata asing atau karakter `—` yang lolos.
