# DEVLOG

Catatan keputusan dan pertanyaan terbuka. Entri terbaru di atas.

---

## 2026-11-27 — A1 Ekspor model analitik (bagian yang bisa dikerjakan tanpa ArchiCAD)

### Status gerbang
| Syarat "Selesai bila" | Status |
|---|---|
| Model portal terbaca lengkap dan cocok dengan ArchiCAD | **BELUM**: butuh ArchiCAD dan add-on terpasang (langkah manual di bawah) |
| Satuan terverifikasi dan terdokumentasi | **BELUM**: `bridge/units.yaml` sengaja `verified: false`, `force: null`, `angle: null` |
| `pytest` lolos termasuk uji tanpa ArchiCAD | **YA**: 53 lolos, 2 di-skip (uji ArchiCAD nyata) |

### API yang dipakai (dicocokkan dengan header DevKit AC 30.3000)
Nama di prompt A1 (`ACAPI_AnalyticalModel_GetAnalyticalModel`, `..._UpdateAnalyticalModel`) adalah nama **AC 26**. Sejak AC 27 namanya `ACAPI_Analytical_*`. Header AC30 punya dua bentuk: dengan `API_Token` (`ACAPI_GetToken ()`) dan versi `inline` tanpa token. Kode memakai versi tanpa token, sama seperti contoh resmi.

| Kebutuhan | Fungsi / struktur | Medan yang dipakai |
|---|---|---|
| Model aktif / per variasi | `ACAPI_Analytical_GetCurrentAnalyticalModel`, `ACAPI_Analytical_GetAnalyticalModel(API_AnalyticalModelVariation)`, `..._GetAnalyticalModelVariation` | `amVariationGuid` |
| Anggota batang | `ACAPI_Analytical_GetCurveElements`, `ACAPI_Analytical_GetCurveMember` → `API_AnalyticalCurveMember` | `analyticalMemberType, elemGuid, crossSection, curve{type, begNode, endNode, midCoords}, internalNodes, rotationAngle, ey, ez, eyVector, ezVector, FEMType, varyingSegmentList` |
| Node | `API_AnalyticalNode` | `nodeId, coord` |
| Penampang | `API_AnalyticalCrossSection` | `crossSectionType, width, height, veneerThickness, profileAttrIndex, materialAttrIndices` |
| Material | `ACAPI_Attribute_Get` (`API_BuildingMaterialID`) | nama building material |
| Release | `ACAPI_Analytical_GetAnalyticalRelease` → `API_AnalyticalReleaseDescription` | `ux..fiz, stiffness*, amPartRef` |
| Perletakan | `ACAPI_Element_GetElemList(API_AnalyticalSupportID)`, `ACAPI_Analytical_GetSupportFromElement`, `..._GetAnalyticalSupportGeometry` | `supportSettings{supportType, supportValues, coordinateSystem}, supportedMemberPartRef`, `coordinates` |
| Beban titik / garis | `API_AnalyticalPointLoadID` / `API_AnalyticalEdgeLoadID` + `..._GetPointLoadFromElement` / `..._GetEdgeLoadFromElement`, `..._GetAnalyticalPointLoadGeometry` | `loadCaseId, loadForceType, coordinateSystemType, x/y/zValue` atau `startValue/endValue, loadDistributionType, loadedMemberPartRef` |
| Load group / case / kombinasi | `ACAPI_Analytical_GetAnalyticalLoadGroups/Group`, `..._GetAllAnalyticalLoadCases/LoadCase`, `..._GetAnalyticalLoadCombinations/Combination` | `name, actionType, loadType, loadGroupGuid`; `category, loadFactors{loadCaseGuid, factor (Optional), multiplier}` |

**Anggota analitik tidak bisa dibuat langsung lewat API.** Yang ada hanya `ACAPI_Analytical_CreateElementFromCurveMember`, yang membuat elemen fisik. Add-on ini tidak memanggilnya karena tahap ini tidak mengubah model.

### Keputusan A1
- Add-on mengirim nilai **mentah**. Semua konversi ada di `bridge/units.py`, dengan faktor dari `bridge/units.yaml`.
- `bridge/units.yaml` bawaan: `length: m` sebagai kandidat, `force: null`, `angle: null`, `verified: false`. Pembaca **menolak** mengonversi sebelum diverifikasi; `--allow-unverified-units` hanya untuk percobaan dan menandai model. Satuan gaya dan sudut tidak ditebak.
- `Section` menyimpan `width_mm` / `height_mm` sesuai penamaan ArchiCAD. Pemetaan ke b/h desain diserahkan ke modul desain (lihat Q-A1-3).
- Id anggota = GUID elemen fisik. Id node = `n<nodeId>`.
- Perletakan dipetakan lewat `partRef` (BegVertex/EndVertex). Kalau gagal, dipakai koordinat yang cocok dengan node dalam toleransi geometri 1 mm.
- Beban titik di tengah anggota dipetakan dengan proyeksi ke sumbu anggota (rasio 0..1).
- Faktor kombinasi disalin apa adanya. `factor` yang kosong tetap `None`, dan tidak ada faktor SNI.
- `tests/data/portal_sintetis_raw.json` adalah **data sintetis** (ditandai) supaya uji berjalan tanpa ArchiCAD. Ekspor nyata ditulis ke `tests/data/portal_raw.json`; ujinya di-skip sampai berkas itu ada dan satuan diverifikasi.

### Keterbatasan yang diketahui
- Anggota lengkung (Arc/Spline/...), anggota bersegmen atau berubah penampang, dan node internal hanya diberi peringatan, tidak dibagi.
- Anggota bidang (pelat, dinding), beban bidang, dan link analitik tidak diekspor, hanya dihitung jumlahnya di `skipped`.
- Perletakan garis atau bidang, beban garis `CustomEdge`, dan release selain di ujung dilewati dengan peringatan.
- Penampang `Attribute` / `Custom` (profil kompleks) belum didukung mesin.
- Eksentrisitas (`ey`, `ez`) dan sumbu lokal dibaca tetapi belum dipakai. Arti tandanya perlu dicek di model uji (Q-A1-4).
- Hanya material pertama penampang yang dipakai.

### Langkah manual untuk menutup A0 dan A1 (di Windows)
1. Build add-on: `addon-analisa/README.md`, bagian Build. Kalau gagal, kirim pesan error lengkap.
2. Pasang lewat Add-On Manager. MDID templat hanya jalan di `Archicad.exe -DEMO`; untuk pemakaian normal, buat MDID sendiri.
3. Buat model uji portal: 2 kolom tinggi **3000 mm**, 1 balok bentang **5000 mm**, penampang kolom 400×400 dan balok 300×500, perletakan jepit, material beton. Bangkitkan Analytical Model.
4. Tambah beban uji: load case "Mati" dengan beban garis merata **10 kN/m** pada balok, dan load case "Hidup" dengan beban titik **10 kN** di tengah balok. Putar balok **30°** pada sumbu lokal (untuk verifikasi sudut; boleh di model terpisah).
5. Jalankan `python -m bridge.ping` dan cocokkan jumlah balok dan kolom dengan model.
6. Jalankan `python -m bridge.analytical --out tests\data\portal_raw.json`. Berkas mentah tetap tersimpan walaupun satuan belum diverifikasi.
7. Buka `portal_raw.json` dan bandingkan: koordinat node (3.0 atau 3000?), beban garis (10, 10000, atau 0.01?), rotasi (30 atau 0.5236?). Isi `bridge/units.yaml`, set `verified: true`, lalu catat bukti di bawah.
8. Jalankan `pytest`. `test_portal_nyata` akan ikut berjalan.

### Hasil verifikasi satuan
_(belum: diisi setelah langkah 7)_

### Pertanyaan terbuka A1
- Q-A1-1: Satuan gaya dan sudut ArchiCAD pada API, menunggu langkah 7.
- Q-A1-2: Apakah `factor` kosong pada `API_AnalyticalLoadFactor` berarti 1.0? Tidak ditebak; dibiarkan `None`. Perlu cek di dokumentasi atau model.
- Q-A1-3: `width` / `height` di `API_AnalyticalCrossSection` sejajar sumbu lokal y atau z? Menentukan b/h untuk desain balok.
- Q-A1-4: Arti tanda dan sumbu `ey` / `ez`, serta arah `eyVector` / `ezVector`.
- Q-A1-5: Apakah `ACAPI_Element_GetElemList(API_AnalyticalSupportID)` mengembalikan perletakan semua lantai atau hanya yang terlihat? Contoh resmi memakainya tanpa filter.

---

## 2026-11-27 — A0 Koneksi Python dan add-on

### Status gerbang
| Syarat | Status |
|---|---|
| `bridge/ping.py` mencetak jumlah balok/kolom yang benar | **BELUM DIUJI NYATA**: diuji dengan server palsu; butuh ArchiCAD |
| `Ping` add-on terpanggil dari Python | **BELUM**: add-on belum dibuild dan dipasang |
| Langkah build dan pasang dapat diulang | README ditulis; belum dicoba di Windows |

### Versi dan lokasi
- DevKit rujukan: **AC 30.3000** (`API.Development.Kit.WIN.30.3000.zip` dari GitHub GRAPHISOFT/archicad-api-devkit). Versi ArchiCAD pengguna belum diketahui; `BuildAddOn.py --acVersion <n>` mengunduh DevKit yang cocok.
- Lokasi `.apx` hasil build: di bawah `addon-analisa\Build\`. Lokasi pastinya dicatat setelah build pertama.
- Sistem build: templat resmi `GRAPHISOFT/archicad-addon-cmake`; `Tools/` adalah submodule `archicad-addon-cmake-tools` pada commit `542e089`.

### Keputusan A0
- Namespace perintah: `ArchiStruktur`. Perintah: `Ping`, `GetAnalyticalModel`. Dimuat awal dengan `APIAddon_Preload` (pola contoh resmi `AddOnCommandTest`).
- `GetResponseSchema` dikosongkan supaya respons galat `{"error": ...}` tidak ditolak validasi ArchiCAD. Pola ini dipelajari dari Tapir; skema keluaran ada di README add-on.
- `bridge/ac.py` memakai HTTP langsung (format kabel diverifikasi dari paket `archicad` 30.3000), bukan objek `ACConnection`. Alasannya: `ACConnection.connect()` mengembalikan `None` tanpa pesan, dan HTTP langsung bisa diuji dengan server palsu.
- Nama proyek diambil dari add-on (`ACAPI_ProjectOperation_Project`) karena paket `archicad` tidak punya perintahnya.

### Kendala dan temuan
- Container cloud tidak punya ArchiCAD atau MSVC, dan komputer pengguna belum terhubung (Remote Control belum aktif). Akibatnya build, pemasangan, dan uji nyata tertunda.
- `clang++ -fsyntax-only` terhadap header DevKit AC30 lolos untuk `Src/*.cpp`, dan terbukti menangkap galat nama medan. Ini belum menggantikan build MSVC.
- Halaman dokumentasi HTML DevKit menampilkan fungsi `ACAPI_Analytical_*` tanpa token, sedangkan header mendeklarasikan keduanya. Header yang menjadi acuan.
- Contoh resmi `StructuralAnalyticalModel_Test` memakai `GetAllAnalyticalLoadCases` untuk mengisi daftar kombinasi (tampaknya salah salin). Kode ini memakai `GetAnalyticalLoadCombinations`.
- Add-on Tapir (MIT) sudah menyediakan perintah analitik serupa (`GetAnalyticalMembers`, `GetAnalyticalSupports`, `GetAnalyticalLoads`, ...). Kalau Tapir terpasang, ia bisa jadi pembanding hasil `GetAnalyticalModel`.

---

## 2026-11-27 — Persetujuan skema
Pengguna menyetujui skema `design_result` v1.0 dan meminta tahap dilanjutkan tanpa bertanya lagi. Pertanyaan terbuka Q1–Q5 tahap 00 tetap terbuka dan dipakai default yang tercatat.

## 2026-11-27 — Tahap 00 Fondasi

### Konteks kerja
- Tahap ini dikerjakan di container Linux (cloud), bukan di komputer Windows pengguna. ArchiCAD, DevKit, dan Visual Studio tidak tersedia di sini.
- Python 3.13, git 2.43, CMake 3.28 di container hanya untuk menjalankan uji, bukan gambaran lingkungan Windows.
- `docs/PANDUAN.md`, `docs/sni/README.md`, dan `prompts/README.md` belum diterima. Belum ada keputusan dari file itu yang dipakai.

### Laporan lingkungan (Windows)
**Belum diisi.** Jalankan di Windows:

```
powershell -ExecutionPolicy Bypass -File tools\cek_lingkungan.ps1
```

lalu tempel tabelnya di sini. Skrip hanya membaca. Hal yang diperiksa: ArchiCAD (versi, jumlah instans berjalan), API DevKit, Visual Studio dan komponen MSVC x64, CMake, Python, git, paket pip, add-on Tapir.

Catatan dari paket `archicad` (diperiksa di container, versi pip 30.3000):
- `ACConnection.connect()` mencari port 19723–19743 di 127.0.0.1. Bila gagal, hasilnya `None`, bukan exception.
- `ACConnection.find_ports()` dapat dipakai mendeteksi lebih dari satu instans ArchiCAD.
- Perintah add-on dipanggil lewat `API.ExecuteAddOnCommand` dengan parameter `addOnCommandId {commandNamespace, commandName}` dan `addOnCommandParameters`. Hasilnya ada di `result.addOnCommandResponse`.
- Paket `archicad` tidak punya perintah bawaan untuk nama proyek. Opsinya Tapir (`GetProjectInfo`) atau perintah di add-on kita sendiri (untuk A0).

### Keputusan skema `design_result` v1.0
1. `schema_version` berupa `const "1.0"`. Validator memeriksa versi lebih dulu supaya versi asing ditolak dengan satu pesan jelas.
2. Satuan dikunci di `project.units` = mm / N / MPa. Medan angka diberi akhiran satuan (`_mm`, `_mpa`).
3. `materials[]` berupa daftar dengan `id`. Anggota merujuk lewat `concrete_ref` dan `rebar_ref`, dan validator memeriksa rujukan beserta jenisnya. `fyt_mpa` ada di material tulangan.
4. `members[]` memakai `oneOf` per `material_kind`. Versi 1 hanya `concrete`. Bahan baru ditambah sebagai cabang baru tanpa mengubah cabang beton.
5. `section` memakai `oneOf` per `shape`. Versi 1 hanya `rect` (`b_mm`, `h_mm`).
6. `checks[]`: `kind` (string snake_case bebas), `location`, `demand`, `capacity`, `demand_unit`, `ratio` ≥ 0, `status`, `code_ref`. `status` ∈ {`lolos_pemeriksaan_program`, `tidak_lolos`, `tidak_diperiksa`}. Kata "aman" tidak dimungkinkan.
7. Tulangan memanjang: `position`, `layer`, `count`, `diameter_mm`. `start_mm` dan `end_mm` opsional untuk tulangan tambahan; kalau kosong berarti sepanjang anggota.
8. Zona transversal: `start_mm`/`end_mm` diukur dari ujung awal anggota, ditambah `diameter_mm`, `spacing_mm`, `legs` (≥ 2), dan `legs_other_dir` (kolom). Validator memeriksa start < end ≤ panjang.
9. `hook_type` berupa kode string bebas, bukan sudut. Bentuk kait adalah ketentuan SNI dan ditetapkan modul detail dari `docs/sni/`.
10. `disclaimer` wajib ada (minimal 20 karakter). `_catatan` opsional untuk penanda contoh.
11. `additionalProperties: false` di semua objek supaya salah ketik tertangkap.
12. Tidak ada angka standar di skema. Batas yang ada hanya syarat fisik (> 0, legs ≥ 2, ratio ≥ 0).

### Pertanyaan terbuka
- Q1: Arah ukur `start_mm` untuk kolom: dari ujung bawah (node awal analitik) atau dari muka lantai? Saat ini dari node awal anggota.
- Q2: Perlukah menyimpan gaya dalam desain (Mu, Vu, Pu per lokasi) di kontrak, atau cukup `demand` di `checks`?
- Q3: Perlukah `hook_type` dipisah menjadi kait ujung sengkang dan kait pengikat silang (cross-tie)?
- Q4: Bentuk penampang berikutnya yang dibutuhkan (lingkaran, T/L untuk balok monolit pelat)?
- Q5: Tanda (`mark`) diambil dari ID elemen ArchiCAD atau dari properti/klasifikasi tertentu?
- Q6: Versi ArchiCAD dan DevKit, menunggu laporan lingkungan.
