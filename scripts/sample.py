"""A made-up meeting for tests, screenshots and checking model quality."""
TALK = """[00:04] Rani · Oke, kita mulai ya. Agenda hari ini peluncuran aplikasi Kebun, targetnya masih pertengahan Januari.
[00:15] Dimas · Dari sisi teknis, fitur pengingat siram sudah selesai. Yang belum itu sinkronisasi offline, masih ada bug kalau pengguna ganti perangkat.
[00:31] Rani · Seberapa parah bug-nya?
[00:35] Dimas · Data tidak hilang, cuma dobel. Saya perkirakan butuh empat hari kerja.
[00:46] Sari · Kalau begitu tanggal lima belas masih aman? Soalnya materi promosi sudah saya jadwalkan mulai tanggal dua belas.
[00:58] Rani · Kita putuskan begini, peluncuran tetap tanggal lima belas Januari, tapi sinkronisasi offline kita keluarkan sebagai versi beta.
[01:12] Dimas · Setuju. Saya selesaikan perbaikan datanya paling lambat hari Jumat.
[01:20] Sari · Untuk harga, survei kemarin menunjukkan pengguna lebih nyaman di dua puluh sembilan ribu per bulan daripada tiga puluh sembilan.
[01:34] Rani · Ambil dua puluh sembilan ribu dulu, kita evaluasi setelah tiga bulan.
[01:42] Sari · Baik. Saya perbarui halaman harga dan kirim drafnya ke tim besok pagi.
[01:52] Dimas · Satu lagi, server kita kuat tidak kalau promosinya ramai? Terakhir uji beban cuma sampai dua ribu pengguna bersamaan.
[02:05] Rani · Belum tahu. Bisa tolong jadwalkan uji beban ulang?
[02:11] Dimas · Bisa, saya jadwalkan minggu depan, tapi saya belum tahu target angkanya berapa.
[02:20] Sari · Saya coba cari proyeksi trafiknya dulu dari kampanye tahun lalu.
[02:29] Rani · Oke. Berarti target angkanya masih menggantung, kita bahas lagi hari Senin. Terima kasih semuanya."""

NOTES = """Peluncuran aplikasi Kebun tetap 15 Januari. Sinkronisasi offline ikut rilis sebagai versi beta karena masih ada data yang dobel saat pengguna ganti perangkat.

## Kesiapan teknis
- Fitur pengingat siram sudah selesai. [00:15]
- Perbaikan data dobel butuh sekitar empat hari kerja. [00:35]
- Uji beban terakhir baru sampai 2.000 pengguna bersamaan. [01:52]

## Harga
- Survei menunjukkan pengguna lebih nyaman di Rp29.000 daripada Rp39.000. [01:20]

## Keputusan
- Peluncuran tetap 15 Januari, sinkronisasi offline berstatus beta. [00:58]
- Harga Rp29.000 per bulan, dievaluasi setelah tiga bulan. [01:34]

## Tindak lanjut
- [x] Selesaikan perbaikan data dobel (Dimas · Jumat) [01:12]
- [ ] Perbarui halaman harga dan kirim drafnya ke tim (Sari · besok pagi) [01:42]
- [ ] Jadwalkan uji beban ulang (Dimas · minggu depan) [02:11]
- [ ] Cari proyeksi trafik dari kampanye tahun lalu (Sari) [02:20]

## Pertanyaan terbuka
- Berapa target pengguna untuk uji beban? [02:29]"""
