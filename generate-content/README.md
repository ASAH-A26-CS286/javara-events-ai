# Sampel generate content

Hasil uji `/generate-caption` dan `/generate-image` (rasio 4:5 dan 9:16) untuk 10 event uji
di [`eval/penilaian-event-uji.md`](../eval/penilaian-event-uji.md). Kesepuluh event mencakup
kelima kode tema kontrak data, tiga tema teks bebas, keempat arketipe layout, dan lokasi
Javara Store Kemang maupun lokasi mitra.

**Run yang dinilai: [`run-20261218-194937/`](run-20261218-194937/)**. Semua caption dan background dari Gemini (jalur
utama, tanpa fallback). Tiap folder `test_XX/` berisi `caption.txt`, `poster_4x5.png`,
`poster_9x16.png`, dan `result.json` (input event, arketipe, model, fallback, latensi).

| Tes | Judul | Tema | Arketipe | Model caption | Model background |
| --- | --- | --- | --- | --- | --- |
| test_01 | Workshop Fermentasi Pangan Nusantara | `Kuliner & Fermentasi` | V1_EDITORIAL_DARK | gemini-3.5-flash-lite | gemini-3.1-flash-image |
| test_02 | Pasar Petani Organik Akhir Pekan | `Komunitas Petani` | V3_BOTANICAL_LIGHT | gemini-3.5-flash-lite | gemini-3.1-flash-image |
| test_03 | Festival Kolaborasi Rasa Nusantara | `Festival Kuliner` | V4_SPLIT_PANEL | gemini-3.5-flash-lite | gemini-3.1-flash-image |
| test_04 | Mengenal Varietas Beras Warisan Nusantara | `learn` | V1_EDITORIAL_DARK | gemini-3.5-flash-lite | gemini-3.1-flash-image |
| test_05 | Cerita Hutan Sagu Papua | `learn` | V2_ATMOSPHERIC_CENTER | gemini-3.5-flash-lite | gemini-3.1-flash-image |
| test_06 | Kelas Meracik Sambal Rempah Nusantara | `workshop_tasting` | V1_EDITORIAL_DARK | gemini-3.5-flash-lite | gemini-3.1-flash-image |
| test_07 | Tasting Session: Cokelat Artisan Papua & Flores | `eat` | V1_EDITORIAL_DARK | gemini-3.5-flash-lite | gemini-3.1-flash-image |
| test_08 | Jamuan Long Table Rasa Flores | `eat` | V2_ATMOSPHERIC_CENTER | gemini-3.5-flash-lite | gemini-3.1-flash-image |
| test_09 | Bazar Produk Pangan Lokal Akhir Tahun | `shop` | V3_BOTANICAL_LIGHT | gemini-3.5-flash-lite | gemini-3.1-flash-image |
| test_10 | Kolaborasi Penenun Ikat & Perajin Bambu Flores | `artisan_collab` | V4_SPLIT_PANEL | gemini-3.5-flash-lite | gemini-3.1-flash-image |

`perbandingan-font-gelap.png` dan `perbandingan-font-terang.png` membandingkan font judul
lama (Noto Serif Display SemiBold) dengan kandidat penggantinya; judul kini memakai
Noto Serif Bold.
