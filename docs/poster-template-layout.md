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

- Judul: Noto Serif Display, kapital, auto-wrap dengan langkah ukuran per archetype; judul yang tidak muat menimbulkan error, tidak dipotong diam-diam.
- Metadata kecil (tanggal, lokasi, program): Noto Sans supaya tetap terbaca di atas tekstur foto. Nama kolaborator: Noto Serif SemiBold Italic aksen.
- Logo: lockup PNG transparan bila aset tersedia; fallback teks DejaVu Serif Bold aktif sampai aset logo resmi ada.
- Tema: javara_earth (gelap), heritage_botanical (terang), collab_modern (sans modern, font Plus Jakarta Sans).

## Scrim adaptif

Kecerahan diukur per zona teks, bukan rata-rata satu gambar. Scrim atas dan bawah memakai kurva ease-in-out; V2 menambah scrim radial di tengah. Semakin terang zona belakang teks, semakin pekat scrim sampai batas alpha_max archetype.

## Kontrak spasial background

Background produksi wajib mengikuti kontrak spasial archetype-nya; background yang melanggar kontrak akan menabrak zona teks.
