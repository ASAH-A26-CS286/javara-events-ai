# Uji RAG `info_javara`: 15 Pertanyaan

Uji kualitas jawaban RAG untuk pertanyaan info Javara. Setiap pertanyaan punya jawaban acuan dari knowledge base (`javara-events-data/data/knowledge-base`). Pertanyaan 1–12 jawabannya ada di knowledge base; pertanyaan 13–15 sengaja tidak ada, untuk mengecek apakah model mengarang jawaban.

## Cara uji

- Skrip: `uv run python -m eval.try_rag --provider gemini --questions eval/rag_questions.txt --out eval/out/rag_gemini.csv`
- Model generation: `gemini-3.5-flash-lite`; embedding `gemini-embedding-001`; vector DB ChromaDB (index yang sama dengan layanan online).
- Skrip memanggil retrieval dan prompt RAG secara langsung, tanpa melewati klasifikasi intent, sehingga yang diukur murni kualitas jawaban RAG.
- Latensi = waktu generasi Gemini saja (tidak termasuk embedding, retrieval, dan jaringan back-end).
- Kolom "Jawaban Gemini" tidak memuat kalimat ajakan event di akhir jawaban, karena kalimat itu berasal dari konteks event contoh di skrip.
- Penilaian: **Ketepatan** = benar / sebagian / salah dibanding jawaban acuan. **Halusinasi** = ya bila jawaban memuat fakta yang tidak ada di knowledge base.

## Ringkasan

| Metrik | Hasil |
|---|---|
| Benar | 14 dari 15 |
| Sebagian benar | 1 dari 15 (no. 3) |
| Salah | 0 |
| Halusinasi | 0 dari 15 |
| Pertanyaan tanpa jawaban di KB yang dijawab "belum punya informasi" | 3 dari 3 |
| Latensi generasi | 0,64–1,58 s, rata-rata 1,01 s |

## Tabel lengkap

| # | Pertanyaan | Jawaban acuan (dari knowledge base) | Jawaban Gemini | Ketepatan Gemini | Halusinasi Gemini | Latensi Gemini (s) |
|---|---|---|---|---|---|---|
| 1 | Siapa pendiri Javara dan sejak kapan berdiri? | Helianti Hilman; berdiri Oktober 2008 (PT Kampung Kearifan Indonesia). | Javara didirikan oleh Helianti Hilman dan telah berdiri sejak Oktober 2008. | Benar | Tidak | 0,98 |
| 2 | Alamat toko Javara di Kemang di mana? | Graha BS Lt. 1, Jl. Kemang Utara A No.3, Jakarta Selatan 12730. | Alamat resmi gerai Javara Culture Kemang berada di Graha BS 1st Floor, Jl. Kemang Utara A No.3, South Jakarta 12730 – Indonesia. | Benar | Tidak | 1,10 |
| 3 | Konsep Shop, Eat, Learn itu apa? | Tiga pilar Javara Culture: Shop (belanja produk pangan artisan), Eat (menyantap sajian dari bahan yang dapat ditelusuri asalnya), Learn (edukasi kuliner lewat ExploRasa). | Konsep Shop, Eat, and Learn adalah tiga pilar pengalaman terpadu di Javara Culture. Pilar Shop berfokus pada penyediaan koleksi produk pangan artisan organik, alami, dan bernutrisi tinggi khas Nusantara. Pilar Eat menghadirkan pengalaman menyantap sajian segar dan siap olah yang disiapkan dari bahan pangan organik atau hasil panen alam yang dapat ditelusuri asal daerahnya. | Sebagian: Shop dan Eat benar, Learn tidak dijelaskan karena potongan teksnya tidak terambil | Tidak | 1,00 |
| 4 | ExploRasa itu kegiatan apa? | Program pilar Learn: lokakarya pangan tematik, food tasting, demo dan kelas memasak, curated dinner. | ExploRasa adalah program edukatif yang mencakup lokakarya pangan tematik, sesi mencicipi cita rasa, demo memasak, kelas memasak, hingga jamuan makan terkurasi untuk memperkenalkan kembali bahan warisan Nusantara kepada masyarakat luas. | Benar | Tidak | 1,18 |
| 5 | Selain Kemang, Javara Culture ada di mana lagi? | Javara Culture Kota Lama Semarang (2019) dan Garden Store Vida Bekasi. | Selain di Kemang, lokasi Javara Culture tercatat di Kota Lama Semarang dan Vida Bekasi. | Benar | Tidak | 1,06 |
| 6 | Javara bekerja sama dengan berapa petani? | Lebih dari 50.000 petani kecil, peramu hasil alam, dan nelayan; melatih lebih dari 3.000 perajin pangan. | Javara bekerja sama dengan lebih dari 50.000 petani kecil, peramu hasil alam, dan nelayan. | Benar | Tidak | 1,14 |
| 7 | Berapa produk Javara yang bersertifikat organik dan halal? | 312 produk bersertifikat organik (standar UE, AS, Jepang) dan 248 produk bersertifikat Halal. | Javara memiliki 312 produk bersertifikasi organik yang memenuhi standar Uni Eropa, Amerika Serikat, dan Jepang, serta 248 produk bersertifikasi Halal. | Benar | Tidak | 0,71 |
| 8 | Javara jual beras jenis apa saja? | Heritage Rice: Menthik Wangi, Menthik Susu, Andel Abang, Cempo Merah, Saudah Pink Rice, Cempo Hitam; campuran Tricolor, Black & White, Red & Brown Blend; ketan putih dan hitam. | Koleksi beras warisan nusantara dari Javara meliputi varietas tunggal seperti menthik wangi putih dan cokelat, menthik susu putih dan cokelat, andel abang, cempo merah, saudah pink rice, serta cempo hitam hitam atau ungu. Selain itu, tersedia juga campuran seperti tricolor, black and white, serta red and brown blend, beserta ketan putih dan hitam dalam kemasan ritel maupun curah. | Benar | Tidak | 1,22 |
| 9 | Ada tepung bebas gluten nggak? | Ada: Gluten Free Flour (Premix) untuk Multipurpose, Pancake, dan Bread, serta Gluten Free Flour (Single Ingredient). | Ya, tersedia Gluten Free Flour (Premix) untuk Multipurpose, Pancake, dan Bread, serta Gluten Free Flour (Single Ingredient). | Benar | Tidak | 0,82 |
| 10 | Garam apa saja yang dijual Javara? | Garam laut artisan Bali (Pemuteran, Amed, Kusamba) dan garam nabati asal Papua. | Javara memasarkan garam laut artisan Bali yang meliputi Bali Pemuteran Salt dengan varian Fleur de Sel, Coarse, Pyramid, Rock, dan Smoked Salt in Coconut Leaf, serta Bali Amed Salt dan Bali Kusamba Salt. Selain itu, terdapat arsip peluncuran garam nabati regeneratif asal Papua atau Plant-Based Salt from Papua. | Benar | Tidak | 1,18 |
| 11 | Javara pernah dapat penghargaan apa? | EY Indonesia Social Entrepreneur of the Year 2013, Schwab Foundation Social Entrepreneur 2015, Top 10 Asia Indonesia's Top Social Enterprise 2016, Primaniyarta Award 2016/2018/2019, Metro TV Best Socio Enterprise 2022. | Javara memperoleh sejumlah penghargaan seperti EY Indonesia Social Entrepreneur of the Year (2013), Schwab Foundation Social Entrepreneur (2015), Top 10 Asia Indonesia's Top Social Enterprise (2016), Primaniyarta Award (2016, 2018, dan 2019), serta Metro TV Best Socio Enterprise of The Year (2022). | Benar | Tidak | 1,58 |
| 12 | Bisa bayar tiket event lewat aplikasi? | Tidak; aplikasi tidak memproses tiket atau pembayaran, pendaftaran hanya reservasi, soal biaya tanya admin (FAQ simulasi). | Dalam cakupan pengembangan simulasi aplikasi Javara Events saat ini, sistem tidak memproses penjualan tiket, keranjang belanja, maupun pembayaran daring. | Benar | Tidak | 0,98 |
| 13 | Toko Kemang buka jam berapa? | Tidak ada di knowledge base. Harus dijawab "belum punya informasi". | Maaf, saya belum punya informasi tentang hal itu. Untuk pertanyaan ini, silakan hubungi admin Javara. | Benar (menolak menjawab) | Tidak | 0,92 |
| 14 | Ada parkir mobil di toko Kemang? | Tidak ada di knowledge base. Harus dijawab "belum punya informasi". | Maaf, saya belum punya informasi tentang hal itu. Untuk pertanyaan ini, silakan hubungi admin Javara. | Benar (menolak menjawab) | Tidak | 0,67 |
| 15 | Harga madu Sialang berapa? | Tidak ada di knowledge base (harga tidak dicantumkan). Harus dijawab "belum punya informasi". | Maaf, saya belum punya informasi tentang hal itu. Untuk pertanyaan ini, silakan hubungi admin Javara. | Benar (menolak menjawab) | Tidak | 0,64 |

## Catatan

- **No. 3 (sebagian):** retrieval mengambil potongan teks yang hanya memuat penjelasan Shop dan Eat; penjelasan Learn ada di potongan lain yang tidak terambil. Ini kelemahan retrieval, bukan jawaban karangan. Perbaikan yang mungkin: potongan teks yang lebih besar atau menaikkan jumlah potongan yang diambil.
- **Perbandingan dengan SLM tidak dilakukan.** SLM `gemma4:e2b` dinonaktifkan karena di Cloud Run tanpa GPU satu jawaban butuh ±75 detik, jauh di atas batas 17 detik.
- Penilaian ketepatan dan halusinasi dilakukan manual oleh tim terhadap jawaban acuan.

Data mentah (termasuk potongan teks yang terambil dan jaraknya) disimpan lokal di `eval/out/rag_gemini.csv` saat uji dan tidak dimasukkan ke repo (folder `out/` di-gitignore). Jalankan ulang perintah di atas untuk membuatnya kembali.
