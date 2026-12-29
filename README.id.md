<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/head-dark.id.svg">
    <img src="docs/head-light.id.svg" alt="Hush. Catatan rapat yang tidak pernah keluar dari komputer Anda.">
  </picture>
</h1>

<p align="center">
  <b>Unduh untuk <a href="https://github.com/gege010/hush/releases/latest/download/Hush-Setup.exe">Windows</a>, <a href="https://github.com/gege010/hush/releases/latest/download/Hush-macOS-arm64.dmg">macOS</a>, atau <a href="https://github.com/gege010/hush/releases/latest/download/Hush-linux-amd64.deb">Linux</a></b>
  &nbsp;&nbsp; <a href="#memasang">Cara memasang</a>
  &nbsp;&nbsp; <a href="README.md">English</a>
</p>

<p align="center">
  <a href="https://github.com/gege010/hush/actions/workflows/check.yml"><img src="https://github.com/gege010/hush/actions/workflows/check.yml/badge.svg?branch=main" alt="Status tes"></a>
  <a href="https://github.com/gege010/hush/releases/latest"><img src="https://img.shields.io/github/v/release/gege010/hush?label=rilis&color=0b6b4b" alt="Rilis terbaru"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/gege010/hush?label=lisensi&color=0b6b4b" alt="Lisensi MIT"></a>
</p>

Hush merekam rapat Anda, menuliskan siapa mengatakan apa, lalu menyusunnya menjadi catatan dan tindak lanjut. Setelah itu Anda bisa bertanya tentang satu rapat atau semuanya. Semua berjalan di komputer Anda dengan model open-weight. Gratis, tanpa akun, langganan, kunci API, atau bot yang ikut masuk ke rapat.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/meeting-dark.id.webp">
  <img src="docs/meeting-light.id.webp" alt="Rapat yang sudah selesai di Hush: suara sebagai garis berwarna, catatan dengan waktu bertautan di kiri, transkrip di kanan">
</picture>

## Catatan yang bisa diperiksa

Model lokal bisa keliru, jadi Hush menunjukkan dasarnya. Setiap poin di catatan bertaut ke menit asalnya: klik, lalu dengarkan apa yang sebenarnya dikatakan. Waktu yang tidak cocok dengan baris di transkrip dibuang.

<table>
  <tr>
    <td width="50%" valign="top">
      <picture>
        <source media="(prefers-color-scheme: dark)" srcset="docs/record-dark.id.webp">
        <img src="docs/record-light.id.webp" alt="Merekam rapat, dengan tombol Off the record dan Hapus 30 detik terakhir di bilah bawah">
      </picture>
      <h3>Tidak semua perlu dicatat</h3>
      Tekan <b>Off the record</b> dan suaranya tidak disimpan. Telanjur terucap? <b>Hapus 30 detik terakhir</b>. Bagian mana pun dari rapat yang sudah selesai juga bisa dihapus, dan ikut hilang dari transkrip, catatan, jawaban, dan pencarian.
    </td>
    <td width="50%" valign="top">
      <picture>
        <source media="(prefers-color-scheme: dark)" srcset="docs/ask-dark.id.webp">
        <img src="docs/ask-light.id.webp" alt="Halaman Tanya, dengan dua jawaban dan menit asalnya">
      </picture>
      <h3>Tanya saja, tidak perlu mencari</h3>
      Bertanyalah tentang satu rapat, satu folder, atau semua yang pernah direkam. Setiap jawaban menyebut sumbernya dan membukanya di menit yang tepat. Kalau sesuatu tidak pernah dibahas, Hush mengatakannya.
    </td>
  </tr>
</table>

## Apa yang keluar dari komputer Anda

Rapat Anda tidak. Hush memakai internet hanya untuk hal di bawah ini, dan **Pengaturan, Privasi** mencatat setiap kalinya.

| Untuk | Kapan |
| --- | --- |
| Mengunduh model | Sekali, saat Anda memilihnya |
| Memeriksa versi baru | Bisa dimatikan |
| Membaca kalender | Hanya jika Anda menambahkan tautan kalender |
| Memanggil webhook | Hanya jika Anda memasangnya. Yang dikirim nomor rapat, bukan isinya |

## Dari kata pertama sampai tugas terakhir

**Selama rapat**
- Merekam mikrofon Anda dan suara peserta, dari aplikasi rapat apa pun, dengan transkrip langsung.
- Mengambil judul dan nama undangan dari kalender, dan menawarkan rekaman saat panggilan dimulai.
- Tetap merekam ketika headset diganti, dan memperingatkan kalau tidak ada suara atau penyimpanan penuh.
- Rapatnya ternyata belum selesai? Lanjutkan merekam, dengan nama dan koreksi yang tetap ada.

**Setelah rapat**
- Membedakan pembicara dan menunjukkan porsi bicaranya. Dengan izinnya, suara itu dikenali di rapat berikutnya.
- Memahami 100 bahasa, dikenali otomatis, Anda pilih, atau campuran dalam satu rapat.
- Perbaiki kata yang salah dengar sekali saja: judul, transkrip, dan catatan ikut berubah.
- Mengumpulkan tindak lanjut dari semua rapat dalam satu daftar, dan menulis catatan dengan gaya Anda.

**Selama Anda menyimpannya**
- Ekspor ke Word, PDF, Markdown, SRT, dan halaman web. Impor audio, video, subtitle, dan teks.
- Menyimpan salinan Markdown setiap rapat di folder pilihan Anda, misalnya vault Obsidian.
- Menahan rapat yang dihapus selama 30 hari, dan mencadangkan semuanya ke satu file.
- Bisa menghapus suara setelah 7, 30, atau 90 hari dan tetap menyimpan teksnya.

<details>
<summary><b>Pintasan</b></summary>
<br>

| Tekan | Untuk |
| --- | --- |
| `Ctrl+K` | Mencari rapat, bertanya, atau menjalankan perintah |
| `Ctrl+F` | Mencari kata di transkrip |
| `Ctrl+Alt+Shift+R` | Memulai atau menyelesaikan rekaman, dari aplikasi mana pun (Windows) |
| `Ctrl+Alt+Shift+O` | Off the record, dari aplikasi mana pun (Windows) |
| `Ctrl+Alt+Shift+H` | Menghapus 30 detik terakhir, dari aplikasi mana pun (Windows) |
| `Ctrl+Alt+Spasi` | Mendikte ke aplikasi apa pun, atau pintasan cadangannya (Windows) |

</details>

## Enam ruang, siang dan malam

![Enam tema warna: Ruang baca, Observatorium, Salju turun, Teater, Galeri, dan Pelabuhan](docs/rooms.webp)

Pilih ruang, geser lampunya ke warna apa pun, lalu tentukan bentuk garis dan huruf catatan Anda. Garis di beranda adalah senar: coba sentuh.

## Memasang

| | Unduh | Lalu |
| --- | --- | --- |
| **Windows** 10 atau 11, 64-bit | [Hush-Setup.exe](https://github.com/gege010/hush/releases/latest/download/Hush-Setup.exe), 76 MB | Buka. Tidak perlu akses administrator, dan Hush bisa memperbarui dirinya nanti |
| **macOS**, Apple silicon | [Hush-macOS-arm64.dmg](https://github.com/gege010/hush/releases/latest/download/Hush-macOS-arm64.dmg), 114 MB | Seret Hush ke Applications, lalu klik kanan dan pilih **Open** |
| **Linux**, Ubuntu 22.04 atau Debian 12 ke atas | [Hush-linux-amd64.deb](https://github.com/gege010/hush/releases/latest/download/Hush-linux-amd64.deb), 124 MB | `sudo apt install ./Hush-linux-amd64.deb` |

Saat pertama dibuka, Hush memeriksa perangkat Anda, menyarankan model yang sesuai, dan mengunduhnya sekali. Setelah itu Hush bekerja tanpa internet.

> [!NOTE]
> Aplikasi belum bertanda tangan digital, jadi Windows mungkin menampilkan peringatan biru. Pilih **Info selengkapnya**, lalu **Tetap jalankan**.
>
> Versi macOS belum dicoba di Mac sungguhan, dan perlu perangkat audio virtual untuk merekam suara peserta. Dikte, pintasan dari aplikasi mana pun, dan pembaruan dari dalam aplikasi baru ada di Windows. Panggilan dikenali di Windows dan Linux.

| | Minimum | Nyaman |
| --- | --- | --- |
| Memori | 8 GB | 16 GB |
| Penyimpanan | 2,5 GB | 5 GB |
| Kartu grafis | Tidak wajib | GPU Vulkan apa pun dengan 4 GB atau lebih |

Beri tahu peserta sebelum merekam. Aturannya berbeda di tiap tempat, dan bertanya itu sopan.

## Lebih lanjut

Rincian model dan kecepatan, server MCP, baris perintah, menjalankan dari kode sumber, dan cara berkontribusi ada di [README bahasa Inggris](README.md#under-the-hood). Menemukan masalah? [Buat laporan](https://github.com/gege010/hush/issues).

Hush berlisensi [MIT](LICENSE). Huruf Instrument Sans memakai [SIL Open Font License](assets/instrumentsans-OFL.txt).
