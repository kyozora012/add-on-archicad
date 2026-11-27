# A0 Koneksi Python dan add-on kosong

Baca `CLAUDE.md`, `docs/PANDUAN.md`, dan `docs/DEVLOG.md`. Buat rencana dulu, tunggu persetujuan.

## Konteks
Sebelum fitur apa pun, buktikan dua jalur: Python berbicara ke ArchiCAD, dan add-on C++ buatan kita bisa dibuild, dimuat, dan dipanggil dari Python.

## Prasyarat
Tahap 00 selesai. ArchiCAD terbuka dengan satu proyek yang punya beberapa balok dan kolom. API DevKit untuk versi ArchiCAD yang sama sudah diunduh (lokasi dicatat di `docs/DEVLOG.md`).

## Tugas
1. **Jalur Python.** Buat `bridge/ping.py` yang terhubung memakai `ACConnection.connect()` dari paket `archicad`, mencetak versi dan nama proyek, lalu jumlah balok dan kolom. Tangani kasus ArchiCAD tidak terbuka atau lebih dari satu instans dengan pesan yang jelas. Tambahkan uji yang dapat dilewati (`skip`) bila ArchiCAD tidak berjalan.
2. **Add-on C++ minimal.** Di `addon-analisa/`, buat add-on dari contoh add-on perintah JSON di API DevKit (cari contoh yang mendaftarkan perintah lewat `API_AddOnCommand`). Salin pola build-nya, jangan membuat sistem build baru dari nol. Daftarkan satu perintah `Ping` yang mengembalikan JSON berisi nama add-on, versi add-on, dan versi ArchiCAD.
3. **Build** dengan CMake dan Visual Studio. Dokumentasikan perintah persis di `addon-analisa/README.md`. Jika build gagal, tampilkan pesan error utuh dan perbaiki.
4. **Pasang dan muat** di ArchiCAD lewat Add-On Manager (Options > Add-On Manager, daftarkan berkas add-on hasil build). Tulis langkahnya di README. Jika perlu tindakan manual di ArchiCAD, berhenti dan minta saya melakukannya.
5. **Panggil dari Python.** Perluas `bridge/` dengan klien kecil yang memanggil perintah kustom (nama namespace add-on dan nama perintah sesuai yang kita daftarkan). Cetak hasil `Ping`.
6. Dokumentasikan di `docs/DEVLOG.md`: versi ArchiCAD dan DevKit, lokasi berkas hasil build, kendala yang ditemui.

## Batasan
- Jangan menambah fitur analisa. Tahap ini hanya membuktikan jalur.
- Add-on tidak mengubah model ArchiCAD.
- Jangan mengubah file DevKit. Salin yang dibutuhkan ke proyek.

## Selesai bila
- `bridge/ping.py` mencetak jumlah balok dan kolom yang benar (saya cocokkan dengan model).
- Perintah `Ping` dari add-on kita terpanggil dari Python dan mengembalikan JSON yang benar.
- Langkah build dan pasang dapat saya ulangi dari README.

## Laporan akhir
Hasil keluaran `ping.py` dan `Ping`, langkah yang saya perlu lakukan manual, kendala, dan saran untuk A1.
