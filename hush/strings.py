"""Every word in the interface: key -> (Indonesian, English)."""
TEXT = {
    # navigation
    "home": ("Beranda", "Home"), "all_meetings": ("Semua rapat", "All meetings"), "tasks": ("Tindak lanjut", "Action items"),
    "ask_all": ("Tanya", "Ask"), "settings": ("Pengaturan", "Settings"), "folders": ("Folder", "Folders"), "search": ("Cari rapat", "Search meetings"),
    "record": ("Mulai rekam", "Start recording"), "import": ("Impor file", "Import a file"), "blank": ("Catatan kosong", "Blank note"),
    "back_to_recording": ("Kembali ke rekaman", "Back to recording"),
    # home
    "quiet_title": ("Hening. Tidak ada yang direkam.", "Quiet. Nothing is being recorded."),
    "quiet_body": ("Garis ini datar karena mikrofon mati. Mulai merekam dan ia akan bergerak mengikuti percakapan.",
                   "This line is flat because the microphone is off. Start recording and it moves with the conversation."),
    "upcoming": ("Berikutnya", "Coming up"), "recent": ("Terakhir", "Recent"), "see_all": ("Lihat semua", "See all"),
    "join_record": ("Gabung dan rekam", "Join and record"), "empty_home": ("Rapat pertama Anda akan muncul di sini.", "Your first meeting will appear here."),
    "empty_search": ("Tidak ada rapat yang cocok.", "No meetings match."), "today": ("Hari ini", "Today"), "yesterday": ("Kemarin", "Yesterday"),
    "paste_link": ("Tempel tautan rapat", "Paste a meeting link"),
    # recording
    "new_meeting": ("Rapat baru", "New meeting"), "recording": ("Merekam", "Recording"), "paused": ("Dijeda", "Paused"),
    "off_record": ("Off the record", "Off the record"), "back_on": ("Rekam lagi", "Back on the record"),
    "off_record_on": ("Off the record. Suara ini tidak disimpan.", "Off the record. This sound is not being saved."),
    "hush_30": ("Hapus 30 detik terakhir", "Hush the last 30 seconds"), "hushed_30": ("30 detik terakhir dihapus dari rekaman.", "The last 30 seconds are gone from the recording."),
    "play": ("Putar", "Play"), "more": ("Lainnya", "More"), "jump": ("Buka di rapat", "Open in the meeting"),
    "pause": ("Jeda", "Pause"), "resume": ("Lanjutkan", "Resume"), "finish": ("Selesai", "Finish"), "jot": ("Tulis poin penting. Hush memakainya saat menyusun catatan.",
                                                                                                "Jot down what matters. Hush uses it when writing the notes."),
    "live_wait": ("Mendengarkan. Kata pertama muncul setelah jeda bicara.", "Listening. The first words appear after a pause in speech."),
    "live_off": ("Transkrip langsung nonaktif. Hush menyalin percakapan setelah rapat selesai.", "Live transcript is off. Hush transcribes when the meeting ends."),
    "my_notes": ("Catatan saya", "My notes"), "microphone": ("Mikrofon", "Microphone"), "call_audio": ("Suara peserta", "Call audio"), "none": ("Tidak direkam", "Not recorded"),
    "live_transcript": ("Transkrip langsung", "Live transcript"), "consent": ("Beri tahu peserta bahwa Anda merekam.", "Let people know you are recording."),
    "me": ("Saya", "Me"), "them": ("Peserta", "Them"), "speaker": ("Pembicara", "Speaker"),
    # meeting
    "notes": ("Catatan", "Notes"), "transcript": ("Transkrip", "Transcript"), "ask": ("Tanya", "Ask"), "people": ("Peserta", "People"),
    "write_notes": ("Susun catatan", "Write notes"), "rewrite_notes": ("Susun ulang", "Rewrite"), "transcribe": ("Transkripsikan", "Transcribe"),
    "transcribe_again": ("Transkripsikan ulang", "Transcribe again"), "edit": ("Edit", "Edit"), "done": ("Selesai", "Done"), "copy": ("Salin", "Copy"), "copied": ("Disalin.", "Copied."),
    "export": ("Ekspor", "Export"), "exported": ("File tersimpan.", "File saved."), "delete": ("Hapus", "Delete"), "cancel": ("Batal", "Cancel"), "move_to": ("Pindahkan ke folder", "Move to folder"),
    "no_folder": ("Tanpa folder", "No folder"), "new_folder": ("Folder baru", "New folder"), "folder_name": ("Nama folder", "Folder name"),
    "delete_title": ("Hapus rapat ini?", "Delete this meeting?"), "delete_body": ("Rekaman, transkrip, dan catatannya dihapus permanen dari komputer ini.", "Its recording, transcript and notes are permanently deleted from this computer."),
    "stale": ("Sebagian rapat dihapus setelah catatan ini dibuat. Susun ulang agar catatan ikut bersih.", "Part of the meeting was hushed after these notes were written. Rewrite them so they match."),
    "empty_notes": ("Belum ada catatan.", "No notes yet."), "empty_notes_body": ("Hush membaca transkrip di komputer ini dan menandai menit asal setiap poin.", "Hush reads the transcript on this computer and marks the minute each point came from."),
    "empty_transcript_view": ("Belum ada transkrip.", "No transcript yet."), "hush_line": ("Hapus bagian ini", "Hush this part"),
    "hush_title": ("Hapus bagian ini selamanya?", "Hush this part for good?"), "hush_body": ("Suaranya diganti hening dan teksnya dihapus. Tidak bisa dibatalkan.", "Its sound becomes silence and its text is deleted. This cannot be undone."),
    "hush_verb": ("Hapus selamanya", "Hush it"), "hushed": ("Bagian itu sudah hening.", "That part is now silent."), "rename_speaker": ("Ganti nama pembicara", "Rename speaker"), "rename": ("Ganti nama", "Rename"),
    "ask_hint": ("Tanyakan apa saja tentang rapat ini", "Ask anything about this meeting"), "ask_all_hint": ("Tanyakan apa saja tentang semua rapat Anda", "Ask anything about all your meetings"),
    "ask_empty": ("Jawaban disertai menit asalnya. Klik untuk mendengarnya.", "Answers come with the minute they are from. Click one to hear it."),
    "ask_all_empty": ("Hush mencari di semua rapat, lalu menunjukkan sumber jawabannya.", "Hush looks through every meeting and shows where the answer came from."),
    "suggest_1": ("Apa yang diputuskan?", "What was decided?"), "suggest_2": ("Apa langkah berikutnya?", "What are the next steps?"), "suggest_3": ("Apa yang masih belum jelas?", "What is still unclear?"),
    "clear_chat": ("Bersihkan percakapan", "Clear conversation"), "language": ("Bahasa catatan", "Notes language"), "auto": ("Ikuti rapat", "Match the meeting"), "template": ("Gaya catatan", "Notes style"),
    "people_hint": ("Hubungkan tab Google Meet atau Zoom untuk mengambil nama peserta yang terlihat.", "Connect a Google Meet or Zoom tab to collect the names shown there."), "connect_tab": ("Hubungkan tab", "Connect tab"),
    "pair_body": ("Pasang ekstensi Hush di Chrome atau Edge, buka panel peserta di tab rapat, lalu tempel kode ini di ekstensi.", "Install the Hush extension in Chrome or Edge, open the participants panel in the meeting tab, then paste this code into the extension."),
    "open_extension": ("Buka folder ekstensi", "Open extension folder"), "disconnect": ("Putuskan", "Disconnect"), "meeting_link": ("Tautan rapat", "Meeting link"), "show_files": ("Tampilkan file audio", "Show audio files"),
    # tasks
    "tasks_empty": ("Tidak ada tindak lanjut terbuka.", "No open action items."), "tasks_empty_body": ("Tugas yang disebut dalam rapat terkumpul di sini.", "Tasks people take on in meetings collect here."), "show_done": ("Tampilkan yang selesai", "Show completed"),
    # states and jobs
    "s_recording": ("Merekam", "Recording"), "s_waiting": ("Menunggu giliran", "Waiting"), "s_transcribing": ("Menyalin percakapan", "Transcribing"), "s_writing": ("Menyusun catatan", "Writing notes"),
    "s_failed": ("Belum selesai", "Not finished"), "s_answering": ("Mencari jawaban", "Looking for the answer"), "s_loading": ("Menyiapkan model", "Getting the model ready"), "stop": ("Hentikan", "Stop"),
    # setup
    "setup_title": ("Siapkan Hush", "Set up Hush"), "setup_body": ("Hush memakai model terbuka yang berjalan di komputer ini. Unduh sekali, lalu semuanya bekerja tanpa internet.", "Hush uses open models that run on this computer. Download them once and everything works offline."),
    "setup_get": ("Unduh dan siapkan", "Download and set up"), "setup_later": ("Nanti saja", "Not now"), "setup_picked": ("Dipilih untuk komputer dengan memori {0} GB.", "Picked for a computer with {0} GB of memory."),
    "setup_banner": ("Model AI belum lengkap", "AI models are not set up yet"), "setup_open": ("Siapkan", "Set up"),
    "job_speech": ("Mengubah suara jadi teks", "Turns speech into text"), "job_notes": ("Menulis catatan dan menjawab", "Writes notes and answers"), "job_voices": ("Membedakan pembicara", "Tells speakers apart"), "job_engine": ("Menjalankan model", "Runs the models"),
    # settings
    "general": ("Umum", "General"), "models": ("Model", "Models"), "recording_tab": ("Rekaman", "Recording"), "privacy": ("Privasi", "Privacy"), "connections": ("Koneksi", "Connections"),
    "ui_language": ("Bahasa aplikasi", "App language"), "appearance": ("Tampilan", "Appearance"), "system": ("Ikuti sistem", "Match system"), "light": ("Terang", "Light"), "dark": ("Gelap", "Dark"),
    "your_name": ("Nama Anda di transkrip", "Your name in transcripts"), "auto_notes": ("Susun catatan otomatis setelah rapat", "Write notes automatically after a meeting"),
    "speech_model": ("Model transkripsi", "Transcription model"), "notes_model": ("Model catatan dan Tanya", "Notes and Ask model"), "download": ("Unduh", "Download"), "use": ("Pakai", "Use"), "in_use": ("Dipakai", "In use"),
    "great": ("Cocok untuk komputer ini", "Suits this computer"), "ok": ("Bisa berjalan di komputer ini", "Runs on this computer"), "heavy": ("Berat untuk komputer ini", "Heavy for this computer"), "remove": ("Hapus", "Remove"),
    "spoken_language": ("Bahasa yang diucapkan", "Spoken language"), "auto_detect": ("Deteksi otomatis", "Detect automatically"), "vocabulary": ("Kosakata khusus", "Custom vocabulary"),
    "vocabulary_hint": ("Nama orang, produk, dan istilah, pisahkan dengan koma", "Names, products and terms, separated by commas"), "diarize": ("Bedakan pembicara dari suaranya", "Tell speakers apart by voice"),
    "detect": ("Tawarkan merekam saat rapat dimulai", "Offer to record when a call starts"), "auto_stop": ("Selesaikan rekaman saat rapat berakhir", "Finish the recording when the call ends"),
    "keep_audio": ("Simpan audio setelah ditranskripsi", "Keep audio after transcribing"), "dictation": ("Dikte di aplikasi apa pun", "Dictate into any app"),
    "dictation_hint": ("Tekan {0}, bicara, lalu tekan lagi. Hush mengetik di posisi kursor.", "Press {0}, speak, then press it again. Hush types where your cursor is."),
    "privacy_title": ("Isi rapat tidak pernah keluar dari komputer ini.", "What you say never leaves this computer."),
    "privacy_body": ("Daftar ini mencatat setiap kali Hush memakai internet dan alasannya.", "This list records every time Hush used the internet, and why."), "ledger_empty": ("Hush belum pernah memakai internet.", "Hush has not used the internet."),
    "model_download": ("Mengunduh model", "Downloaded a model"), "calendar": ("Membaca kalender Anda", "Read your calendar"), "webhook": ("Memberi tahu webhook Anda", "Notified your webhook"),
    "open_library": ("Buka folder pustaka", "Open library folder"), "calendar_address": ("Alamat kalender privat", "Private calendar address"), "calendar_hint": ("Tautan iCal dari Google, Outlook, atau Apple", "The iCal link from Google, Outlook or Apple"),
    "calendar_file": ("Buka file .ics", "Open an .ics file"), "save": ("Simpan", "Save"), "mcp_title": ("Hubungkan ke asisten AI", "Connect an AI assistant"),
    "mcp_body": ("Tambahkan ini sebagai server MCP lokal. Asisten hanya bisa membaca, dan mungkin mengirim yang dibacanya ke layanannya sendiri.", "Add this as a local MCP server. The assistant can only read, and may send what it reads to its own service."), "copy_config": ("Salin konfigurasi", "Copy configuration"),
    "webhook_title": ("Webhook saat catatan siap", "Webhook when notes are ready"), "webhook_secret_hint": ("Rahasia, berlaku sampai Hush ditutup", "Secret, kept until Hush closes"),
    # prompts
    "call_started": ("{0} sedang berlangsung", "{0} call in progress"), "call_record": ("Rekam", "Record"), "call_ended": ("Rapat sudah selesai?", "Has the call ended?"), "keep_going": ("Terus rekam", "Keep recording"), "dismiss": ("Tutup", "Dismiss"),
    "dictating": ("Mendengarkan", "Listening"), "typing": ("Menulis", "Writing"), "close_title": ("Rekaman masih berjalan", "Still recording"), "close_body": ("Selesaikan rekaman dan tutup Hush? Transkripnya dibuat saat Hush dibuka lagi.", "Finish the recording and close Hush? It is transcribed the next time you open Hush."), "close_yes": ("Selesaikan dan tutup", "Finish and close"),
    # templates
    "tpl_general": ("Umum", "General"), "tpl_standup": ("Stand-up", "Stand-up"), "tpl_retro": ("Retrospektif", "Retrospective"), "tpl_client": ("Klien", "Client"), "tpl_interview": ("Wawancara", "Interview"),
    "tpl_project": ("Rencana proyek", "Project plan"), "tpl_lecture": ("Kuliah", "Lecture"), "tpl_one_on_one": ("Empat mata", "One-on-one"), "tpl_custom": ("Gaya sendiri", "Your own"), "custom_style": ("Jelaskan catatan yang Anda inginkan", "Describe the notes you want"),
    # errors
    "e_no_source": ("Pilih mikrofon atau suara peserta untuk direkam.", "Choose a microphone or call audio to record."), "e_device": ("Perangkat audio tidak bisa dibuka. Periksa izin mikrofon atau pilih perangkat lain.", "The audio device could not be opened. Check microphone permission or choose another device."),
    "e_speech_model_missing": ("Unduh model transkripsi terlebih dahulu.", "Download a transcription model first."), "e_notes_model_missing": ("Unduh model catatan terlebih dahulu.", "Download a notes model first."),
    "e_engine_failed": ("Model berhenti bekerja. Tutup aplikasi berat atau pilih model yang lebih kecil.", "The model stopped. Close heavy apps or choose a smaller model."), "e_notes_incomplete": ("Catatan terpotong. Coba susun ulang.", "The notes were cut short. Try writing them again."),
    "e_too_long": ("Pertanyaan ini terlalu panjang untuk model.", "This question is too long for the model."), "e_empty_transcript": ("Tidak ada percakapan yang bisa dirangkum.", "There is no conversation to summarise."),
    "e_nothing_to_ask": ("Belum ada transkrip untuk dicari.", "There is no transcript to search yet."), "e_no_audio": ("Tidak ditemukan suara di file ini.", "No sound was found in this file."), "e_no_speech": ("Tidak ada ucapan yang terdengar di rekaman ini.", "No speech was heard in this recording."),
    "e_bad_link": ("Gunakan tautan Google Meet, Zoom, Teams, atau Webex.", "Use a Google Meet, Zoom, Teams or Webex link."), "e_bad_room": ("Gunakan tautan Google Meet atau Zoom yang memuat kode rapat.", "Use a Google Meet or Zoom link that includes the meeting code."),
    "e_calendar": ("Kalender tidak bisa dibaca. Periksa alamat atau filenya.", "The calendar could not be read. Check the address or file."), "e_checksum": ("File unduhan rusak. Coba lagi.", "The download was damaged. Try again."),
    "e_network": ("Tidak bisa tersambung. Periksa internet, lalu lanjutkan unduhan.", "Could not connect. Check your internet, then resume the download."), "e_unsupported_platform": ("Mesin AI belum tersedia untuk jenis komputer ini.", "The AI engine is not available for this kind of computer."),
    "e_hotkey": ("Pintasan dikte sedang dipakai aplikasi lain.", "Another app is using the dictation shortcut."), "e_live_missed": ("Sebagian transkrip langsung terlewat. Transkrip akhir akan lengkap.", "Some live text was skipped. The final transcript will be complete."),
    "e_unknown": ("Terjadi masalah: {0}", "Something went wrong: {0}"), "e_webhook": ("Catatan tersimpan, tetapi webhook gagal.", "Notes saved, but the webhook failed."), "e_not_wav": ("Audio rapat ini tidak bisa diubah.", "This meeting's audio cannot be changed."), "e_disk": ("Ruang penyimpanan tidak cukup.", "There is not enough disk space."),
}


def table(language):
    column = 0 if language == "id" else 1
    return {key: pair[column] for key, pair in TEXT.items()}
