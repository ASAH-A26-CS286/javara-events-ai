# Template Layout Poster 4:5 dan 9:16 — Spec 2.0

Zona teks, font, dan margin aman untuk poster promosi dari `/generate-image`. Ukuran piksel memakai standar Instagram: 4:5 = 1080x1350, 9:16 = 1080x1920.

Sumber kebenaran koordinat: [`app/prompts/layout_spec_v2.json`](../app/prompts/layout_spec_v2.json) (`spec_version` 2.0). Dokumen ini ringkasannya.

## Alur pembuatan poster

1. Archetype dipilih dari kata kunci judul dan tema event (`app/services/image.py`).
2. Background dibuat Gemini tanpa teks, mengikuti `ai_prompt_contract` archetype tersebut (komposisi dan negative prompt).
3. Teks event ditempel di atas background (`app/services/image_compose.py`).

Spec ini menentukan zona teks, font, dan margin aman supaya teks tidak bertabrakan dengan subjek gambar.

## Sistem template

Template bukan satu posisi teks pakem. Empat archetype produksi dipilih menurut jenis background:

- V1_EDITORIAL_DARK: foto kuliner gelap, judul di sepertiga atas, subjek hero di 42 sampai 82 persen tinggi kanvas.
- V2_ATMOSPHERIC_CENTER: latar suasana hutan atau lanskap merata, judul di tengah dengan scrim radial.
- V3_BOTANICAL_LIGHT: ilustrasi botanikal di kertas krem, judul ringkas di atas, tanpa scrim.
- V4_SPLIT_PANEL: foto ramai atau kolaborasi multi-brand, subjek hanya di 58 persen atas, teks di panel solid bawah.

Yang tetap di semua archetype: rasio, margin aman, urutan baca logo lalu eyebrow lalu judul lalu subtitle lalu program lalu footer, kontras teks terhadap zona lokalnya, dan teks logistik tidak menimpa area fokus gambar.

## Margin aman

- 4:5: atas 64, bawah 64, kiri 72, kanan 72.
- 9:16: atas 220, bawah 340, kiri 84, kanan 84, plus inset kanan Reels 140 supaya footer kanan tidak tertutup tombol interaksi.

## Tipografi dan tema

- Judul: Noto Serif Bold, kapital, auto-wrap dengan langkah ukuran per archetype (`title_size_steps`, `title_max_lines`). Bila tidak ada langkah yang muat, ukuran turun per 4 px sampai 32 px tanpa batas baris, dan judul boleh memakai zona subtitle (yang belum dipakai). Setelah ukuran dan jumlah baris ditetapkan, panjang baris diseimbangkan (lebar tersempit yang tetap menghasilkan jumlah baris yang sama). Judul tidak pernah dipotong; jika tetap tidak muat, komposisi gagal. Noto Serif Bold dipilih menggantikan Noto Serif Display karena garis tipis varian Display (pada A, Z, L, N) terlalu halus untuk dibaca di layar ponsel dan di atas foto.
- Eyebrow: label tema, bukan kodenya (`shop` Belanja, `eat` Kuliner, `learn` Kelas & Belajar, `artisan_collab` Kolaborasi Artisan, `workshop_tasting` Workshop & Cicip; `app/core/themes.py`).
- Metadata kecil (tanggal, lokasi, program): Noto Sans supaya tetap terbaca di atas tekstur foto. Nama kolaborator: Noto Serif SemiBold Italic aksen. Teks metadata mengecil sampai 18 px agar muat di zonanya.
- Logo: lockup PNG transparan bila aset tersedia (`app/assets/logo/logo_white.png` / `logo_dark.png`, sesuai `logo_variant` tema); fallback teks DejaVu Serif Bold aktif sampai aset logo resmi ada.
- Berkas font ada di `app/assets/fonts/`. Tema collab_modern (Plus Jakarta Sans) belum dipakai arketipe mana pun, jadi fontnya belum disertakan.
- Tema: javara_earth (gelap), heritage_botanical (terang), collab_modern (sans modern, font Plus Jakarta Sans).

## Scrim adaptif

Kecerahan diukur per zona teks (`sample_box`), bukan rata-rata satu gambar. Opasitas naik linear dari alpha_min (zona gelap) ke alpha_max saat kecerahan rata-rata mencapai `local_luminance_threshold`. Scrim atas dan bawah pekat penuh di sisi tepi kanvas, lalu memudar dengan kurva ease-in-out di 45 persen bagian dalam pitanya; V2 menambah scrim radial di tengah.

V2 memudarkan scrim radialnya sampai nol tepat di jari-jarinya, jadi tepi kotak scrim tidak terlihat.

## Latar teks (penjaga kontras)

Scrim berukuran tetap per zona, sedangkan subjek dari Gemini kadang masuk ke area teks. Karena itu setiap elemen teks (logo, eyebrow, judul, footer kiri, footer kanan) dicek sendiri setelah scrim dan panel dipasang:

- Background diukur di halo sekitar 6 px di sekeliling huruf, per petak 128 px. Yang dipakai adalah petak terburuk, supaya subjek di bawah satu kata tidak hilang dalam rata-rata.
- Tema gelap (teks terang, ada drop shadow): persentil 90 kecerahan harus ≤ 100. Tema terang (teks gelap, tanpa shadow): persentil 3 harus ≥ 215. Keduanya menjaga kontras sekitar 5:1 atau lebih terhadap warna teks.
- Bila belum tercapai, di belakang elemen itu dipasang persegi panjang yang diblur (padding 32 px, blur 22 px). Opasitasnya sebesar yang dibutuhkan untuk mencapai target, paling tinggi 0,82. Warnanya `scrim_color` pada tema gelap dan `panel_bg` (warna kertas) pada tema terang.
- Background yang sudah kontras tidak berubah sama sekali.

## Kontrak spasial background

Background produksi wajib mengikuti kontrak spasial archetype-nya (`ai_prompt_contract`); background yang melanggar kontrak akan menabrak zona teks, lalu diredam oleh latar teks di atas.

Kontrak menyebut posisi dengan kata-kata (mis. "bagian atas, sedikit lebih dari sepertiga tinggi bingkai"), bukan angka persen atau kode warna. Model gambar pernah menggambar angka persen dari kontrak sebagai label di background; negative prompt juga melarang angka, label persen, garis bantu, penggaris, dan grid.
