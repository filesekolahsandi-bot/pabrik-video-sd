import os, re, time, asyncio, textwrap, urllib.request, urllib.parse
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

async def buat_suara(teks, out_mp3):
    comm = edge_tts.Communicate(teks, "id-ID-GadisNeural", rate="-5%", pitch="+2Hz")
    await comm.save(out_mp3)

def get_font(sz):
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]:
        if os.path.exists(p): return ImageFont.truetype(p, sz)
    return ImageFont.load_default()

def buat_slide(bab_no, judul_vid, judul_bab, poin, img_en, out_jpg):
    img = Image.new("RGB", (1280, 720), (245, 250, 255))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 1280, 95], fill=(25, 118, 210))
    d.text((40, 30), f"BELAJAR SERU SD | {judul_vid[:55]}", fill=(255, 255, 255), font=get_font(28))
    d.rounded_rectangle([40, 125, 760, 680], radius=20, fill=(255, 255, 255), outline=(180, 210, 240), width=4)
    d.text((70, 150), f"Bagian {bab_no}: {judul_bab}", fill=(21, 101, 192), font=get_font(34))
    d.line([70, 205, 730, 205], fill=(255, 193, 7), width=5)

    y = 230
    for line in poin.split("\n"):
        if not line.strip(): continue
        for sub in textwrap.wrap(line.strip(), width=42):
            if y < 630:
                d.text((70, y), sub, fill=(40, 45, 55), font=get_font(25))
                y += 36
        y += 10

    p = urllib.parse.quote(f"cute 2d educational kids cartoon vector illustration, bright colors, {img_en}")
    url = f"https://pollinations.ai{p}?width=512&height=512&seed={bab_no*137}&nologo=true"
    tmp = f"raw_{bab_no}.jpg"
    ok = False
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=35) as r, open(tmp, "wb") as f:
            f.write(r.read())
        ilus = Image.open(tmp).convert("RGB").resize((450, 450))
        img.paste(ilus, (790, 175))
        d.rectangle([790, 175, 1240, 625], outline=(255, 160, 0), width=6)
        ok = True
    except Exception:
        pass
    finally:
        if os.path.exists(tmp): os.remove(tmp)

    if not ok:
        d.rounded_rectangle([790, 175, 1240, 625], radius=25, fill=(255, 243, 205), outline=(255, 160, 0), width=6)
        d.text((870, 350), f"BAGIAN {bab_no}", fill=(230, 81, 0), font=get_font(44))
        d.text((845, 415), "Ayo Simak Baik-Baik!", fill=(100, 70, 20), font=get_font(25))
    img.save(out_jpg, "JPEG", quality=90)

def main():
    os.makedirs(FOLDER_VIDEO, exist_ok=True)
    h1 = tanya_gemini(f"Sutradara Video YouTube SD Kurikulum Merdeka. Pilih 1 kelas (1-6 SD), 1 mapel (Matematika/IPAS/Bahasa Indonesia/Pendidikan Pancasila), 1 topik mendalam 6-8 menit. Hindari: [{cek_judul_lama()}]. Balas HANYA format: Kelas X - Mapel | Judul Video")
    kelas_mapel, judul_video = [x.strip() for x in h1.split("|", 1)]
    print(f"Membuat video: {kelas_mapel} - {judul_video}")

    bab_list = [
        ("Pendahuluan & Cerita", "Sapaan ceria pembuka YouTube, cerita pemantik sehari-hari anak SD, dan manfaat materi ini."),
        ("Konsep Utama", "Jelaskan konsep inti secara perlahan, mendalam, dan mudah dicerna anak SD dengan perumpamaan."),
        ("Contoh Sehari-hari", "Berikan 2-3 contoh nyata di rumah/sekolah secara rinci langkah demi langkah."),
        ("Latihan Soal Interaktif", "Berikan 2 soal latihan seru, ajak siswa menebak dulu, lalu bahas jawabannya dengan ramah."),
        ("Rangkuman & Tantangan", "Rangkum pelajaran hari ini dan beri 1 aktivitas seru bersama orang tua/guru di rumah.")
    ]

    klip_list, arsip_vo = [], []
    for idx, (nama_bab, tugas) in enumerate(bab_list, 1):
        print(f"Proses Bab {idx}/5...")
        vo = tanya_gemini(f"Presenter YouTube Edukasi SD ramah. Tulis narasi Voice Over [{kelas_mapel}] '{judul_video}' bagian {idx}: {nama_bab}. Tugas: {tugas}. Wajib 180-220 kata bahasa Indonesia lisan alami tanpa tanda bintang/pagar/kurung.")
        vo = re.sub(r'[*#_`~>\[\]\n]+', ' ', vo).strip()
        arsip_vo.append(f"#### Bagian {idx}: {nama_bab}\n{vo}\n")

        vis = tanya_gemini(f"Dari narasi '{nama_bab}' topik '{judul_video}': tulis 4 poin papan tulis (maks 8 kata/poin diawali •) dan 1 prompt gambar kartun 2D Inggris (maks 10 kata). Format persis:\nPOIN:\n• ...\nGAMBAR: ...")
        poin, img_en = f"• Belajar {judul_video}\n• Simak penjelasan guru\n• Perhatikan contoh nyata\n• Ayo berlatih bersama!", "happy indonesian elementary kids studying"
        if "POIN:" in vis and "GAMBAR:" in vis:
            p_part, g_part = vis.split("GAMBAR:", 1)
            poin, img_en = p_part.replace("POIN:", "").strip(), g_part.strip()

        mp3, jpg = f"a_{idx}.mp3", f"s_{idx}.jpg"
        asyncio.run(buat_suara(vo, mp3))
        buat_slide(idx, judul_video, nama_bab, poin, img_en, jpg)
        ac = AudioFileClip(mp3)
        klip_list.append(ImageClip(jpg).with_duration(ac.duration).with_audio(ac))

    desk_yt = tanya_gemini(f"Buat deskripsi upload YouTube [{kelas_mapel}] '{judul_video}': ringkasan 2 kalimat, 2 ide pendampingan orang tua/guru, dan 5 hashtag.")
    vid = concatenate_videoclips(klip_list, method="compose")
    dur = round(vid.duration / 60, 1)

    wib = timezone(timedelta(hours=7))
    now = datetime.now(wib)
    slug = re.sub(r'[^a-zA-Z0-9]+', '_', f"{kelas_mapel}_{judul_video}").strip('_')[:55]
    mp4_name = f"{now.strftime('%Y%m%d_%H%M')}_{slug}.mp4"
    out_path = os.path.join(FOLDER_VIDEO, mp4_name)

    vid.write_videofile(out_path, fps=12, codec="libx264", audio_codec="aac", preset="ultrafast", logger=None)
    vid.close()
    for c in klip_list: c.close()
    for i in range(1, 6):
        for f in [f"a_{i}.mp3", f"s_{i}.jpg"]:
            if os.path.exists(f): os.remove(f)

    baru = f"## {kelas_mapel}: {judul_video}\n*Dibuat: {now.strftime('%d-%m-%Y %H:%M WIB')} | Durasi: ±{dur} Menit*\n\n* 🎬 **Download Video YouTube (.mp4):** [`{mp4_name}`](./{FOLDER_VIDEO}/{mp4_name})\n\n### 📋 Deskripsi YouTube & Panduan Orang Tua/Guru\n{desk_yt}\n\n### 🎙️ Naskah Lengkap\n" + "\n".join(arsip_vo) + "\n---\n\n"
    lama = open(FILE_ARSIP, "r", encoding="utf-8").read() if os.path.exists(FILE_ARSIP) else ""
    with open(FILE_ARSIP, "w", encoding="utf-8") as f: f.write(baru + lama)
    print(f"SUKSES! {out_path} ({dur} menit)")

if __name__ == "__main__":
    main()
