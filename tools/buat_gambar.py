#!/usr/bin/env python3
"""
Buat gambar baru otomatis lewat Pollinations (gen.pollinations.ai) dari seni/daftar_gambar.txt:
  - latar : versi jam dari latar yang ada (prompt kunci + blok jam, docs/PROMPT_KEPING_CAHAYA.md)
  - keping: karakter beraktivitas di latar kosong (gambar referensi karakter ikut dikirim),
            lalu dipotong jadi keping & dimasukkan ke lembar (tools/ambil_keping.py, cara lembut).

Yang sudah ada hasilnya dilewati. Berhenti rapi bila saldo Pollinations habis (coba lagi besok / isi saldo).
Setiap hasil disimpan juga di seni/hasil_ai/ untuk diperiksa.

Kunci API: variabel POLLINATIONS_KEY (sk_...). Di sesi Claude, kunci disuntikkan otomatis oleh jaringan.
Model bawaan: microsoft/mai-image-2.7 (gratis, gaya anime, susunan ruangan tetap). Ganti dengan --model.

Pemakaian:
  python3 tools/buat_gambar.py                 # kerjakan daftar sampai habis / saldo habis
  python3 tools/buat_gambar.py --maks 3        # paling banyak 3 gambar
  python3 tools/buat_gambar.py --hanya ayah    # hanya baris yang memuat kata ini
  python3 tools/buat_gambar.py --coba          # tampilkan apa yang akan dibuat
  python3 tools/buat_gambar.py --hanya ayah --kandidat 3     # 3 versi per keping untuk dipilih
  python3 tools/buat_gambar.py --pilih seni/hasil_ai/ayah__ruang_makan_pagi__2.jpg
  python3 tools/buat_gambar.py --ulang ayah/ruang_makan_pagi # buat ulang keping yang sudah ada
"""
import argparse
import base64
import io
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ASSETS = os.path.join(ROOT, "app", "src", "main", "assets")
LATAR = os.path.join(ASSETS, "latar")
DAFTAR = os.path.join(ROOT, "seni", "daftar_gambar.txt")
HASIL = os.path.join(ROOT, "seni", "hasil_ai")
URL = "https://gen.pollinations.ai/v1/images/edits"

STYLE = ("Same anime visual novel art style as the base image: modern Japanese anime, clean thin lineart, "
         "soft cel shading, gentle colors.")

KUNCI_LATAR = ("Use the attached image as the exact base image. Keep the SAME place, same camera angle, same framing, "
               "same zoom and composition, every object and building in exactly the same position, size and shape. "
               "Do not add or remove anything. No people, no text. Change ONLY the time of day and the lighting: ")

JAM = {
    ("dalam", "pagi"): "early morning, about 7 AM. Soft golden sunlight enters through the windows from the LEFT side, "
                       "long soft shadows fall to the right. Windows show a pale blue morning sky. Lamps are OFF.",
    ("dalam", "siang"): "midday, about 12 noon. Bright even daylight from high above, short shadows. Windows show a clear "
                        "blue sky with a few white clouds. Neutral white light, lamps are OFF.",
    ("dalam", "sore"): "late afternoon, about 5 PM. Warm orange sunlight enters from the RIGHT side, long shadows fall to "
                       "the left. Windows show a golden-orange sky. Lamps still OFF.",
    ("dalam", "malam"): "night, about 8 PM. Windows show a dark navy-blue night sky, no sunlight. All ceiling and table "
                        "lamps are ON, giving warm yellow light and soft warm pools of light on the floor.",
    ("luar", "pagi"): "early morning, about 7 AM. Low golden sun from the LEFT side, long soft shadows falling to the "
                      "right, pale blue sky with light morning haze. Street lamps OFF.",
    ("luar", "siang"): "midday, about 12 noon. Bright sun high above, short shadows, clear deep-blue sky with white "
                       "clouds, vivid natural colors. Street lamps OFF.",
    ("luar", "sore"): "late afternoon, about 5 PM. Warm orange sun low on the RIGHT side, long shadows falling to the "
                      "left, golden-orange and pink sky. Street lamps OFF.",
    ("luar", "malam"): "night, about 8 PM. Dark navy-blue sky with the moon and stars, cool blue moonlight, street lamps "
                       "and house windows glowing warm yellow. No sunlight.",
}

# Ciri wajib tiap karakter (diambil dari gambar karakter aslinya) + larangan, supaya wajah & postur tidak ditafsirkan ulang.
KARAKTER = {
    "ayah": ("the father, Indonesian fisherman, 44 years old. MUST match: lean wiry build with a slim waist and sinewy arms "
             "(NOT muscular, NOT bulky), narrow long face with high cheekbones and a defined jaw, fine age lines around the "
             "eyes and on the forehead, tired kind eyes, short messy black hair with clearly visible grey strands at the "
             "temples, short stubble beard and thin mustache, deeply tanned sun-weathered skin. Do NOT make him younger, "
             "rounder-faced or more muscular than the reference"),
    "ibu": ("the mother, Indonesian woman, 41 years old. MUST match: soft full figure (plump, not slim), round warm motherly "
            "face, black hair tied in a low bun with a few loose strands, small gold hoop earrings, light tan skin, gentle "
            "smile. Do NOT make her younger or slimmer than the reference"),
    "laras": ("the little sister Laras, Indonesian girl, 11 years old, small child body (much shorter than the adults), "
              "round childish face, big bright brown eyes, black hair in two short pigtails with straight bangs, light tan "
              "skin, child-appropriate. Do NOT make her look older than 11"),
    "bayu": ("Bayu, Indonesian teenage boy, about 17, slim athletic build, short spiky black hair, tanned skin, bright "
             "cheerful grin. Do NOT make him older or bulkier than the reference"),
    "sekar": ("Sekar, Indonesian teenage girl, about 17, long straight black hair with a purple headband, round thin-framed "
              "glasses, calm gentle face, slim build. Do NOT change her glasses or hairstyle"),
}

KUNCI_KARAKTER = ("Image 2 (full body) and image 3 (face close-up) show the SAME person and are the exact reference: "
                  "keep the identical face shape, eyes, nose, mouth, eyebrows, facial hair, hairstyle, hair color, skin tone, "
                  "age and body proportions. Only the pose, clothes (if described) and lighting may change.")


def kunci_api():
    return os.environ.get("POLLINATIONS_KEY") or "proxy-injected"


def data_uri(im: Image.Image) -> str:
    buf = io.BytesIO()
    im.convert("RGB").save(buf, "JPEG", quality=90)
    return "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()


class SaldoHabis(Exception):
    pass


def edit(model, prompt, images, size, seed):
    body = {"model": model, "prompt": prompt, "image": [{"image_url": data_uri(i)} for i in images],
            "size": size, "seed": seed}
    req = urllib.request.Request(URL, data=json.dumps(body).encode(),
                                 headers={"Content-Type": "application/json", "Authorization": f"Bearer {kunci_api()}"})
    try:
        with urllib.request.urlopen(req, timeout=300) as r:
            d = json.loads(r.read())
    except urllib.error.HTTPError as e:
        msg = e.read().decode(errors="replace")[:400]
        if e.code == 402:
            raise SaldoHabis(msg)
        raise RuntimeError(f"HTTP {e.code}: {msg}")
    return Image.open(io.BytesIO(base64.b64decode(d["data"][0]["b64_json"]))).convert("RGB")


def latar_sumber(nama):
    sys.path.insert(0, os.path.dirname(__file__))
    from proses_masuk import latar_sumber as ls
    return ls(nama)


def ref_karakter(cid):
    """(seluruh badan, wajah close-up) di atas latar abu-abu polos."""
    p = os.path.join(ASSETS, "karakter", cid + ".png")
    if not os.path.exists(p):
        p = os.path.join(ASSETS, "karakter", cid + ".webp")
    im = Image.open(p).convert("RGBA")
    g = Image.new("RGBA", im.size, (128, 128, 128, 255))
    g.alpha_composite(im)
    g = g.convert("RGB")
    # wajah: bagian atas badan (sekitar 33% tinggi), di tengah kepala
    import numpy as np
    a = np.asarray(im)[..., 3] > 20
    ys, xs = np.where(a)
    top, bottom = ys.min(), ys.max()
    h = int((bottom - top) * 0.33)
    head = xs[ys < top + h // 2]
    cx = int(head.mean()) if len(head) else im.width // 2
    face = g.crop((max(0, cx - h // 2 - h // 6), max(0, top - h // 10), min(im.width, cx + h // 2 + h // 6), top + h))
    face = face.resize((768, int(768 * face.height / face.width)), Image.LANCZOS)
    body = g.copy()
    body.thumbnail((640, 1100))
    return body, face


def baca_daftar():
    out = []
    for line in open(DAFTAR, encoding="utf-8"):
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        out.append([x.strip() for x in line.split("|")])
    return out


def sudah(item):
    if item[0] == "latar":
        return os.path.exists(os.path.join(HASIL, item[1] + ".jpg"))
    return os.path.exists(os.path.join(ROOT, "seni", "keping", item[1], item[2] + ".png"))


def ukuran(im):
    # kelipatan 16 terdekat, rasio sama
    return f"{round(im.width / 16) * 16}x{round(im.height / 16) * 16}"


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--model", default="microsoft/mai-image-2.7")
    p.add_argument("--maks", type=int, default=999)
    p.add_argument("--hanya")
    p.add_argument("--seed", type=int, default=7)
    p.add_argument("--coba", action="store_true")
    p.add_argument("--kandidat", type=int, default=1, help="jumlah versi per keping untuk dipilih (biaya ikut berlipat)")
    p.add_argument("--ulang", nargs="*", default=[], help="buat ulang keping ini walau sudah ada, mis. ayah/ruang_makan_pagi")
    p.add_argument("--pilih", help="pakai kandidat ini jadi keping, mis. seni/hasil_ai/ayah__ruang_makan_pagi__2.jpg")
    a = p.parse_args()

    if a.pilih:
        nm = os.path.splitext(os.path.basename(a.pilih))[0].split("__")
        cid, nama = nm[0], nm[1]
        src = latar_sumber(nama)
        subprocess.run([sys.executable, os.path.join(ROOT, "tools", "ambil_keping.py"),
                        os.path.join(LATAR, src + ".jpg"), a.pilih, cid, nama], check=True)
        return
    for u in ([] if a.coba else a.ulang):
        cid, nama = u.split("/", 1)
        for ext in (".png", ".txt"):
            f = os.path.join(ROOT, "seni", "keping", cid, nama + ext)
            if os.path.exists(f):
                os.remove(f)

    ulang = {tuple(u.split("/", 1)) for u in a.ulang}
    todo = [i for i in baca_daftar() if (not sudah(i) or (i[0] == "keping" and (i[1], i[2]) in ulang))
            and (not a.hanya or a.hanya in " ".join(i))]
    print(f"{len(todo)} gambar belum ada" + (f" (dibatasi {a.maks})" if a.maks < len(todo) else ""))
    os.makedirs(HASIL, exist_ok=True)
    dibuat = 0
    for item in todo[: a.maks]:
        try:
            if item[0] == "latar":
                _, nama, dari, jam, tempat = item
                base = Image.open(os.path.join(LATAR, dari + ".jpg")).convert("RGB")
                prompt = KUNCI_LATAR + JAM[(tempat, jam)] + " " + STYLE
                print(f"latar  {nama:28s} dari {dari} …", flush=True)
                if a.coba:
                    continue
                im = edit(a.model, prompt, [base], ukuran(base), a.seed).resize(base.size, Image.LANCZOS)
                im.save(os.path.join(HASIL, nama + ".jpg"), quality=92)
                os.makedirs(os.path.join(ROOT, "seni", "masuk", "latar"), exist_ok=True)
                im.save(os.path.join(ROOT, "seni", "masuk", "latar", nama + ".jpg"), quality=92)
            else:
                _, cid, nama, aktivitas = item
                src = latar_sumber(nama)
                if not src:
                    print(f"lewati {cid}/{nama}: latar kosong belum ada")
                    continue
                base = Image.open(os.path.join(LATAR, src + ".jpg")).convert("RGB")
                desc = KARAKTER.get(cid, f"the character {cid}")
                prompt = (f"Image 1 is the background scene. {KUNCI_KARAKTER} The person is {desc}. "
                          f"Edit image 1: add exactly this one person, {aktivitas}. "
                          "Natural relaxed posture that fits the activity, correct size compared to the furniture and doors. "
                          "Do NOT change the camera, framing, zoom or composition: every wall, window, furniture and floor tile "
                          "must stay in exactly the same position and size. Keep the same light direction and colors as image 1, "
                          "natural contact shadows. " + STYLE + " No other people, no text.")
                print(f"keping {cid + '/' + nama:28s} di {src} …", flush=True)
                if a.coba:
                    continue
                body, face = ref_karakter(cid)
                kandidat = []
                for k in range(a.kandidat):
                    im = edit(a.model, prompt, [base, body, face], ukuran(base), a.seed + k).resize(base.size, Image.LANCZOS)
                    fk = os.path.join(HASIL, f"{cid}__{nama}__{k + 1}.jpg")
                    im.save(fk, quality=92)
                    kandidat.append(fk)
                    print(f"    kandidat {k + 1}: {os.path.relpath(fk, ROOT)}")
                if a.kandidat > 1:
                    # beberapa kandidat: dipilih dulu (lihat seni/hasil_ai/), lalu: --pilih <file>
                    continue
                f = kandidat[0]
                r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "ambil_keping.py"),
                                    os.path.join(LATAR, src + ".jpg"), f, cid, nama], capture_output=True, text=True)
                print("   ", (r.stdout or r.stderr).strip().splitlines()[-1] if (r.stdout or r.stderr).strip() else "")
            dibuat += 1
        except SaldoHabis as e:
            print("\nSaldo Pollinations habis — berhenti. Lanjutkan besok (saldo gratis diisi ulang) atau isi saldo.\n ", e)
            break
        except Exception as e:
            print("   gagal:", e)
        time.sleep(2)
    # latar baru → masuk ke assets + samakan cahaya
    if dibuat and os.listdir(os.path.join(ROOT, "seni", "masuk", "latar")):
        subprocess.run([sys.executable, os.path.join(ROOT, "tools", "proses_masuk.py")])
    print(f"selesai: {dibuat} gambar dibuat")


if __name__ == "__main__":
    main()
