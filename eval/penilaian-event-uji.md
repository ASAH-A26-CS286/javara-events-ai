# Penilaian 10 Event Uji

Lembar penilaian generator konten promosi untuk 10 event uji Javara. Kesepuluh event mencakup kelima kode tema kontrak data (`shop`, `eat`, `learn`, `artisan_collab`, `workshop_tasting`) ditambah tiga tema teks bebas, keempat arketipe layout poster, dan lokasi Javara Store Kemang maupun lokasi mitra.

Caption dan background poster dihasilkan oleh service lewat Gemini (jalur utama, tanpa fallback); teks event di poster ditempel oleh service dengan Pillow. Berkas lengkapnya (caption, poster 4:5 dan 9:16, `result.json`) ada di `generate-content/run-20261218-194937/`. Prompt gambar 4:5 dicantumkan sebagai referensi. Dua penilai mengisi skor 1-5 untuk tiap kriteria: relevansi, bahasa, daya tarik, kesesuaian brand.

Skala: 1 sangat kurang, 2 kurang, 3 cukup, 4 baik, 5 sangat baik.

## Event 1: Workshop Fermentasi Pangan Nusantara

- Tema: Kuliner & Fermentasi
- Deskripsi: Belajar membuat tempe, tape, dan kombucha dari bahan lokal Indonesia. Peserta membawa pulang starter fermentasi.
- Kolaborator: Chef Budi & Komunitas Pangan Lokal
- Kuota: 30 peserta
- Jadwal: Minggu, 27 Desember 2026, 10.00 WIB
- Lokasi: Javara Store Kemang, Jakarta Selatan
- Layout poster: `V1_EDITORIAL_DARK`

Caption (Gemini `gemini-3.5-flash-lite`):

> Sudahkah kamu mencoba teknik pengolahan pangan warisan Nusantara melalui fermentasi? 🌿
>
> Dalam Workshop Fermentasi Pangan Nusantara bersama Chef Budi & Komunitas Pangan Lokal, peserta akan belajar membuat tempe, tape, dan kombucha dari bahan lokal Indonesia. Setiap peserta juga akan membawa pulang starter fermentasi.
>
> Fermentasi bukan sekadar cara mengawetkan, melainkan bentuk kearifan lokal yang memperkaya cita rasa dan gizi pangan Nusantara.
>
> 🗓️ Minggu, 27 Desember 2026
> ⏰ 10.00 WIB
> 📍 Javara Store Kemang, Jakarta Selatan
> 👥 Kuota 30 peserta
>
> 📝 Daftar di sini: https://javara-events.web.app/events/test_01
>
> Sampai jumpa di Javara Store Kemang!
>
> #WorkshopFermentasi #FermentasiPangan #PanganLokal #KearifanLokal #JavaraIndonesia

Poster 4:5 dan 9:16:

<img src="../generate-content/run-20261218-194937/test_01/poster_4x5.png" width="360" alt="Poster 4:5 Workshop Fermentasi Pangan Nusantara"> <img src="../generate-content/run-20261218-194937/test_01/poster_9x16.png" width="270" alt="Poster 9:16 Workshop Fermentasi Pangan Nusantara">

<details>
<summary>Prompt gambar 4:5</summary>

> Create a background image for an Instagram promotion of an event held by Javara, an Indonesian social enterprise that brings local and heritage foods from small farmers and indigenous communities across Indonesia (spices, heirloom rice, forest honey, palm sugar, fermented foods) to its store in Kemang, Jakarta.
>
> Format: portrait 4:5 Instagram feed post.
>
> What the event is about (use it only to choose the subject matter): Workshop Fermentasi Pangan Nusantara (Kuliner & Fermentasi)
>
> Composition (follow strictly, the empty areas are reserved for text added later):
> Editorial warm food photography from a slightly overhead angle. The upper part of the frame, a little more than a third of its height, is very dark, moody, clean negative space that falls into deep shadow, reserved for typography. Place the hero dish, woven basket or heritage ingredients in the middle of the frame, below that dark area and clear of the bottom edge. A dark rustic wooden or stone surface runs along the bottom of the frame.
> These placement notes only describe where things go. Do not draw them: no guide lines, rulers, grids, markers, measurements or labels. Empty or dark areas must be part of the same photographed scene (shadowed wall, background falling into darkness) and blend gradually into the subject, never a flat band, block or hard horizontal edge.
>
> Look and feel: warm, natural, artisanal and rooted in Indonesian food culture. Natural materials such as wood, woven bamboo, banana leaves, clay and stone. Soft natural light. Food, ingredients, tools and settings only; no recognisable faces, no plastic packaging, no brand names.
>
> This image is only a background: a designer adds the event text afterwards, so the image must not contain any written words, numbers, signs, labels or captions.
>
> Never include: text, letters, typography, logos, watermarks, bright top background, cluttered top edge, white borders, frames, numbers, percentage labels, guide lines, rulers, grid lines.

</details>

| Penilai | Relevansi | Bahasa | Daya tarik | Kesesuaian brand | Catatan |
| --- | --- | --- | --- | --- | --- |
| Naufal |  |  |  |  |  |
| Amin | 5 | 5 | 5 | 5 | Caption lengkap dan poster fermentasinya pas. |

## Event 2: Pasar Petani Organik Akhir Pekan

- Tema: Komunitas Petani
- Deskripsi: Belanja langsung dari petani organik mitra Javara: beras heirloom, rempah, madu hutan, dan sayur segar. Ada sesi cicip dan cerita asal-usul bahan.
- Kolaborator: Jaringan Petani Organik Jawa Barat
- Kuota: 150 peserta
- Jadwal: Sabtu, 9 Januari 2027, 08.00 WIB
- Lokasi: Javara Store Kemang, Jakarta Selatan
- Layout poster: `V3_BOTANICAL_LIGHT`

Caption (Gemini `gemini-3.5-flash-lite`):

> Mari habiskan akhir pekan dengan mendukung dan berbelanja langsung dari para produsen pangan lokal. 🌿
>
> Pasar Petani Organik Akhir Pekan bersama Jaringan Petani Organik Jawa Barat menghadirkan kesempatan berbelanja langsung dari petani organik mitra Javara. Temukan beras heirloom, rempah, madu hutan, dan sayur segar. Nikmati juga sesi cicip dan cerita asal-usul bahan langsung dari sumbernya.
>
> Setiap bahan pangan membawa cerita tentang dedikasi petani yang merawat bumi dan warisan Nusantara.
>
> 🗓️ Sabtu, 9 Januari 2027
> ⏰ 08.00 WIB
> 📍 Javara Store Kemang, Jakarta Selatan
> 👥 Kuota 150 peserta
>
> 📝 Daftar segera di: https://javara-events.web.app/events/test_02
>
> Sampai jumpa di Javara Culture!
>
> #PasarPetaniOrganik #PetaniLokal #PanganOrganik #PanganLokal #JavaraIndonesia

Poster 4:5 dan 9:16:

<img src="../generate-content/run-20261218-194937/test_02/poster_4x5.png" width="360" alt="Poster 4:5 Pasar Petani Organik Akhir Pekan"> <img src="../generate-content/run-20261218-194937/test_02/poster_9x16.png" width="270" alt="Poster 9:16 Pasar Petani Organik Akhir Pekan">

<details>
<summary>Prompt gambar 4:5</summary>

> Create a background image for an Instagram promotion of an event held by Javara, an Indonesian social enterprise that brings local and heritage foods from small farmers and indigenous communities across Indonesia (spices, heirloom rice, forest honey, palm sugar, fermented foods) to its store in Kemang, Jakarta.
>
> Format: portrait 4:5 Instagram feed post.
>
> What the event is about (use it only to choose the subject matter): Pasar Petani Organik Akhir Pekan (Komunitas Petani)
>
> Composition (follow strictly, the empty areas are reserved for text added later):
> Warm, flat-textured cream parchment paper that fills the whole frame from edge to edge, seen straight on: not a sheet lying on a table, no mockup, no surrounding surface. Hand-painted gouache botanical illustration of Indonesian spices, heritage grains and tropical leaves arranged as a wreath around the centre of the frame, kept well away from the top and bottom edges. The top part of the frame, a little more than a quarter of its height, and the bottom part, about a fifth of its height, are completely empty, clean cream paper for typography. Jars and packages in the illustration are plain, without labels.
> These placement notes only describe where things go. Do not draw them: no guide lines, rulers, grids, markers, measurements or labels. Empty or dark areas must be part of the same photographed scene (shadowed wall, background falling into darkness) and blend gradually into the subject, never a flat band, block or hard horizontal edge.
>
> Look and feel: warm, natural, artisanal and rooted in Indonesian food culture. Natural materials such as wood, woven bamboo, banana leaves, clay and stone. Soft natural light. Food, ingredients, tools and settings only; no recognisable faces, no plastic packaging, no brand names.
>
> This image is only a background: a designer adds the event text afterwards, so the image must not contain any written words, numbers, signs, labels or captions.
>
> Never include: text, letters, typography, logos, dark background, photorealistic shadows, busy top edge, busy bottom edge, numbers, percentage labels, guide lines, rulers, grid lines, jar labels, handwriting, paper mockup, table surface, paper edges.

</details>

| Penilai | Relevansi | Bahasa | Daya tarik | Kesesuaian brand | Catatan |
| --- | --- | --- | --- | --- | --- |
| Naufal |  |  |  |  |  |
| Amin | 4 | 4 | 4 | 4 | Poster rempah generik, suasana pasar petani kurang terasa; penutup caption menyebut Javara Culture padahal lokasi Javara Store Kemang. |

## Event 3: Festival Kolaborasi Rasa Nusantara

- Tema: Festival Kuliner
- Deskripsi: Kolaborasi chef muda dan produsen pangan lokal menyajikan menu dari rempah dan biji-bijian Nusantara. Termasuk demo masak dan talkshow pangan berkelanjutan.
- Kolaborator: Kolektif Chef Muda Jakarta
- Kuota: 200 peserta
- Jadwal: Sabtu, 23 Januari 2027, 15.00 WIB
- Lokasi: M Bloc Space, Jakarta Selatan (lokasi mitra)
- Layout poster: `V4_SPLIT_PANEL`

Caption (Gemini `gemini-3.5-flash-lite`):

> Sudah siap merayakan kekayaan rasa dari berbagai penjuru Nusantara dalam satu hari penuh? 🌿
>
> Festival Kolaborasi Rasa Nusantara menghadirkan kolaborasi chef muda dan produsen pangan lokal. Kolektif Chef Muda Jakarta bersama Javara menyajikan menu istimewa dari rempah dan biji-bijian Nusantara, lengkap dengan demo masak dan talkshow pangan berkelanjutan.
>
> Setiap bahan dan hidangan membawa cerita tentang tanah asal serta dedikasi produsen yang merawat keanekaragaman pangan lokal.
>
> 🗓️ Sabtu, 23 Januari 2027
> ⏰ 15.00 WIB
> 📍 M Bloc Space, Jakarta Selatan
> 👥 Kuota 200 peserta
>
> 📝 Segera daftar di sini: https://javara-events.web.app/events/test_03
>
> Ingin mengeksplorasi lebih banyak ragam pangan artisan? Mampir juga ke Javara Store Kemang, Jl. Kemang Utara A No. 3, Jakarta Selatan.
>
> Sampai jumpa di sana!
>
> #FestivalKolaborasiRasaNusantara #FestivalKuliner #PanganLokal #PanganNusantara #JavaraIndonesia

Poster 4:5 dan 9:16:

<img src="../generate-content/run-20261218-194937/test_03/poster_4x5.png" width="360" alt="Poster 4:5 Festival Kolaborasi Rasa Nusantara"> <img src="../generate-content/run-20261218-194937/test_03/poster_9x16.png" width="270" alt="Poster 9:16 Festival Kolaborasi Rasa Nusantara">

<details>
<summary>Prompt gambar 4:5</summary>

> Create a background image for an Instagram promotion of an event held by Javara, an Indonesian social enterprise that brings local and heritage foods from small farmers and indigenous communities across Indonesia (spices, heirloom rice, forest honey, palm sugar, fermented foods) to its store in Kemang, Jakarta.
>
> Format: portrait 4:5 Instagram feed post.
>
> What the event is about (use it only to choose the subject matter): Festival Kolaborasi Rasa Nusantara (Festival Kuliner)
>
> Composition (follow strictly, the empty areas are reserved for text added later):
> Vibrant warm editorial photography of an Indonesian culinary gathering, artisan products or a cooking scene. Keep every key subject in the upper part of the frame, a little more than half of its height. The lower part will be covered by a solid graphic panel, so place no key subjects there.
> These placement notes only describe where things go. Do not draw them: no guide lines, rulers, grids, markers, measurements or labels. Empty or dark areas must be part of the same photographed scene (shadowed wall, background falling into darkness) and blend gradually into the subject, never a flat band, block or hard horizontal edge.
>
> Look and feel: warm, natural, artisanal and rooted in Indonesian food culture. Natural materials such as wood, woven bamboo, banana leaves, clay and stone. Soft natural light. Food, ingredients, tools and settings only; no recognisable faces, no plastic packaging, no brand names.
>
> This image is only a background: a designer adds the event text afterwards, so the image must not contain any written words, numbers, signs, labels or captions.
>
> Never include: text, letters, logos, watermarks, key subjects at bottom edge, numbers, percentage labels, guide lines, rulers, grid lines.

</details>

| Penilai | Relevansi | Bahasa | Daya tarik | Kesesuaian brand | Catatan |
| --- | --- | --- | --- | --- | --- |
| Naufal |  |  |  |  |  |
| Amin | 4 | 5 | 4 | 5 | Rasa festival dan chef tidak terlihat di poster. |

## Event 4: Mengenal Varietas Beras Warisan Nusantara

- Tema: `learn` (Kelas & Belajar)
- Deskripsi: Kelas singkat mengenal beras merah, beras hitam, dan beras heirloom dari berbagai daerah: asal-usul, cara tanam, dan cara memasaknya agar teksturnya pas.
- Kolaborator: Asosiasi Petani Organik Jawa Barat
- Kuota: 40 peserta
- Jadwal: Sabtu, 16 Januari 2027, 10.00 WIB
- Lokasi: Javara Store Kemang, Jakarta Selatan
- Layout poster: `V1_EDITORIAL_DARK`

Caption (Gemini `gemini-3.5-flash-lite`):

> Berapa banyak varietas beras lokal yang sudah kamu tahu? 🌾
>
> Mengenal Varietas Beras Warisan Nusantara bersama Asosiasi Petani Organik Jawa Barat mengajakmu mengenal beras merah, beras hitam, dan beras heirloom dari berbagai daerah. Kamu akan belajar tentang asal-usul, cara tanam, hingga cara memasaknya agar teksturnya pas.
>
> Setiap butir beras menyimpan cerita tentang petani dan tanah tempatnya tumbuh.
>
> 🗓️ Sabtu, 16 Januari 2027
> ⏰ 10.00 WIB
> 📍 Javara Store Kemang, Jakarta Selatan
> 👥 Kuota 40 peserta
>
> 📝 Daftar segera di sini: https://javara-events.web.app/events/test_04
>
> Sampai jumpa di Javara Store Kemang!
>
> #MengenalBerasNusantara #BerasWarisan #PanganLokal #PetaniOrganik #JavaraIndonesia

Poster 4:5 dan 9:16:

<img src="../generate-content/run-20261218-194937/test_04/poster_4x5.png" width="360" alt="Poster 4:5 Mengenal Varietas Beras Warisan Nusantara"> <img src="../generate-content/run-20261218-194937/test_04/poster_9x16.png" width="270" alt="Poster 9:16 Mengenal Varietas Beras Warisan Nusantara">

<details>
<summary>Prompt gambar 4:5</summary>

> Create a background image for an Instagram promotion of an event held by Javara, an Indonesian social enterprise that brings local and heritage foods from small farmers and indigenous communities across Indonesia (spices, heirloom rice, forest honey, palm sugar, fermented foods) to its store in Kemang, Jakarta.
>
> Format: portrait 4:5 Instagram feed post.
>
> What the event is about (use it only to choose the subject matter): Mengenal Varietas Beras Warisan Nusantara (Kelas & Belajar)
>
> Composition (follow strictly, the empty areas are reserved for text added later):
> Editorial warm food photography from a slightly overhead angle. The upper part of the frame, a little more than a third of its height, is very dark, moody, clean negative space that falls into deep shadow, reserved for typography. Place the hero dish, woven basket or heritage ingredients in the middle of the frame, below that dark area and clear of the bottom edge. A dark rustic wooden or stone surface runs along the bottom of the frame.
> These placement notes only describe where things go. Do not draw them: no guide lines, rulers, grids, markers, measurements or labels. Empty or dark areas must be part of the same photographed scene (shadowed wall, background falling into darkness) and blend gradually into the subject, never a flat band, block or hard horizontal edge.
>
> Look and feel: warm, natural, artisanal and rooted in Indonesian food culture. Natural materials such as wood, woven bamboo, banana leaves, clay and stone. Soft natural light. Food, ingredients, tools and settings only; no recognisable faces, no plastic packaging, no brand names.
>
> This image is only a background: a designer adds the event text afterwards, so the image must not contain any written words, numbers, signs, labels or captions.
>
> Never include: text, letters, typography, logos, watermarks, bright top background, cluttered top edge, white borders, frames, numbers, percentage labels, guide lines, rulers, grid lines.

</details>

| Penilai | Relevansi | Bahasa | Daya tarik | Kesesuaian brand | Catatan |
| --- | --- | --- | --- | --- | --- |
| Naufal |  |  |  |  |  |
| Amin | 5 | 5 | 5 | 5 | Subjek beras pusakanya paling bercerita. |

## Event 5: Cerita Hutan Sagu Papua

- Tema: `learn` (Kelas & Belajar)
- Deskripsi: Sesi berbagi tentang hutan sagu di Papua, peran masyarakat adat dalam menjaganya, dan olahan sagu sebagai pangan pokok. Ditutup dengan cicip papeda.
- Kolaborator: Yayasan Pangan Lestari Papua
- Kuota: 60 peserta
- Jadwal: Sabtu, 30 Januari 2027, 14.00 WIB
- Lokasi: Rumah Budaya Nusantara, Jakarta Pusat (lokasi mitra)
- Layout poster: `V2_ATMOSPHERIC_CENTER`

Caption (Gemini `gemini-3.5-flash-lite`):

> Mari mengenal lebih dekat kekayaan alam dan budaya dari Tanah Papua. 🌿
>
> Cerita Hutan Sagu Papua menghadirkan Yayasan Pangan Lestari Papua dalam sesi berbagi tentang hutan sagu di Papua, peran masyarakat adat dalam menjaganya, dan olahan sagu sebagai pangan pokok. Sesi ini akan ditutup dengan cicip papeda.
>
> Menjaga pangan pokok adalah cara kita menghormati pengetahuan masyarakat adat dan kelestarian alam.
>
> 🗓️ Sabtu, 30 Januari 2027
> ⏰ 14.00 WIB
> 📍 Rumah Budaya Nusantara, Jakarta Pusat
> 👥 Kuota 60 peserta
>
> 📝 Amankan kursimu: https://javara-events.web.app/events/test_05
>
> Ingin mengenal ragam pangan Nusantara lainnya? Mampir juga ke Javara Store Kemang, Jl. Kemang Utara A No. 3, Jakarta Selatan.
>
> Sampai jumpa!
>
> #CeritaHutanSaguPapua #PanganPapua #MasyarakatAdat #PanganLokal #JavaraIndonesia

Poster 4:5 dan 9:16:

<img src="../generate-content/run-20261218-194937/test_05/poster_4x5.png" width="360" alt="Poster 4:5 Cerita Hutan Sagu Papua"> <img src="../generate-content/run-20261218-194937/test_05/poster_9x16.png" width="270" alt="Poster 9:16 Cerita Hutan Sagu Papua">

<details>
<summary>Prompt gambar 4:5</summary>

> Create a background image for an Instagram promotion of an event held by Javara, an Indonesian social enterprise that brings local and heritage foods from small farmers and indigenous communities across Indonesia (spices, heirloom rice, forest honey, palm sugar, fermented foods) to its store in Kemang, Jakarta.
>
> Format: portrait 4:5 Instagram feed post.
>
> What the event is about (use it only to choose the subject matter): Cerita Hutan Sagu Papua (Kelas & Belajar)
>
> Composition (follow strictly, the empty areas are reserved for text added later):
> Full-bleed atmospheric misty Indonesian rainforest, traditional wooden texture or serene moody landscape. Even dark-to-midtone lighting across the middle of the frame with a gentle natural vignette at the edges. The middle of the scene is naturally calm, such as soft mist, distant trees or open space, with no bright highlights or busy detail. The scene itself provides the calm area: do not add any overlay, box, strip or darkened shape.
> These placement notes only describe where things go. Do not draw them: no guide lines, rulers, grids, markers, measurements or labels. Empty or dark areas must be part of the same photographed scene (shadowed wall, background falling into darkness) and blend gradually into the subject, never a flat band, block or hard horizontal edge.
>
> Look and feel: warm, natural, artisanal and rooted in Indonesian food culture. Natural materials such as wood, woven bamboo, banana leaves, clay and stone. Soft natural light. Food, ingredients, tools and settings only; no recognisable faces, no plastic packaging, no brand names.
>
> This image is only a background: a designer adds the event text afterwards, so the image must not contain any written words, numbers, signs, labels or captions.
>
> Never include: text, letters, logos, bright sun flares, high contrast clutter in center, people close-up, numbers, percentage labels, guide lines, rulers, grid lines, translucent overlay, darkened strip, text box.

</details>

| Penilai | Relevansi | Bahasa | Daya tarik | Kesesuaian brand | Catatan |
| --- | --- | --- | --- | --- | --- |
| Naufal |  |  |  |  |  |
| Amin | 5 | 5 | 5 | 5 | Paling atmosferik; label kecil di atas daun kontrasnya paling rendah. |

## Event 6: Kelas Meracik Sambal Rempah Nusantara

- Tema: `workshop_tasting` (Workshop & Cicip)
- Deskripsi: Praktik membuat tiga sambal khas daerah dengan cabai, garam laut, dan rempah pilihan, lalu mencicipinya bersama nasi hangat.
- Kolaborator: -
- Kuota: 25 peserta
- Jadwal: Sabtu, 6 Februari 2027, 11.00 WIB
- Lokasi: Javara Store Kemang, Jakarta Selatan
- Layout poster: `V1_EDITORIAL_DARK`

Caption (Gemini `gemini-3.5-flash-lite`):

> Siapa yang selalu rindu cita rasa sambal tradisional? 🌶️
>
> Dalam Kelas Meracik Sambal Rempah Nusantara, kamu bisa praktik langsung membuat tiga sambal khas daerah menggunakan cabai, garam laut, dan rempah pilihan. Setelah itu, kita cicipi bersama dengan nasi hangat.
>
> Setiap racikan sambal adalah warisan rasa yang merayakan kekayaan rempah Nusantara.
>
> 🗓️ Sabtu, 6 Februari 2027
> ⏰ 11.00 WIB
> 📍 Javara Store Kemang, Jakarta Selatan
> 👥 Kuota 25 peserta
>
> 📝 Daftar di sini: https://javara-events.web.app/events/test_06
>
> Sampai jumpa di Javara Culture!
>
> #KelasMeracikSambal #SambalNusantara #RempahLokal #PanganLokal #JavaraIndonesia

Poster 4:5 dan 9:16:

<img src="../generate-content/run-20261218-194937/test_06/poster_4x5.png" width="360" alt="Poster 4:5 Kelas Meracik Sambal Rempah Nusantara"> <img src="../generate-content/run-20261218-194937/test_06/poster_9x16.png" width="270" alt="Poster 9:16 Kelas Meracik Sambal Rempah Nusantara">

<details>
<summary>Prompt gambar 4:5</summary>

> Create a background image for an Instagram promotion of an event held by Javara, an Indonesian social enterprise that brings local and heritage foods from small farmers and indigenous communities across Indonesia (spices, heirloom rice, forest honey, palm sugar, fermented foods) to its store in Kemang, Jakarta.
>
> Format: portrait 4:5 Instagram feed post.
>
> What the event is about (use it only to choose the subject matter): Kelas Meracik Sambal Rempah Nusantara (Workshop & Cicip)
>
> Composition (follow strictly, the empty areas are reserved for text added later):
> Editorial warm food photography from a slightly overhead angle. The upper part of the frame, a little more than a third of its height, is very dark, moody, clean negative space that falls into deep shadow, reserved for typography. Place the hero dish, woven basket or heritage ingredients in the middle of the frame, below that dark area and clear of the bottom edge. A dark rustic wooden or stone surface runs along the bottom of the frame.
> These placement notes only describe where things go. Do not draw them: no guide lines, rulers, grids, markers, measurements or labels. Empty or dark areas must be part of the same photographed scene (shadowed wall, background falling into darkness) and blend gradually into the subject, never a flat band, block or hard horizontal edge.
>
> Look and feel: warm, natural, artisanal and rooted in Indonesian food culture. Natural materials such as wood, woven bamboo, banana leaves, clay and stone. Soft natural light. Food, ingredients, tools and settings only; no recognisable faces, no plastic packaging, no brand names.
>
> This image is only a background: a designer adds the event text afterwards, so the image must not contain any written words, numbers, signs, labels or captions.
>
> Never include: text, letters, typography, logos, watermarks, bright top background, cluttered top edge, white borders, frames, numbers, percentage labels, guide lines, rulers, grid lines.

</details>

| Penilai | Relevansi | Bahasa | Daya tarik | Kesesuaian brand | Catatan |
| --- | --- | --- | --- | --- | --- |
| Naufal |  |  |  |  |  |
| Amin | 5 | 4 | 5 | 5 | Poster sambalnya spesifik dan hidup; penutup caption menyebut Javara Culture padahal lokasi Javara Store Kemang. |

## Event 7: Tasting Session: Cokelat Artisan Papua & Flores

- Tema: `eat` (Kuliner)
- Deskripsi: Mencicipi cokelat single origin dari Papua dan Flores, mengenali perbedaan rasa dari tiap daerah, dan memadukannya dengan kopi lokal.
- Kolaborator: Komunitas Slow Food Indonesia
- Kuota: 50 peserta
- Jadwal: Sabtu, 13 Februari 2027, 16.00 WIB
- Lokasi: Javara Store Kemang, Jakarta Selatan
- Layout poster: `V1_EDITORIAL_DARK`

Caption (Gemini `gemini-3.5-flash-lite`):

> Sudahkah kamu merasakan kekayaan rasa cokelat dari tanah Papua dan Flores? 🍫
>
> Tasting Session: Cokelat Artisan Papua & Flores bersama Komunitas Slow Food Indonesia mengajakmu mencicipi cokelat single origin dari Papua dan Flores. Kamu bisa mengenali perbedaan rasa dari tiap daerah dan memadukannya dengan kopi lokal.
>
> Di balik sebatang cokelat ada cerita tentang petani dan tanah tempat tanaman itu tumbuh subur.
>
> 🗓️ Sabtu, 13 Februari 2027
> ⏰ 16.00 WIB
> 📍 Javara Store Kemang, Jakarta Selatan
> 👥 Kuota 50 orang
>
> 📝 Daftar segera di sini: https://javara-events.web.app/events/test_07
>
> Sampai jumpa di Javara Store Kemang!
>
> #TastingSession #CokelatArtisan #PanganLokal #SlowFoodIndonesia #JavaraIndonesia

Poster 4:5 dan 9:16:

<img src="../generate-content/run-20261218-194937/test_07/poster_4x5.png" width="360" alt="Poster 4:5 Tasting Session: Cokelat Artisan Papua & Flores"> <img src="../generate-content/run-20261218-194937/test_07/poster_9x16.png" width="270" alt="Poster 9:16 Tasting Session: Cokelat Artisan Papua & Flores">

<details>
<summary>Prompt gambar 4:5</summary>

> Create a background image for an Instagram promotion of an event held by Javara, an Indonesian social enterprise that brings local and heritage foods from small farmers and indigenous communities across Indonesia (spices, heirloom rice, forest honey, palm sugar, fermented foods) to its store in Kemang, Jakarta.
>
> Format: portrait 4:5 Instagram feed post.
>
> What the event is about (use it only to choose the subject matter): Tasting Session: Cokelat Artisan Papua & Flores (Kuliner)
>
> Composition (follow strictly, the empty areas are reserved for text added later):
> Editorial warm food photography from a slightly overhead angle. The upper part of the frame, a little more than a third of its height, is very dark, moody, clean negative space that falls into deep shadow, reserved for typography. Place the hero dish, woven basket or heritage ingredients in the middle of the frame, below that dark area and clear of the bottom edge. A dark rustic wooden or stone surface runs along the bottom of the frame.
> These placement notes only describe where things go. Do not draw them: no guide lines, rulers, grids, markers, measurements or labels. Empty or dark areas must be part of the same photographed scene (shadowed wall, background falling into darkness) and blend gradually into the subject, never a flat band, block or hard horizontal edge.
>
> Look and feel: warm, natural, artisanal and rooted in Indonesian food culture. Natural materials such as wood, woven bamboo, banana leaves, clay and stone. Soft natural light. Food, ingredients, tools and settings only; no recognisable faces, no plastic packaging, no brand names.
>
> This image is only a background: a designer adds the event text afterwards, so the image must not contain any written words, numbers, signs, labels or captions.
>
> Never include: text, letters, typography, logos, watermarks, bright top background, cluttered top edge, white borders, frames, numbers, percentage labels, guide lines, rulers, grid lines.

</details>

| Penilai | Relevansi | Bahasa | Daya tarik | Kesesuaian brand | Catatan |
| --- | --- | --- | --- | --- | --- |
| Naufal |  |  |  |  |  |
| Amin | 5 | 4 | 4 | 5 | Poster cokelatnya agak gelap monoton; kuota ditulis orang, bukan peserta. |

## Event 8: Jamuan Long Table Rasa Flores

- Tema: `eat` (Kuliner)
- Deskripsi: Makan malam bersama di satu meja panjang dengan menu dari bahan pangan Flores: jagung titi, sorgum, ikan bakar, dan kopi Bajawa.
- Kolaborator: Chef Rina & Dapur Flores
- Kuota: 40 peserta
- Jadwal: Sabtu, 20 Februari 2027, 18.00 WIB
- Lokasi: Taman Langsat, Jakarta Selatan (lokasi mitra)
- Layout poster: `V2_ATMOSPHERIC_CENTER`

Caption (Gemini `gemini-3.5-flash-lite`):

> Makan malam bersama dalam kehangatan satu meja panjang yang merayakan kekayaan rasa Flores. 🌿
>
> Jamuan Long Table Rasa Flores bersama Chef Rina & Dapur Flores menghadirkan makan malam istimewa dengan menu dari bahan pangan Flores: jagung titi, sorgum, ikan bakar, dan kopi Bajawa.
>
> Setiap sajian membawa cerita tentang tradisi, tanah, dan tangan-tangan petani yang merawat pangan warisan Nusantara.
>
> 🗓️ Sabtu, 20 Februari 2027
> ⏰ 18.00 WIB
> 📍 Taman Langsat, Jakarta Selatan
> 👥 Kuota 40 peserta
>
> 📝 Daftar di sini: https://javara-events.web.app/events/test_08
>
> Ingin tahu lebih banyak tentang ragam pangan lokal? Mampir juga ke Javara Store Kemang di Jl. Kemang Utara A No. 3, Jakarta Selatan.
>
> Sampai berjumpa di meja makan.
>
> #JamuanLongTableRasaFlores #RasaFlores #PanganLokal #PanganWarisan #JavaraIndonesia

Poster 4:5 dan 9:16:

<img src="../generate-content/run-20261218-194937/test_08/poster_4x5.png" width="360" alt="Poster 4:5 Jamuan Long Table Rasa Flores"> <img src="../generate-content/run-20261218-194937/test_08/poster_9x16.png" width="270" alt="Poster 9:16 Jamuan Long Table Rasa Flores">

<details>
<summary>Prompt gambar 4:5</summary>

> Create a background image for an Instagram promotion of an event held by Javara, an Indonesian social enterprise that brings local and heritage foods from small farmers and indigenous communities across Indonesia (spices, heirloom rice, forest honey, palm sugar, fermented foods) to its store in Kemang, Jakarta.
>
> Format: portrait 4:5 Instagram feed post.
>
> What the event is about (use it only to choose the subject matter): Jamuan Long Table Rasa Flores (Kuliner)
>
> Composition (follow strictly, the empty areas are reserved for text added later):
> Full-bleed atmospheric misty Indonesian rainforest, traditional wooden texture or serene moody landscape. Even dark-to-midtone lighting across the middle of the frame with a gentle natural vignette at the edges. The middle of the scene is naturally calm, such as soft mist, distant trees or open space, with no bright highlights or busy detail. The scene itself provides the calm area: do not add any overlay, box, strip or darkened shape.
> These placement notes only describe where things go. Do not draw them: no guide lines, rulers, grids, markers, measurements or labels. Empty or dark areas must be part of the same photographed scene (shadowed wall, background falling into darkness) and blend gradually into the subject, never a flat band, block or hard horizontal edge.
>
> Look and feel: warm, natural, artisanal and rooted in Indonesian food culture. Natural materials such as wood, woven bamboo, banana leaves, clay and stone. Soft natural light. Food, ingredients, tools and settings only; no recognisable faces, no plastic packaging, no brand names.
>
> This image is only a background: a designer adds the event text afterwards, so the image must not contain any written words, numbers, signs, labels or captions.
>
> Never include: text, letters, logos, bright sun flares, high contrast clutter in center, people close-up, numbers, percentage labels, guide lines, rulers, grid lines, translucent overlay, darkened strip, text box.

</details>

| Penilai | Relevansi | Bahasa | Daya tarik | Kesesuaian brand | Catatan |
| --- | --- | --- | --- | --- | --- |
| Naufal |  |  |  |  |  |
| Amin | 4 | 5 | 4 | 4 | Meja panjang dan jamuan bersamanya tidak tergambar di poster. |

## Event 9: Bazar Produk Pangan Lokal Akhir Tahun

- Tema: `shop` (Belanja)
- Deskripsi: Belanja produk pangan lokal pilihan Javara dengan harga spesial: madu hutan, gula kelapa, garam laut, rempah, dan hampers akhir tahun.
- Kolaborator: UMKM Mitra Javara
- Kuota: 200 peserta
- Jadwal: Senin, 28 Desember 2026, 09.00 WIB
- Lokasi: Javara Store Kemang, Jakarta Selatan
- Layout poster: `V3_BOTANICAL_LIGHT`

Caption (Gemini `gemini-3.5-flash-lite`):

> Sudah siap menyambut akhir tahun dengan hasil bumi terbaik Nusantara? 🌿
>
> Bazar Produk Pangan Lokal Akhir Tahun bersama UMKM Mitra Javara mengajakmu mampir dan berbelanja aneka produk pangan lokal pilihan Javara. Yang bisa kamu temukan meliputi madu hutan, gula kelapa, garam laut, rempah, dan hampers akhir tahun.
>
> Setiap produk yang kamu pilih membawa cerita tentang kerja keras produsen lokal di berbagai daerah.
>
> 🗓️ Senin, 28 Desember 2026
> ⏰ 09.00 WIB
> 📍 Javara Store Kemang, Jakarta Selatan
> 👥 Kuota 200 orang
>
> 📝 Pendaftaran bisa diakses melalui link berikut: https://javara-events.web.app/events/test_09
>
> Sampai jumpa di Javara Store Kemang!
>
> #BazarProdukPanganLokal #PanganLokal #BelanjaPangan #JavaraCulture #JavaraIndonesia

Poster 4:5 dan 9:16:

<img src="../generate-content/run-20261218-194937/test_09/poster_4x5.png" width="360" alt="Poster 4:5 Bazar Produk Pangan Lokal Akhir Tahun"> <img src="../generate-content/run-20261218-194937/test_09/poster_9x16.png" width="270" alt="Poster 9:16 Bazar Produk Pangan Lokal Akhir Tahun">

<details>
<summary>Prompt gambar 4:5</summary>

> Create a background image for an Instagram promotion of an event held by Javara, an Indonesian social enterprise that brings local and heritage foods from small farmers and indigenous communities across Indonesia (spices, heirloom rice, forest honey, palm sugar, fermented foods) to its store in Kemang, Jakarta.
>
> Format: portrait 4:5 Instagram feed post.
>
> What the event is about (use it only to choose the subject matter): Bazar Produk Pangan Lokal Akhir Tahun (Belanja)
>
> Composition (follow strictly, the empty areas are reserved for text added later):
> Warm, flat-textured cream parchment paper that fills the whole frame from edge to edge, seen straight on: not a sheet lying on a table, no mockup, no surrounding surface. Hand-painted gouache botanical illustration of Indonesian spices, heritage grains and tropical leaves arranged as a wreath around the centre of the frame, kept well away from the top and bottom edges. The top part of the frame, a little more than a quarter of its height, and the bottom part, about a fifth of its height, are completely empty, clean cream paper for typography. Jars and packages in the illustration are plain, without labels.
> These placement notes only describe where things go. Do not draw them: no guide lines, rulers, grids, markers, measurements or labels. Empty or dark areas must be part of the same photographed scene (shadowed wall, background falling into darkness) and blend gradually into the subject, never a flat band, block or hard horizontal edge.
>
> Look and feel: warm, natural, artisanal and rooted in Indonesian food culture. Natural materials such as wood, woven bamboo, banana leaves, clay and stone. Soft natural light. Food, ingredients, tools and settings only; no recognisable faces, no plastic packaging, no brand names.
>
> This image is only a background: a designer adds the event text afterwards, so the image must not contain any written words, numbers, signs, labels or captions.
>
> Never include: text, letters, typography, logos, dark background, photorealistic shadows, busy top edge, busy bottom edge, numbers, percentage labels, guide lines, rulers, grid lines, jar labels, handwriting, paper mockup, table surface, paper edges.

</details>

| Penilai | Relevansi | Bahasa | Daya tarik | Kesesuaian brand | Catatan |
| --- | --- | --- | --- | --- | --- |
| Naufal |  |  |  |  |  |
| Amin | 5 | 4 | 4 | 5 | Produknya pas, tapi layout poster nyaris sama dengan Event 2; kuota ditulis orang. |

## Event 10: Kolaborasi Penenun Ikat & Perajin Bambu Flores

- Tema: `artisan_collab` (Kolaborasi Artisan)
- Deskripsi: Pameran dan demo karya penenun ikat dan perajin bambu dari Flores, lengkap dengan cerita di balik motif dan teknik pembuatannya. Karya tersedia untuk dibeli.
- Kolaborator: Kolektif Penenun Sikka & Perajin Bambu Ngada
- Kuota: 80 peserta
- Jadwal: Sabtu, 6 Maret 2027, 13.00 WIB
- Lokasi: Dia.Lo.Gue Artspace, Kemang (lokasi mitra)
- Layout poster: `V4_SPLIT_PANEL`

Caption (Gemini `gemini-3.5-flash-lite`):

> Sudahkah kamu mengenal karya tangan dari para perajin dan penenun Flores? 🌿
>
> Dalam Kolaborasi Penenun Ikat & Perajin Bambu Flores bersama Kolektif Penenun Sikka & Perajin Bambu Ngada, kamu bisa menikmati pameran dan demo karya lengkap dengan cerita di balik motif dan teknik pembuatannya. Semua karya juga tersedia untuk dibeli.
>
> Setiap karya membawa cerita tentang budaya dan tradisi yang dirawat dari generasi ke generasi.
>
> 🗓️ Sabtu, 6 Maret 2027
> ⏰ 13.00 WIB
> 📍 Dia.Lo.Gue Artspace, Kemang
> 👥 Kuota 80 peserta
>
> 📝 Amankan kursimu: https://javara-events.web.app/events/test_10
>
> Ingin melihat lebih dekat ragam produk artisan Nusantara? Mampir juga ke Javara Store Kemang, Jl. Kemang Utara A No. 3, Jakarta Selatan.
>
> Sampai jumpa di sana!
>
> #KainIkatFlores #PerajinBambu #ArtisanFlores #FoodAndCulture #JavaraIndonesia

Poster 4:5 dan 9:16:

<img src="../generate-content/run-20261218-194937/test_10/poster_4x5.png" width="360" alt="Poster 4:5 Kolaborasi Penenun Ikat & Perajin Bambu Flores"> <img src="../generate-content/run-20261218-194937/test_10/poster_9x16.png" width="270" alt="Poster 9:16 Kolaborasi Penenun Ikat & Perajin Bambu Flores">

<details>
<summary>Prompt gambar 4:5</summary>

> Create a background image for an Instagram promotion of an event held by Javara, an Indonesian social enterprise that brings local and heritage foods from small farmers and indigenous communities across Indonesia (spices, heirloom rice, forest honey, palm sugar, fermented foods) to its store in Kemang, Jakarta.
>
> Format: portrait 4:5 Instagram feed post.
>
> What the event is about (use it only to choose the subject matter): Kolaborasi Penenun Ikat & Perajin Bambu Flores (Kolaborasi Artisan)
>
> Composition (follow strictly, the empty areas are reserved for text added later):
> Vibrant warm editorial photography of an Indonesian culinary gathering, artisan products or a cooking scene. Keep every key subject in the upper part of the frame, a little more than half of its height. The lower part will be covered by a solid graphic panel, so place no key subjects there.
> These placement notes only describe where things go. Do not draw them: no guide lines, rulers, grids, markers, measurements or labels. Empty or dark areas must be part of the same photographed scene (shadowed wall, background falling into darkness) and blend gradually into the subject, never a flat band, block or hard horizontal edge.
>
> Look and feel: warm, natural, artisanal and rooted in Indonesian food culture. Natural materials such as wood, woven bamboo, banana leaves, clay and stone. Soft natural light. Food, ingredients, tools and settings only; no recognisable faces, no plastic packaging, no brand names.
>
> This image is only a background: a designer adds the event text afterwards, so the image must not contain any written words, numbers, signs, labels or captions.
>
> Never include: text, letters, logos, watermarks, key subjects at bottom edge, numbers, percentage labels, guide lines, rulers, grid lines.

</details>

| Penilai | Relevansi | Bahasa | Daya tarik | Kesesuaian brand | Catatan |
| --- | --- | --- | --- | --- | --- |
| Naufal |  |  |  |  |  |
| Amin | 3 | 5 | 4 | 4 | Poster didominasi makanan, tenun ikat dan bambu hanya muncul sedikit. |

## Rekap

| Event | Rata-rata Naufal | Rata-rata Amin | Rata-rata akhir |
| --- | --- | --- | --- |
| 1. Workshop Fermentasi Pangan Nusantara |  | 5,00 |  |
| 2. Pasar Petani Organik Akhir Pekan |  | 4,00 |  |
| 3. Festival Kolaborasi Rasa Nusantara |  | 4,50 |  |
| 4. Mengenal Varietas Beras Warisan Nusantara |  | 5,00 |  |
| 5. Cerita Hutan Sagu Papua |  | 5,00 |  |
| 6. Kelas Meracik Sambal Rempah Nusantara |  | 4,75 |  |
| 7. Tasting Session: Cokelat Artisan Papua & Flores |  | 4,50 |  |
| 8. Jamuan Long Table Rasa Flores |  | 4,25 |  |
| 9. Bazar Produk Pangan Lokal Akhir Tahun |  | 4,50 |  |
| 10. Kolaborasi Penenun Ikat & Perajin Bambu Flores |  | 4,00 |  |
