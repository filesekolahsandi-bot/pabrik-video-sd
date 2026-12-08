import os
import re
import time
import urllib.request
import urllib.parse
from datetime import datetime, timezone, timedelta
from google import genai
from gtts import gTTS
from PIL import Image, ImageDraw
from moviepy import ImageClip, AudioFileClip, concatenate_videoclips

API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
FILE_ARSIP = "BANK_VIDEO_EDUKASI_SD.md"
FOLDER_VIDEO = "video_siap_download"

client = genai.Client(api_key=API_KEY)

def tanya_gemini(prompt):
    # Mencoba ulang otomatis hingga 5 kali jika server Google sedang penuh (503)
    daftar_model = ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-2.5-flash"]
    
    for percobaan in range(5):
        model_pilihan = daftar_model[percobaan % len(daftar_model)]
        try:
            response = client.models.generate_content(
                model=model_pilihan,
                contents=prompt,
            )
            return response.text.strip()
        except Exception as e:
            print(f"Percobaan {percobaan + 1} ({model_pilihan}) tertunda: {e}")
            time.sleep(8) # Tunggu 8 detik lalu coba lagi otomatis
            
    raise RuntimeError("Server AI sedang sangat sibuk setelah 5 kali percobaan. Akan dicoba otomatis pada jadwal berikutnya.")

def cek_judul_lama():
    if not os.path.exists(FILE_ARSIP):
        return ""
    with open(FILE_ARSIP, "r", encoding="utf-8") as f:
        baris = [line.strip() for line in f if line.startswith("## ")]
    return ", ".join(baris[-20:])

def unduh_atau_buat_gambar(prompt_en, nama_file):
    p = urllib.parse.quote(f"cute 2d educational kids cartoon illustration, bright colors, {prompt_en}")
    url = f"https://pollinations.ai{p}?width=1080&height=1920&nologo=true"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=45) as resp:
            with open(nama_file, "wb") as f:
                f.write(resp.read())
        img = Image.open(nama_file).convert("RGB").resize((1080, 1920))
        img.save(nama_file, "JPEG")
        return True
    except Exception as e:
        print(f"Menggunakan gambar cadangan karena server gambar sibuk: {e}")
        img = Image.new("RGB", (1080, 1920), color=(255, 235, 150))
        draw = ImageDraw.Draw(img)
        draw.rectangle([60, 60, 1020, 1860], outline=(255, 140, 0), width=15)
        img.save(nama_file, "JPEG")
        return False

def jalankan_tim_video():
    os.makedirs(FOLDER_VIDEO, exist_ok=True)
    judul_lama = cek_judul_lama()

    # AGEN 1: SUTRADARA KURIKULUM SD
    prompt_1 = f"""Kamu adalah Sutradara Konten Video Edukasi SD di Indonesia (Kurikulum Merdeka).
    Pilih secara acak 1 jenjang kelas (Kelas 1 sampai 6 SD), 1 mata pelajaran (Matematika, IPAS, Bahasa Indonesia, atau Pendidikan Pancasila), dan 1 topik menarik untuk video pendek berdurasi sekitar 45-60 detik.
    HINDARI topik berikut karena sudah dibuat: [{judul_lama}].
    Balas HANYA dengan format persis seperti ini tanpa kata tambahan:
    Kelas X - Mata Pelajaran | Judul Video Menarik"""

    hasil_1 = tanya_gemini(prompt_1)
    if not hasil_1 or "|" not in hasil_1:
        raise RuntimeError(f"Agen 1 gagal menentukan topik. Respon: {hasil_1}")

    kelas_mapel, judul_video = [x.strip() for x in hasil_1.split("|", 1)]

    # AGEN 2: PENULIS NASKAH SUARA (VOICE OVER)
    prompt_2 = f"""Kamu adalah Penulis Naskah Video Edukasi Anak SD yang ceria.
    Tulis naskah suara (Voice Over) untuk video [{kelas_mapel}] berjudul "{judul_video}".
    Aturan wajib:
    - Panjang sekitar 80 sampai 110 kata saja agar durasi video pas 45-60 detik.
    - Gunakan sapaan hangat ("Halo adik-adik!"), bahasa sederhana ramah anak SD, dan contoh konkret di rumah.
    - Tulis dalam paragraf mengalir biasa TANPA simbol bintang, pagar, tanda kurung, atau keterangan adegan agar enak dibacakan mesin suara."""
    naskah_vo = tanya_gemini(prompt_2).replace("*", "").replace("#", "")

    # AGEN 3: PENGARAH VISUAL (3 ADEGAN)
    prompt_3 = f"""Berdasarkan video "{judul_video}" ({kelas_mapel}), buatkan 3 deskripsi gambar ilustrasi kartun 2D anak-anak yang ceria dalam bahasa Inggris (maksimal 10 kata per deskripsi, tanpa tanda baca rumit).
    Balas HANYA dengan format persis seperti ini:
    Deskripsi gambar adegan pembuka | Deskripsi gambar adegan inti | Deskripsi gambar adegan penutup"""
    hasil_gambar = tanya_gemini(prompt_3)
    
    deskripsi_gambar = ["happy indonesian elementary students learning together", "colorful educational school illustration", "smiling teacher and kids celebrating learning"]
    if hasil_gambar and hasil_gambar.count("|") >= 2:
        bagian_g = [x.strip() for x in hasil_gambar.split("|")[:3]]
        deskripsi_gambar = bagian_g

    # AGEN 4: PEMBUAT KUIS & PANDUAN ORANG TUA/GURU
    prompt_4 = f"""Untuk video "{judul_video}" ({kelas_mapel}), buatkan:
    1. Satu pertanyaan kuis interaktif beserta jawabannya untuk ditulis di deskripsi/grup WA.
    2. Dua ide kegiatan praktik sederhana di rumah/kelas untuk orang tua dan guru mendampingi anak belajar topik ini."""
    kuis_tips = tanya_gemini(prompt_4)

    # TAHAP PRODUKSI AUDIO (SUARA NARATOR)
    print("Membuat audio narator bahasa Indonesia...")
    file_audio = "temp_suara.mp3"
    tts = gTTS(text=naskah_vo, lang="id", slow=False)
    tts.save(file_audio)
    klip_audio = AudioFileClip(file_audio)
    durasi_total = klip_audio.duration

    # TAHAP PRODUKSI GAMBAR & RENDER VIDEO .MP4
    print("Mengunduh gambar ilustrasi dan merender video MP4...")
    file_gambar_list = []
    for i, desk in enumerate(deskripsi_gambar):
        nama_img = f"temp_img_{i}.jpg"
        unduh_atau_buat_gambar(desk, nama_img)
        file_gambar_list.append(nama_img)

    durasi_per_gambar = durasi_total / len(file_gambar_list)
    klip_gambar = [ImageClip(img).with_duration(durasi_per_gambar) for img in file_gambar_list]
    
    video_gabungan = concatenate_videoclips(klip_gambar, method="compose")
    video_final = video_gabungan.with_audio(klip_audio)

    wib = timezone(timedelta(hours=7))
    waktu_str = datetime.now(wib).strftime("%Y%m%d_%H%M")
    waktu_baca = datetime.now(wib).strftime("%d-%m-%Y %H:%M WIB")
    
    judul_bersih = re.sub(r'[^a-zA-Z0-9]+', '_', f"{kelas_mapel}_{judul_video}").strip('_')[:50]
    nama_file_mp4 = f"{waktu_str}_{judul_bersih}.mp4"
    path_output_mp4 = os.path.join(FOLDER_VIDEO, nama_file_mp4)

    video_final.write_videofile(
        path_output_mp4,
        fps=24,
        codec="libx264",
        audio_codec="aac",
        logger=None
    )

    klip_audio.close()
    video_final.close()
    if os.path.exists(file_audio):
        os.remove(file_audio)
    for img in file_gambar_list:
        if os.path.exists(img):
            os.remove(img)

    konten_baru = f"""## {kelas_mapel}: {judul_video}
*Diproduksi otomatis pada: {waktu_baca}*

* 🎬 **File Video Siap Download:** [`{nama_file_mp4}`](./{FOLDER_VIDEO}/{nama_file_mp4})

### 🎙️ Naskah Suara (Voice Over)
{naskah_vo}

### 👨‍👩‍👧‍👦 Kuis & Panduan Orang Tua/Guru
{kuis_tips}

---

"""
    konten_lama = ""
    if os.path.exists(FILE_ARSIP):
        with open(FILE_ARSIP, "r", encoding="utf-8") as f:
            konten_lama = f.read()

    with open(FILE_ARSIP, "w", encoding="utf-8") as f:
        f.write(konten_baru + konten_lama)
    
    print(f"SUKSES RENDER VIDEO! File tersimpan di: {path_output_mp4}")

if __name__ == "__main__":
    jalankan_tim_video()
