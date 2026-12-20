import os
import re
from datetime import datetime
import google.generativeai as genai

# 1. Konfigurasi Gemini API
api_key = os.environ.get("GEMINI_API_KEY")
genai.configure(api_key=api_key)
model = genai.GenerativeModel("gemini-2.5-flash")

file_bank = "BANK_VIDEO_EDUKASI_SD.md"

# 2. Tentukan urutan kelas otomatis: 6 -> 5 -> 4 -> 3 -> 2 -> 1 -> ulang ke 6
urutan_kelas = [6, 5, 4, 3, 2, 1]
kelas_target = 6

if os.path.exists(file_bank):
    with open(file_bank, "r", encoding="utf-8") as f:
        isi_lama = f.read()
    # Cari tag kelas terakhir yang pernah dibuat
    riwayat_kelas = re.findall(r"\[TARGET_KELAS:\s*(\d)\]", isi_lama)
    if riwayat_kelas:
        kelas_terakhir = int(riwayat_kelas[-1])
        idx = urutan_kelas.index(kelas_terakhir)
        kelas_target = urutan_kelas[(idx + 1) % len(urutan_kelas)]

# 3. Prompt khusus YouTube Edukasi SD (1 Narator, 5-7 Menit, Kurikulum Merdeka)
prompt = f"""
Kamu adalah guru SD kreatif dan pembuat konten pendidikan YouTube terbaik di Indonesia.
Buatlah 1 naskah video pembelajaran YouTube lengkap untuk **Kelas {kelas_target} SD (Kurikulum Merdeka)**.

ATURAN WAJIB:
1. **Satu Narator Tunggal:** HANYA gunakan 1 suara narator (Guru/Pembawa Acara yang ramah, hangat, dan antusias). JANGAN ada dialog Kakak dan Adik.
2. **Durasi 5 - 7 Menit:** Total ucapan narator harus panjang, mendalam, dan mengalir seperti bercerita di kelas (sekitar 750 - 950 kata, terbagi ke dalam 15 sampai 18 adegan).
3. **Bahasa Mudah Dipahami Siswa Kelas {kelas_target} SD:** Gunakan contoh nyata sehari-hari, analogi sederhana, pertanyaan pemantik kepada penonton, dan kuis interaktif singkat di tengah atau akhir video.
4. **Tanpa Kata Asing Sulit:** Gunakan istilah Bahasa Indonesia yang natural dan mudah diucapkan oleh mesin suara (hindari singkatan atau kata Inggris yang sulit dieja).

FORMAT OUTPUT HARUS PERSIS SEPERTI INI:

# Judul Video YouTube: [Tulis Judul yang Menarik Klik & Ramah Pencarian YouTube]
[TARGET_KELAS: {kelas_target}]
Tanggal Produksi: {datetime.now().strftime('%Y-%m-%d %H:%M')}

## Deskripsi YouTube & Panduan Orang Tua/Guru
(Tulis ringkasan materi, tujuan pembelajaran Kurikulum Merdeka, ide aktivitas pendampingan untuk orang tua di rumah & guru di kelas, serta tagar YouTube relevan)

## 🎬 Panduan Merakit Animasi di Canva (15-18 Adegan)

Adegan 1 (Menit 00:00) — Suara: NARATOR
* Teks Kotak Biru Canva: [Poin 1] • [Poin 2] • [Poin 3]
* Cari Elemen di Canva: [kata kunci ilustrasi bahasa Inggris]
* Ucapan: "[Tulis kalimat pembuka yang hangat dan memancing rasa ingin tahu siswa sekitar 45-60 kata]"

(Lanjutkan sampai Adegan 15 atau 18 hingga total durasi mencapai 5-7 menit, ditutup dengan kesimpulan, kuis singkat untuk dijawab di kolom komentar, dan salam penutup).
"""

response = model.generate_content(prompt)
hasil_naskah = response.text

# 4. Simpan ke BANK_VIDEO_EDUKASI_SD.md
pemisah = "\n\n" + ("=" * 60) + "\n\n"
with open(file_bank, "a", encoding="utf-8") as f:
    f.write(pemisah + hasil_naskah)

print(f"✅ Berhasil membuat naskah Kelas {kelas_target} SD berdurasi 5-7 menit!")
