# FireHull-DAA

**Analisis Spasial Hotspot Borneo dengan Komparasi Brute Force dan QuickHull**

Proyek Desain dan Analisis Algoritma (DAA) — Kelompok 6, Universitas Negeri Surabaya.

FireHull menganalisis sebaran hotspot NASA FIRMS VIIRS menggunakan Convex Hull. Kedua algoritma inti diimplementasikan manual dalam Python, tanpa memanggil library Convex Hull siap pakai. Aplikasi memisahkan analisis data historis, pembelajaran langkah algoritma, komparasi hasil, teori kompleksitas, dan pengukuran performa. Tidak ada klasifikasi atau komponen machine learning.

## Menjalankan aplikasi

Buka direktori yang berisi `app.py` dan `requirements.txt`. Gunakan Python 3.12.

Windows: klik `run.bat`, atau gunakan terminal:

```bash
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Linux/macOS: `sh run.sh` atau perintah Python di atas. Buka URL lokal yang ditampilkan terminal (biasanya http://localhost:8501). Peta planar berfungsi offline setelah dependensi terpasang; OpenTopoMap memerlukan internet. Tema terang/gelap tersedia lewat Settings → Theme pada Streamlit.

## Menu aplikasi

Delapan tab di halaman utama menampilkan data dan hasil analisis Convex Hull. Panel di sisi kiri mengatur tanggal, wilayah, jenis peta, dan pengulangan waktu.

| Menu | Fitur |
|---|---|
| Dashboard | Statistik dataset, distribusi titik, tren harian/bulanan |
| Dataset & Preprocessing | Audit data, filter, koordinat unik, proyeksi dan ekspor CSV |
| Peta Convex Hull | QuickHull semua titik pada satu tanggal atau seluruh periode; vertex, luas, perimeter |
| Simulasi Algoritma | Jejak aktual tiap pasangan Brute Force atau partisi QuickHull, slider langkah, cross product |
| Komparasi Algoritma | Dua algoritma pada input identik, hasil, overlay, waktu, peak memory, jumlah operasi, speedup, ekspor |
| Analisis Kompleksitas | Paradigma, Big-O, rumus, grafik pertumbuhan teoretis |
| Benchmark Performa | Input bertingkat, median waktu, memori, operasi, speedup, ekspor CSV |
| Metodologi | Pipeline, rumus, pseudocode, interpretasi dan sumber |

## Dataset dan konfigurasi

Dataset bawaan sama seperti FireHull-ML: NASA FIRMS VIIRS S-NPP ARCHIVE + NRT dari 29 Oktober 2025 sampai 29 Oktober 2026. Dataset ZIP berisi kedua CSV asli dan dibaca langsung tanpa ekstraksi manual. Batas daratan Borneo berasal dari GSHHS; lisensinya disertakan dalam `data/`. Upload ZIP pengganti bersifat opsional, dengan tepat satu CSV ARCHIVE dan satu CSV NRT yang memiliki latitude, longitude dan acq_date.

Default: seluruh rentang data, filter daratan utama Borneo aktif, seed 42, komparasi 100 titik unik dan 3 pengulangan waktu. Peta planar dipilih sebagai default agar tidak bergantung pada layanan tile; OpenTopoMap dapat dipilih di sidebar. Simulasi 3–18 titik; komparasi/benchmark 3–350 titik untuk menjaga responsivitas Brute Force, sedangkan peta QuickHull tidak memakai batas tersebut. Untuk eksperimen, tersedia titik FIRMS, acak seragam, lingkaran dan kolinear.

Preprocessing: penggabungan ARCHIVE + NRT, validasi koordinat/tanggal, deduplikasi rekaman berdasarkan koordinat/tanggal/waktu/satelit (jika tersedia), filter rentang tanggal dan wilayah, proyeksi LAEA berpusat 1° LU dan 114° BT dalam km, deduplikasi koordinat untuk masukan algoritma. Kedua algoritma selalu menerima himpunan koordinat yang sama pada satu eksperimen. Sampel maksimum dipilih tanpa pengembalian dan ukuran benchmark lebih kecil adalah prefix sampel maksimum. Peta besar hanya merender maksimal 12.000 deteksi, tetapi hull penuh tetap dihitung dari seluruh titik unik.

## Algoritma dan metodologi

**Brute Force** menguji seluruh pasangan A,B. Pasangan diterima sebagai sisi hull jika tidak ada titik pada kedua sisi garis AB dan tidak ada titik kolinear di luar ruas AB. Pemeriksaan titik dapat dihentikan lebih awal. Kompleksitas best-case O(n²), worst-case O(n³); performa empiris bergantung urutan serta distribusi data. Batas jumlah cross product adalah C(n,2)(n−2). Ruang tambahan O(n).

**QuickHull** memilih dua titik ekstrem, memisahkan kandidat di kiri/kanan, memilih titik terjauh untuk setiap ruas, kemudian membagi masalah menjadi submasalah AC dan CB. Implementasi memakai stack eksplisit (setara alur divide and conquer rekursif). Partisi seimbang O(n log n), partisi sangat timpang O(n²). Sorting input O(n log n) dalam batas atas; ruang tambahan O(n) karena subhimpunan kandidat terpisah dan stack serta vertex dibatasi jumlah titik. Jumlah cross product dihitung dari operasi orientasi yang benar-benar dipanggil, termasuk pemilihan pivot. Toleransi EPS=1e-9 pada cross product (km²). Kedua algoritma mengembalikan vertex CCW dari titik leksikografis terkecil, dengan titik kolinear interior tidak dipertahankan. Kasus 0–2 vertex tidak dianggap poligon (luas dan perimeter 0).

Rumus inti:

- Cross(A,B,C) = (Bx−Ax)(Cy−Ay) − (By−Ay)(Cx−Ax).
- Jarak C ke garis AB = |Cross(A,B,C)| / ||B−A||.
- Luas = 0,5 × |Σ(x_i y_(i+1) − x_(i+1) y_i)| (Shoelace).
- Perimeter = Σ sqrt((x_(i+1)−x_i)²+(y_(i+1)−y_i)²).
- Speedup = median waktu Brute Force / median waktu QuickHull.
- Reduksi peak memory = (peak BF − peak QH)/peak BF × 100%; nilai negatif berarti QuickHull memakai lebih banyak memori.

## Evaluasi dan benchmark

Waktu mengukur pemanggilan fungsi algoritma (termasuk sorting/deduplikasi internal dan pengurutan output) dengan perf_counter_ns, tidak termasuk pembacaan data, sampling, proyeksi, rendering, atau pencatatan trace. Satu pemanggilan awal untuk mendapatkan hasil; pengukuran waktu berikutnya berulang dengan urutan algoritma bergantian. Peak memory diukur pada pemanggilan terpisah dengan tracemalloc, dalam KiB (alokasi Python terlacak, bukan RAM total proses). Kesetaraan dinilai dari himpunan vertex pada input identik; bukan akurasi klasifikasi, IoU terhadap area terbakar, atau ground truth kebakaran.

`hasil_benchmark.csv` berisi hasil pengukuran aktual dari satu eksekusi dataset bawaan, seed 42, 3 pengulangan, n = 25, 50, 100, 150, 250, 350. Lihat `hasil_pengujian.txt` untuk log dan lingkungan pengukuran. Hasil waktu/memori berbeda antar perangkat; benchmark ulang tersedia di aplikasi atau CLI:

```bash
python benchmark.py --sizes 25 50 100 150 250 350 --seed 42 --repeats 3 --output hasil_benchmark.csv
python test.py
```

Pengujian menggunakan kasus degenerat, kotak dengan titik interior/kolinear, skenario sintetis, verifikasi independen monotone chain (hanya oracle pengujian, bukan algoritma aplikasi), dataset asli, proyeksi, dan konstruksi grafik. Pengujian backend tidak memerlukan Streamlit.

## Struktur proyek

- `app.py`: GUI Streamlit dan integrasi seluruh menu.
- `data.py`: pembacaan, pembersihan, dan filter dataset.
- `algoritma.py`: proyeksi, geometri, Brute Force, QuickHull, operasi dan peak memory.
- `benchmark.py`: sampling, eksperimen komparasi, benchmark bertingkat, CLI.
- `visual.py`: peta, simulasi, grafik benchmark.
- `test.py`: unit/integration test backend.
- `hasil_benchmark.csv`, `hasil_pengujian.txt`: hasil aktual pengujian.
- `data/`: ZIP FIRMS, GeoJSON, lisensi.
- `.streamlit/config.toml`, `requirements.txt`, `run.bat`, `run.sh`, `.gitignore`: konfigurasi dan launcher.

## Pembagian tugas

1. Abiyyu Syauqi Admaja — Integrasi sistem, benchmark, pengujian dan evaluasi algoritma.
2. Fahmi Bima Yudhistira — Dataset, preprocessing, filter spasial/temporal dan proyeksi koordinat.
3. Ilmanza Nafis Adidarma — Implementasi Brute Force, orientasi titik, validasi sisi dan analisis kompleksitas.
4. Brilian Nur Muhammad — Implementasi QuickHull, partisi kandidat, titik terjauh, stack dan analisis kompleksitas.
5. Evans Lordy Arrow Sarumaha — GUI Streamlit, peta geospasial, visualisasi simulasi dan grafik performa.

## Deployment di Streamlit Community Cloud

1. Siapkan repositori GitHub `AbiyyuSyauqi/FireHull-DAA` pada branch `main`. Letakkan `app.py`, `requirements.txt`, folder `data` dan `.streamlit` langsung di direktori utama bersama berkas proyek lainnya. Pertahankan ZIP dataset di dalam `data`.
2. Masuk ke [Streamlit Community Cloud](https://share.streamlit.io/) dengan akun GitHub yang memiliki akses ke repositori.
3. Pilih **Create app** lalu **Yup, I have an app**. Pilih repositori di atas, branch `main`, dan berkas utama `app.py`.
4. Isi **App URL** dengan `firehull-daa` jika tersedia. Di **Advanced settings**, pilih Python 3.12. Aplikasi ini tidak memerlukan Secrets.
5. Pilih **Deploy**. Setelah aplikasi terbuka, periksa tampilan awal dengan periode bawaan dan filter daratan aktif.

### Pemeriksaan setelah deployment

- Dashboard menampilkan 321.611 rekaman mentah dan 317.645 deteksi tersaring.
- Peta Convex Hull menampilkan 317.639 titik unik dan 23 titik sudut pada seluruh periode.
- Pada Komparasi Algoritma, gunakan data NASA FIRMS dan 100 titik, lalu pilih **Jalankan komparasi**. Hasil yang diharapkan adalah **Hull identik** bernilai **YA**.

## Batas interpretasi

Convex Hull adalah poligon konveks terkecil yang menutupi semua titik dalam cakupan. Hull dapat melintasi laut dan meliputi wilayah tanpa deteksi. Luas hull bukan luas area yang benar-benar terbakar dan perimeter planar bukan jarak geodesik. Deteksi anomali termal satelit tidak selalu merupakan satu kejadian kebakaran unik. Kinerja algoritma tergantung jumlah, distribusi dan urutan titik serta platform pengukuran. Benchmark subset tidak dapat disamakan dengan hull seluruh dataset.

## Sumber

- NASA FIRMS VIIRS: https://firms.modaps.eosdis.nasa.gov/
- GSHHS (batas daratan): lisensi di `data/COPYING` dan `data/COPYING.LESSER`.
- OpenTopoMap: © OpenStreetMap contributors, SRTM; © OpenTopoMap (CC BY-SA 3.0).
- C. B. Barber, D. P. Dobkin, H. Huhdanpaa, “The Quickhull Algorithm for Convex Hulls,” ACM Transactions on Mathematical Software, 22(4), 1996, doi:10.1145/235815.235821.
