---
name: skripsi-architect-playbook
description: Playbook penyusunan naskah skripsi kuantitatif per micro-block (BAB I–V) dengan teknik structural slot-filling, lexical cohesion (keyword-chaining), dan integrasi penuh ke data lokal serta skripsi-mendeley-architect. Gunakan saat menulis, menyempurnakan, atau merevisi bagian mana pun dari BAB I hingga BAB V di workspace skripsi ini.
---

# SKRIPSI ARCHITECT PLAYBOOK (MICRO-BLOCK & LEXICAL COHESION)

Skill ini meniru dan meningkatkan arsitektur penulisan granular (per blok 2 paragraf / per sub-bab) agar setiap bagian skripsi mengalir akademis, konsisten antar-paragraf, dan langsung terhubung ke data riset serta `.docx` lokal tanpa perlu alat eksternal.

---

## 1. Sumber Data Lokal Wajib (Sebelum Menulis)

Sebelum menyusun blok mana pun, baca dan jangkar seluruh klaim pada file sumber di workspace ini:
1. **Desain, Judul, Variabel, Gap, & Penelitian Terdahulu:**
   `06_CATATAN_RISET_DAN_PERENCANAAN/MATRIX_PENGAJUAN_JUDUL_YAFI.md`
2. **Angka Statistik Presisi ($N = 479$), 3 Paradoks Kebijakan, & Studi Kasus Daerah:**
   `06_CATATAN_RISET_DAN_PERENCANAAN/research_context_statistical_findings_spbe_2024.md`
3. **Pedoman Format & Tata Bahasa Kampus:**
   `03_PEDOMAN_DAN_TEMPLATE/pedoman skripsi FEB UNJ.pdf` dan `03_PEDOMAN_DAN_TEMPLATE/Format minimal tata bahasa pola penjelasan bab IV.md`
4. **Referensi & Metadata Mendeley (Zero-Hallucination):**
   `05_REFERENSI_DAN_NASKAH_PATOKAN/referensi_spbe.bib` dan `05_REFERENSI_DAN_NASKAH_PATOKAN/jurnal_terkurasi/matriks_bab2.md`
5. **Draf Aktif Word:**
   `01_DRAF_AKTIF/`

---

## 2. Empat Pilar Teknik Penulisan

1. **Micro-Chunking per Blok (Jangan Sekaligus Satu BAB):**
   - Pecah penulisan per sub-bagian atau blok 2 paragraf (misalnya di Latar Belakang: *Fakta Fenomena* → *Fakta Literatur* → *Penjelasan Variabel X* → *Hipotesa* → *Tujuan/Urgensi* → *Lokasi/Populasi/Sampel*).
2. **Strict Structural Slot-Filling:**
   - Setiap blok mengikuti slot kalimat yang ketat (lihat template masing-masing di `references/`):
     - *Kalimat 1:* Pernyataan/definisi umum atau pengantar peneliti (atau kalimat penyambung dari paragraf sebelumnya).
     - *Kalimat Tengah:* Fakta statistik, regulasi, atau sintesis temuan studi terdahulu.
     - *Kalimat Penutup:* Simpulan peneliti / penegasan gap dengan penelitian ini.
3. **Lexical Cohesion (Keyword-Chaining Antar Kalimat & Antar Paragraf):**
   - Ulangi kata kunci di akhir kalimat/paragraf sebagai frasa pengait di awal kalimat/paragraf berikutnya (contoh: akhir paragraf *"belum mencerminkan konsistensi penerapan SPBE"* → awal paragraf berikutnya *"Ketidakonsistenan penerapan SPBE tersebut mendorong peneliti..."*).
4. **Negative Guardrails:**
   - Dilarang menulis kalimat pengantar basa-basi (*"Berikut adalah..."*).
   - Dilarang memecah paragraf naratif menjadi bullet points atau sub-judul liar kecuali diminta oleh pedoman kampus.
   - Patuhi aturan gaya `skripsi-mendeley-architect`: tanpa *em-dash* (`—`), format sitasi siap injeksi Mendeley (`{{CITE_NAR: key | hal}}` / `{{CITE_PAR: key | hal}}`), dan audit *italic* untuk istilah asing.

---

## 3. Peta Referensi Prompt per BAB

Baca file referensi yang sesuai sebelum menyusun blok tertentu:
- **BAB I (Pendahuluan — Latar Belakang 6 Blok, Rumusan, Tujuan, Manfaat, Batasan, Novelty, Asumsi):**
  Lihat [bab1_prompts.md](references/bab1_prompts.md)
- **BAB II (Kajian Pustaka — Teori Utama, Landasan Teori, Tinjauan Pustaka, Kerangka Berpikir Kuantitatif, Hipotesis):**
  Lihat [bab2_prompts.md](references/bab2_prompts.md)
- **BAB III (Metode Penelitian — Jenis, Lokasi/Waktu, Sumber Data, Variabel, Operasionalisasi, Populasi/Sampel, Instrumen, Pengumpulan & Analisis Data, Validitas, Reliabilitas, Hipotesis Statistik, Etika):**
  Lihat [bab3_prompts.md](references/bab3_prompts.md)
- **BAB IV (Hasil & Pembahasan Kuantitatif — Paragraf Awal, Deskriptif Responden/Penelitian, Asumsi Klasik, Normalitas, Multikolinearitas, Heteroskedastisitas, Regresi, Uji t, Uji F, Determinasi, Pembahasan):**
  Lihat [bab4_prompts.md](references/bab4_prompts.md)
- **BAB V & Tools (Keterbatasan, Kesimpulan Dasar, Kesimpulan & Saran, Abstrak, Review Jurnal):**
  Lihat [bab5_dan_umum_prompts.md](references/bab5_dan_umum_prompts.md)

---

## 4. Alur Eksekusi ke `.docx`

1. Tentukan blok/sub-bab yang diminta user dan baca template terkait di `references/`.
2. Tarik fakta, angka, dan sitasi dari folder riset lokal (`04_DATA_DAN_OLAH_STATISTIK`, `05_REFERENSI_DAN_NASKAH_PATOKAN`, `06_CATATAN_RISET_DAN_PERENCANAAN`).
3. Jika menyambung paragraf sebelumnya, baca kalimat terakhir paragraf sebelumnya dari draf `.docx` untuk melakukan *keyword-chaining*.
4. Tulis draf sesuai aturan slot-filling + kohesi, lalu teruskan ke workflow `skripsi-mendeley-architect` (`scripts/mendeley_injector.py`) bila langsung dimasukkan ke file `.docx`.
