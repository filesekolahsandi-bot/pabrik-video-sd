import os, wave, math, textwrap, urllib.request, urllib.parse
import edge_tts
from PIL import Image, ImageDraw, ImageFont

PALET = [
    ((25, 118, 210), (235, 246, 255), (255, 193, 7)),
    ((46, 125, 50),  (238, 250, 240), (255, 152, 0)),
    ((230, 81, 0),   (255, 245, 235), (3, 169, 244)),
    ((106, 27, 154), (248, 240, 255), (255, 213, 79)),
    ((0, 131, 143),  (235, 252, 255), (255, 112, 67))
]

async def buat_suara_guru(teks, out_mp3):
    comm = edge_tts.Communicate(teks, "id-ID-ArdiNeural", rate="+0%", pitch="+3Hz")
    await comm.save(out_mp3)

def buat_bgm_ceria(durasi, out_wav):
    sr = 22050
    total = int(durasi * sr)
    nada = [523.25, 659.25, 783.99, 880.00, 783.99, 659.25, 587.33, 783.99]
    spk = int(0.45 * sr)
    with wave.open(out_wav, "w") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sr)
        buf = bytearray()
        for i in range(total):
            f = nada[(i // spk) % len(nada)]
            pos = (i % spk) / spk
            amp = math.sin(math.pi * pos) ** 1.5
            val = int(1800 * amp * math.sin(2 * math.pi * f * (i / sr)))
            buf.extend(val.to_bytes(2, byteorder="little", signed=True))
        wf.writeframes(buf)

def get_font(sz):
    for p in ["/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf"]:
        if os.path.exists(p): return ImageFont.truetype(p, sz)
    return ImageFont.load_default()

def gambar_guru_vektor(d, x0, y0, idx):
    d.rounded_rectangle([x0, y0, x0+440, y0+410], radius=30, fill=(255, 248, 225), outline=(255, 179, 0), width=6)
    cx, cy = x0 + 220, y0 + 185
    baju = [(30, 136, 229), (67, 160, 71), (244, 81, 30)][idx % 3]
    d.pieslice([cx-110, cy+55, cx+110, cy+215], 180, 360, fill=baju)
    d.ellipse([cx-65, cy-75, cx+65, cy+55], fill=(255, 218, 185), outline=(93, 64, 55), width=3)
    d.pieslice([cx-68, cy-82, cx+68, cy-10], 180, 360, fill=(45, 45, 50))
    d.ellipse([cx-42, cy-25, cx-8, cy+5], outline=(33, 33, 33), width=4)
    d.ellipse([cx+8, cy-25, cx+42, cy+5], outline=(33, 33, 33), width=4)
    d.line([cx-8, cy-10, cx+8, cy-10], fill=(33, 33, 33), width=4)
    d.ellipse([cx-29, cy-15, cx-19, cy-5], fill=(33, 33, 33))
    d.ellipse([cx+21, cy-15, cx+31, cy-5], fill=(33, 33, 33))
    d.arc([cx-25, cy+5, cx+25, cy+35], 10, 170, fill=(211, 47, 47), width=4)
    teks = ["Ayo Perhatikan!", "Coba Tebak Yuk!", "Kamu Hebat!"][idx % 3]
    d.rounded_rectangle([x0+65, y0+340, x0+375, y0+395], radius=12, fill=(255, 255, 255), outline=baju, width=4)
    d.text((x0+105, y0+353), teks, fill=baju, font=get_font(24))

def buat_slide(no, judul_vid, sub_judul, poin, sub_bawah, img_en, out_jpg):
    w_hdr, w_bg, w_aksen = PALET[(no - 1) % len(PALET)]
    img = Image.new("RGB", (1280, 720), w_bg)
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, 1280, 82], fill=w_hdr)
    d.text((35, 24), f"RUANG BELAJAR SD  |  {judul_vid[:52]}", fill=(255, 255, 255), font=get_font(26))
    d.rounded_rectangle([35, 105, 775, 540], radius=24, fill=(255, 255, 255), outline=w_hdr, width=4)
    d.text((65, 128), sub_judul[:36], fill=w_hdr, font=get_font(34))
    d.line([65, 178, 745, 178], fill=w_aksen, width=6)

    y = 205
    for line in poin.split("\n"):
        if not line.strip(): continue
        for sub in textwrap.wrap(line.strip(), width=36):
            if y < 500:
                d.text((65, y), sub, fill=(30, 35, 45), font=get_font(28))
                y += 40
        y += 12

    p = urllib.parse.quote(f"cute 2d kids cartoon vector illustration, bright colors, {img_en}")
    url = f"https://pollinations.ai{p}?width=512&height=512&seed={no*99}&nologo=true"
    tmp = f"raw_{no}.jpg"
    ok = False
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=25) as r, open(tmp, "wb") as f: f.write(r.read())
        ilus = Image.open(tmp).convert("RGB").resize((440, 410))
        img.paste(ilus, (805, 115))
        d.rounded_rectangle([805, 115, 1245, 525], radius=20, outline=w_aksen, width=6)
        ok = True
    except Exception: pass
    finally:
        if os.path.exists(tmp): os.remove(tmp)

    if not ok: gambar_guru_vektor(d, 805, 115, no)

    d.rounded_rectangle([35, 560, 1245, 695], radius=18, fill=(25, 30, 40), outline=w_aksen, width=4)
    baris_sub = textwrap.wrap(sub_bawah, width=68)[:2]
    sy = 582 if len(baris_sub) > 1 else 608
    for sb in baris_sub:
        d.text((60, sy), sb, fill=(255, 255, 255), font=get_font(27))
        sy += 42
    img.save(out_jpg, "JPEG", quality=90)
