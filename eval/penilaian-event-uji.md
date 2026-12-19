# Penilaian Draft Promosi: 10 Event Uji

Lembar evaluasi kualitas draft promosi (rencana pengujian "Evaluasi kualitas draft"). Caption dan poster di bawah adalah **hasil asli generator** (Gemini + penempelan teks Pillow), bukan template: dibuat 19-12-2026 11.07 WIB oleh `uv run python -m eval.promo_sheet generate`, lewat `/generate-caption` dan `/generate-image` di `https://javara-events-ai-ks6ykc5vqa-et.a.run.app` (revisi `javara-events-ai-00010-p7s`). Data 10 event bersifat sintetis ([`promo_events.json`](promo_events.json)) dan dipilih agar mencakup kelima kode tema kontrak data (`shop`, `eat`, `learn`, `artisan_collab`, `workshop_tasting`) ditambah tema teks bebas, keempat layout poster, serta lokasi Javara Store Kemang maupun lokasi mitra.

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
Skor terisi: 20 dari 20 baris (10 event × 2 penilai).

| Kriteria | Rata-rata | Ambang | Hasil |
|---|---|---|---|
| Ketepatan | 4.95 | ≥ 4.0 | Lulus |
| Kelengkapan | 5.00 | ≥ 4.0 | Lulus |
| Keterbacaan | 4.45 | ≥ 4.0 | Lulus |
| Layout & rasio | 4.45 | ≥ 4.0 | Lulus |
| Ketepatan terendah | 4 | ≥ 4 | Lulus |

| Penilai | Ketepatan | Kelengkapan | Keterbacaan | Layout & rasio |
|---|---|---|---|---|
| Naufal Falah Abdurrazaq | 5.00 | 5.00 | 4.50 | 4.90 |
| Aminadab Yunus | 4.90 | 5.00 | 4.40 | 4.00 |

Selisih skor antarpenilai lebih dari 1 poin: 1 kasus: Event 10: Kolaborasi Penenun Ikat & Perajin Bambu Flores (Layout & rasio)

**Kesimpulan: LULUS ambang.**
<!-- REKAP:END -->

## Event 1: Workshop Fermentasi Pangan Nusantara

**Data event (acuan ketepatan):**

- Tema: Kuliner & Fermentasi
- Waktu: Minggu, 27 Desember 2026, 10.00 WIB
- Lokasi: Javara Store Kemang, Jakarta Selatan
- Kolaborator: Chef Budi & Komunitas Pangan Lokal
- Kuota: 30 peserta
- Deskripsi admin: Belajar membuat tempe, tape, dan kombucha dari bahan lokal Indonesia. Peserta membawa pulang starter fermentasi.
- Tautan daftar: https://asah-a26-cs286.web.app/events/evt_uji_001
- Layout poster: `V1_EDITORIAL_DARK`

**Model:** caption `gemini-3.5-flash-lite` · 4:5 `gemini-3.1-flash-image` · 9:16 `gemini-3.1-flash-image`

**Caption:**

> Sudahkah kamu mencoba menjelajahi kekayaan rasa dari proses fermentasi tradisional Nusantara? 🌿
>
> Dalam Workshop Fermentasi Pangan Nusantara bersama Chef Budi & Komunitas Pangan Lokal, peserta akan belajar membuat tempe, tape, dan kombucha dari bahan lokal Indonesia, serta membawa pulang starter fermentasi.
>
> Seni mengolah pangan lokal ini adalah warisan pengetahuan leluhur yang patut kita lestarikan.
>
> 🗓️ Minggu, 27 Desember 2026
> ⏰ 10.00 WIB
> 📍 Javara Store Kemang, Jakarta Selatan
> 👥 Kuota 30 orang
>
> 📝 Daftar di sini: https://asah-a26-cs286.web.app/events/evt_uji_001
>
> Sampai jumpa di Javara Culture!
>
> #WorkshopFermentasiPanganNusantara #KulinerDanFermentasi #PanganLokal #JavaraCulture #JavaraIndonesia

Cek otomatis caption: judul ✅ · tanggal ✅ · jam ✅ · lokasi ✅ · kolaborator ✅ · tautan daftar ✅

**Poster:**

| Feed 4:5 | Story 9:16 |
|---|---|
| <a href="promo_output/evt_uji_001/poster_4x5.jpg"><img src="promo_output/evt_uji_001/poster_4x5.jpg" width="320"></a> | <a href="promo_output/evt_uji_001/poster_9x16.jpg"><img src="promo_output/evt_uji_001/poster_9x16.jpg" width="225"></a> |

**Skor:**

| Penilai | Ketepatan | Kelengkapan | Keterbacaan | Layout & rasio | Catatan |
|---|---|---|---|---|---|
| Naufal Falah Abdurrazaq | 5 | 5 | 4 | 5 | Teks cukup terbaca, ilustrasi bisa ditingkatkan agar lebih khas dengan kegiatannya |
| Aminadab Yunus | 5 | 5 | 5 | 5 | Caption dan kedua poster tepat serta lengkap; teks kontras dan terbaca jelas di kedua rasio. |

## Event 2: Pasar Petani Organik Akhir Pekan

**Data event (acuan ketepatan):**

- Tema: Komunitas Petani
- Waktu: Sabtu, 9 Januari 2027, 08.00 WIB
- Lokasi: Javara Store Kemang, Jakarta Selatan
- Kolaborator: Jaringan Petani Organik Jawa Barat
- Kuota: 150 peserta
- Deskripsi admin: Belanja langsung dari petani organik mitra Javara: beras heirloom, rempah, madu hutan, dan sayur segar. Ada sesi cicip dan cerita asal-usul bahan.
- Tautan daftar: https://asah-a26-cs286.web.app/events/evt_uji_002
- Layout poster: `V3_BOTANICAL_LIGHT`

**Model:** caption `gemini-3.5-flash-lite` · 4:5 `gemini-3.1-flash-image` · 9:16 `gemini-3.1-flash-image`

**Caption:**

> Sudahkah kamu tahu dari mana bahan makananmu berasal? 🌿
>
> Pasar Petani Organik Akhir Pekan menghadirkan Jaringan Petani Organik Jawa Barat di Javara Store Kemang. Belanja langsung dari petani organik mitra Javara mulai dari beras heirloom, rempah, madu hutan, hingga sayur segar, serta ikuti sesi cicip dan cerita asal-usul bahan.
>
> Setiap bahan pangan membawa cerita tentang dedikasi petani lokal yang merawat tanah Nusantara.
>
> 🗓️ Sabtu, 9 Januari 2027
> ⏰ 08.00 WIB
> 📍 Javara Store Kemang, Jakarta Selatan
> 👥 Kuota 150 peserta
>
> 📝 Pendaftaran dan info lengkap di sini: https://asah-a26-cs286.web.app/events/evt_uji_002
>
> Mari merapat dan dukung petani lokal akhir pekan ini!
>
> #PasarPetaniOrganik #PetaniLokal #OrganikIndonesia #PanganLokal #JavaraIndonesia

Cek otomatis caption: judul ✅ · tanggal ✅ · jam ✅ · lokasi ✅ · kolaborator ✅ · tautan daftar ✅

**Poster:**

| Feed 4:5 | Story 9:16 |
|---|---|
| <a href="promo_output/evt_uji_002/poster_4x5.jpg"><img src="promo_output/evt_uji_002/poster_4x5.jpg" width="320"></a> | <a href="promo_output/evt_uji_002/poster_9x16.jpg"><img src="promo_output/evt_uji_002/poster_9x16.jpg" width="225"></a> |

**Skor:**

| Penilai | Ketepatan | Kelengkapan | Keterbacaan | Layout & rasio | Catatan |
|---|---|---|---|---|---|
| Naufal Falah Abdurrazaq | 5 | 5 | 4 | 5 | Ada sedikit bagian teks yang overlapping dengan ilustrasi |
| Aminadab Yunus | 5 | 5 | 5 | 5 | Data tepat dan lengkap; background botanikal sesuai tema dan teks mudah dibaca di kedua rasio. |

## Event 3: Festival Kolaborasi Rasa Nusantara

**Data event (acuan ketepatan):**

- Tema: Festival Kuliner
- Waktu: Sabtu, 23 Januari 2027, 15.00 WIB
- Lokasi: M Bloc Space, Jakarta Selatan
- Kolaborator: Kolektif Chef Muda Jakarta
- Kuota: 200 peserta
- Deskripsi admin: Kolaborasi chef muda dan produsen pangan lokal menyajikan menu dari rempah dan biji-bijian Nusantara. Termasuk demo masak dan talkshow pangan berkelanjutan.
- Tautan daftar: https://asah-a26-cs286.web.app/events/evt_uji_003
- Layout poster: `V4_SPLIT_PANEL`

**Model:** caption `gemini-3.5-flash-lite` · 4:5 `gemini-3.1-flash-image` · 9:16 `gemini-3.1-flash-image`

**Caption:**

> Sudah siap merayakan kekayaan rasa dari berbagai penjuru Nusantara sore ini? 🌿
>
> Festival Kolaborasi Rasa Nusantara menghadirkan kolaborasi antara Kolektif Chef Muda Jakarta dan produsen pangan lokal untuk menyajikan menu dari rempah dan biji-bijian Nusantara. Selama acara, kamu bisa mengikuti demo masak dan talkshow pangan berkelanjutan.
>
> Setiap bahan yang diolah membawa kisah dari tangan para petani lokal yang merawat keragaman pangan negeri.
>
> 🗓️ Sabtu, 23 Januari 2027
> ⏰ 15.00 WIB
> 📍 M Bloc Space, Jakarta Selatan
> 👥 Kuota 200 peserta
>
> 📝 Amankan kursimu di sini: https://asah-a26-cs286.web.app/events/evt_uji_003
>
> Ingin tahu lebih banyak tentang ragam pangan lokal? Mampir juga ke Javara Store Kemang, Jl. Kemang Utara A No. 3, Jakarta Selatan.
>
> #FestivalKolaborasiRasaNusantara #RasaNusantara #FestivalKuliner #PanganLokal #JavaraIndonesia

Cek otomatis caption: judul ✅ · tanggal ✅ · jam ✅ · lokasi ✅ · kolaborator ✅ · tautan daftar ✅

**Poster:**

| Feed 4:5 | Story 9:16 |
|---|---|
| <a href="promo_output/evt_uji_003/poster_4x5.jpg"><img src="promo_output/evt_uji_003/poster_4x5.jpg" width="320"></a> | <a href="promo_output/evt_uji_003/poster_9x16.jpg"><img src="promo_output/evt_uji_003/poster_9x16.jpg" width="225"></a> |

**Skor:**

| Penilai | Ketepatan | Kelengkapan | Keterbacaan | Layout & rasio | Catatan |
|---|---|---|---|---|---|
| Naufal Falah Abdurrazaq | 5 | 5 | 5 | 5 | Caption sudah merepresentasikan sepenuhnya kegiatan yang disusun oleh admin pada deskripsi event |
| Aminadab Yunus | 4 | 5 | 5 | 4 | Data inti tepat dan lengkap, tetapi caption menyebut "sore ini" untuk event mendatang; story menyisakan ruang kosong besar di bawah. |

## Event 4: Mengenal Varietas Beras Warisan Nusantara

**Data event (acuan ketepatan):**

- Tema: learn
- Waktu: Sabtu, 16 Januari 2027, 10.00 WIB
- Lokasi: Javara Store Kemang, Jakarta Selatan
- Kolaborator: Asosiasi Petani Organik Jawa Barat
- Kuota: 40 peserta
- Deskripsi admin: Kelas singkat mengenal beras merah, beras hitam, dan beras heirloom dari berbagai daerah: asal-usul, cara tanam, dan cara memasaknya agar teksturnya pas.
- Tautan daftar: https://asah-a26-cs286.web.app/events/evt_uji_004
- Layout poster: `V1_EDITORIAL_DARK`

**Model:** caption `gemini-3.5-flash-lite` · 4:5 `gemini-3.1-flash-image` · 9:16 `gemini-3.1-flash-image`

**Caption:**

> Sudahkah kamu tahu ragam beras lokal yang ada di Nusantara? 🌾
>
> Mengenal Varietas Beras Warisan Nusantara bersama Asosiasi Petani Organik Jawa Barat mengajakmu mengikuti kelas singkat mengenal beras merah, beras hitam, dan beras heirloom dari berbagai daerah. Kamu akan belajar tentang asal-usul, cara tanam, hingga cara memasaknya agar teksturnya pas.
>
> Setiap butir beras heirloom membawa cerita tentang tradisi dan tangan-tangan petani lokal yang merawatnya.
>
> 🗓️ Sabtu, 16 Januari 2027
> ⏰ 10.00 WIB
> 📍 Javara Store Kemang, Jakarta Selatan
> 👥 Kuota 40 peserta
>
> 📝 Segera daftar di link berikut sebelum penuh: https://asah-a26-cs286.web.app/events/evt_uji_004
>
> Sampai jumpa di kelas!
>
> #MengenalBerasWarisan #BerasHeirloom #PetaniLokal #PanganWarisan #JavaraIndonesia

Cek otomatis caption: judul ✅ · tanggal ✅ · jam ✅ · lokasi ✅ · kolaborator ✅ · tautan daftar ✅

**Poster:**

| Feed 4:5 | Story 9:16 |
|---|---|
| <a href="promo_output/evt_uji_004/poster_4x5.jpg"><img src="promo_output/evt_uji_004/poster_4x5.jpg" width="320"></a> | <a href="promo_output/evt_uji_004/poster_9x16.jpg"><img src="promo_output/evt_uji_004/poster_9x16.jpg" width="225"></a> |

**Skor:**

| Penilai | Ketepatan | Kelengkapan | Keterbacaan | Layout & rasio | Catatan |
|---|---|---|---|---|---|
| Naufal Falah Abdurrazaq | 5 | 5 | 5 | 5 | Background pada posisi teks diletakkan sudah cukup gelap sehingga cukup kontras untuk dibaca |
| Aminadab Yunus | 5 | 5 | 4 | 4 | Data tepat dan lengkap; footer story kecil di atas nampan anyaman dan area bawah gelap cukup luas. |

## Event 5: Cerita Hutan Sagu Papua

**Data event (acuan ketepatan):**

- Tema: learn
- Waktu: Sabtu, 30 Januari 2027, 14.00 WIB
- Lokasi: Rumah Budaya Nusantara, Jakarta Pusat
- Kolaborator: Yayasan Pangan Lestari Papua
- Kuota: 60 peserta
- Deskripsi admin: Sesi berbagi tentang hutan sagu di Papua, peran masyarakat adat dalam menjaganya, dan olahan sagu sebagai pangan pokok. Ditutup dengan cicip papeda.
- Tautan daftar: https://asah-a26-cs286.web.app/events/evt_uji_005
- Layout poster: `V2_ATMOSPHERIC_CENTER`

**Model:** caption `gemini-3.5-flash-lite` · 4:5 `gemini-3.1-flash-image` · 9:16 `gemini-3.1-flash-image`

**Caption:**

> Seberapa jauh kamu mengenal sagu sebagai pangan pokok Nusantara? 🌿
>
> Cerita Hutan Sagu Papua bersama Yayasan Pangan Lestari Papua mengajak kamu mengikuti sesi berbagi tentang hutan sagu di Papua, peran masyarakat adat dalam menjaganya, dan olahan sagu sebagai pangan pokok. Sesi ini ditutup dengan cicip papeda.
>
> Menjaga pangan lokal berarti menghargai pengetahuan masyarakat adat yang telah merawat bumi turun-temurun.
>
> 🗓️ Sabtu, 30 Januari 2027
> ⏰ 14.00 WIB
> 📍 Rumah Budaya Nusantara, Jakarta Pusat
> 👥 Kuota 60 peserta
>
> 📝 Daftar di sini: https://asah-a26-cs286.web.app/events/evt_uji_005
>
> Ingin tahu lebih banyak tentang ragam pangan Nusantara? Mampir juga ke Javara Store Kemang, Jl. Kemang Utara A No. 3, Jakarta Selatan.
>
> #CeritaHutanSaguPapua #SaguPapua #PanganLokal #IndigenousKnowledge #JavaraIndonesia

Cek otomatis caption: judul ✅ · tanggal ✅ · jam ✅ · lokasi ✅ · kolaborator ✅ · tautan daftar ✅

**Poster:**

| Feed 4:5 | Story 9:16 |
|---|---|
| <a href="promo_output/evt_uji_005/poster_4x5.jpg"><img src="promo_output/evt_uji_005/poster_4x5.jpg" width="320"></a> | <a href="promo_output/evt_uji_005/poster_9x16.jpg"><img src="promo_output/evt_uji_005/poster_9x16.jpg" width="225"></a> |

**Skor:**

| Penilai | Ketepatan | Kelengkapan | Keterbacaan | Layout & rasio | Catatan |
|---|---|---|---|---|---|
| Naufal Falah Abdurrazaq | 5 | 5 | 4 | 5 | Teks Javara sedikit kurang terbaca, dan teks "kelas & belajar" kurang kontras dengan background |
| Aminadab Yunus | 5 | 5 | 4 | 5 | Data tepat dan lengkap, layout rapi; footer poster berada di atas latar ramai sehingga perlu perhatian ekstra. |

## Event 6: Kelas Meracik Sambal Rempah Nusantara

**Data event (acuan ketepatan):**

- Tema: workshop_tasting
- Waktu: Sabtu, 6 Februari 2027, 11.00 WIB
- Lokasi: Javara Store Kemang, Jakarta Selatan
- Kolaborator: -
- Kuota: 25 peserta
- Deskripsi admin: Praktik membuat tiga sambal khas daerah dengan cabai, garam laut, dan rempah pilihan, lalu mencicipinya bersama nasi hangat.
- Tautan daftar: https://asah-a26-cs286.web.app/events/evt_uji_006
- Layout poster: `V1_EDITORIAL_DARK`

**Model:** caption `gemini-3.5-flash-lite` · 4:5 `gemini-3.1-flash-image` · 9:16 `gemini-3.1-flash-image`

**Caption:**

> Siapa di sini yang selalu kurang kalau makan tanpa sambal? 🌶️
>
> Kelas Meracik Sambal Rempah Nusantara mengajakmu praktik membuat tiga sambal khas daerah dengan cabai, garam laut, dan rempah pilihan, lalu mencicipinya bersama nasi hangat.
>
> Setiap ulekan menyimpan cerita kekayaan rempah dari berbagai penjuru Nusantara.
>
> 🗓️ Sabtu, 6 Februari 2027
> ⏰ 11.00 WIB
> 📍 Javara Store Kemang, Jakarta Selatan
> 👥 Kuota 25 peserta
>
> 📝 Segera daftar di sini: https://asah-a26-cs286.web.app/events/evt_uji_006
>
> Sampai jumpa di Kemang!
>
> #KelasMeracikSambal #SambalNusantara #PanganLokal #JavaraCulture #JavaraIndonesia

Cek otomatis caption: judul ✅ · tanggal ✅ · jam ✅ · lokasi ✅ · tautan daftar ✅

**Poster:**

| Feed 4:5 | Story 9:16 |
|---|---|
| <a href="promo_output/evt_uji_006/poster_4x5.jpg"><img src="promo_output/evt_uji_006/poster_4x5.jpg" width="320"></a> | <a href="promo_output/evt_uji_006/poster_9x16.jpg"><img src="promo_output/evt_uji_006/poster_9x16.jpg" width="225"></a> |

**Skor:**

| Penilai | Ketepatan | Kelengkapan | Keterbacaan | Layout & rasio | Catatan |
|---|---|---|---|---|---|
| Naufal Falah Abdurrazaq | 5 | 5 | 5 | 5 |  |
| Aminadab Yunus | 5 | 5 | 4 | 4 | Data tepat dan lengkap; lokasi pada story membungkus dua baris dan area bawah gelap kosong cukup luas. |

## Event 7: Tasting Session: Cokelat Artisan Papua & Flores

**Data event (acuan ketepatan):**

- Tema: eat
- Waktu: Sabtu, 13 Februari 2027, 16.00 WIB
- Lokasi: Javara Store Kemang, Jakarta Selatan
- Kolaborator: Komunitas Slow Food Indonesia
- Kuota: 50 peserta
- Deskripsi admin: Mencicipi cokelat single origin dari Papua dan Flores, mengenali perbedaan rasa dari tiap daerah, dan memadukannya dengan kopi lokal.
- Tautan daftar: https://asah-a26-cs286.web.app/events/evt_uji_007
- Layout poster: `V1_EDITORIAL_DARK`

**Model:** caption `gemini-3.5-flash-lite` · 4:5 `gemini-3.1-flash-image` · 9:16 `gemini-3.1-flash-image`

**Caption:**

> Pernahkah kamu merasakan perbedaan rasa cokelat dari tanah yang berbeda? 🍫
>
> Dalam Tasting Session: Cokelat Artisan Papua & Flores bersama Komunitas Slow Food Indonesia, kita akan mencicipi cokelat single origin dari Papua dan Flores. Kamu bisa mengenali perbedaan rasa dari tiap daerah sekaligus memadukannya dengan kopi lokal.
>
> Setiap biji kakao menyimpan cerita tentang petani yang merawatnya dengan penuh ketulusan.
>
> 🗓️ Sabtu, 13 Februari 2027
> ⏰ 16.00 WIB
> 📍 Javara Store Kemang, Jakarta Selatan
> 👥 Kuota 50 peserta
>
> 📝 Daftar di sini: https://asah-a26-cs286.web.app/events/evt_uji_007
>
> Sampai jumpa di Javara Store Kemang!
>
> #TastingSession #CokelatArtisan #CokelatPapuaFlores #KulinerNusantara #JavaraIndonesia

Cek otomatis caption: judul ✅ · tanggal ✅ · jam ✅ · lokasi ✅ · kolaborator ✅ · tautan daftar ✅

**Poster:**

| Feed 4:5 | Story 9:16 |
|---|---|
| <a href="promo_output/evt_uji_007/poster_4x5.jpg"><img src="promo_output/evt_uji_007/poster_4x5.jpg" width="320"></a> | <a href="promo_output/evt_uji_007/poster_9x16.jpg"><img src="promo_output/evt_uji_007/poster_9x16.jpg" width="225"></a> |

**Skor:**

| Penilai | Ketepatan | Kelengkapan | Keterbacaan | Layout & rasio | Catatan |
|---|---|---|---|---|---|
| Naufal Falah Abdurrazaq | 5 | 5 | 5 | 5 |  |
| Aminadab Yunus | 5 | 5 | 4 | 4 | Data tepat dan lengkap; nama kolaborator pada story kecil di atas latar cokelat dan daun, area bawah kosong. |

## Event 8: Jamuan Long Table Rasa Flores

**Data event (acuan ketepatan):**

- Tema: eat
- Waktu: Sabtu, 20 Februari 2027, 18.00 WIB
- Lokasi: Taman Langsat, Jakarta Selatan
- Kolaborator: Chef Rina & Dapur Flores
- Kuota: 40 peserta
- Deskripsi admin: Makan malam bersama di satu meja panjang dengan menu dari bahan pangan Flores: jagung titi, sorgum, ikan bakar, dan kopi Bajawa.
- Tautan daftar: https://asah-a26-cs286.web.app/events/evt_uji_008
- Layout poster: `V2_ATMOSPHERIC_CENTER`

**Model:** caption `gemini-3.5-flash-lite` · 4:5 `gemini-3.1-flash-image` · 9:16 `gemini-3.1-flash-image`

**Caption:**

> Makan malam bersama dalam kehangatan satu meja panjang yang merayakan kekayaan rasa Flores. 🌿
>
> Jamuan Long Table Rasa Flores bersama Chef Rina & Dapur Flores menghadirkan makan malam istimewa dengan menu dari bahan pangan Flores: jagung titi, sorgum, ikan bakar, dan kopi Bajawa.
>
> Setiap sajian membawa cerita tentang tanah, tradisi, dan petani lokal yang merawat pangan warisan Nusantara.
>
> 🗓️ Sabtu, 20 Februari 2027
> ⏰ 18.00 WIB
> 📍 Taman Langsat, Jakarta Selatan
> 👥 Kuota 40 peserta
>
> 📝 Daftar di sini: https://asah-a26-cs286.web.app/events/evt_uji_008
>
> Ingin tahu lebih banyak tentang pangan lokal? Mampir juga ke Javara Store Kemang, Jl. Kemang Utara A No. 3, Jakarta Selatan.
>
> Sampai jumpa di meja makan!
>
> #JamuanLongTableRasaFlores #KulinerFlores #PanganWarisan #JavaraIndonesia

Cek otomatis caption: judul ✅ · tanggal ✅ · jam ✅ · lokasi ✅ · kolaborator ✅ · tautan daftar ✅

**Poster:**

| Feed 4:5 | Story 9:16 |
|---|---|
| <a href="promo_output/evt_uji_008/poster_4x5.jpg"><img src="promo_output/evt_uji_008/poster_4x5.jpg" width="320"></a> | <a href="promo_output/evt_uji_008/poster_9x16.jpg"><img src="promo_output/evt_uji_008/poster_9x16.jpg" width="225"></a> |

**Skor:**

| Penilai | Ketepatan | Kelengkapan | Keterbacaan | Layout & rasio | Catatan |
|---|---|---|---|---|---|
| Naufal Falah Abdurrazaq | 5 | 5 | 4 | 4 | Ilustrasi kurang cocok dengan layout yang digunakan, Sebagian besar ilustrasi tertutup teks dan overlay |
| Aminadab Yunus | 5 | 5 | 4 | 3 | Data tepat dan lengkap; background feed hutan tanpa jamuan, dan judul story menimpa bangku kayu. |

## Event 9: Bazar Produk Pangan Lokal Akhir Tahun

**Data event (acuan ketepatan):**

- Tema: shop
- Waktu: Senin, 28 Desember 2026, 09.00 WIB
- Lokasi: Javara Store Kemang, Jakarta Selatan
- Kolaborator: UMKM Mitra Javara
- Kuota: 200 peserta
- Deskripsi admin: Belanja produk pangan lokal pilihan Javara dengan harga spesial: madu hutan, gula kelapa, garam laut, rempah, dan hampers akhir tahun.
- Tautan daftar: https://asah-a26-cs286.web.app/events/evt_uji_009
- Layout poster: `V3_BOTANICAL_LIGHT`

**Model:** caption `gemini-3.5-flash-lite` · 4:5 `gemini-3.1-flash-image` · 9:16 `gemini-3.1-flash-image`

**Caption:**

> Sudah siap menyambut akhir tahun dengan produk pangan terbaik dari petani lokal? 🌿
>
> Bazar Produk Pangan Lokal Akhir Tahun bersama UMKM Mitra Javara mengajakmu belanja produk pangan lokal pilihan Javara. Ada madu hutan, gula kelapa, garam laut, rempah, dan hampers akhir tahun untuk melengkapi momen spesialmu.
>
> Dibalik setiap produk yang kamu bawa pulang, ada kisah dedikasi para produsen lokal yang merawat keanekaragaman pangan Nusantara.
>
> 🗓️ Senin, 28 Desember 2026
> ⏰ 09.00 WIB
> 📍 Javara Store Kemang, Jakarta Selatan
> 👥 Kuota 200 peserta
>
> 📝 Daftar segera melalui link ini: https://asah-a26-cs286.web.app/events/evt_uji_009
>
> Sampai jumpa di Javara Culture!
>
> #BazarPanganLokal #ProdukLokal #UMKMMitraJavara #PanganLokal #JavaraIndonesia

Cek otomatis caption: judul ✅ · tanggal ✅ · jam ✅ · lokasi ✅ · kolaborator ✅ · tautan daftar ✅

**Poster:**

| Feed 4:5 | Story 9:16 |
|---|---|
| <a href="promo_output/evt_uji_009/poster_4x5.jpg"><img src="promo_output/evt_uji_009/poster_4x5.jpg" width="320"></a> | <a href="promo_output/evt_uji_009/poster_9x16.jpg"><img src="promo_output/evt_uji_009/poster_9x16.jpg" width="225"></a> |

**Skor:**

| Penilai | Ketepatan | Kelengkapan | Keterbacaan | Layout & rasio | Catatan |
|---|---|---|---|---|---|
| Naufal Falah Abdurrazaq | 5 | 5 | 4 | 5 | Sama dengan event 2, ada sedikit overlapping di bagian jadwal dengan ilustrasi |
| Aminadab Yunus | 5 | 5 | 4 | 4 | Data tepat dan lengkap; ada typo "Dibalik" di caption dan ruang kosong story cukup besar. |

## Event 10: Kolaborasi Penenun Ikat & Perajin Bambu Flores

**Data event (acuan ketepatan):**

- Tema: artisan_collab
- Waktu: Sabtu, 6 Maret 2027, 13.00 WIB
- Lokasi: Dia.Lo.Gue Artspace, Kemang
- Kolaborator: Kolektif Penenun Sikka & Perajin Bambu Ngada
- Kuota: 80 peserta
- Deskripsi admin: Pameran dan demo karya penenun ikat dan perajin bambu dari Flores, lengkap dengan cerita di balik motif dan teknik pembuatannya. Karya tersedia untuk dibeli.
- Tautan daftar: https://asah-a26-cs286.web.app/events/evt_uji_010
- Layout poster: `V4_SPLIT_PANEL`

**Model:** caption `gemini-3.5-flash-lite` · 4:5 `gemini-3.1-flash-image` · 9:16 `gemini-3.1-flash-image`

**Caption:**

> Sudahkah kamu melihat langsung keindahan tenun ikat dan kerajinan bambu dari Flores? 🌿
>
> Kolaborasi Penenun Ikat & Perajin Bambu Flores bersama Kolektif Penenun Sikka & Perajin Bambu Ngada menghadirkan pameran dan demo karya dari Flores. Temukan cerita di balik motif dan teknik pembuatannya, serta berbagai karya yang tersedia untuk dibeli.
>
> Setiap karya membawa cerita tentang budaya dan keterampilan masyarakat lokal yang diwariskan turun-temurun.
>
> 🗓️ Sabtu, 6 Maret 2027
> ⏰ 13.00 WIB
> 📍 Dia.Lo.Gue Artspace, Kemang
> 👥 Kuota 80 orang
>
> 📝 Daftar segera di sini: https://asah-a26-cs286.web.app/events/evt_uji_010
>
> Ingin mengenal lebih banyak karya dan pangan artisan lokal? Mampir juga ke Javara Store Kemang, Jl. Kemang Utara A No. 3, Jakarta Selatan.
>
> Sampai jumpa di sana!
>
> #KolektifPenenunSikka #PerajinBambuNgada #KerajinanFlores #PanganLokal #JavaraIndonesia

Cek otomatis caption: judul ✅ · tanggal ✅ · jam ✅ · lokasi ✅ · kolaborator ✅ · tautan daftar ✅

**Poster:**

| Feed 4:5 | Story 9:16 |
|---|---|
| <a href="promo_output/evt_uji_010/poster_4x5.jpg"><img src="promo_output/evt_uji_010/poster_4x5.jpg" width="320"></a> | <a href="promo_output/evt_uji_010/poster_9x16.jpg"><img src="promo_output/evt_uji_010/poster_9x16.jpg" width="225"></a> |

**Skor:**

| Penilai | Ketepatan | Kelengkapan | Keterbacaan | Layout & rasio | Catatan |
|---|---|---|---|---|---|
| Naufal Falah Abdurrazaq | 5 | 5 | 5 | 5 | Ilustrasi kurang menggambarkan kegiatan |
| Aminadab Yunus | 5 | 5 | 5 | 2 | Teks tepat, lengkap, dan terbaca, tetapi background memasak/rempah tidak sesuai tema tenun ikat dan anyaman bambu. |
