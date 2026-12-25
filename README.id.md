<p align="center"><img src="assets/hush.svg" width="84" alt=""></p>
<h1 align="center">Hush</h1>
<p align="center">Catatan rapat yang tidak pernah keluar dari komputer Anda.<br><a href="README.md">English</a></p>

![Beranda Hush](docs/home.id.png)

Hush merekam rapat, menulis transkrip, membedakan pembicara, lalu menyusun catatan dan tindak lanjut. Setelah itu Anda bisa bertanya tentang satu rapat atau semuanya. Semua berjalan di komputer Anda dengan model open-weight. Tidak ada akun, langganan, kunci API, atau bot yang ikut masuk ke rapat.

![Halaman rapat di Hush](docs/meeting.id.png)

## Kemampuan

- **Merekam dua sisi.** Mikrofon Anda dan suara peserta, dari aplikasi rapat apa pun.
- **Catatan yang bisa diperiksa.** Tiap poin menuju menit asalnya. Waktu yang tidak cocok dengan transkrip dibuang.
- **Tanya.** Untuk satu rapat, satu folder, atau semuanya. Jawaban menunjukkan sumbernya.
- **Off the record.** Sekali tekan, suara tidak disimpan. Ada juga tombol untuk menghapus 30 detik terakhir, dan bagian mana pun dari rapat yang sudah selesai bisa dihapus.
- **Catatan pemakaian internet.** Pengaturan menampilkan kapan dan untuk apa Hush memakai internet. Isi rapat tidak pernah dikirim.
- **Pembicara** dipisahkan otomatis, bisa diberi nama, terlihat porsi bicaranya, dan bisa diikuti satu per satu.
- **100 bahasa,** dikenali otomatis, Anda pilih, atau campuran dalam satu rapat. Transkripsi bisa diulang dengan model, bahasa, atau jumlah pembicara lain.
- **Tandai momen** saat mendengarkan, lalu kembali ke sana nanti.
- **Gaya catatan buatan sendiri** di samping yang bawaan.
- **Tindak lanjut** dari semua rapat dalam satu daftar.
- **Makin mengenal Anda.** Beri nama pembicara dan, dengan izinnya, Hush mengenali suara itu di rapat berikutnya. Perbaiki kata yang salah dengar sekali saja: judul, transkrip, dan catatan ikut berubah, dan kata itu masuk kosakata.
- **Dihapus berarti hilang.** Yang dihapus permanen juga hilang dari catatan, jawaban, indeks pencarian, dan salinan pengaman milik Hush. Hanya file cadangan yang Anda buat sendiri yang tetap menyimpannya.
- **Tidak ada yang hilang karena salah tekan.** Rapat yang dihapus menunggu 30 hari di Sampah. Satu file mencadangkan semuanya dan memulihkannya di komputer lain.
- **Rapatnya ternyata belum selesai?** Lanjutkan merekam di rapat yang sama. Nama pembicara dan koreksi Anda tetap ada. Kalau komputer tertidur, rekaman berlanjut saat bangun.
- **Transkrip yang enak dibaca.** "Em" dan kata yang terulang disembunyikan, bukan dibuang. Cari kata dengan `Ctrl+F`, dan pindahkan satu baris ke pembicara yang benar.
- **Catatan di folder Anda.** Hush bisa menyimpan file Markdown untuk setiap rapat di folder pilihan Anda, misalnya vault Obsidian.
- **Pintasan dari aplikasi mana pun** (Windows): mulai atau selesai dengan `Ctrl+Alt+Shift+R`, off the record dengan `O`, hapus 30 detik terakhir dengan `H`. Hush juga bisa bersembunyi saat Anda berbagi layar.
- **Mengikuti Anda.** Ganti headset di tengah rapat dan rekaman tetap berjalan. Rekaman suara bisa terhapus sendiri setelah 7, 30, atau 90 hari, sedangkan teksnya tetap ada.
- **Transkrip langsung, kalender, deteksi panggilan, dan dikte** ke aplikasi apa pun dengan Ctrl+Alt+Spasi atau pintasan cadangannya (Windows).
- **Memberi tahu sebelum terlambat.** Saat merekam, Hush memperingatkan kalau tidak ada suara yang masuk, penyimpanan penuh, atau mikrofon terlepas, juga ketika jendela lain sedang di depan.
- **Kalender yang mengisi.** Rekaman memakai judul dan nama undangan dari rapat yang dijadwalkan saat itu, dan Hush mengingatkan ketika rapatnya mulai.
- **Tidak mengganggu.** Tutup jendelanya dan Hush menunggu di dekat jam, siap menawarkan rekaman saat panggilan dimulai. Ini bisa dimatikan.
- **Impor** audio, video, subtitle, dan teks. **Ekspor** ke Word, PDF, Markdown, SRT, dan halaman web.
- **Terhubung ke alat lain** lewat server MCP lokal, baris perintah (`Hush.exe --record` dan `--finish` juga bisa), tautan ke rapat, dan webhook bertanda tangan.

## Atur sesuai selera

![Enam ruang](docs/rooms.png)

Ada enam ruang, masing-masing dengan siang dan malam. Geser lampu ke warna apa pun, pilih bentuk garis, huruf dan ukuran catatan, serta sidebar lebar atau ramping. Tekan `Ctrl+K` untuk mencari rapat, bertanya, atau menjalankan perintah.

## Memulai

Unduh `Hush-Setup.exe` (72 MB) dari [rilis terbaru](https://github.com/gege010/hush/releases/latest), lalu buka. Tidak perlu akses administrator, dan setelah itu Hush memperbarui dirinya sendiri. Aplikasi belum bertanda tangan digital, jadi Windows mungkin menampilkan peringatan biru: pilih **Info selengkapnya**, lalu **Tetap jalankan**.

**Linux** (Ubuntu 22.04 atau Debian 12 ke atas): unduh `Hush-linux-amd64.deb`, lalu jalankan `sudo apt install ./Hush-linux-amd64.deb`. Suara mikrofon dan peserta direkam lewat PulseAudio atau PipeWire. Dikte dan pembaruan dari dalam aplikasi baru ada di Windows.

Perlu Windows 10 64-bit atau Ubuntu 22.04, memori 8 GB (nyaman di 16 GB), dan ruang 2,5 sampai 5 GB. GPU tidak wajib. Dukungan macOS sudah ditulis, tetapi belum dicoba di Mac sungguhan.

Untuk menjalankan dari kode sumber dengan Python 3.11:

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
