# UJI A0 + A1 di laptop: build add-on, pasang, ekspor portal, verifikasi satuan

Baca `CLAUDE.md`, `docs/DEVLOG.md` (bagian A0 dan A1), dan `addon-analisa/README.md`.

## Konteks
Kode A0 dan A1 ditulis di container cloud tanpa ArchiCAD dan tanpa Visual Studio. Yang sudah terbukti hanyalah `pytest` (uji dengan server tiruan dan data sintetis) serta `clang -fsyntax-only` terhadap header DevKit AC30. Yang **belum** pernah terbukti: build MSVC, pemuatan di ArchiCAD, angka dari model nyata, dan satuan ArchiCAD.

Pengguna **bukan programmer**. Jelaskan setiap langkah dengan bahasa sederhana. Untuk tindakan di dalam ArchiCAD (klik menu, membuat model), beri instruksi langkah demi langkah, lalu tunggu pengguna mengonfirmasi.

## Izin dari pengguna
- Boleh menjalankan perintah apa pun di dalam folder proyek ini.
- Boleh **membaca** sistem untuk cek lingkungan.
- **Memasang perangkat lunak** (Visual Studio Build Tools, CMake, Python, git, paket pip) dan **mengubah apa pun di luar folder proyek**: sebutkan dulu apa yang akan dipasang, ukurannya, dan alasannya, lalu tunggu "ya".
- Paket Python dipasang di virtualenv `.venv` di folder proyek. Ini tidak perlu ditanyakan.
- Jangan mengubah model ArchiCAD milik pengguna selain model uji yang dibuat khusus untuk tahap ini.

## Langkah

### 1. Cek lingkungan
- Jalankan `powershell -ExecutionPolicy Bypass -File tools\cek_lingkungan.ps1` dan tampilkan tabelnya.
- Tentukan: versi ArchiCAD (harus 27 atau lebih baru), apakah ArchiCAD sedang berjalan, dan versi Visual Studio beserta toolset C++-nya.
- Tulis tabel hasilnya di `docs/DEVLOG.md`, bagian "Laporan lingkungan".
- Kalau ada yang kurang, buat daftar yang perlu dipasang. Contoh: Visual Studio 2022 Build Tools dengan workload "Desktop development with C++" dan toolset yang sesuai tabel di `addon-analisa/README.md`; CMake 3.19 atau lebih baru; Python 3.10 atau lebih baru. Minta izin, lalu pasang. `winget` boleh dipakai kalau ada.

### 2. Siapkan Python
```
python -m venv .venv
.venv\Scripts\python -m pip install -e .[semua]
.venv\Scripts\python -m pytest -q
```
Uji harus lolos seperti di cloud (53 lolos, 2 di-skip). Kalau ada yang gagal di Windows, perbaiki, misalnya masalah jalur atau encoding.

### 3. Build add-on
- Pastikan folder `addon-analisa\Tools` berisi `CMakeCommon.cmake`. Kalau proyek berasal dari git clone dan bukan dari zip, jalankan dulu `git submodule update --init --recursive`.
- Dari folder `addon-analisa`:
  `..\.venv\Scripts\python Tools\BuildAddOn.py --configFile config.json --acVersion <versi ArchiCAD> --buildConfig RelWithDebInfo`
  Skrip ini mengunduh DevKit yang cocok dengan versi ArchiCAD.
- Kalau build gagal, **tampilkan pesan error utuh**. Perbaiki dengan merujuk ke header DevKit yang terunduh, jangan ke ingatan. Header versi pengguna bisa berbeda dari AC30 yang dipakai di cloud.
- Cari berkas `.apx` hasil build (`dir /s /b Build\*.apx`) dan catat jalurnya di DEVLOG.

### 4. Pasang di ArchiCAD (pengguna yang mengklik, Anda yang memandu)
- Tutup ArchiCAD bila sedang terbuka. Buka lagi dalam mode demo: `"<folder ArchiCAD>\Archicad.exe" -DEMO`. Mode ini diperlukan karena MDID add-on masih nilai templat. Jelaskan ke pengguna bahwa ini hanya untuk uji.
- Pandu pengguna: **Options > Add-On Manager**, lalu *Edit list of available Add-Ons* → **Add** → pilih `.apx` dari langkah 3 → pastikan "ArchiStruktur Analisa" tercentang → OK.
- Kalau ArchiCAD menolak memuat add-on, minta pengguna memotret atau menyalin pesannya, lalu diagnosis.

### 5. Uji Ping
- Minta pengguna membuat atau membuka proyek baru, lalu simpan dengan nama `portal-uji`.
- Jalankan `.venv\Scripts\python -m bridge.ping` dan tampilkan keluarannya.
- Yang diharapkan: versi ArchiCAD benar, nama proyek `portal-uji`, dan "Add-on Ping" berisi JSON (bukan GAGAL).
- Kalau Ping gagal, diagnosis: add-on termuat atau tidak, nama namespace benar atau tidak, dan apakah `API.IsAddOnCommandAvailable` menjawab.

### 6. Buat model uji portal (pengguna yang mengklik, Anda yang memandu)
Pandu pengguna langkah demi langkah di ArchiCAD:
- 2 kolom beton 400×400 mm, tinggi **3000 mm**, di x = 0 dan x = **5000 mm**.
- 1 balok beton 300×500 mm di puncak kolom, menghubungkan keduanya (bentang **5000 mm**).
- Semua elemen berfungsi struktural *Load-Bearing* dan bermaterial beton.
- Bangkitkan Structural Analytical Model. Tambahkan perletakan jepit di kaki kedua kolom.
- Load case "Mati": beban garis merata **10 kN/m** arah gravitasi pada balok.
- Load case "Hidup": beban titik **10 kN** arah gravitasi di tengah balok.
- Buat satu kombinasi berisi kedua load case dengan faktor 1.0. Ini hanya uji satuan, bukan kombinasi SNI.
- Kalau memungkinkan, putar balok **30°** pada sumbu lokalnya (atau buat salinan balok terputar) untuk menguji satuan sudut.
- Jalankan lagi `bridge.ping`. Jumlah balok = 1 dan kolom = 2 harus cocok, dan pengguna mengonfirmasi.

### 7. Ekspor dan verifikasi satuan
- Jalankan `.venv\Scripts\python -m bridge.analytical --out tests\data\portal_raw.json`. Galat satuan pada tahap ini wajar; berkas mentah tetap tersimpan.
- Buka `portal_raw.json`, lalu tentukan dari **angka**, bukan dari asumsi:
  - panjang: koordinat z puncak kolom bernilai 3 (m), 300 (cm), atau 3000 (mm)?
  - gaya: beban garis bernilai 10 (kN/m), 10000 (N/m), atau 0.01 (kN/mm)? Beban titik 10 (kN) atau 10000 (N)?
  - sudut: `rotationAngle` bernilai 30 (derajat) atau 0.5236 (rad)?
  - lebar dan tinggi penampang balok: `width` = 300 dan `height` = 500, atau terbalik? Ini menjawab Q-A1-3.
- Kalau hasilnya tidak cocok dengan pilihan di `bridge/units.py`, berhenti dan laporkan. Jangan menambah faktor tebakan.
- Isi `bridge/units.yaml` (`length`, `force`, `angle`, `verified: true`, `verified_by`, `verified_note` berisi bukti angka). Catat buktinya di DEVLOG, bagian "Hasil verifikasi satuan".
- Jalankan `.venv\Scripts\python -m bridge.analytical --raw tests\data\portal_raw.json` lalu tampilkan ringkasannya. Panjang kolom harus 3000 mm, balok 5000 mm, beban garis −10 N/mm, beban titik −10000 N (tanda mengikuti arah sumbu z).

### 8. Uji dan tutup
- `.venv\Scripts\python -m pytest -q`. `test_portal_nyata` sekarang ikut berjalan. Sesuaikan isinya dengan model uji (kolom 3000, balok 5000) bila perlu.
- Kalau Tapir terpasang, bandingkan hasil `GetAnalyticalModel` dengan perintah analitik Tapir sebagai pembanding.
- Isi `docs/validasi.md`, bagian "A1: model nyata": tabel besaran, nilai manual, nilai program, selisih.
- Perbarui status gerbang A0 dan A1 di DEVLOG, lalu jawab Q-A1-1 sampai Q-A1-5 yang sudah bisa dijawab.
- Commit kecil per langkah, dengan pesan commit yang jelas.

## Batasan
- Jangan menambah fitur analisa atau desain.
- Jangan mengisi angka SNI.
- Jangan mengubah file di dalam DevKit yang terunduh.

## Selesai bila
- Add-on terbuild dan termuat. `bridge.ping` menampilkan jumlah balok dan kolom yang dikonfirmasi pengguna, dan `Ping` mengembalikan JSON.
- `portal_raw.json` nyata tersimpan, satuan terverifikasi dengan bukti angka, dan `units.yaml` berstatus `verified: true`.
- `pytest` lolos, termasuk `test_portal_nyata`.

## Laporan akhir
Gunakan bahasa sederhana. Laporkan:
- versi ArchiCAD, Visual Studio, dan DevKit;
- jalur `.apx`;
- keluaran `ping` dan ringkasan model;
- satuan yang ditemukan beserta buktinya;
- hasil `pytest`;
- kendala yang ditemui;
- langkah manual yang masih tersisa.
