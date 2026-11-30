#!/usr/bin/env python3
"""
Rapikan potongan karakter (PNG/WebP transparan yang dulu dipotong dari latar putih).

Masalah potongan lama (tools/hapus_latar.py menebak "putih = latar"):
  - baju putih, kerah, kilau rambut ikut jadi tembus pandang;
  - tepi menyisakan garis putih (halo) saat ditaruh di latar gelap;
  - bintik-bintik kecil yang lepas dari badan.

Cara kerja:
  1. Tempel potongan lama ke atas putih -> kembali ke gambar asli berlatar putih.
  2. Model AI khusus gambar anime (isnet-anime) menentukan bentuk badan -> bagian dalam dibuat padat.
  3. Tepi tetap memakai alpha lama yang halus (helai rambut tidak hilang), tapi hanya di sekitar badan.
  4. Warna tepi dibersihkan dari campuran putih latar (dekontaminasi) -> tidak ada garis putih.
  5. Bintik lepas dibuang.

Pemakaian:
  pip install pillow numpy scipy "rembg[cpu]"
  python3 tools/rapikan_potongan.py app/src/main/assets/karakter/ibu.png [file lain ...]
  python3 tools/rapikan_potongan.py --semua            # semua file di assets/karakter (kecuali *_foto)
  Tambah --keluar <folder> untuk menyimpan hasil ke folder lain (bawaan: menimpa file aslinya).
"""
import argparse
import glob
import os
import sys

import numpy as np
from PIL import Image
from scipy import ndimage as ndi

KARAKTER = os.path.join(os.path.dirname(__file__), "..", "app", "src", "main", "assets", "karakter")


def rapikan(path: str, session) -> Image.Image:
    from rembg import remove

    src = Image.open(path).convert("RGBA")
    a_old = np.asarray(src)[..., 3].astype(np.float32) / 255.0

    # 1) kembali ke gambar berlatar putih
    white = Image.new("RGBA", src.size, (255, 255, 255, 255))
    white.alpha_composite(src)
    C = np.asarray(white.convert("RGB")).astype(np.float32)

    # 2) bentuk badan dari model AI
    m = np.asarray(remove(white.convert("RGB"), session=session, only_mask=True)).astype(np.float32) / 255.0
    body = m > 0.5
    # (sengaja tanpa fill_holes: celah antara lengan dan badan harus tetap tembus)
    # buang pulau kecil dari model
    lab, n = ndi.label(body)
    if n > 1:
        sizes = ndi.sum(body, lab, range(1, n + 1))
        body = np.isin(lab, 1 + np.flatnonzero(sizes >= max(2000, sizes.max() * 0.01)))
    # pasti badan -> padat. Hanya bagian yang model sangat yakin dan jauh dari tepi,
    # supaya celah putih di sela rambut tidak ikut jadi padat.
    core = ndi.binary_erosion(body, iterations=10) & (m > 0.97)
    near = ndi.binary_dilation(body, iterations=10)        # boleh ada helai rambut halus

    # 3) alpha akhir: padat di dalam, alpha lama (halus) di tepi, nol jauh di luar
    a = np.where(core, 1.0, a_old)
    a = np.where(near, a, 0.0)
    a[a < 0.04] = 0.0

    # 5) bintik lepas yang tidak tersambung ke badan
    vis = a > 0.04
    lab, n = ndi.label(vis)
    if n > 1:
        sizes = ndi.sum(vis, lab, range(1, n + 1))
        keep = 1 + np.flatnonzero(sizes >= 150)
        a = np.where(np.isin(lab, keep), a, 0.0)

    # 4) dekontaminasi: C = a*F + (1-a)*255  ->  F = (C - (1-a)*255) / a
    edge = (a > 0) & (a < 0.999)
    F = C.copy()
    aa = np.clip(a, 1e-3, 1.0)[..., None]
    F[edge] = np.clip((C[edge] - (1 - aa[edge]) * 255.0) / aa[edge], 0, 255)
    # tepi yang sangat tipis: pakai warna badan terdekat agar tidak bercak
    thin = (a > 0) & (a < 0.25)
    if thin.any():
        solid = a >= 0.6
        _, (iy, ix) = ndi.distance_transform_edt(~solid, return_indices=True)
        F[thin] = F[iy[thin], ix[thin]] * 0.7 + F[thin] * 0.3

    out = np.dstack([F, a * 255.0]).round().clip(0, 255).astype(np.uint8)
    return Image.fromarray(out, "RGBA")


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("files", nargs="*")
    p.add_argument("--semua", action="store_true", help="semua karakter di assets/karakter")
    p.add_argument("--keluar", help="folder hasil (bawaan: timpa file asli)")
    args = p.parse_args()

    files = list(args.files)
    if args.semua:
        files += sorted(f for f in glob.glob(os.path.join(KARAKTER, "*.*"))
                        if f.endswith((".png", ".webp")) and "_foto" not in f)
    if not files:
        p.print_help()
        sys.exit(1)

    from rembg import new_session
    session = new_session("isnet-anime")
    for f in files:
        out = rapikan(f, session)
        dst = os.path.join(args.keluar, os.path.basename(f)) if args.keluar else f
        if args.keluar:
            os.makedirs(args.keluar, exist_ok=True)
        if dst.endswith(".webp"):
            out.save(dst, "WEBP", lossless=False, quality=92, alpha_quality=100, method=6)
        else:
            out.save(dst, "PNG", optimize=True)
        print("rapi:", os.path.basename(f))


if __name__ == "__main__":
    main()
