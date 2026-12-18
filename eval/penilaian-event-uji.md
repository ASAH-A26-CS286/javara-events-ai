# Penilaian Draft Promosi: 10 Event Uji

Lembar evaluasi kualitas draft promosi (rencana pengujian "Evaluasi kualitas draft"). Caption dan poster di bawah adalah **hasil asli generator** (Gemini + penempelan teks Pillow), bukan template: dibuat 18-12-2026 20.51 WIB oleh `uv run python -m eval.promo_sheet generate`, lewat `/generate-caption` dan `/generate-image` di `https://poster---javara-events-ai-ks6ykc5vqa-et.a.run.app` (revisi `javara-events-ai-00008-sul`). Data 10 event bersifat sintetis ([`promo_events.json`](promo_events.json)); lokasi mitra diambil dari data event tim Data Science.

Poster disimpan sebagai JPEG kualitas 90 agar repo tetap ringan; service mengirim PNG dengan ukuran sama. Klik gambar untuk melihat ukuran penuh.

**Penilai:** Naufal Falah Abdurrazaq dan Aminadab Yunus. Setiap penilai mengisi barisnya sendiri tanpa melihat skor penilai lain.

## Rubrik (skala 1–5)

Satu skor per kriteria untuk setiap event, mencakup caption dan kedua poster. Jika kualitas poster 4:5 dan 9:16 berbeda, pakai skor yang **lebih rendah**.

| Kriteria | Yang dinilai | 5 | 3 | 1 |
|---|---|---|---|---|
| **Ketepatan** | Judul, tanggal, jam WIB, lokasi, dan kolaborator di caption dan poster sama dengan data event. Tidak ada informasi karangan (harga, fasilitas, kuota, nama lain). | Semua tepat, tidak ada karangan | Ada kekeliruan kecil yang tidak menyesatkan (mis. penulisan nama) | Tanggal, jam, atau lokasi salah, atau ada informasi karangan |
| **Kelengkapan** | Caption: ajakan, deskripsi singkat, tanggal & jam, lokasi, tautan daftar, hashtag. Poster: judul, tanggal & jam, lokasi. | Semua unsur ada | Kurang 1–2 unsur pendukung | Unsur inti (judul, tanggal, lokasi, tautan) hilang |
| **Keterbacaan** | Teks poster terbaca jelas di layar HP: kontras, ukuran huruf, tidak tertutup objek. Caption mudah dibaca dan bahasanya wajar. | Semua teks langsung terbaca | Sebagian teks perlu diperhatikan untuk terbaca | Teks utama sulit atau tidak terbaca |
| **Layout & rasio** | 4:5 = 1080×1350, 9:16 = 1080×1920. Teks di area aman, tidak terpotong, komposisi rapi; background sesuai tema dan tanpa artefak (teks palsu, watermark, kotak/mockup). | Rapi di kedua rasio, siap unggah | Layak unggah dengan sedikit penyesuaian | Teks terpotong, rasio salah, atau background tidak layak |

**Ambang lulus:** rata-rata setiap kriteria **≥ 4.0**, dan **tidak ada skor Ketepatan di bawah 4**.

## Rekap

<!-- REKAP:START -->
_Belum ada skor. Setelah kedua penilai selesai mengisi, jalankan `uv run python -m eval.promo_sheet summarize`._
<!-- REKAP:END -->

## Event 1: Workshop Fermentasi Pangan Nusantara

**Data event (acuan ketepatan):**

- Tema: Kuliner & Fermentasi
- Waktu: Sabtu, 9 Januari 2027, 10.00 WIB
- Lokasi: Javara Flagship Store, Jl. Kemang Raya No. 55, Jakarta Selatan
- Kolaborator: Chef Budi Santoso
- Kuota: 30 peserta
- Deskripsi admin: Belajar membuat tempe dan tape dengan bahan pangan lokal bersama praktisi fermentasi.
- Tautan daftar: https://asah-a26-cs286.web.app/events/evt_uji_001

**Model:** caption `gemini-3.5-flash-lite` · 4:5 `gemini-3.1-flash-image` · 9:16 `gemini-3.1-flash-image`

**Caption:**

> Sudahkah kamu mencoba membuat sendiri pangan fermentasi tradisional? 🌿
>
> Workshop Fermentasi Pangan Nusantara bersama Chef Budi Santoso mengajak kamu belajar membuat tempe dan tape dengan bahan pangan lokal bersama praktisi fermentasi.
>
> Seni mengolah pangan melalui fermentasi adalah warisan pengetahuan yang dijaga turun-temurun oleh masyarakat.
>
> 🗓️ Sabtu, 9 Januari 2027
> ⏰ 10.00 WIB
> 📍 Javara Flagship Store, Jl. Kemang Raya No. 55, Jakarta Selatan
> 👥 Kuota 30 peserta
>
> 📝 Segera daftar di link berikut: https://asah-a26-cs286.web.app/events/evt_uji_001
>
> Sampai jumpa di Javara!
>
> #WorkshopFermentasiPanganNusantara #FermentasiNusantara #KulinerDanFermentasi #PanganLokal #JavaraIndonesia

Cek otomatis caption: judul ✅ · tanggal ✅ · jam ✅ · lokasi ✅ · kolaborator ✅ · tautan daftar ✅

**Poster:**

| Feed 4:5 | Story 9:16 |
|---|---|
| <a href="promo_output/evt_uji_001/poster_4x5.jpg"><img src="promo_output/evt_uji_001/poster_4x5.jpg" width="320"></a> | <a href="promo_output/evt_uji_001/poster_9x16.jpg"><img src="promo_output/evt_uji_001/poster_9x16.jpg" width="225"></a> |

**Skor:**

| Penilai | Ketepatan | Kelengkapan | Keterbacaan | Layout & rasio | Catatan |
|---|---|---|---|---|---|
| Naufal Falah Abdurrazaq |  |  |  |  |  |
| Aminadab Yunus |  |  |  |  |  |

## Event 2: Kelas Memasak Rendang Sapi Tradisional

**Data event (acuan ketepatan):**

- Tema: Kuliner Nusantara
- Waktu: Minggu, 10 Januari 2027, 13.00 WIB
- Lokasi: Nusa Gastronomy Studio, Jl. Kemang Raya No. 81, Jakarta Selatan
- Kolaborator: Chef Ratna Wijaya
- Kuota: 25 peserta
- Deskripsi admin: Praktik memasak rendang sapi dengan bumbu rempah asli Minangkabau.
- Tautan daftar: https://asah-a26-cs286.web.app/events/evt_uji_002

**Model:** caption `gemini-3.5-flash-lite` · 4:5 `gemini-3.1-flash-image` · 9:16 `gemini-3.1-flash-image`

**Caption:**

> Siap meracik bumbu rempah asli Minangkabau di dapur? 🍲
>
> Kelas Memasak Rendang Sapi Tradisional bersama Chef Ratna Wijaya mengajak peserta untuk praktik langsung memasak rendang sapi dengan bumbu rempah asli Minangkabau.
>
> Setiap hidangan warisan membawa cerita tentang tradisi dan keahlian yang diwariskan dari generasi ke generasi.
>
> 🗓️ Minggu, 10 Januari 2027
> ⏰ 13.00 WIB
> 📍 Nusa Gastronomy Studio, Jl. Kemang Raya No. 81, Jakarta Selatan
> 👥 Kuota 25 peserta
>
> 📝 Daftar di sini: https://asah-a26-cs286.web.app/events/evt_uji_002
>
> Ingin melihat lebih banyak ragam pangan Nusantara? Mampir juga ke Javara Store Kemang, Jl. Kemang Utara A No. 3, Jakarta Selatan.
>
> Sampai jumpa di kelas!
>
> #KelasMemasakRendang #KulinerNusantara #RendangSapi #PanganLokal #JavaraIndonesia

Cek otomatis caption: judul ✅ · tanggal ✅ · jam ✅ · lokasi ✅ · kolaborator ✅ · tautan daftar ✅

**Poster:**

| Feed 4:5 | Story 9:16 |
|---|---|
| <a href="promo_output/evt_uji_002/poster_4x5.jpg"><img src="promo_output/evt_uji_002/poster_4x5.jpg" width="320"></a> | <a href="promo_output/evt_uji_002/poster_9x16.jpg"><img src="promo_output/evt_uji_002/poster_9x16.jpg" width="225"></a> |

**Skor:**

| Penilai | Ketepatan | Kelengkapan | Keterbacaan | Layout & rasio | Catatan |
|---|---|---|---|---|---|
| Naufal Falah Abdurrazaq |  |  |  |  |  |
| Aminadab Yunus |  |  |  |  |  |

## Event 3: Pasar Petani Javara: Panen Raya Kopi

**Data event (acuan ketepatan):**

- Tema: Pasar & Komunitas
- Waktu: Sabtu, 16 Januari 2027, 08.00 WIB
- Lokasi: Javara Flagship Store, Jl. Kemang Raya No. 55, Jakarta Selatan
- Kolaborator: Kelompok Tani Kopi Ciwidey
- Kuota: 100 peserta
- Deskripsi admin: Pasar petani dengan produk kopi arabika dari petani mitra di Jawa Barat.
- Tautan daftar: https://asah-a26-cs286.web.app/events/evt_uji_003

**Model:** caption `gemini-3.5-flash-lite` · 4:5 `gemini-3.1-flash-image` · 9:16 `default-background` (fallback)

**Caption:**

> Mampir dan rayakan panen kopi bersama para petani langsung! ☕
>
> Pasar Petani Javara: Panen Raya Kopi menghadirkan Kelompok Tani Kopi Ciwidey dalam sebuah pasar petani dengan produk kopi arabika dari petani mitra di Jawa Barat.
>
> Setiap biji kopi membawa kisah tentang ketulusan merawat tanah dan dedikasi petani lokal kita.
>
> 🗓️ Sabtu, 16 Januari 2027
> ⏰ 08.00 WIB
> 📍 Javara Flagship Store, Jl. Kemang Raya No. 55, Jakarta Selatan
> 👥 Kuota 100 orang
>
> 📝 Daftar di sini: https://asah-a26-cs286.web.app/events/evt_uji_003
>
> Sampai jumpa di Kemang!
>
> #PasarPetaniJavara #PanenRayaKopi #KopiArabika #PetaniLokal #JavaraIndonesia

Cek otomatis caption: judul ✅ · tanggal ✅ · jam ✅ · lokasi ✅ · kolaborator ✅ · tautan daftar ✅

**Poster:**

| Feed 4:5 | Story 9:16 |
|---|---|
| <a href="promo_output/evt_uji_003/poster_4x5.jpg"><img src="promo_output/evt_uji_003/poster_4x5.jpg" width="320"></a> | <a href="promo_output/evt_uji_003/poster_9x16.jpg"><img src="promo_output/evt_uji_003/poster_9x16.jpg" width="225"></a> |

**Skor:**

| Penilai | Ketepatan | Kelengkapan | Keterbacaan | Layout & rasio | Catatan |
|---|---|---|---|---|---|
| Naufal Falah Abdurrazaq |  |  |  |  |  |
| Aminadab Yunus |  |  |  |  |  |

## Event 4: Bincang Gizi: Pangan Lokal untuk Keluarga

**Data event (acuan ketepatan):**

- Tema: Edukasi Gizi
- Waktu: Rabu, 20 Januari 2027, 19.00 WIB
- Lokasi: Javara Flagship Store, Jl. Kemang Raya No. 55, Jakarta Selatan
- Kolaborator: dr. Sari Utami, M.Gizi
- Kuota: 50 peserta
- Deskripsi admin: Diskusi gizi seimbang berbasis pangan lokal bersama ahli gizi.
- Tautan daftar: https://asah-a26-cs286.web.app/events/evt_uji_004

**Model:** caption `gemini-3.5-flash-lite` · 4:5 `gemini-3.1-flash-image` · 9:16 `gemini-3.1-flash-image`

**Caption:**

> Bagaimana cara merawat keluarga dengan kekayaan pangan di sekitar kita? 🌿
>
> Bincang Gizi: Pangan Lokal untuk Keluarga bersama dr. Sari Utami, M.Gizi mengajak kita mendiskusikan gizi seimbang berbasis pangan lokal.
>
> Memahami gizi keluarga jadi lebih bermakna saat kita kembali pada pangan warisan Nusantara.
>
> 🗓️ Rabu, 20 Januari 2027
> ⏰ 19.00 WIB
> 📍 Javara Flagship Store, Jl. Kemang Raya No. 55, Jakarta Selatan
> 👥 Kuota 50 peserta
>
> 📝 Daftar di sini: https://asah-a26-cs286.web.app/events/evt_uji_004
>
> Sampai jumpa di Javara Culture!
>
> #BincangGizi #PanganLokal #EdukasiGizi #KeluargaSehat #JavaraIndonesia

Cek otomatis caption: judul ✅ · tanggal ✅ · jam ✅ · lokasi ✅ · kolaborator ✅ · tautan daftar ✅

**Poster:**

| Feed 4:5 | Story 9:16 |
|---|---|
| <a href="promo_output/evt_uji_004/poster_4x5.jpg"><img src="promo_output/evt_uji_004/poster_4x5.jpg" width="320"></a> | <a href="promo_output/evt_uji_004/poster_9x16.jpg"><img src="promo_output/evt_uji_004/poster_9x16.jpg" width="225"></a> |

**Skor:**

| Penilai | Ketepatan | Kelengkapan | Keterbacaan | Layout & rasio | Catatan |
|---|---|---|---|---|---|
| Naufal Falah Abdurrazaq |  |  |  |  |  |
| Aminadab Yunus |  |  |  |  |  |

## Event 5: Workshop Membuat Sambal Fermentasi

**Data event (acuan ketepatan):**

- Tema: Kuliner & Fermentasi
- Waktu: Sabtu, 23 Januari 2027, 14.30 WIB
- Lokasi: Studio Dapur Komunitas Organik, Jl. Senopati No. 24, Jakarta Selatan
- Kolaborator: Chef Budi Santoso
- Kuota: 20 peserta
- Deskripsi admin: Praktik membuat sambal fermentasi dari cabai dan bahan segar petani.
- Tautan daftar: https://asah-a26-cs286.web.app/events/evt_uji_005

**Model:** caption `gemini-3.5-flash-lite` · 4:5 `gemini-3.1-flash-image` · 9:16 `gemini-3.1-flash-image`

**Caption:**

> Suka sambal dan penasaran dengan proses fermentasinya? 🌶️
>
> Workshop Membuat Sambal Fermentasi bersama Chef Budi Santoso mengajakmu praktik langsung membuat sambal fermentasi dari cabai dan bahan segar petani. 
>
> Di balik setiap racikan bumbu tersimpan cerita tentang kerja keras petani lokal yang merawat hasil bumi.
>
> 🗓️ Sabtu, 23 Januari 2027
> ⏰ 14.30 WIB
> 📍 Studio Dapur Komunitas Organik, Jl. Senopati No. 24, Jakarta Selatan
> 👥 Kuota 20 peserta
>
> 📝 Segera daftar di sini: https://asah-a26-cs286.web.app/events/evt_uji_005
>
> Ingin tahu lebih banyak tentang ragam pangan lokal? Mampir juga ke Javara Store Kemang, Jl. Kemang Utara A No. 3, Jakarta Selatan.
>
> Sampai jumpa!
>
> #WorkshopMembuatSambalFermentasi #SambalFermentasi #Fermentasi #KulinerNusantara #JavaraIndonesia

Cek otomatis caption: judul ✅ · tanggal ✅ · jam ✅ · lokasi ✅ · kolaborator ✅ · tautan daftar ✅

**Poster:**

| Feed 4:5 | Story 9:16 |
|---|---|
| <a href="promo_output/evt_uji_005/poster_4x5.jpg"><img src="promo_output/evt_uji_005/poster_4x5.jpg" width="320"></a> | <a href="promo_output/evt_uji_005/poster_9x16.jpg"><img src="promo_output/evt_uji_005/poster_9x16.jpg" width="225"></a> |

**Skor:**

| Penilai | Ketepatan | Kelengkapan | Keterbacaan | Layout & rasio | Catatan |
|---|---|---|---|---|---|
| Naufal Falah Abdurrazaq |  |  |  |  |  |
| Aminadab Yunus |  |  |  |  |  |

## Event 6: Festival Kolaborasi UMKM Pangan

**Data event (acuan ketepatan):**

- Tema: Festival & Kolaborasi
- Waktu: Sabtu, 30 Januari 2027, 09.00 WIB
- Lokasi: Javara Flagship Store, Jl. Kemang Raya No. 55, Jakarta Selatan
- Kolaborator: Asosiasi UMKM Jakarta Selatan
- Kuota: 200 peserta
- Deskripsi admin: Festival kolaborasi UMKM pangan lokal dengan bazar dan demo masak.
- Tautan daftar: https://asah-a26-cs286.web.app/events/evt_uji_006

**Model:** caption `gemini-3.5-flash-lite` · 4:5 `gemini-3.1-flash-image` · 9:16 `gemini-3.1-flash-image`

**Caption:**

> Mari rayakan ragam rasa Nusantara bersama para produsen lokal! 🌿
>
> Festival Kolaborasi UMKM Pangan hasil kerja sama dengan Asosiasi UMKM Jakarta Selatan menghadirkan bazar dan demo masak yang meriah.
>
> Dukungan pada UMKM pangan lokal adalah langkah nyata merawat keanekaragaman pangan warisan Indonesia.
>
> 🗓️ Sabtu, 30 Januari 2027
> ⏰ 09.00 WIB
> 📍 Javara Flagship Store, Jl. Kemang Raya No. 55, Jakarta Selatan
> 👥 Kuota 200 peserta
>
> 📝 Daftar di sini: https://asah-a26-cs286.web.app/events/evt_uji_006
>
> Sampai jumpa di lokasi!
>
> #FestivalKolaborasiUMPangan #UMKMPangan #PanganLokal #FestivalPangan #JavaraIndonesia

Cek otomatis caption: judul ✅ · tanggal ✅ · jam ✅ · lokasi ✅ · kolaborator ✅ · tautan daftar ✅

**Poster:**

| Feed 4:5 | Story 9:16 |
|---|---|
| <a href="promo_output/evt_uji_006/poster_4x5.jpg"><img src="promo_output/evt_uji_006/poster_4x5.jpg" width="320"></a> | <a href="promo_output/evt_uji_006/poster_9x16.jpg"><img src="promo_output/evt_uji_006/poster_9x16.jpg" width="225"></a> |

**Skor:**

| Penilai | Ketepatan | Kelengkapan | Keterbacaan | Layout & rasio | Catatan |
|---|---|---|---|---|---|
| Naufal Falah Abdurrazaq |  |  |  |  |  |
| Aminadab Yunus |  |  |  |  |  |

## Event 7: Kelas Barista Kopi Nusantara

**Data event (acuan ketepatan):**

- Tema: Kopi
- Waktu: Rabu, 3 Februari 2027, 15.00 WIB
- Lokasi: Artisan Roastery Cafe, Jl. Gandaria Tengah III No. 12, Jakarta Selatan
- Kolaborator: Barista Andi Pratama
- Kuota: 15 peserta
- Deskripsi admin: Belajar teknik seduh kopi tubruk dan pour over dari biji kopi Nusantara.
- Tautan daftar: https://asah-a26-cs286.web.app/events/evt_uji_007

**Model:** caption `gemini-3.5-flash-lite` · 4:5 `gemini-3.1-flash-image` · 9:16 `gemini-3.1-flash-image`

**Caption:**

> Siap menyeduh secangkir kopi dengan cerita dari berbagai penjuru Nusantara? ☕
>
> Kelas Barista Kopi Nusantara bersama Barista Andi Pratama mengajak kamu belajar teknik seduh kopi tubruk dan pour over dari biji kopi Nusantara.
>
> Setiap biji kopi membawa kisah perjalanan panjang dari kebun para petani lokal.
>
> 🗓️ Rabu, 3 Februari 2027
> ⏰ 15.00 WIB
> 📍 Artisan Roastery Cafe, Jl. Gandaria Tengah III No. 12, Jakarta Selatan
> 👥 Kuota 15 peserta
>
> 📝 Pendaftaran bisa dilakukan di: https://asah-a26-cs286.web.app/events/evt_uji_007
>
> Ingin tahu lebih banyak tentang ragam pangan lokal? Mampir juga ke Javara Store Kemang, Jl. Kemang Utara A No. 3, Jakarta Selatan.
>
> Sampai jumpa!
>
> #KelasBaristaKopiNusantara #KopiNusantara #PanganLokal #PetaniLokal #JavaraIndonesia

Cek otomatis caption: judul ✅ · tanggal ✅ · jam ✅ · lokasi ✅ · kolaborator ✅ · tautan daftar ✅

**Poster:**

| Feed 4:5 | Story 9:16 |
|---|---|
| <a href="promo_output/evt_uji_007/poster_4x5.jpg"><img src="promo_output/evt_uji_007/poster_4x5.jpg" width="320"></a> | <a href="promo_output/evt_uji_007/poster_9x16.jpg"><img src="promo_output/evt_uji_007/poster_9x16.jpg" width="225"></a> |

**Skor:**

| Penilai | Ketepatan | Kelengkapan | Keterbacaan | Layout & rasio | Catatan |
|---|---|---|---|---|---|
| Naufal Falah Abdurrazaq |  |  |  |  |  |
| Aminadab Yunus |  |  |  |  |  |

## Event 8: Demo Masak Sayur Organik Musiman

**Data event (acuan ketepatan):**

- Tema: Kuliner Sehat
- Waktu: Sabtu, 6 Februari 2027, 10.30 WIB
- Lokasi: Kebun Kumara Urban Space, Situ Gintung, Tangerang Selatan
- Kolaborator: Chef Ratna Wijaya
- Kuota: 40 peserta
- Deskripsi admin: Demo memasak sayur organik musiman dari kebun mitra Javara.
- Tautan daftar: https://asah-a26-cs286.web.app/events/evt_uji_008

**Model:** caption `gemini-3.5-flash-lite` · 4:5 `gemini-3.1-flash-image` · 9:16 `gemini-3.1-flash-image`

**Caption:**

> Ingin tahu cara mengolah hasil kebun lokal jadi hidangan yang lezat? 🌿
>
> Demo Masak Sayur Organik Musiman bersama Chef Ratna Wijaya mengajakmu melihat langsung demo memasak sayur organik musiman dari kebun mitra Javara.
>
> Setiap bahan sayuran organik membawa cerita tentang petani kecil yang merawat tanah dengan penuh ketekunan.
>
> 🗓️ Sabtu, 6 Februari 2027
> ⏰ 10.30 WIB
> 📍 Kebun Kumara Urban Space, Situ Gintung, Tangerang Selatan
> 👥 Kuota 40 orang
>
> 📝 Daftar segera di sini: https://asah-a26-cs286.web.app/events/evt_uji_008
>
> Ingin lebih dekat dengan ragam produk pangan lokal? Mampir juga ke Javara Store Kemang, Jl. Kemang Utara A No. 3, Jakarta Selatan.
>
> Sampai jumpa!
>
> #DemoMasakSayurOrganik #KulinerSehat #SayurOrganik #PanganLokal #JavaraIndonesia

Cek otomatis caption: judul ✅ · tanggal ✅ · jam ✅ · lokasi ✅ · kolaborator ✅ · tautan daftar ✅

**Poster:**

| Feed 4:5 | Story 9:16 |
|---|---|
| <a href="promo_output/evt_uji_008/poster_4x5.jpg"><img src="promo_output/evt_uji_008/poster_4x5.jpg" width="320"></a> | <a href="promo_output/evt_uji_008/poster_9x16.jpg"><img src="promo_output/evt_uji_008/poster_9x16.jpg" width="225"></a> |

**Skor:**

| Penilai | Ketepatan | Kelengkapan | Keterbacaan | Layout & rasio | Catatan |
|---|---|---|---|---|---|
| Naufal Falah Abdurrazaq |  |  |  |  |  |
| Aminadab Yunus |  |  |  |  |  |

## Event 9: Workshop Mengolah Singkong Jadi Kudapan

**Data event (acuan ketepatan):**

- Tema: Pangan Lokal
- Waktu: Sabtu, 13 Februari 2027, 10.00 WIB
- Lokasi: Javara Flagship Store, Jl. Kemang Raya No. 55, Jakarta Selatan
- Kolaborator: Ibu Lastri Handayani
- Kuota: 25 peserta
- Deskripsi admin: Mengolah singkong menjadi kudapan modern tanpa menghilangkan cita rasa asli.
- Tautan daftar: https://asah-a26-cs286.web.app/events/evt_uji_009

**Model:** caption `gemini-3.5-flash-lite` · 4:5 `gemini-3.1-flash-image` · 9:16 `gemini-3.1-flash-image`

**Caption:**

> Pernahkah kamu membayangkan singkong diolah menjadi kudapan modern yang lezat? 🍠
>
> Dalam Workshop Mengolah Singkong Jadi Kudapan bersama Ibu Lastri Handayani, peserta akan belajar mengolah singkong menjadi kudapan modern tanpa menghilangkan cita rasa asli.
>
> Pangan lokal seperti singkong menyimpan potensi besar yang terus dirawat oleh para petani di berbagai daerah Nusantara.
>
> 🗓️ Sabtu, 13 Februari 2027
> ⏰ 10.00 WIB
> 📍 Javara Flagship Store, Jl. Kemang Raya No. 55, Jakarta Selatan
> 👥 Kuota 25 peserta
>
> 📝 Pendaftaran dapat diakses di sini: https://asah-a26-cs286.web.app/events/evt_uji_009
>
> Sampai jumpa di Kemang!
>
> #WorkshopSingkong #PanganLokal #KudapanNusantara #JavaraCulture #JavaraIndonesia

Cek otomatis caption: judul ✅ · tanggal ✅ · jam ✅ · lokasi ✅ · kolaborator ✅ · tautan daftar ✅

**Poster:**

| Feed 4:5 | Story 9:16 |
|---|---|
| <a href="promo_output/evt_uji_009/poster_4x5.jpg"><img src="promo_output/evt_uji_009/poster_4x5.jpg" width="320"></a> | <a href="promo_output/evt_uji_009/poster_9x16.jpg"><img src="promo_output/evt_uji_009/poster_9x16.jpg" width="225"></a> |

**Skor:**

| Penilai | Ketepatan | Kelengkapan | Keterbacaan | Layout & rasio | Catatan |
|---|---|---|---|---|---|
| Naufal Falah Abdurrazaq |  |  |  |  |  |
| Aminadab Yunus |  |  |  |  |  |

## Event 10: Bazar Produk Petani & Komunitas

**Data event (acuan ketepatan):**

- Tema: Pasar & Komunitas
- Waktu: Sabtu, 20 Februari 2027, 09.00 WIB
- Lokasi: Javara Flagship Store, Jl. Kemang Raya No. 55, Jakarta Selatan
- Kolaborator: Komunitas Pangan Lokal Kemang
- Kuota: 150 peserta
- Deskripsi admin: Bazar produk petani dan komunitas pangan lokal di area toko.
- Tautan daftar: https://asah-a26-cs286.web.app/events/evt_uji_010

**Model:** caption `gemini-3.5-flash-lite` · 4:5 `gemini-3.1-flash-image` · 9:16 `default-background` (fallback)

**Caption:**

> Mendukung petani kecil dan masyarakat adat kini bisa dimulai dari langkah sederhana di sekitar kita. 🌿
>
> Bazar Produk Petani & Komunitas menghadirkan Komunitas Pangan Lokal Kemang untuk merayakan kekayaan pangan lokal bersama. Temukan berbagai produk langsung dari produsen dalam acara bazar produk petani dan komunitas pangan lokal di area toko.
>
> Setiap produk yang hadir membawa cerita tentang daerah asal dan tangan-tangan terampil yang merawat keanekaragaman pangan Nusantara.
>
> 🗓️ Sabtu, 20 Februari 2027
> ⏰ 09.00 WIB
> 📍 Javara Flagship Store, Jl. Kemang Raya No. 55, Jakarta Selatan
> 👥 Kuota 150 orang
>
> 📝 Daftar di sini: https://asah-a26-cs286.web.app/events/evt_uji_010
>
> Sampai jumpa di Javara!
>
> #BazarProdukPetaniKomunitas #PasarKomunitas #PanganLokal #PetaniLokal #JavaraIndonesia

Cek otomatis caption: judul ✅ · tanggal ✅ · jam ✅ · lokasi ✅ · kolaborator ✅ · tautan daftar ✅

**Poster:**

| Feed 4:5 | Story 9:16 |
|---|---|
| <a href="promo_output/evt_uji_010/poster_4x5.jpg"><img src="promo_output/evt_uji_010/poster_4x5.jpg" width="320"></a> | <a href="promo_output/evt_uji_010/poster_9x16.jpg"><img src="promo_output/evt_uji_010/poster_9x16.jpg" width="225"></a> |

**Skor:**

| Penilai | Ketepatan | Kelengkapan | Keterbacaan | Layout & rasio | Catatan |
|---|---|---|---|---|---|
| Naufal Falah Abdurrazaq |  |  |  |  |  |
| Aminadab Yunus |  |  |  |  |  |
