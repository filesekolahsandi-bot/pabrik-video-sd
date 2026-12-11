import os, re, time, asyncio
from datetime import datetime, timezone, timedelta
from google import genai
import edge_tts
from moviepy import AudioFileClip, AudioClip, concatenate_audioclips

API_KEY = os.environ.get("GEMINI_API_KEY", "").strip()
FILE_ARSIP = "BANK_VIDEO_EDUKASI_SD.md"
FOLDER_AUDIO = "audio_siap_canva"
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

async def buat_suara_ekspresif(teks_dialog, peran, out_mp3):
    # Pecah dialog per kalimat agar intonasi tiap kalimat naik-turun lebih alami
    kalimat_list = [k.strip() for k in re.split(r'(?<=[.!?])\s+', teks_dialog) if k.strip()]
    sub_klip, temp_sub = [], []
    jeda_kecil = AudioClip(lambda t: 0, duration=0.22, fps=44100)

    for j, kal in enumerate(kalimat_list):
        sub_file = f"sub_{peran}_{j}_{int(time.time()*1000)}.mp3"
        # Variasikan sedikit nada & kecepatan berdasarkan tanda baca (! atau ?)
        if "?" in kal:
            rate, pitch = ("+4%", "+12Hz") if peran == "ADIK" else ("+0%", "+3Hz")
        elif "!" in kal:
            rate, pitch = ("+5%", "+14Hz") if peran == "ADIK" else ("+1%", "+4Hz")
        else:
            rate, pitch = ("+2%", "+9Hz") if peran == "ADIK" else ("-2%", "+0Hz")

        suara = "id-ID-ArdiNeural" if peran == "ADIK" else "id-ID-GadisNeural"
        comm = edge_tts.Communicate(kal, suara, rate=rate, pitch=pitch)
        await comm.save(sub_file)
        sub_klip.append(AudioFileClip(sub_file))
        sub_klip.append(jeda_kecil)
        temp_sub.append(sub_file)

    gabung = concatenate_audioclips(sub_klip)
    gabung.write_audiofile(out_mp3, logger=None)
    gabung.close()
    for c in sub_klip:
        if c is not jeda_kecil: c.close()
    for f in temp_sub:
        if os.path.exists(f): os.remove(f)

def main():
    os.makedirs(FOLDER_AUDIO, exist_ok=True)
    h1 = tanya_gemini(f"Pakar Kurikulum Merdeka SD Indonesia. Pilih 1 Fase & Kelas (Fase A Kelas 1-2, Fase B Kelas 3-4, atau Fase C Kelas 5-6), 1 mapel Kurikulum Merdeka (IPAS, Matematika, Bahasa Indonesia, atau Pendidikan Pancasila), dan 1 topik Capaian Pembelajaran (CP) menarik untuk video 3-5 menit. Hindari: [{cek_judul_lama()}]. Balas HANYA format: Fase X (Kelas Y) - Mapel | Judul Video")
    kelas_mapel, judul_video = [x.strip() for x in h1.split("|", 1)]
    print(f"Membuat paket Kurikulum Merdeka: {kelas_mapel} - {judul_video}")

    p_naskah = f"""Buat naskah video animasi edukasi SD Kurikulum Merdeka (gaya dialog interaktif KAKAK dan ADIK yang ceria & ekspresif seperti kartun Geniora) untuk [{kelas_mapel}] topik "{judul_video}".
    Sisipkan nilai Profil Pelajar Pancasila secara alami.
    Aturan penulisan: Gunakan kata bahasa Indonesia yang baku dan mudah dieja (hindari nama tokoh aneh), kalimat pendek 8-14 kata per kalimat, dan gunakan tanda tanya (?) atau tanda seru (!) agar intonasi hidup.
    Buat tepat **10 adegan berurutan** (total 450-550 kata).
    Balas HANYA dengan format persis ini untuk 10 adegan:
    ===ADEGAN===
    PERAN: KAKAK atau ADIK
    DIALOG: (2-3 kalimat percakapan ceria, natural, tanpa simbol bintang/pagar/kurung)
    KOTAK_BIRU: (Judul kotak & 2 poin singkat untuk ditempel di Canva)
    KATA_KUNCI_CANVA: (2-3 kata kunci bahasa Inggris untuk mencari elemen vektor flat di Canva)
    ===ADEGAN==="""

    respon = tanya_gemini(p_naskah)
    blok_list = [b.strip() for b in respon.split("===ADEGAN===") if "DIALOG:" in b][:10]

    klip_audio_list, temp_files, panduan_storyboard = [], [], []
    waktu_berjalan = 0.0
    jeda_antar_orang = AudioClip(lambda t: 0, duration=0.45, fps=44100)

    for idx, blok in enumerate(blok_list, 1):
        m_peran = re.search(r"PERAN:\s*(KAKAK|ADIK)", blok, re.I)
        m_dial = re.search(r"DIALOG:(.*?)(?=KOTAK_BIRU:|$)", blok, re.S)
        m_kotak = re.search(r"KOTAK_BIRU:(.*?)(?=KATA_KUNCI_CANVA:|$)", blok, re.S)
        m_kw = re.search(r"KATA_KUNCI_CANVA:(.*)", blok, re.S)

        peran = m_peran.group(1).upper() if m_peran else ("ADIK" if idx % 2 == 0 else "KAKAK")
        dialog = re.sub(r'[*#_`~>\[\]\n]+', ' ', m_dial.group(1)).strip() if m_dial else f"Ayo belajar {judul_video}!"
        kotak = m_kotak.group(1).strip() if m_kotak else judul_video
        kw = m_kw.group(1).strip() if m_kw else "flat vector kids learning"

        mp3 = f"part_{idx}.mp3"
        asyncio.run(buat_suara_ekspresif(dialog, peran, mp3))
        ac = AudioFileClip(mp3)
        
        menit_mulai = f"{int(waktu_berjalan // 60):02d}:{int(waktu_berjalan % 60):02d}"
        waktu_berjalan += ac.duration + 0.45
        klip_audio_list.append(ac)
        klip_audio_list.append(jeda_antar_orang)
        temp_files.append(mp3)

        panduan_storyboard.append(
            f"#### Adegan {idx} (Menit `{menit_mulai}`) — Suara: **{peran}**\n"
            f"* **Teks Kotak Biru Canva:** {kotak}\n"
            f"* **Cari Elemen di Canva:** `{kw}`\n"
            f"* **Ucapan:** \"{dialog}\"\n"
        )

    desk_yt = tanya_gemini(f"Buat deskripsi YouTube Kurikulum Merdeka [{kelas_mapel}] '{judul_video}': tujuan pembelajaran singkat, 2 ide aktivitas proyek/pendampingan untuk guru & orang tua, dan 5 hashtag (#KurikulumMerdeka dll).")
    audio_final = concatenate_audioclips(klip_audio_list)
    dur_menit = round(audio_final.duration / 60, 1)

    wib = timezone(timedelta(hours=7))
    now = datetime.now(wib)
    slug = re.sub(r'[^a-zA-Z0-9]+', '_', f"{kelas_mapel}_{judul_video}").strip('_')[:55]
    mp3_name = f"{now.strftime('%Y%m%d_%H%M')}_{slug}.mp3"
    out_mp3 = os.path.join(FOLDER_AUDIO, mp3_name)

    audio_final.write_audiofile(out_mp3, logger=None)
    audio_final.close()
    for c in klip_audio_list:
        if c is not jeda_antar_orang: c.close()
    for f in temp_files:
        if os.path.exists(f): os.remove(f)

    baru = (
        f"## {kelas_mapel}: {judul_video}\n"
        f"*Kurikulum Merdeka | Dibuat: {now.strftime('%d-%m-%Y %H:%M WIB')} | Durasi Audio: ±{dur_menit} Menit*\n\n"
        f"* 🎧 **Download Audio Dialog (.mp3):** [`{mp3_name}`](./{FOLDER_AUDIO}/{mp3_name})\n\n"
        f"### 📋 Tujuan Pembelajaran, Deskripsi YouTube & Panduan Guru/Orang Tua\n{desk_yt}\n\n"
        f"### 🎬 Panduan Merakit Animasi di Canva (10 Adegan)\n" + "\n".join(panduan_storyboard) + "\n---\n\n"
    )
    lama = open(FILE_ARSIP, "r", encoding="utf-8").read() if os.path.exists(FILE_ARSIP) else ""
    with open(FILE_ARSIP, "w", encoding="utf-8") as f: f.write(baru + lama)
    print(f"SUKSES! Audio MP3 ekspresif siap: {out_mp3}")

if __name__ == "__main__":
    main()
