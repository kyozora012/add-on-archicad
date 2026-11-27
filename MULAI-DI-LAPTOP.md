# Mulai di laptop (untuk pemula)

Tujuannya: Claude bekerja langsung di laptop Windows Anda, yaitu menjalankan perintah, build add-on, dan berbicara dengan ArchiCAD. Anda cukup mengklik di ArchiCAD saat diminta.

## 1. Siapkan folder proyek
1. Ekstrak `archi-struktur.zip` ke `C:\Proyek\`. Hasilnya folder `C:\Proyek\archi-struktur`.
2. Buka folder itu dan pastikan isinya ada: `CLAUDE.md`, `addon-analisa`, `bridge`, `engine`, dan seterusnya.

## 2. Jalankan Claude di laptop (pilih salah satu)

**A. Aplikasi desktop Claude (paling mudah)**
1. Pasang dan masuk ke aplikasi desktop Claude.
2. Buka bagian **Code**, pilih folder lokal `C:\Proyek\archi-struktur`, lalu mulai sesi baru.

**B. Claude Code di terminal**
1. Pasang Claude Code (lihat https://code.claude.com/docs).
2. Buka PowerShell, lalu jalankan:
   ```
   cd C:\Proyek\archi-struktur
   claude
   ```

## 3. Kirim prompt uji
Ketik di sesi Claude yang baru:

```
Kerjakan prompts/UJI-A0-A1.md. Aku bukan programmer, pandu aku langkah demi langkah saat perlu klik di ArchiCAD.
```

Claude akan memeriksa laptop, minta izin sebelum memasang apa pun (misalnya Visual Studio Build Tools), build add-on, lalu memandu Anda di ArchiCAD.

## Hal yang perlu Anda lakukan sendiri
- Menjawab "ya" atau "tidak" saat Claude minta izin memasang program atau menjalankan perintah.
- Mengklik di ArchiCAD: Add-On Manager, dan membuat model portal uji.
- Mencocokkan jumlah balok dan kolom yang ditampilkan dengan model Anda.

## Kalau macet
- Salin pesan error **utuh** ke Claude, jangan diringkas.
- Kalau ArchiCAD menampilkan dialog, potret layar (screenshot) dan tempel ke Claude.
