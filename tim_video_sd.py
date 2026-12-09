import os, re, time, asyncio
from datetime import datetime, timezone, timedelta
from google import genai
from moviepy import ImageClip, AudioFileClip, CompositeAudioClip, concatenate_videoclips
from desain_video import buat_suara_guru, buat_bgm_ceria, buat_slide

API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
FILE_ARSIP = "BANK_VIDEO_EDUKASI_SD.md"
FOLDER_VIDEO = "video_youtube_hd"
client = genai.Client(api_key=API_KEY)

def tanya_gemini(prompt):
    models = ["gemini-3.5-flash-lite", "gemini-3.5-flash", "gemini-2.5-flash"]
    for i in range(5):
        try:
            return client.models.generate_content(model=models[i % 3], contents=prompt).text.strip()
        except Exception as e:
            print(f"Retry {i+1}: {e}")
            time.sleep(8)
    raise RuntimeError("Server AI sibuk.")

def cek_judul_lama():
    if not os.path.exists(FILE_ARSIP): return ""
    with open(FILE_ARSIP, "r", encoding="utf-8") as f:
        return ", ".join([l.strip() for l in f if l.startswith("## ")][-25:])

def main():
    os.makedirs(FOLDER_VIDEO, exist_ok=True)
    h1 = tanya_gemini(f"Sutradara Video Edukasi SD Kurikulum Merdeka. Pilih 1 kelas (1-6 SD), 1 mapel (Matematika/IPAS/Bahasa Indonesia/Pendidikan Pancasila), 1 topik menarik durasi 4-6 menit. Hindari: [{cek_judul_lama()}]. Balas HANYA format: Kelas X - Mapel | Judul Video Menarik")
    kelas_mapel, judul_video = [x.strip() for x in h1.split("|", 1)]
    print(f"Membuat video: {kelas_mapel} - {judul_video}")

    bab_list = [
        ("1. Hook & Rasa Penasaran", "Buka dengan pertanyaan unik yang memancing rasa ingin tahu anak SD dalam 10 detik pertama, lalu ceritakan kejadian sehari-hari."),
        ("2. Konsep Dasar Mudah", "Jelaskan inti materi dengan bahasa percakapan sederhana menggunakan benda nyata di sekitar anak seperti kue atau buah."),
        ("3. Contoh Nyata di Sekitar", "Berikan contoh penerapan langkah demi langkah yang konkret dan mudah dibayangkan anak SD."),
        ("4. Kuis Tebak Interaktif", "Ajukan 1 pertanyaan kuis seru, beri kalimat ajakan menebak dalam 3 detik, lalu jelaskan jawabannya dengan semangat."),
        ("5. Rangkuman & Aksi Seru", "Rangkum inti pelajaran dengan kalimat positif dan ajak anak mempraktikkan satu kegiatan seru bersama orang tua atau guru.")
    ]

    klip_list, arsip_vo, no_adegan = [], [], 1
    for nama_bab, tugas in bab_list:
        print(f"Memproduksi {nama_bab}...")
        p_bab = f"Kamu Bapak Guru SD ramah di YouTube Edukasi. Buatkan materi [{kelas_mapel}] topik '{judul_video}' bagian {nama_bab} ({tugas}). Pecah menjadi 3 adegan berurutan (total 130-150 kata). Balas HANYA format ini:\n===ADEGAN===\nNARASI: (2-3 kalimat lisan Bapak Guru tanpa simbol bintang/pagar/kurung)\nPOIN:\n• Poin 1\n• Poin 2\n• Poin 3\nGAMBAR: (deskripsi kartun 2D Inggris maks 8 kata)\n===ADEGAN==="
        respon = tanya_gemini(p_bab)
        blok_adegan = [b.strip() for b in respon.split("===ADEGAN===") if "NARASI:" in b][:3]
        if not blok_adegan:
            blok_adegan = [f"NARASI: Mari pelajari {judul_video} bersama Bapak Guru!\nPOIN:\n• {judul_video}\n• Simak dengan ceria\n• Ayo berlatih\nGAMBAR: happy indonesian teacher and kids"]

        narasi_bab = []
        for blok in blok_adegan:
            m_nar = re.search(r"NARASI:(.*?)(?=POIN:|$)", blok, re.S)
            m_poi = re.search(r"POIN:(.*?)(?=GAMBAR:|$)", blok, re.S)
            m_gbr = re.search(r"GAMBAR:(.*)", blok, re.S)
            teks_vo = re.sub(r'[*#_`~>\[\]\n]+', ' ', m_nar.group(1)).strip() if m_nar else f"Ayo belajar {judul_video}!"
            teks_poin = m_poi.group(1).strip() if m_poi else f"• {judul_video}\n• Perhatikan contoh\n• Belajar itu seru"
            teks_gbr = m_gbr.group(1).strip() if m_gbr else "cute cartoon kids learning"

            narasi_bab.append(teks_vo)
            mp3, jpg = f"a_{no_adegan}.mp3", f"s_{no_adegan}.jpg"
            asyncio.run(buat_suara_guru(teks_vo, mp3))
            buat_slide(no_adegan, judul_video, nama_bab, teks_poin, teks_vo, teks_gbr, jpg)
            ac = AudioFileClip(mp3)
            klip_list.append(ImageClip(jpg).with_duration(ac.duration).with_audio(ac))
            no_adegan += 1
        arsip_vo.append(f"#### {nama_bab}\n" + " ".join(narasi_bab) + "\n")

    desk_yt = tanya_gemini(f"Buat deskripsi upload YouTube [{kelas_mapel}] '{judul_video}': ringkasan 2 kalimat untuk orang tua/guru, 2 aktivitas di rumah, dan 5 hashtag.")
    vid_polos = concatenate_videoclips(klip_list, method="compose")
    dur_detik, dur_menit = vid_polos.duration, round(vid_polos.duration / 60, 1)

    buat_bgm_ceria(dur_detik, "bgm_ceria.wav")
    klip_bgm = AudioFileClip("bgm_ceria.wav")
    vid_final = vid_polos.with_audio(CompositeAudioClip([vid_polos.audio, klip_bgm]))

    wib = timezone(timedelta(hours=7))
    now = datetime.now(wib)
    slug = re.sub(r'[^a-zA-Z0-9]+', '_', f"{kelas_mapel}_{judul_video}").strip('_')[:55]
    mp4_name = f"{now.strftime('%Y%m%d_%H%M')}_{slug}.mp4"
    out_path = os.path.join(FOLDER_VIDEO, mp4_name)

    vid_final.write_videofile(out_path, fps=12, codec="libx264", audio_codec="aac", preset="ultrafast", logger=None)
    vid_final.close()
    klip_bgm.close()
    for c in klip_list: c.close()

    baru = f"## {kelas_mapel}: {judul_video}\n*Dibuat: {now.strftime('%d-%m-%Y %H:%M WIB')} | Durasi: ±{dur_menit} Menit | Narator: Guru Laki-laki + Backsound*\n\n* 🎬 **Download Video YouTube (.mp4):** [`{mp4_name}`](./{FOLDER_VIDEO}/{mp4_name})\n\n### 📋 Deskripsi YouTube & Panduan Orang Tua/Guru\n{desk_yt}\n\n### 🎙️ Naskah Lengkap\n" + "\n".join(arsip_vo) + "\n---\n\n"
    lama = open(FILE_ARSIP, "r", encoding="utf-8").read() if os.path.exists(FILE_ARSIP) else ""
    with open(FILE_ARSIP, "w", encoding="utf-8") as f: f.write(baru + lama)
    print(f"SUKSES! {out_path} ({dur_menit} menit)")

if __name__ == "__main__":
    main()
