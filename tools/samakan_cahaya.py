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

Pemakaian:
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


def main():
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
