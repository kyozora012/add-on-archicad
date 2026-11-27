# Proyek: plugin ArchiCAD untuk analisa struktur dan gambar detail

Dua add-on ArchiCAD dalam satu repo, dengan satu mesin Python bersama.

- **Analisa**: baca model analitik ArchiCAD, analisa struktur, desain elemen, tulis hasil.
- **Detail**: baca hasil desain, gambar detail pembesian dan tabel besi (BBS).
- Keduanya hanya dihubungkan oleh file kontrak `contract/design_result.json`.

Panduan lengkap: `docs/PANDUAN.md`. Prompt per tahap: `prompts/`. Urutan kerja: `prompts/README.md`.

## Lingkungan
- Windows, ArchiCAD terpasang di komputer ini. Add-on dibuild dengan Visual Studio dan CMake.
- Jalur Python ke ArchiCAD: paket `archicad` (JSON API lewat HTTP). Add-on Tapir mungkin terpasang.
- Nama fungsi dan struktur API ArchiCAD harus diverifikasi di header API DevKit yang cocok dengan versi ArchiCAD. Jangan mengandalkan ingatan.

## Arsitektur (wajib diikuti)
```
addon-analisa/   C++ tipis: baca Analytical Model, tulis hasil ke elemen
addon-detail/    C++ tipis: gambar detail 2D dan tabel besi
engine/
  core/          model, analisa (PyNite; OpenSeesPy untuk nonlinier/gempa), kombinasi beban. Netral bahan
  design/        satu folder per bahan dan standar (beton/sni2847, baja/sni1729, kayu/...)
  detail/        generator data detail per bahan
bridge/          klien Python ke ArchiCAD (paket archicad)
contract/        skema JSON berversi dan contoh
tests/           uji otomatis dan kasus hitungan manual
docs/            panduan, catatan rumus, kutipan pasal SNI
prompts/         prompt kerja per tahap
```

Aturan batas:
- `engine/` murni Python. Dilarang import modul ArchiCAD atau `archicad` di dalamnya.
- Add-on C++ hanya membaca model, memanggil mesin, dan menggambar. Tidak ada rumus desain di C++.
- Modul desain bahan baru ditambah sebagai folder baru. Jangan mengubah `engine/core/` untuk satu bahan.

## Satuan
- Internal mesin: mm, N, MPa, N·mm, derajat. Konversi hanya di `bridge/` dan add-on.
- ArchiCAD biasanya memakai meter. Verifikasi dengan model uji berukuran diketahui, jangan berasumsi.

## Aturan rumus dan standar (paling penting)
1. Mekanika dasar (kesetimbangan, sifat penampang, teori balok) boleh ditulis langsung.
2. Semua angka dan batas dari standar (faktor reduksi, batas tulangan, jarak, panjang penyaluran, kait, faktor beban, parameter gempa) **wajib bersumber dari `docs/sni/`** yang diisi pengguna, atau dari file konfigurasi parameter yang pengguna setujui.
3. Jika angka standar belum tersedia: tulis `TODO(SNI): <apa yang dibutuhkan>` dan hentikan bagian itu. Dilarang menebak atau mengisi dari ingatan.
4. Setiap fungsi desain memuat docstring: nomor pasal, satuan masukan dan keluaran, asumsi.
5. Parameter standar disimpan sebagai data (YAML atau JSON), bukan konstanta tersebar di kode.

## Cara kerja
- Selalu mulai dengan rencana, tunggu persetujuan, baru menulis kode.
- Satu tahap per sesi. Berhenti di setiap gerbang ("Selesai bila") dan laporkan.
- Tulis uji dulu untuk fungsi hitung. Jalankan `pytest` dan tampilkan hasilnya sebelum menyatakan selesai.
- Bandingkan hasil dengan hitungan manual dan catat selisihnya di `tests/` atau `docs/validasi.md`.
- Commit kecil per fitur, pesan commit jelas.
- Catat keputusan dan pertanyaan terbuka di `docs/DEVLOG.md`.
- Pesan error build C++ ditampilkan utuh, jangan diringkas.
- Jangan memasang atau mengubah apa pun di luar folder proyek tanpa bertanya.

## Bukan tanggung jawab kode ini
- Keputusan akhir desain. Semua laporan dan gambar memuat catatan: hasil wajib diverifikasi dan ditandatangani insinyur struktur berlisensi.
- Jangan menyatakan hasil "aman" atau "memenuhi syarat". Gunakan istilah "rasio kapasitas" dan "lolos pemeriksaan program".
