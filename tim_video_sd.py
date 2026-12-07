import os
import json
import urllib.request
import urllib.error
import urllib.parse
from datetime import datetime, timezone, timedelta

API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
FILE_ARSIP = "BANK_VIDEO_EDUKASI_SD.md"

def tanya_gemini(prompt):
    if not API_KEY:
        raise RuntimeError("GEMINI_API_KEY kosong atau belum terbaca!")

    if API_KEY.startswith("AQ."):
        host = "https://googleapis.com"
        path = "/v1/publishers/google/models/gemini-2.5-flash:generateContent"
        url = f"{host}{path}?key={API_KEY}"
    else:
        host = "https://googleapis.com"
        path = "/v1beta/models/gemini-2.5-flash:generateContent"
        url = f"{host}{path}?key={API_KEY}"
        
    data = json.dumps({"contents": [{"role": "user", "parts": [{"text": prompt}]}]}).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    
    try:
        with urllib.request.urlopen(req) as response:
            hasil = json.loads(response.read().decode("utf-8"))
            return hasil["candidates"][0]["content"]["parts"][0]["text"].strip()
    except urllib.error.HTTPError as e:
        pesan_error = e.read().decode("utf-8")
        raise RuntimeError(f"HTTP {e.code}: {pesan_error}")
    except Exception as e:
        raise RuntimeError(f"Error Koneksi: {e}")

def cek_judul_lama():
    if not os.path.exists(FILE_ARSIP):
        return ""
    with open(FILE_ARSIP, "r", encoding="utf-8") as f:
        baris = [line.strip() for line in f if line.startswith("## ")]
    return ", ".join(baris[-20:])

def jalankan_tim_video():
    judul_lama = cek_judul_lama()

    # AGEN 1: SUTRADARA KURIKULUM SD
    prompt_1 = f"""Kamu adalah Sutradara Konten Video Edukasi SD di Indonesia (Kurikulum Merdeka).
    Pilih secara acak 1 jenjang kelas (Kelas 1 sampai 6 SD), 1 mata pelajaran (Matematika, IPAS, Bahasa Indonesia, atau Pendidikan Pancasila), dan 1 topik menarik untuk video pendek berdurasi 1-2 menit.
    HINDARI topik berikut karena sudah dibuat: [{judul_lama}].
    Balas HANYA dengan format persis seperti ini tanpa kata tambahan:
    Kelas X - Mata Pelajaran | Judul Video Menarik"""

    hasil_1 = tanya_gemini(prompt_1)
    if not hasil_1 or "|" not in hasil_1:
        raise RuntimeError(f"Agen 1 gagal menghasilkan format topik. Respon: {hasil_1}")

    kelas_mapel, judul_video = [x.strip() for x in hasil_1.split("|", 1)]

    # AGEN 2: PENULIS NASKAH SUARA (VOICE OVER)
    prompt_2 = f"""Kamu adalah Penulis Naskah Video Edukasi Anak SD yang ceria.
    Tulis naskah suara (Voice Over) untuk video [{kelas_mapel}] berjudul "{judul_video}".
    Aturan: Gunakan sapaan hangat ("Halo adik-adik!"), bahasa sederhana ramah anak SD, dan contoh konkret di sekitar rumah. Buat dalam 3 paragraf pendek tanpa simbol aneh agar siap langsung dimasukkan ke aplikasi Text-to-Speech (seperti CapCut/Canva)."""
    naskah_vo = tanya_gemini(prompt_2)

    # AGEN 3: PENGARAH VISUAL & LINK GAMBAR OTOMATIS (2 ADEGAN)
    prompt_3 = f"""Berdasarkan video "{judul_video}" ({kelas_mapel}), buatkan 2 deskripsi gambar ilustrasi kartun 2D anak-anak yang ceria dalam bahasa Inggris (maksimal 12 kata per deskripsi, tanpa tanda baca rumit).
    Balas HANYA dengan format persis seperti ini:
    Deskripsi gambar adegan pembuka | Deskripsi gambar adegan contoh materi"""
    hasil_gambar = tanya_gemini(prompt_3)
    
    link_g1, link_g2 = "", ""
    if hasil_gambar and "|" in hasil_gambar:
        g1, g2 = [x.strip() for x in hasil_gambar.split("|", 1)]
        p1 = urllib.parse.quote(f"cute 2d educational kids cartoon illustration, bright colors, {g1}")
        p2 = urllib.parse.quote(f"cute 2d educational kids cartoon illustration, bright colors, {g2}")
        link_g1 = f"https://pollinations.ai{p1}?width=1080&height=1920&nologo=true"
        link_g2 = f"https://pollinations.ai{p2}?width=1080&height=1920&nologo=true"

    # AGEN 4: PEMBUAT KUIS & PANDUAN ORANG TUA/GURU
    prompt_4 = f"""Untuk video "{judul_video}" ({kelas_mapel}), buatkan:
    1. Satu pertanyaan kuis interaktif untuk akhir video beserta jawabannya.
    2. Dua ide kegiatan praktik sederhana di rumah/kelas untuk orang tua dan guru mendampingi anak belajar topik ini."""
    kuis_tips = tanya_gemini(prompt_4)

    # SIMPAN KE ARSIP MARKDOWN GITHUB
    wib = timezone(timedelta(hours=7))
    waktu = datetime.now(wib).strftime("%d-%m-%Y %H:%M WIB")

    konten_baru = f"""## {kelas_mapel}: {judul_video}
*Diproduksi otomatis pada: {waktu}*

### 🎙️ Naskah Suara (Voice Over)
{naskah_vo}

### 🎨 Aset Gambar Ilustrasi (Klik untuk Buka & Simpan)
* **Adegan 1 (Pembuka):** [Buka Gambar 1]({link_g1})
* **Adegan 2 (Contoh Materi):** [Buka Gambar 2]({link_g2})

### 👨‍👩‍👧‍👦 Kuis Akhir Video & Panduan Orang Tua/Guru
{kuis_tips}

---

"""
    konten_lama = ""
    if os.path.exists(FILE_ARSIP):
        with open(FILE_ARSIP, "r", encoding="utf-8") as f:
            konten_lama = f.read()

    with open(FILE_ARSIP, "w", encoding="utf-8") as f:
        f.write(konten_baru + konten_lama)
    
    print(f"SUKSES! Paket video dibuat: {kelas_mapel} - {judul_video}")

if __name__ == "__main__":
    jalankan_tim_video()
