#!/usr/bin/env python3
"""
Susun semua keping seorang karakter menjadi SATU lembar gambar (spritesheet) + daftar letaknya.

Masukan : seni/keping/<id>/<nama>.png  dan  <nama>.txt  ("latar | x, y, lebar, tinggi")
          (dibuat oleh tools/ambil_keping.py)
Keluaran: app/src/main/assets/keping/<id>.png   lembar berisi semua keping
          app/src/main/assets/keping/<id>.txt   satu baris per keping:
          nama | latar | x, y, lebar, tinggi (di latar, 0..1) | x, y, lebar, tinggi (di lembar, piksel)

Pemakaian:
  python3 tools/buat_lembar.py laras          # satu karakter
  python3 tools/buat_lembar.py --semua        # semua karakter di seni/keping/
"""
import argparse
import glob
import os
import sys

from PIL import Image

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SUMBER = os.path.join(ROOT, "seni", "keping")
TUJUAN = os.path.join(ROOT, "app", "src", "main", "assets", "keping")
LEBAR_MAKS = 2048
JARAK = 2  # piksel kosong antar keping, supaya tepi tidak saling bocor saat digambar


def susun(karakter: str) -> None:
    folder = os.path.join(SUMBER, karakter)
    files = sorted(glob.glob(os.path.join(folder, "*.png")))
    keping = []
    for f in files:
        nama = os.path.splitext(os.path.basename(f))[0]
        meta = os.path.join(folder, nama + ".txt")
        if not os.path.exists(meta):
            print(f"  lewati {nama}: {nama}.txt (posisi) tidak ada")
            continue
        latar, pos = [s.strip() for s in open(meta, encoding="utf-8").read().split("|", 1)]
        keping.append((nama, latar, pos, Image.open(f).convert("RGBA")))
    if not keping:
        sys.exit(f"Tidak ada keping di {folder}")

    # penataan rak sederhana: yang tinggi dulu, berjajar ke kanan, pindah baris bila penuh
    urut = sorted(keping, key=lambda k: -k[3].height)
    letak = {}
    x = y = tinggi_baris = 0
    lebar = 0
    for nama, _, _, im in urut:
        if im.width > LEBAR_MAKS:
            sys.exit(f"Keping {nama} lebih lebar dari {LEBAR_MAKS}px")
        if x + im.width > LEBAR_MAKS:
            x, y, tinggi_baris = 0, y + tinggi_baris + JARAK, 0
        letak[nama] = (x, y)
        x += im.width + JARAK
        lebar = max(lebar, x)
        tinggi_baris = max(tinggi_baris, im.height)
    tinggi = y + tinggi_baris

    lembar = Image.new("RGBA", (lebar, tinggi), (0, 0, 0, 0))
    baris = [
        f"# Lembar keping {karakter} — dibuat otomatis oleh tools/buat_lembar.py, jangan diubah manual.",
        "# nama | latar | x, y, lebar, tinggi (di latar, 0..1) | x, y, lebar, tinggi (di lembar, piksel)",
    ]
    for nama, latar, pos, im in sorted(keping, key=lambda k: k[0]):
        lx, ly = letak[nama]
        lembar.alpha_composite(im, (lx, ly))
        baris.append(f"{nama} | {latar} | {pos} | {lx}, {ly}, {im.width}, {im.height}")

    os.makedirs(TUJUAN, exist_ok=True)
    lembar.save(os.path.join(TUJUAN, karakter + ".png"), optimize=True)
    with open(os.path.join(TUJUAN, karakter + ".txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(baris) + "\n")
    kb = os.path.getsize(os.path.join(TUJUAN, karakter + ".png")) // 1024
    print(f"lembar {karakter}: {len(keping)} keping · {lebar}x{tinggi} px · {kb} KB")


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("karakter", nargs="*")
    p.add_argument("--semua", action="store_true")
    a = p.parse_args()
    ids = list(a.karakter)
    if a.semua:
        ids += sorted(d for d in os.listdir(SUMBER) if os.path.isdir(os.path.join(SUMBER, d)))
    if not ids:
        p.print_help()
        sys.exit(1)
    for k in ids:
        susun(k)


if __name__ == "__main__":
    main()
