# 00 Fondasi repo dan kontrak data

Baca `CLAUDE.md` dan `docs/PANDUAN.md`. Jangan menulis kode sebelum rencana saya setujui.

## Konteks
Kita membangun dua add-on ArchiCAD (Analisa dan Detail) dengan satu mesin Python dan satu file kontrak `design_result.json`. Tahap ini menyiapkan fondasinya.

## Tugas
1. **Periksa lingkungan** (Windows) dan laporkan dalam tabel: versi ArchiCAD terpasang, apakah API DevKit untuk versi itu sudah ada dan di mana, Visual Studio (versi dan komponen C++), CMake, Python, git, dan paket `archicad` di pip. Tandai yang kurang dan cara memasangnya. Jangan memasang apa pun sebelum saya setuju.
2. **Buat struktur folder** sesuai `CLAUDE.md`: `addon-analisa/`, `addon-detail/`, `engine/{core,design/beton/sni2847,detail/beton}`, `bridge/`, `contract/`, `tests/`, `docs/`. Tambahkan `__init__.py` yang perlu, `.gitignore` (build, `__pycache__`, `.venv`, hasil laporan), dan `pyproject.toml` dengan dependensi: `numpy`, `PyNiteFEA`, `concreteproperties`, `openpyxl`, `jsonschema`, `pyyaml`, `archicad`, `pytest`.
3. **Rancang skema `contract/design_result.schema.json`** (JSON Schema, versi 1) untuk balok dan kolom beton, dengan struktur yang mudah diperluas ke bahan lain. Usulkan medan berikut dan jelaskan alasannya:
   - `schema_version`, `generated_at`, `generator` (nama dan versi)
   - `project`: nama, satuan (mm, N, MPa)
   - `materials`: beton (`fc_mpa`), baja tulangan (`fy_mpa` dan `fyt_mpa` untuk sengkang)
   - `members[]`: id elemen ArchiCAD (GUID), tanda elemen, `type` (`beam` atau `column`), `material_kind` (`concrete`), penampang (bentuk, `b_mm`, `h_mm`), panjang, selimut, `checks` (rasio kapasitas per jenis pemeriksaan dan `status`), `reinforcement` (memanjang: posisi, jumlah, diameter; transversal: daftar zona dengan batas awal dan akhir, diameter, jarak, jumlah kaki, jenis kait), `code_refs[]` (nomor pasal yang dipakai)
   Jangan menetapkan nilai angka standar apa pun di skema.
4. **Buat dua contoh** `contract/examples/balok-contoh.json` dan `kolom-contoh.json` dengan angka ilustrasi yang jelas ditandai "contoh, bukan hasil desain".
5. **Buat validator** `contract/validate.py` dan uji `tests/test_contract.py`: contoh valid lolos, dan minimal 4 kasus rusak (medan hilang, tipe salah, satuan salah, versi tidak dikenal) gagal dengan pesan jelas.
6. **Buat `docs/DEVLOG.md`** dengan keputusan tahap ini dan pertanyaan terbuka.
7. `git init` dan commit awal. Pesan commit jelas.
8. **Berhenti** dan minta persetujuan saya atas skema sebelum selesai.

## Batasan
- Jangan menulis kode add-on C++ atau mesin analisa pada tahap ini.
- Jangan mengisi angka standar di skema atau contoh selain yang ditandai ilustrasi.
- Jangan memasang perangkat lunak tanpa bertanya.

## Selesai bila
- Laporan lingkungan lengkap dengan daftar yang kurang.
- Skema, dua contoh, validator, dan uji ada. `pytest` lolos.
- Saya telah menyetujui skema.

## Laporan akhir
Ringkas: apa yang dibuat, pytest lolos atau tidak, keputusan skema yang perlu saya periksa, pertanyaan terbuka.
