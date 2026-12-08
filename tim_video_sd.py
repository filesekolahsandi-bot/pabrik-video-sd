import os, re, time, wave, math, random, asyncio, textwrap, urllib.request, urllib.parse
from datetime import datetime, timezone, timedelta
from google import genai
import edge_tts
from PIL import Image, ImageDraw, ImageFont
from moviepy import ImageClip, AudioFileClip, CompositeAudioClip, concatenate_videoclips

API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
FILE_ARSIP = "BANK_VIDEO_EDUKASI_SD.md"
FOLDER_VIDEO = "video_youtube_hd"
client = genai.Client(api_key=API_KEY)

# Palet warna ceria & kontras untuk anak SD (Header, Latar, Aksen)
PALET_WARNA = [
    ((25, 118, 210), (235, 246, 255), (255, 193, 7)),   # Biru Cerah & Kuning
    ((46, 125, 50),  (238, 250, 240), (255, 152, 0)),   # Hijau Segar & Oranye
    ((230, 81, 0),   (255, 245, 235), (3, 169, 244)),   # Oranye Hangat & Biru Langit
    ((106, 27, 154), (248, 240, 255), (255, 213, 79)),  # Ungu Ceria & Emas
    ((0, 131, 143),  (235, 252, 255), (255, 112, 67))   # Tosca Segar & Koral
]

def tanya_gemini(prompt):
    models = ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-2.5-flash"]
    for i in range(5):
        try:
            res = client.models.generate_content(model=models[i % 3], contents=prompt)
            return res.text.strip()
        except Exception as e:
            print(f"Retry {i+1}: {e}")
            time.sleep(8)
    raise RuntimeError("Server AI sibuk setelah 5 percobaan.")

def cek_judul_lama():
    if not os.path.exists(FILE_ARSIP): return ""
    with open(FILE_ARSIP, "r", encoding="utf-8") as f:
        return ", ".join([l.strip() for l in f if l.startswith("## ")][-25:])

async def buat_suara_guru(teks, out_mp3):
    # Suara Guru Laki-laki Bahasa Indonesia (Ardi) dengan intonasi bersemangat & jelas
    comm = edge_tts.Communicate(teks, "id-ID-ArdiNeural", rate="+0%", pitch="+3Hz")
    await comm.save(out_mp3)

def buat_musik_latar_ceria(durasi_detik, out_wav):
    # Membuat musik latar (backsound) melodi lembut bebas hak cipta secara otomatis
    sample_rate = 22050
    total_samples = int(durasi_detik * sample_rate)
    # Tangga nada ceria C Mayor (C5, E5, G5, A5, G5, E5, D5, G5)
    nada = [523.25, 659.25, 783.99, 880.00, 783.99, 659.25, 587.33, 783.99]
    durasi_ketuk = 0.45
    samples_per_ketuk = int(durasi_ketuk * sample_rate)
    
    with wave.open(out_wav, "w") as wav_file:
        wav_file.setnchannels(1)
        wav_file.setsampwidth(2)
        wav_file.setframerate(sample_rate)
        
        buf = bytearray()
        for i in range(total_samples):
            idx_ketuk = (i // samples_per_ketuk) % len(nada)
            pos_dalam_ketuk = (i % samples_per_ketuk) / samples_per_ketuk
            freq = nada[idx_ketuk]
            # Amplop suara lembut (fade in & fade out tiap nada seperti denting xylophone/piano anak)
            amplop = math.sin(math.pi * pos_dalam_ketuk) ** 1.5
            # Volume sangat lembut (1800 dari maks 32767 -> ~5.5%) agar suara Pak Guru tetap dominan
            val = int(1800 * amplop * math.sin(2 * math.pi * freq * (i / sample_rate)))
            buf.extend(val.to_bytes(2, byteorder="little", signed=True))
        wav_file.writeframes(buf)

def get_font(sz):
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]:
        if os.path.exists(p): return ImageFont.truetype(p, sz)
    return ImageFont.load_default()

def gambar_karakter_guru_vektor(draw, x0, y0, ekspresi_idx):
    # Menggambar karakter Bapak Guru kartun yang ramah secara vektor jika gambar AI sedang sibuk
    draw.rounded_rectangle([x0, y0, x0+440, y0+410], radius=30, fill=(255, 248, 225), outline=(255, 179, 0), width=6)
    cx, cy = x0 + 220, y0 + 185
    # Badan / Baju Batik/Kemeja Guru
    warna_baju = [(30, 136, 229), (67, 160, 71), (244, 81, 30)][ekspresi_idx % 3]
    draw.pieslice([cx-110, cy+55, cx+110, cy+215], 180, 360, fill=warna_baju)
    # Kepala & Rambut
    draw.ellipse([cx-65, cy-75, cx+65, cy+55], fill=(255, 218, 185), outline=(93, 64, 55), width=3)
    draw.pieslice([cx-68, cy-82, cx+68, cy-10], 180, 360, fill=(45, 45, 50))
    # Kacamata & Mata Ceria
    draw.ellipse([cx-42, cy-25, cx-8, cy+5], outline=(33, 33, 33), width=4)
    draw.ellipse([cx+8, cy-25, cx+42, cy+5], outline=(33, 33, 33), width=4)
    draw.line([cx-8, cy-10, cx+8, cy-10], fill=(33, 33, 33), width=4)
    draw.ellipse([cx-29, cy-15, cx-19, cy-5], fill=(33, 33, 33))
    draw.ellipse([cx+21, cy-15, cx+31, cy-5], fill=(33, 33, 33))
    # Senyum Ramah
    draw.arc([cx-25, cy+5, cx+25, cy+35], 10, 170, fill=(211, 47, 47), width=4)
    # Papan Mini di Tangan Guru
    teks_papan = ["Ayo Perhatikan!", "Coba Tebak Yuk!", "Kamu Hebat!"][ekspresi_idx % 3]
    draw.rounded_rectangle([x0+65, y0+340, x0+375, y0+395], radius=12, fill=(255, 255, 255), outline=warna_baju, width=4)
    draw.text((x0+105, y0+353), teks_papan, fill=warna_baju, font=get_font(24))

def buat_slide_dinamis(adegan_no, judul_vid, sub_judul, poin_besar, subtitel_bawah, img_en, out_jpg):
    w_hdr, w_bg, w_aksen = PALET_WARNA[(adegan_no - 1) % len(PALET_WARNA)]
    img = Image.new("RGB", (1280, 720), w_bg)
    d = ImageDraw.Draw(img)

    # 1. Header Atas Cerah
    d.rectangle([0, 0, 1280, 82], fill=w_hdr)
    d.text((35, 24), f"RUANG BELAJAR SD  |  {judul_vid[:52]}", fill=(255, 255, 255), font=get_font(26))

    # 2. Papan Materi Kiri (Font Besar & Kontras)
    d.rounded_rectangle([35, 105, 775, 540], radius=24, fill=(255, 255, 255), outline=w_hdr, width=4)
    d.text((65, 128), sub_judul[:36], fill=w_hdr, font=get_font(34))
    d.line([65, 178, 745, 178], fill=w_aksen, width=6)

    y = 205
    for line in poin_besar.split("\n"):
        if not line.strip(): continue
        for sub in textwrap.wrap(line.strip(), width=36):
            if y < 500:
                d.text((65, y), sub, fill=(30, 35, 45), font=get_font(28))
                y += 40
        y += 12

    # 3. Kotak Ilustrasi Kanan (AI Image atau Karakter Guru Vektor)
    p = urllib.parse.quote(f"cute 2d kids cartoon vector illustration, bright colors, {img_en}")
    url = f"https://pollinations.ai{p}?width=512&height=512&seed={adegan_no*99}&nologo=true"
    tmp = f"raw_{adegan_no}.jpg"
    ok = False
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=25) as r, open(tmp, "wb") as f:
            f.write(r.read())
        ilus = Image.open(tmp).convert("RGB").resize((440, 410))
        img.paste(ilus, (805, 115))
        d.rounded_rectangle([805, 115, 1245, 525], radius=20, outline=w_aksen, width=6)
        ok = True
    except Exception:
        pass
    finally:
        if os.path.exists(tmp): os.remove(tmp)

    if not ok:
        gambar_karakter_guru_vektor(d, 805, 115, adegan_no)

    # 4. Kotak Subtitel Besar di Bawah Layar (Mudah Dibaca Anak SD)
    d.rounded_rectangle([35, 560, 1245, 695], radius=18, fill=(25, 30, 40), outline=w_aksen, width=4)
    baris_sub = textwrap.wrap(subtitel_bawah, width=68)[:2]
    sy = 582 if len(baris_sub) > 1 else 608
    for sb in baris_sub:
        d.text((60, sy), sb, fill=(255, 255, 255), font=get_font(27))
        sy += 42

    img.save(out_jpg, "JPEG", quality=90)

def main():
    os.makedirs(FOLDER_VIDEO, exist_ok=True)
    h1 = tanya_gemini(f"Sutradara Video Edukasi SD Kurikulum Merdeka. Pilih 1 kelas (1-6 SD), 1 mapel (Matematika/IPAS/Bahasa Indonesia/Pendidikan Pancasila), 1 topik menarik durasi 4-6 menit. Hindari: [{cek_judul_lama()}]. Balas HANYA format: Kelas X - Mapel | Judul Video Menarik")
    kelas_mapel, judul_video = [x.strip() for x in h1.split("|", 1)]
    print(f"Membuat video profesional: {kelas_mapel} - {judul_video}")

    # 5 Bab yang masing-masing dipecah menjadi 3 adegan visual (Total 15 pergantian visual dinamis!)
    bab_list = [
        ("1. Hook & Rasa Penasaran", "Buka dengan pertanyaan unik yang memancing rasa ingin tahu anak SD dalam 10 detik pertama, lalu ceritakan kejadian sehari-hari yang berkaitan dengan topik."),
        ("2. Konsep Dasar Mudah", "Jelaskan inti materi dengan bahasa percakapan sederhana menggunakan benda nyata di sekitar anak seperti kue, buah, atau mainan."),
        ("3. Contoh Nyata di Sekitar", "Berikan contoh penerapan langkah demi langkah yang konkret dan mudah dibayangkan anak SD."),
        ("4. Kuis Tebak Interaktif", "Ajukan 1 pertanyaan kuis seru, beri kalimat ajakan menebak (seperti 'Coba tebak dalam 3 detik ya!'), lalu jelaskan jawabannya dengan penuh semangat."),
        ("5. Rangkuman & Aksi Seru", "Rangkum inti pelajaran dengan kalimat positif dan ajak anak mempraktikkan satu kegiatan seru bersama orang tua atau guru.")
    ]

    klip_list, arsip_vo = [], []
    nomor_adegan = 1

    for idx, (nama_bab, tugas) in enumerate(bab_list, 1):
        print(f"Memproduksi {nama_bab}...")
        # Minta AI menulis 3 adegan singkat per bab agar layar berganti setiap ~15-20 detik
        prompt_bab = f"""Kamu adalah Bapak Guru SD yang ramah, ceria, dan ekspresif di YouTube Edukasi.
        Buatkan materi untuk [{kelas_mapel}] topik "{judul_video}" pada bagian **{nama_bab}** ({tugas}).
        Pecah bagian ini menjadi **3 adegan berurutan** agar visual video berganti setiap 15-20 detik (total sekitar 130-150 kata untuk 3 adegan).
        Balas HANYA dengan format persis seperti ini untuk 3 adegan:
        ===ADEGAN===
        NARASI: (Tulis 2-3 kalimat lisan Bapak Guru yang hangat, alami, tanpa tanda bintang/pagar/kurung)
        POIN:
        • Poin singkat 1 (maks 6 kata)
        • Poin singkat 2 (maks 6 kata)
        • Poin singkat 3 (maks 6 kata)
        GAMBAR: (deskripsi kartun 2D anak-anak dalam bahasa Inggris, maks 8 kata)
        ===ADEGAN===
        (ulangi format yang sama untuk adegan ke-2 dan ke-3)"""

        respon = tanya_gemini(prompt_bab)
        blok_adegan = [b.strip() for b in respon.split("===ADEGAN===") if "NARASI:" in b][:3]
        
        if not blok_adegan:
