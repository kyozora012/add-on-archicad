# A1 Ekspor model analitik

Baca `CLAUDE.md`, `docs/PANDUAN.md`, `docs/DEVLOG.md`. Buat rencana dulu, tunggu persetujuan.

## Konteks
ArchiCAD menurunkan Analytical Model dari elemen pemikul beban. Tahap ini mengambil model itu lewat add-on dan mengubahnya menjadi struktur data netral bahan di mesin Python.

## Prasyarat
A0 selesai. Model uji di ArchiCAD: satu portal sederhana (dua kolom, satu balok) dengan perletakan, beban mati dan hidup, dan material beton yang terdefinisi. Jika belum ada, minta saya membuatnya dan berikan daftar langkahnya.

## Tugas
1. **Pelajari API.** Baca header dan dokumentasi API DevKit untuk Analytical Model (fungsi `ACAPI_AnalyticalModel_GetAnalyticalModel`, `ACAPI_AnalyticalModel_UpdateAnalyticalModel`, serta struktur `API_AnalyticalModel...` untuk anggota, perletakan, sambungan, load case, load group, dan kombinasi). Laporkan nama persis struktur dan medan yang akan dipakai sebelum menulis kode. Catat bahwa anggota analitik tidak bisa dibuat via API.
2. **Perintah JSON `GetAnalyticalModel`** di `addon-analisa/`. Masukan opsional: variasi model (default). Keluaran JSON: daftar node (id, koordinat), anggota (id anggota, GUID elemen fisik, jenis, node awal dan akhir, penampang, material, eksentrisitas, orientasi sumbu lokal), perletakan, sambungan, load case dan beban, serta kombinasi bila tersedia. Sertakan semua satuan yang dipakai ArchiCAD secara eksplisit di keluaran.
3. **Konversi satuan** hanya di `bridge/`. Verifikasi satuan ArchiCAD (biasanya meter) dengan model uji berukuran diketahui, lalu tulis hasil verifikasi di `docs/DEVLOG.md`. Satuan internal mesin: mm, N, MPa.
4. **Struktur data mesin** di `engine/core/model.py` (dataclass): `Node`, `Member`, `Section`, `Material`, `Support`, `LoadCase`, `Load`, `LoadCombination`, `StructuralModel`. Netral bahan: bahan hanya diwakili oleh parameter, bukan logika. Tambahkan validasi (anggota merujuk node yang ada, penampang tidak kosong).
5. **Pembaca** di `bridge/` yang memanggil `GetAnalyticalModel` dan mengubah JSON ke `StructuralModel`, ditambah penulisan hasil mentah ke `tests/data/portal_raw.json` agar uji berjalan tanpa ArchiCAD.
6. **Uji** (`tests/test_model.py`): memuat `portal_raw.json`, memeriksa jumlah node, anggota, panjang, perletakan, dan satuan mm.
7. Dokumentasikan keterbatasan yang ditemui (elemen yang tidak diturunkan, pelat dan dinding, eksentrisitas) di `docs/DEVLOG.md`.

## Batasan
- Jangan menganalisa apa pun pada tahap ini.
- Jangan mengubah model ArchiCAD.
- Jangan menebak makna medan struktur API. Jika tidak jelas, tulis pertanyaan di DEVLOG.

## Selesai bila
- Model portal terbaca lengkap (node, anggota, perletakan, beban) dan angkanya cocok dengan model di ArchiCAD yang saya periksa.
- Satuan terverifikasi dan terdokumentasi.
- `pytest` lolos, termasuk uji tanpa ArchiCAD.

## Laporan akhir
Ringkasan model terbaca (jumlah dan contoh angka), keterbatasan, dan pertanyaan terbuka.
