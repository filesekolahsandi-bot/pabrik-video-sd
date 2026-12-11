import os, re, time, wave
from datetime import datetime, timezone, timedelta
from google import genai
from google.genai import types
from moviepy import AudioFileClip, concatenate_audioclips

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
            print(f"Retry teks {i+1}: {e}")
            time.sleep(8)
    raise RuntimeError("Server AI sibuk.")

def cek_judul_lama():
    if not os.path.exists(FILE_ARSIP): return ""
    with open(FILE_ARSIP, "r", encoding="utf-8") as f:
        return ", ".join([l.strip() for l in f if l.startswith("## ")][-25:])

def simpan_pcm_ke_wav(pcm_bytes, out_wav, sample_rate=24000):
    with wave.open(out_wav, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        wf.writeframes(pcm_bytes)

def rekam_dialog_gemini(naskah_bagian, out_wav):
    # Menggunakan Multi-Speaker Gemini Native Audio agar Kakak & Adik berdialog dalam 1 panggilan
    instruksi = (
        "Bacakan naskah drama edukasi anak SD berikut dalam Bahasa Indonesia dengan ekspresi yang sangat hidup, ceria, hangat, "
        "ada tawa ringan saat senang, dan nada penasaran saat bertanya layaknya pengisi suara kartun anak profesional:\n\n"
        + naskah_bagian
    )
    for percobaan in range(4):
        try:
            response = client.models.generate_content(
                model="gemini-2.5-flash-preview-tts",
                contents=instruksi,
                config=types.GenerateContentConfig(
                    response_modalities=["AUDIO"],
                    speech_config=types.SpeechConfig(
                        multi_speaker_voice_config=types.MultiSpeakerVoiceConfig(
                            speaker_voice_configs=[
                                types.SpeakerVoiceConfig(
                                    speaker="KAKAK",
                                    voice_config=types.VoiceConfig(
                                        prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name="Aoede")
                                    )
                                ),
                                types.SpeakerVoiceConfig(
                                    speaker="ADIK",
                                    voice_config=types.VoiceConfig(
                                        prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name="Puck")
                                    )
                                )
                            ]
                        )
                    )
                )
            )
            for part in response.candidates[0].content.parts:
                if part.inline_data and part.inline_data.data:
                    simpan_pcm_ke_wav(part.inline_data.data, out_wav)
                    return
        except Exception as e:
            print(f"Menunggu kuota Gemini Audio (percobaan {percobaan+1}): {e}")
            time.sleep(20)
    raise RuntimeError("Gemini Audio sedang penuh setelah 4 kali mencoba.")

def main():
    os.makedirs(FOLDER_AUDIO, exist_ok=True)
    h1 = tanya_gemini(f"Pakar Kurikulum Merdeka SD Indonesia. Pilih 1 Fase & Kelas (Fase A Kelas 1-2, Fase B Kelas 3-4, atau Fase C Kelas 5-6), 1 mapel Kurikulum Merdeka (IPAS, Matematika, Bahasa Indonesia, atau Pendidikan Pancasila), dan 1 topik Capaian Pembelajaran (CP) menarik untuk video 3-5 menit. Hindari: [{cek_judul_lama()}]. Balas HANYA format: Fase X (Kelas Y) - Mapel | Judul Video")
    kelas_mapel, judul_video = [x.strip() for x in h1.split("|", 1)]
    print(f"Membuat paket Gemini Multi-Speaker: {kelas_mapel} - {judul_video}")

    p_naskah = f"""Buat naskah video animasi edukasi SD Kurikulum Merdeka (gaya dialog interaktif KAKAK dan ADIK yang ceria & ekspresif seperti kartun Geniora) untuk [{kelas_mapel}] topik "{judul_video}".
    Sisipkan nilai Profil Pelajar Pancasila secara alami.
    Buat tepat **8 adegan berurutan** (total 380-450 kata).
    Balas HANYA dengan format persis ini untuk 8 adegan:
    ===ADEGAN===
    PERAN: KAKAK atau ADIK
    DIALOG: (2-3 kalimat percakapan ceria, natural, ekspresif, tanpa simbol bintang/pagar/kurung)
    KOTAK_BIRU: (Judul kotak & 2 poin singkat untuk ditempel di Canva)
    KATA_KUNCI_CANVA: (2-3 kata kunci bahasa Inggris untuk mencari elemen vektor flat di Canva)
    ===ADEGAN==="""

    respon = tanya_gemini(p_naskah)
    blok_list = [b.strip() for b in respon.split("===ADEGAN===") if "DIALOG:" in b][:8]

    naskah_paruh_1, naskah_paruh_2, panduan_storyboard = [], [], []
    for idx, blok in enumerate(blok_list, 1):
        m_peran = re.search(r"PERAN:\s*(KAKAK|ADIK)", blok, re.I)
        m_dial = re.search(r"DIALOG:(.*?)(?=KOTAK_BIRU:|$)", blok, re.S)
        m_kotak = re.search(r"KOTAK_BIRU:(.*?)(?=KATA_KUNCI_CANVA:|$)", blok, re.S)
        m_kw = re.search(r"KATA_KUNCI_CANVA:(.*)", blok, re.S)

        peran = m_peran.group(1).upper() if m_peran else ("ADIK" if idx % 2 == 0 else "KAKAK")
        dialog = re.sub(r'[*#_`~>\[\]\n]+', ' ', m_dial.group(1)).strip() if m_dial else f"Ayo belajar {judul_video}!"
        kotak = m_kotak.group(1).strip() if m_kotak else judul_video
        kw = m_kw.group(1).strip() if m_kw else "flat vector kids learning"

        baris_naskah = f"{peran}: {dialog}"
        if idx <= 4:
            naskah_paruh_1.append(baris_naskah)
        else:
            naskah_paruh_2.append(baris_naskah)

        panduan_storyboard.append(
            f"#### Adegan {idx} — Suara: **{peran}**\n"
            f"* **Teks Kotak Biru Canva:** {kotak}\n"
            f"* **Cari Elemen di Canva:** `{kw}`\n"
            f"* **Ucapan:** \"{dialog}\"\n"
        )

    print("Merekam paruh 1 dengan Gemini Multi-Speaker...")
    rekam_dialog_gemini("\n".join(naskah_paruh_1), "bagian1.wav")
    time.sleep(15) # Jeda agar aman dari batas per menit API gratis
    print("Merekam paruh 2 dengan Gemini Multi-Speaker...")
    rekam_dialog_gemini("\n".join(naskah_paruh_2), "bagian2.wav")

    desk_yt = tanya_gemini(f"Buat deskripsi YouTube Kurikulum Merdeka [{kelas_mapel}] '{judul_video}': tujuan pembelajaran singkat, 2 ide aktivitas proyek/pendampingan untuk guru & orang tua, dan 5 hashtag (#KurikulumMerdeka dll).")
    ac1 = AudioFileClip("bagian1.wav")
    ac2 = AudioFileClip("bagian2.wav")
    audio_final = concatenate_audioclips([ac1, ac2])
    dur_menit = round(audio_final.duration / 60, 1)

    wib = timezone(timedelta(hours=7))
    now = datetime.now(wib)
    slug = re.sub(r'[^a-zA-Z0-9]+', '_', f"{kelas_mapel}_{judul_video}").strip('_')[:55]
    mp3_name = f"{now.strftime('%Y%m%d_%H%M')}_{slug}.mp3"
    out_mp3 = os.path.join(FOLDER_AUDIO, mp3_name)

    audio_final.write_audiofile(out_mp3, logger=None)
    audio_final.close()
    ac1.close()
    ac2.close()
    for f in ["bagian1.wav", "bagian2.wav"]:
        if os.path.exists(f): os.remove(f)

    baru = (
        f"## {kelas_mapel}: {judul_video}\n"
        f"*Kurikulum Merdeka (Gemini Multi-Speaker Audio) | Dibuat: {now.strftime('%d-%m-%Y %H:%M WIB')} | Durasi Audio: ±{dur_menit} Menit*\n\n"
        f"* 🎧 **Download Audio Dialog Ekspresif (.mp3):** [`{mp3_name}`](./{FOLDER_AUDIO}/{mp3_name})\n\n"
        f"### 📋 Tujuan Pembelajaran, Deskripsi YouTube & Panduan Guru/Orang Tua\n{desk_yt}\n\n"
        f"### 🎬 Panduan Merakit Animasi di Canva (8 Adegan)\n" + "\n".join(panduan_storyboard) + "\n---\n\n"
    )
    lama = open(FILE_ARSIP, "r", encoding="utf-8").read() if os.path.exists(FILE_ARSIP) else ""
    with open(FILE_ARSIP, "w", encoding="utf-8") as f: f.write(baru + lama)
    print(f"SUKSES! Audio Gemini Multi-Speaker siap: {out_mp3}")

if __name__ == "__main__":
    main()
