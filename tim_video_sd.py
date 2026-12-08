import os
import re
import time
import asyncio
import textwrap
import urllib.request
import urllib.parse
from datetime import datetime, timezone, timedelta
from google import genai
import edge_tts
from PIL import Image, ImageDraw, ImageFont
from moviepy import ImageClip, AudioFileClip, concatenate_videoclips

API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
FILE_ARSIP = "BANK_VIDEO_EDUKASI_SD.md"
FOLDER_VIDEO = "video_youtube_hd"

client = genai.Client(api_key=API_KEY)

def tanya_gemini(prompt):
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
            time.sleep(8)
    raise RuntimeError("Server AI sedang sibuk setelah 5 kali percobaan.")

def cek_judul_lama():
    if not os.path.exists(FILE_ARSIP):
        return ""
    with open(FILE_ARSIP, "r", encoding="utf-8") as f:
        baris = [line.strip() for line in f if line.startswith("## ")]
    return ", ".join(baris[-25:])

def bersihkan_teks_vo(teks):
    teks = re.sub(r'[*#_`~>\[\]]', '', teks)
    teks = re.sub(r'\n+', ' ', teks)
    return teks.strip()

async def buat_suara_manusia(teks, output_mp3):
    # Suara neural Bahasa Indonesia "id-ID-GadisNeural" yang natural seperti manusia
    communicate = edge_tts.Communicate(teks, "id-ID-GadisNeural", rate="-5%", pitch="+2Hz")
    await communicate.save(output_mp3)

def muat_font(ukuran):
    jalur_font = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"
    ]
    for path in jalur_font:
        if os.path.exists(path):
            return ImageFont.truetype(path, ukuran)
    return ImageFont.load_default()

def buat_slide_pembelajaran(nomor_bab, judul_video, judul_bab, poin_layar, prompt_gambar_en, nama_file_out):
    lebar, tinggi = 1280, 720
    kanvas = Image.new("RGB", (lebar, tinggi), color=(245, 250, 255))
    draw = ImageDraw.Draw(kanvas)

    # Header Papan Tulis Edukasi
    draw.rectangle([0, 0, lebar, 95], fill=(25, 118, 210))
    font_judul_atas = muat_font(28)
    font_bab = muat_font(36)
    font_poin = muat_font(26)

    draw.text((40, 30), f"BELAJAR SERU SD  |  {judul_video[:55]}", fill=(255, 255, 255), font=font_judul_atas)

    # Kotak Materi di Sisi Kiri
    draw.rounded_rectangle([40, 125, 760, 680], radius=20, fill=(255, 255, 255), outline=(180, 210, 240), width=4)
    draw.text((70, 150), f"Bagian {nomor_bab}: {judul_bab}", fill=(21, 101, 192), font=font_bab)
    draw.line([70, 205, 730, 205], fill=(255, 193, 7), width=5)

    posisi_y = 230
    for baris_asli in poin_layar.split("\n"):
        baris_bersih = baris_asli.strip()
        if not baris_bersih:
            continue
        bungkus = textwrap.wrap(baris_bersih, width=42)
        for sub_baris in bungkus:
            if posisi_y < 630:
                draw.text((70, posisi_y), sub_baris, fill=(40, 45, 55), font=font_poin)
                posisi_y += 38
        posisi_y += 12

    # Kotak Ilustrasi Gambar di Sisi Kanan
    p = urllib.parse.quote(f"cute 2d educational kids cartoon vector illustration, bright cheerful colors, {prompt_gambar_en}")
    seed = nomor_bab * 137
    url_img = f"https://pollinations.ai{p}?width=512&height=512&seed={seed}&nologo=true"
    temp_ilustrasi = f"temp_raw_{nomor_bab}.jpg"
    
    gambar_berhasil = False
    try:
        req = urllib.request.Request(url_img, headers={"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"})
        with urllib.request.urlopen(req, timeout=40) as resp:
            with open(temp_ilustrasi, "wb") as f:
                f.write(resp.read())
        ilustrasi = Image.open(temp_ilustrasi).convert("RGB").resize((450, 450))
        kanvas.paste(ilustrasi, (790, 175))
        draw.rectangle([790, 175, 1240, 625], outline=(255, 160, 0), width=6)
        gambar_berhasil = True
    except Exception as e:
        print(f"Info gambar bab {nomor_bab}: {e}")
    finally:
        if os.path.exists(temp_ilustrasi):
            os.remove(temp_ilustrasi)

    if not gambar_berhasil:
        draw.rounded_rectangle([790, 175, 1240, 625], radius=25, fill=(255, 243, 205), outline=(255, 160, 0), width=6)
        font_besar = muat_font(44)
        draw.text((870, 350), f"BAGIAN {nomor_bab}", fill=(230, 81, 0), font=font_besar)
        draw.text((845, 415), "Ayo Simak Baik-Baik!", fill=(100, 70, 20), font=font_poin)

    kanvas.save(nama_file_out, "JPEG", quality=90)

def jalankan_tim_video():
    os.makedirs(FOLDER_VIDEO, exist_ok=True)
    judul_lama = cek_judul_lama()

    # AGEN 1: SUTRADARA KURIKULUM & MERANCANG 5 BAB VIDEO YOUTUBE (5-10 MENIT)
    prompt_1 = f"""Kamu adalah Sutradara Konten Video Edukasi YouTube untuk siswa SD di Indonesia (Kurikulum Merdeka).
    Pilih 1 jenjang kelas (Kelas 1 sampai 6 SD), 1 mata pelajaran (Matematika, IPAS, Bahasa Indonesia, atau Pendidikan Pancasila), dan 1 topik mendalam yang cocok dibahas selama 6 sampai 8 menit.
    HINDARI topik berikut: [{judul_lama}].
    Balas HANYA dengan format persis seperti ini tanpa kata pembuka/penutup:
    Kelas X - Mata Pelajaran | Judul Video YouTube Menarik"""

    hasil_1 = tanya_gemini(prompt_1)
    if not hasil_1 or "|" not in hasil_1:
        raise RuntimeError(f"Agen 1 gagal: {hasil_1}")

    kelas_mapel, judul_video = [x.strip() for x in hasil_1.split("|", 1)]
    print(f"Memulai produksi video panjang: {kelas_mapel} - {judul_video}")

    struktur_bab = [
        ("Pendahuluan & Cerita Pemantik", "Buat sapaan ceria pembuka channel YouTube edukasi, perkenalkan topik dengan cerita sehari-hari yang dekat dengan anak SD, dan jelaskan mengapa materi ini penting dipelajari."),
        ("Memahami Konsep Utama", "Jelaskan konsep inti materi ini secara perlahan, mendalam, dan mudah dicerna siswa SD menggunakan perumpamaan sederhana."),
        ("Contoh Penerapan Sehari-hari", "Berikan 2 sampai 3 contoh nyata di rumah atau di sekolah secara rinci langkah demi langkah agar siswa benar-benar paham."),
        ("Latihan Soal & Pembahasan Interaktif", "Berikan 2 soal latihan menantang. Ajak siswa menebak jawabannya dulu dengan memberi jeda kalimat, lalu bahas cara menjawabnya dengan ramah."),
        ("Rangkuman & Tantangan di Rumah", "Rangkum poin penting pelajaran hari ini dan berikan satu aktivitas seru yang bisa dipraktikkan siswa bersama orang tua atau guru.")
    ]

    klip_video_bab = []
    naskah_lengkap_arsip = []

    for idx, (nama_bab, instruksi_bab) in enumerate(struktur_bab, start=1):
        print(f"Memproduksi Bab {idx}/5: {nama_bab}...")
        
        prompt_vo = f"""Kamu adalah Guru SD sekaligus Presenter YouTube Edukasi anak yang ramah, hangat, dan pintar bercerita.
        Tulis naskah narasi suara (Voice Over) untuk video [{kelas_mapel}] berjudul "{judul_video}", khusus untuk **Bagian {idx}: {nama_bab}**.
        Tugas bagian ini: {instruksi_bab}
        Aturan wajib:
        - Panjang naskah wajib sekitar 180 sampai 220 kata agar penjelasan tuntas dan tidak terburu-buru.
        - Gunakan bahasa Indonesia lisan yang mengalir alami saat dibacakan (seperti Kakak/Guru menyapa adik-adik di YouTube).
        - DILARANG menggunakan tanda bintang (*), tanda pagar (#), tanda kurung instruksi kamera, atau daftar poin bersimbol; tulis dalam kalimat paragraf utuh siap baca."""
        
        teks_vo = bersihkan_teks_vo(tanya_gemini(prompt_vo))
        naskah_lengkap_arsip.append(f"#### Bagian {idx}: {nama_bab}\n{teks_vo}\n")

        prompt_visual = f"""Berdasarkan narasi bagian "{nama_bab}" untuk topik "{judul_video}" ({kelas_mapel}):
        1. Tulis 4 poin ringkasan singkat (maksimal 8 kata per poin, diawali tanda •) untuk ditampilkan di papan tulis video.
        2. Tulis 1 deskripsi gambar kartun 2D anak-anak dalam bahasa Inggris (maksimal 10 kata).
        Balas HANYA dengan format persis seperti ini:
        POIN:
        • Poin 1
        • Poin 2
        • Poin 3
        • Poin 4
        GAMBAR: deskripsi bahasa inggris"""

        respon_vis = tanya_gemini(prompt_visual)
        poin_layar = f"• Mempelajari {judul_video}\n• Simak penjelasan dengan saksama\n• Perhatikan contoh di sekitar kita\n• Ayo berlatih bersama!"
        prompt_img_en = "happy indonesian elementary school kids studying together"

        if "POIN:" in respon_vis and "GAMBAR:" in respon_vis:
            bagian_poin, bagian_gbr = respon_vis.split("GAMBAR:", 1)
            poin_layar = bagian_poin.replace("POIN:", "").strip()
            prompt_img_en = bagian_gbr.strip()

        file_mp3_bab = f"temp_audio_{idx}.mp3"
        asyncio.run(buat_suara_manusia(teks_vo, file_mp3_bab))
        audio_clip = AudioFileClip(file_mp3_bab)

        file_jpg_bab = f"temp_slide_{idx}.jpg"
        buat_slide_pembelajaran(idx, judul_video, nama_bab, poin_layar, prompt_img_en, file_jpg_bab)

        img_clip = ImageClip(file_jpg_bab).with_duration(audio_clip.duration).with_audio(audio_clip)
        klip_video_bab.append(img_clip)

    prompt_4 = f"""Buatkan deskripsi siap salin untuk upload video YouTube [{kelas_mapel}] berjudul "{judul_video}", berisi:
    1. Ringkasan isi video (2 kalimat menarik untuk orang tua dan guru).
    2. 2 ide aktivitas pendampingan belajar di rumah/kelas.
    3. 5 tagar (hashtag) YouTube edukasi SD yang relevan."""
    deskripsi_yt = tanya_gemini(prompt_4)

    print("Menggabungkan seluruh bab menjadi video YouTube HD...")
    video_final = concatenate_videoclips(klip_video_bab, method="compose")
    durasi_menit = round(video_final.duration / 60, 1)

    wib = timezone(timedelta(hours=7))
    waktu_str = datetime.now(wib).strftime("%Y%m%d_%H%M")
