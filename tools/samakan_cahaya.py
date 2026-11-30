#!/usr/bin/env python3
"""
Samakan nada cahaya gambar latar yang berlabel jam sama (pagi / siang / sore / malam).

Gambar latar dibuat AI satu per satu, jadi "pagi" di dapur bisa lebih gelap dari "malam",
atau "pagi" di kamar terlalu biru. Alat ini menyamakan terang, kontras, dan kehangatan warna
setiap gambar ke satu gambar ACUAN per jam (ruang warna LAB: rata-rata & sebaran tiap kanal).

Yang BISA diperbaiki : terang-gelap, kontras, warna hangat/dingin, kepekatan warna.
Yang TIDAK bisa      : arah sinar matahari, letak bayangan, lampu menyala/mati, langit di jendela.
                       Itu harus lewat gambar ulang (lihat docs/KEPING.md bagian "Aturan cahaya").

KELUARGA: koreksi yang dihitung dari latar kosong (mis. dapur_pagi) juga diterapkan PERSIS SAMA ke
gambar ruangan & jam yang sama yang berisi orang (dapur__ibu_pagi, dapur__ibu_pagi-ibu2, ...), supaya
warna ruangan tidak berganti saat orang datang/pergi. Keping di seni/keping/ yang diambil dari latar
itu juga ikut dikoreksi lalu lembarnya disusun ulang.

Mode --semua (disarankan): semua latar disamakan ke TARGET angka per jam, terpisah untuk ruang dalam & luar
(data/latar.txt "tempat"). Gambar dasar disamakan ke target jam aslinya ("waktu"), versi jam (_pagi, ...) ke target
jamnya. Target bisa diubah di TARGET di bawah. Lihat hasilnya dengan tools/cek_cahaya.py.
  python3 tools/samakan_cahaya.py --semua [--coba] [--kekuatan 0.75] [--hanya nama1 nama2 ...]
  Jalankan --semua penuh SEKALI saja; untuk gambar baru pakai --hanya (tools/proses_masuk.py melakukannya otomatis),
  supaya gambar lama tidak terus disimpan ulang.

Pemakaian (mode acuan gambar):
  pip install pillow numpy opencv-python-headless
  python3 tools/samakan_cahaya.py --acuan pagi=ruang_makan_pagi siang=ruang_tengah_siang malam=ruang_tengah_malam \\
      --gambar dapur_pagi kamar_laras_pagi ruang_tengah_pagi ... [--keluar folder] [--kekuatan 0.85] [--coba]
  Nama gambar tanpa .jpg (latar KOSONG), dicari di app/src/main/assets/latar/. Jam dibaca dari akhiran nama.
  Tanpa --keluar, file aslinya ditimpa. --coba hanya menampilkan apa yang akan diubah.
"""
import argparse
import glob
import os
import re
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
LATAR = os.path.join(ROOT, "app", "src", "main", "assets", "latar")
SENI = os.path.join(ROOT, "seni", "keping")
JAM = r"(pagi|siang|sore|malam)"

# Target rata-rata (L = kecerahan 0..100, b = kehangatan: + kuning/jingga, - biru) per tempat & jam.
# Diambil dari gambar yang sudah bagus: dalam = ruang_makan_pagi / ruang_tengah_siang / ruang_tengah / ruang_tengah_malam.
TARGET = {
    "dalam": {"pagi": (54, 15), "siang": (60, 11), "sore": (50, 26), "malam": (35, 20)},
    "luar": {"pagi": (53, 13), "siang": (57, 6), "sore": (47, 25), "malam": (24, -14)},
}

# Tidak ikut --semua: warnanya tidak bisa dipaksa tanpa rusak (langit biru senja jadi keruh). Perlu gambar ulang.
LEWATI = {"kota_besar"}


def lab(img: Image.Image) -> np.ndarray:
    rgb = np.asarray(img.convert("RGB")).astype(np.float32) / 255.0
    return cv2.cvtColor(rgb, cv2.COLOR_RGB2LAB)  # L 0..100, a/b bertanda


def stats(L: np.ndarray):
    flat = L.reshape(-1, 3)
    return flat.mean(0), flat.std(0) + 1e-3


def jam(name: str):
    m = re.search(r"_" + JAM + r"(?:_|-|$)", name)
    return m.group(1) if m else None


def koreksi(src_mean, src_std, ref_mean, ref_std, kekuatan):
    """Fungsi koreksi tetap (dihitung sekali dari latar kosong, dipakai untuk seluruh keluarganya)."""
    scale = np.clip(ref_std / src_std, 0.6, 1.6)

    def apply(img: Image.Image) -> Image.Image:
        has_alpha = img.mode == "RGBA"
        alpha = img.getchannel("A") if has_alpha else None
        L = lab(img)
        out = (L - src_mean) * scale + ref_mean
        out = L + (out - L) * kekuatan
        out[..., 0] = np.clip(out[..., 0], 0, 100)
        rgb = cv2.cvtColor(out.astype(np.float32), cv2.COLOR_LAB2RGB)
        res = Image.fromarray((np.clip(rgb, 0, 1) * 255).round().astype(np.uint8))
        if has_alpha:
            res.putalpha(alpha)
        return res

    return apply


def keluarga(nama: str, t: str):
    """latar kosong 'dapur_pagi' → gambar berisi orang dari ruangan & jam yang sama."""
    ruang = re.sub(r"_" + t + r"$", "", nama)
    out = []
    for f in sorted(glob.glob(os.path.join(LATAR, ruang + "__*.jpg"))):
        n = os.path.splitext(os.path.basename(f))[0]
        if jam(n) == t:
            out.append(n)
    return out


def keping_dari(latar_nama: str):
    """Keping di seni/keping/<id>/<nama>.png yang diambil dari latar ini."""
    out = []
    for meta in glob.glob(os.path.join(SENI, "*", "*.txt")):
        if open(meta, encoding="utf-8").read().split("|", 1)[0].strip() == latar_nama:
            out.append(meta[:-4] + ".png")
    return out


def baca_latar():
    lab, dalam, cur = {}, set(), None
    for line in open(os.path.join(ROOT, "app", "src", "main", "assets", "data", "latar.txt"), encoding="utf-8"):
        line = line.split("#")[0].strip()
        m = re.match(r"\[(.+)\]", line)
        if m:
            cur = m.group(1)
        elif cur and line.startswith("waktu"):
            lab[cur] = line.split("=", 1)[1].strip()
        elif cur and line.startswith("tempat") and line.split("=", 1)[1].strip() == "dalam":
            dalam.add(cur)
    return lab, dalam


def koreksi_target(img: Image.Image, target, kekuatan):
    """Fungsi koreksi: kecerahan dikali (bukan ditambah, supaya hitam tetap hitam), kehangatan digeser."""
    L = lab(img)
    mL, mb = L[..., 0].mean(), L[..., 2].mean()
    gain = float(np.clip((target[0] / max(mL, 1.0)) ** kekuatan, 0.75, 1.35))
    shift_b = (target[1] - mb) * kekuatan

    def apply(im: Image.Image) -> Image.Image:
        has_alpha = im.mode == "RGBA"
        alpha = im.getchannel("A") if has_alpha else None
        X = lab(im)
        X[..., 0] = np.clip(X[..., 0] * gain, 0, 100)
        X[..., 2] = X[..., 2] + shift_b
        rgb = cv2.cvtColor(X.astype(np.float32), cv2.COLOR_LAB2RGB)
        res = Image.fromarray((np.clip(rgb, 0, 1) * 255).round().astype(np.uint8))
        if has_alpha:
            res.putalpha(alpha)
        return res

    return apply, gain, shift_b


def keluarga_dasar(nama: str):
    """latar dasar 'ruang_makan' → gambar berisi orang tanpa jam (ruang_makan__ayah, ...-ayah2)."""
    out = []
    for f in sorted(glob.glob(os.path.join(LATAR, nama + "__*.jpg"))):
        n = os.path.splitext(os.path.basename(f))[0]
        if jam(n) is None:
            out.append(n)
    return out


def semua(kekuatan: float, coba: bool, hanya=None):
    lab_, dalam = baca_latar()
    files = sorted(os.path.splitext(f)[0] for f in os.listdir(LATAR) if f.endswith(".jpg"))
    lembar_ubah = set()
    for n in files:
        if "__" in n or "-" in n:
            continue  # gambar berisi orang ikut keluarganya
        if n in LEWATI or (hanya is not None and n not in hanya):
            continue
        if n in lab_:
            t = lab_[n]  # gambar dasar: waktu aslinya
            induk = n
        else:
            t = jam(n)
            induk = re.sub(r"_" + JAM + r"$", "", n)
        if t not in ("pagi", "siang", "sore", "malam"):
            continue  # tetap / tidak dikenal
        tempat = "dalam" if (n in dalam or induk in dalam) else "luar"
        target = TARGET[tempat][t]
        src = os.path.join(LATAR, n + ".jpg")
        fix, gain, sb = koreksi_target(Image.open(src), target, kekuatan)
        anggota = [n] + (keluarga_dasar(n) if n in lab_ else keluarga(n, t))
        kep = keping_dari(n)
        print(f"{n:24s} {tempat:5s} {t:5s} terang x{gain:.2f} hangat {sb:+5.1f}"
              + (f"  + {len(anggota) - 1} gambar berorang" if len(anggota) > 1 else "")
              + (f"  + {len(kep)} keping" if kep else ""))
        if coba:
            continue
        for m in anggota:
            path = os.path.join(LATAR, m + ".jpg")
            fix(Image.open(path)).save(path, quality=90, optimize=True)
        for k in kep:
            fix(Image.open(k).convert("RGBA")).save(k, optimize=True)
            lembar_ubah.add(os.path.basename(os.path.dirname(k)))
    for k in sorted(lembar_ubah):
        subprocess.run([sys.executable, os.path.join(ROOT, "tools", "buat_lembar.py"), k], check=True)


def main():
    if "--semua" in sys.argv:
        kek = float(sys.argv[sys.argv.index("--kekuatan") + 1]) if "--kekuatan" in sys.argv else 0.75
        hanya = None
        if "--hanya" in sys.argv:
            hanya = {x for x in sys.argv[sys.argv.index("--hanya") + 1:] if not x.startswith("--")}
        semua(kek, "--coba" in sys.argv, hanya)
        return
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--acuan", nargs="+", required=True, help="jam=nama_gambar, mis. pagi=ruang_makan_pagi")
    p.add_argument("--gambar", nargs="+", required=True)
    p.add_argument("--keluar")
    p.add_argument("--kekuatan", type=float, default=0.85, help="0..1, seberapa kuat disamakan")
    p.add_argument("--coba", action="store_true")
    a = p.parse_args()

    acuan = {}
    for item in a.acuan:
        t, n = item.split("=", 1)
        acuan[t] = stats(lab(Image.open(os.path.join(LATAR, n + ".jpg"))))

    lembar_ubah = set()
    for n in a.gambar:
        t = jam(n)
        if t not in acuan:
            print("lewati (tak ada acuan untuk jamnya):", n)
            continue
        src = os.path.join(LATAR, n + ".jpg")
        fix = koreksi(*stats(lab(Image.open(src))), *acuan[t], a.kekuatan)
        anggota = [n] + keluarga(n, t)
        kep = keping_dari(n)
        print(f"{n} ({t}): {', '.join(anggota[1:]) or '-'}" + (f" · keping: {len(kep)}" if kep else ""))
        if a.coba:
            continue
        for m in anggota:
            path = os.path.join(LATAR, m + ".jpg")
            dst = os.path.join(a.keluar, m + ".jpg") if a.keluar else path
            if a.keluar:
                os.makedirs(a.keluar, exist_ok=True)
            fix(Image.open(path)).save(dst, quality=90, optimize=True)
        if not a.keluar:
            for k in kep:
                fix(Image.open(k).convert("RGBA")).save(k, optimize=True)
                lembar_ubah.add(os.path.basename(os.path.dirname(k)))
    for k in sorted(lembar_ubah):
        subprocess.run([sys.executable, os.path.join(ROOT, "tools", "buat_lembar.py"), k], check=True)


if __name__ == "__main__":
    main()
