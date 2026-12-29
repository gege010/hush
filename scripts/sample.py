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

TALK_EN = """[00:04] Rani · All right, let's start. Today is about the launch of the Kebun app, still planned for the middle of January.
[00:15] Dimas · On the technical side the watering reminder is done. Offline sync is not: there is still a bug when people change phones.
[00:31] Rani · How bad is it?
[00:35] Dimas · Nothing gets lost, it only shows up twice. I think it needs four working days.
[00:46] Sari · So is the fifteenth still safe? I have the promotion planned from the twelfth.
[00:58] Rani · Let's decide it like this: we launch on the fifteenth of January, and offline sync ships as a beta.
[01:12] Dimas · Agreed. I will finish the data repair by Friday.
[01:20] Sari · On the price, the survey says people are happier with four dollars a month than with six.
[01:34] Rani · Four dollars it is, and we look at it again after three months.
[01:42] Sari · Good. I will update the pricing page and send the team a draft tomorrow morning.
[01:52] Dimas · One more thing, can our server take a busy launch? The last load test stopped at two thousand people at once.
[02:05] Rani · I don't know. Could you plan another load test?
[02:11] Dimas · Yes, next week, but I don't know which number we should aim for.
[02:20] Sari · I will look up the traffic from last year's campaign first.
[02:29] Rani · Fine. So the target is still open, and we come back to it on Monday. Thank you, everyone."""

NOTES_EN = """The Kebun app launches on 15 January. Offline sync ships as a beta, because data still shows up twice when people change phones.

## Technical state
- The watering reminder is done. [00:15]
- Repairing the doubled data needs about four working days. [00:35]
- The last load test stopped at 2,000 people at once. [01:52]

## Price
- The survey says people are happier with $4 than with $6. [01:20]

## Decisions
- Launch stays on 15 January, with offline sync as a beta. [00:58]
- $4 a month, looked at again after three months. [01:34]

## Action items
- [x] Finish the data repair (Dimas · Friday) [01:12]
- [ ] Update the pricing page and send the team a draft (Sari · tomorrow morning) [01:42]
- [ ] Plan another load test (Dimas · next week) [02:11]
- [ ] Look up the traffic from last year's campaign (Sari) [02:20]

## Open questions
- How many people should the load test aim for? [02:29]"""
