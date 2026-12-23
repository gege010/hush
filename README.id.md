<p align="center"><img src="assets/hush.svg" width="84" alt=""></p>
<h1 align="center">Hush</h1>
<p align="center">Catatan rapat yang tidak pernah keluar dari komputer Anda.<br><a href="README.md">English</a></p>

![Halaman rapat di Hush](docs/meeting.id.png)

Hush merekam rapat, menulis transkrip, membedakan pembicara, lalu menyusun catatan dan tindak lanjut. Setelah itu Anda bisa bertanya tentang satu rapat atau semuanya. Semua berjalan di komputer Anda dengan model open-weight. Tidak ada akun, langganan, kunci API, atau bot yang ikut masuk ke rapat.

## Kemampuan

- **Merekam dua sisi.** Mikrofon Anda dan suara peserta, dari aplikasi rapat apa pun.
- **Catatan yang bisa diperiksa.** Tiap poin menuju menit asalnya. Waktu yang tidak cocok dengan transkrip dibuang.
- **Tanya.** Untuk satu rapat, satu folder, atau semuanya. Jawaban menunjukkan sumbernya.
- **Off the record.** Sekali tekan, suara tidak disimpan. Ada juga tombol untuk menghapus 30 detik terakhir, dan bagian mana pun dari rapat yang sudah selesai bisa dihapus.
- **Catatan pemakaian internet.** Pengaturan menampilkan kapan dan untuk apa Hush memakai internet. Isi rapat tidak pernah dikirim.
- **Pembicara** dipisahkan otomatis dan bisa Anda beri nama.
- **Tindak lanjut** dari semua rapat dalam satu daftar.
- **Transkrip langsung, kalender, deteksi panggilan, dan dikte** ke aplikasi apa pun dengan Ctrl+Alt+Spasi atau pintasan cadangannya (Windows).
- **Impor** audio, video, subtitle, dan teks. **Ekspor** ke Word, PDF, Markdown, dan SRT.
- **Terhubung ke alat lain** lewat server MCP lokal, baris perintah, dan webhook bertanda tangan.

## Memulai

Perlu Windows 10 64-bit, memori 8 GB (nyaman di 16 GB), dan ruang 2,5 sampai 5 GB. GPU tidak wajib. Dukungan macOS sudah ditulis, tetapi belum dicoba di Mac sungguhan.

```powershell
git clone https://github.com/gege010/hush
cd hush
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m hush
```

Saat pertama dibuka, Hush memeriksa perangkat, menyarankan model yang sesuai, dan mengunduhnya sekali. Setelah itu Hush bekerja tanpa internet.

Beri tahu peserta sebelum merekam, dan periksa poin penting lewat menit yang ditautkan, karena model lokal bisa keliru.

Detail model, MCP, dan cara berkontribusi ada di [README bahasa Inggris](README.md). Lisensi MIT.
