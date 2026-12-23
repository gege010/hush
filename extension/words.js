const WORDS = {
  title: ["Peserta rapat", "People in this meeting"],
  body: ["Buka panel peserta di tab rapat, lalu tempel kode dari Hush.", "Open the participants panel in the meeting tab, then paste the code from Hush."],
  code: ["Kode dari Hush", "Code from Hush"],
  start: ["Hubungkan", "Connect"],
  stop: ["Putuskan", "Disconnect"],
  idle: ["Belum terhubung.", "Not connected."],
  wrongTab: ["Buka tab rapat Google Meet atau Zoom di web.", "Open the tab with Google Meet or Zoom on the web."],
  wrongCode: ["Kode tidak lengkap. Salin lagi dari Hush.", "The code is incomplete. Copy it from Hush again."],
  connecting: ["Menghubungkan ke Hush", "Connecting to Hush"],
  seen: ["nama terlihat.", "names visible."],
  openPanel: ["Terhubung. Buka panel peserta agar nama terlihat.", "Connected. Open the participants panel to show names."],
  otherRoom: ["Kode ini milik rapat lain.", "This code belongs to another meeting."],
  refused: ["Kode ditolak. Salin kode baru dari Hush.", "The code was refused. Copy a new one from Hush."],
  unreachable: ["Hush tidak terbuka. Buka Hush lalu salin kode baru.", "Hush is not open. Open Hush and copy a new code."],
};
const t = (key) => WORDS[key][navigator.language.startsWith("id") ? 0 : 1];
