#!/usr/bin/env python3
"""
Lihat & ukur cahaya SEMUA lokasi di keempat jam, persis seperti yang tampil di game:
versi khusus jam (latar/<lokasi>_<jam>.jpg) bila ada, selain itu gambar dasar yang diwarnai otomatis
sesuai data/latar.txt (sama dengan TimeLook.kt).

Hasil:
  - tabel angka per lokasi & jam: kecerahan (L 0..100) dan kehangatan (b: + kuning/jingga, - biru)
  - gambar perbandingan (baris = lokasi, kolom = pagi/siang/sore/malam)

Pemakaian:
  pip install pillow numpy opencv-python-headless
  python3 tools/cek_cahaya.py [--gambar hasil.jpg] [--lokasi dapur ruang_makan ...]
"""
import argparse
import os
import re

import cv2
import numpy as np
from PIL import Image, ImageDraw

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
ASSETS = os.path.join(ROOT, "app", "src", "main", "assets")
LATAR = os.path.join(ASSETS, "latar")
JAM = ["pagi", "siang", "sore", "malam"]

# sama dengan TimeLook.kt: (skala RGB, geser RGB, saturasi) relatif terhadap siang
LOOKS = {
    "pagi": ([1.02, 1.0, 0.96], [6, 4, 0], 1.0),
    "siang": ([1, 1, 1], [0, 0, 0], 1.0),
    "sore": ([1.08, 0.9, 0.72], [10, 0, -6], 0.95),
    "malam": ([0.42, 0.48, 0.70], [0, 4, 22], 0.65),
    "malam_dalam": ([0.80, 0.64, 0.47], [4, 2, 0], 0.9),
}


def _diag(scale, off):
    m = np.eye(4)
    m[0, 0], m[1, 1], m[2, 2] = scale
    m[:3, 3] = off
    return m


def _sat(s):
    inv = 1 - s
    r, g, b = 0.213 * inv, 0.715 * inv, 0.072 * inv
    m = np.eye(4)
    m[:3, :3] = [[r + s, g, b], [r, g + s, b], [r, g, b + s]]
    return m


def time_matrix(base, target, dalam=False):
    """TimeLook.matrix: None = tidak diubah."""
    if base is None or target is None or base == target or base in ("tetap", "malam"):
        return None
    bs, bo, bsat = LOOKS[base]
    ts, to, tsat = LOOKS["malam_dalam" if dalam and target == "malam" else target]
    m = _diag([1 / s for s in bs], [-o / s for o, s in zip(bo, bs)])
    m = _sat(1 / bsat) @ m
    m = _sat(tsat) @ m
    m = _diag(ts, to) @ m
    return m


def apply(m, img: Image.Image) -> Image.Image:
    a = np.asarray(img.convert("RGB")).astype(np.float32)
    flat = a.reshape(-1, 3)
    out = flat @ m[:3, :3].T + m[:3, 3]
    return Image.fromarray(np.clip(out, 0, 255).reshape(a.shape).astype(np.uint8))


def labels():
    """{latar: waktu} dan himpunan latar ruang dalam, dari data/latar.txt."""
    lab, dalam, cur = {}, set(), None
    for line in open(os.path.join(ASSETS, "data", "latar.txt"), encoding="utf-8"):
        line = line.split("#")[0].strip()
        m = re.match(r"\[(.+)\]", line)
        if m:
            cur = m.group(1)
        elif cur and line.startswith("waktu"):
            lab[cur] = line.split("=", 1)[1].strip()
        elif cur and line.startswith("tempat") and line.split("=", 1)[1].strip() == "dalam":
            dalam.add(cur)
    return lab, dalam


def lokasi_list():
    out = []
    for line in open(os.path.join(ASSETS, "data", "lokasi.txt"), encoding="utf-8"):
        m = re.match(r"\[(.+)\]", line.strip())
        if m:
            out.append(m.group(1))
    return out


def tampil(lokasi: str, jam: str, lab: dict, dalam: set):
    """(gambar seperti di game, nama file, cara) untuk lokasi & jam."""
    var = os.path.join(LATAR, f"{lokasi}_{jam}.jpg")
    if os.path.exists(var):
        return Image.open(var).convert("RGB"), f"{lokasi}_{jam}", "versi jam"
    base = Image.open(os.path.join(LATAR, lokasi + ".jpg")).convert("RGB")
    m = time_matrix(lab.get(lokasi), jam, lokasi in dalam)
    if m is None:
        return base, lokasi, "asli" if lab.get(lokasi) != "malam" or jam == "malam" else "asli (malam, tak diterangkan)"
    return apply(m, base), lokasi, f"diwarnai {lab.get(lokasi)}→{jam}"


def ukur(img: Image.Image):
    a = np.asarray(img.convert("RGB").resize((60, 107))).astype(np.float32) / 255
    L = cv2.cvtColor(a, cv2.COLOR_RGB2LAB).reshape(-1, 3)
    return L[:, 0].mean(), L[:, 2].mean()  # kecerahan, kehangatan (b)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--gambar", help="simpan gambar perbandingan ke file ini")
    p.add_argument("--lokasi", nargs="*")
    a = p.parse_args()
    lab, dalam = labels()
    locs = a.lokasi or [l for l in lokasi_list() if os.path.exists(os.path.join(LATAR, l + ".jpg"))]

    print(f"{'lokasi':18s} " + " ".join(f"{j:>16s}" for j in JAM) + "   (terang / hangat)")
    cells = []
    for loc in locs:
        row = []
        for j in JAM:
            img, f, cara = tampil(loc, j, lab, dalam)
            L, b = ukur(img)
            row.append((img, f, cara, L, b))
        cells.append((loc, row))
        print(f"{loc:18s} " + " ".join(f"{r[3]:7.0f} / {r[4]:+5.0f} " for r in row))

    if a.gambar:
        w, h, pad = 120, 213, 16
        sheet = Image.new("RGB", (110 + w * 4, pad + len(cells) * (h + pad)), (24, 24, 28))
        d = ImageDraw.Draw(sheet)
        for i, j in enumerate(JAM):
            d.text((110 + i * w + 4, 2), j, fill=(230, 230, 230))
        for r, (loc, row) in enumerate(cells):
            y = pad + r * (h + pad)
            d.text((4, y + h // 2), loc[:17], fill=(230, 230, 230))
            for i, (img, f, cara, L, b) in enumerate(row):
                t = img.copy()
                t.thumbnail((w - 4, h))
                sheet.paste(t, (110 + i * w, y))
                d.text((110 + i * w + 2, y + h - 12), f"{L:.0f}/{b:+.0f}", fill=(255, 255, 120))
        sheet.save(a.gambar, quality=85)
        print("gambar:", a.gambar)


if __name__ == "__main__":
    main()
