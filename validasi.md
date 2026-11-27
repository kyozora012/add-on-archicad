# Validasi terhadap hitungan manual

Setiap uji hitung mencatat nilai yang diharapkan dari hitungan tangan, nilai dari program, dan selisihnya.

## A1: konversi model (tests/test_model.py, data sintetis)
Satuan sumber fixture: panjang m, gaya N. Satuan ArchiCAD **belum** diverifikasi; tabel ini hanya menguji logika konversi.

| Besaran | Hitungan manual | Program | Selisih |
|---|---|---|---|
| Panjang kolom | 3.5 m × 1000 = 3500 mm | 3500.0 mm | 0 |
| Panjang balok | √(6² + 0² + 0²) m = 6 m = 6000 mm | 6000.0 mm | 0 |
| Panjang batang (3,4,0) mm | √(3000² + 4000²) = 5000 mm | 5000.0 mm | 0 |
| Beban garis merata | −15000 N/m ÷ 1000 mm/m = −15 N/mm | −15.0 N/mm | 0 |
| Beban garis, sumber kN | −15 kN/m × 1000 ÷ 1000 = −15 N/mm | −15.0 N/mm | 0 |
| Beban trapesium | 0 → −8000 N/m = 0 → −8 N/mm pada 0.25L–0.75L | 0 → −8.0, rasio 0.25–0.75 | 0 |
| Posisi beban titik | x = 3 m pada balok 0–6 m → rasio 3/6 = 0.5 | 0.5 | 0 |
| Penampang | 0.3 m × 0.5 m = 300 × 500 mm | 300 × 500 | 0 |

## A1: model nyata
_(belum: menunggu `tests/data/portal_raw.json` dan verifikasi satuan, lihat DEVLOG A1 langkah 3–7)_
