#!/usr/bin/env python3
"""
Ambil KEPING karakter yang sedang beraktivitas (lapisan 2) dari sepasang gambar:
latar kosong + latar yang sama dengan karakter di dalamnya.

Paling bersih: gambar kedua dibuat dengan INPAINTING di atas latar kosong (sisa ruangan tidak berubah).
Hasil edit AI biasa (seluruh gambar digambar ulang tipis-tipis, mis. dari tools/buat_gambar.py) juga bisa:
alat memakai "cara lembut" — ambil daerah karakter saja, samakan warnanya, tepi dihaluskan. Ditolak bila
ruangannya bergeser / di-zoom / berubah terlalu banyak.

Hasil disimpan di seni/keping/<id_karakter>/<nama_keping>.png (+ .txt berisi posisinya), lalu
lembar (spritesheet) karakter itu langsung disusun ulang ke app/src/main/assets/keping/ (tools/buat_lembar.py).

Nama keping menentukan kapan keping dipakai (lihat docs/KEPING.md):
  <lokasi>                  karakter ada di lokasi itu (kegiatan biasa)
  <lokasi>_<jam>            khusus pagi / siang / sore / malam
  <lokasi>_libur            hari Minggu / libur
  <lokasi>_tidur            sedang tidur di lokasi itu
  <nama>-2, <nama>-3 ...    pose menoleh ke pemain (diputar berurutan saat diketuk)

Pemakaian:
  pip install pillow numpy scipy opencv-python-headless
  python3 tools/ambil_keping.py <latar_kosong.jpg> <latar_dengan_karakter.jpg> <id_karakter> <nama_keping>
  mis.  python3 tools/ambil_keping.py app/src/main/assets/latar/kamar_laras.jpg baru/laras_belajar.jpg laras kamar_laras
  Opsi: --peka 7 (beda warna minimal), --batas 25 (persen gambar maksimal yang boleh berubah)
"""
import argparse
import os
import subprocess
import sys

import cv2
import numpy as np
from PIL import Image
from scipy import ndimage as ndi

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
SUMBER = os.path.join(ROOT, "seni", "keping")


def lab(a: np.ndarray) -> np.ndarray:
    return cv2.cvtColor(a.astype(np.float32) / 255.0, cv2.COLOR_RGB2LAB)


def _match_warna(B, A, luar):
    """Samakan warna B ke A (rata-rata & sebaran LAB), dihitung dari daerah di luar karakter."""
    la, lb = lab(A), lab(B)
    out = lb.copy()
    for c in range(3):
        ma, sa = la[..., c][luar].mean(), la[..., c][luar].std() + 1e-3
        mb, sb = lb[..., c][luar].mean(), lb[..., c][luar].std() + 1e-3
        out[..., c] = (lb[..., c] - mb) * (sa / sb) + ma
    return np.clip(cv2.cvtColor(out.astype(np.float32), cv2.COLOR_LAB2RGB) * 255, 0, 255)


def _mask_lembut(A, B, T):
    """Daerah karakter pada gambar yang digambar ulang seluruhnya: garis dihaluskan dulu supaya
    pergeseran garis tipis di seluruh gambar tidak dianggap perubahan; ambil daerah beda terbesar."""
    d = np.sqrt(((lab(cv2.GaussianBlur(A, (0, 0), 2.5)) - lab(cv2.GaussianBlur(B, (0, 0), 2.5))) ** 2).sum(2))
    d = cv2.GaussianBlur(d, (0, 0), 4)
    m = ndi.binary_opening(d > T, iterations=3)
    lab_, n = ndi.label(m)
    if n == 0:
        return m
    sz = ndi.sum(m, lab_, range(1, n + 1))
    big = lab_ == (1 + int(np.argmax(sz)))
    near = ndi.binary_dilation(big, iterations=25)
    keep = [i + 1 for i in range(n) if sz[i] > 800 and (near & (lab_ == i + 1)).any()]
    m = np.isin(lab_, keep)
    m = ndi.binary_closing(m, iterations=10)
    return ndi.binary_fill_holes(m)


def ambil_lembut(A, B, T=14.0, batas_area=40.0):
    """Cara cadangan untuk hasil AI biasa (bukan inpainting): potong daerah karakter, samakan warnanya
    dengan latar, tepi dihaluskan lebar supaya menyatu. Sisa latar tetap persis aslinya."""
    m0 = _mask_lembut(A, B, T)
    Bc = _match_warna(B, A, ~ndi.binary_dilation(m0, iterations=20))
    m = _mask_lembut(A, Bc, T)
    area = 100 * m.mean()
    if area == 0:
        sys.exit("Tidak ditemukan karakter baru di gambar.")
    if area > batas_area:
        sys.exit(f"Daerah yang berubah {area:.0f}% (batas {batas_area:.0f}%): ruangannya ikut berubah terlalu banyak "
                 "(bergeser/di-zoom/cahaya lain). Ulangi dengan perintah 'jangan ubah kamera & susunan'.")
    alpha = cv2.GaussianBlur(ndi.binary_dilation(m, iterations=4).astype(np.float32), (0, 0), 3.5)
    return Bc, alpha, area


def ambil(kosong: str, isi: str, peka: float, batas: float):
    a_img = Image.open(kosong).convert("RGB")
    b_img = Image.open(isi).convert("RGB")
    if a_img.size != b_img.size:
        ra, rb = a_img.width / a_img.height, b_img.width / b_img.height
        if abs(ra - rb) / ra > 0.01:
            sys.exit(f"Bentuk gambar berbeda: {a_img.width}x{a_img.height} vs {b_img.width}x{b_img.height} — "
                     "hasil harus dari latar yang sama tanpa dipotong (rasio 9:16).")
        print(f"  ukuran hasil {b_img.width}x{b_img.height} disesuaikan ke {a_img.width}x{a_img.height}")
        b_img = b_img.resize(a_img.size, Image.LANCZOS)
    A = np.asarray(a_img).astype(np.float32)
    B = np.asarray(b_img).astype(np.float32)

    d = np.sqrt(((lab(A) - lab(B)) ** 2).sum(2))
    d = cv2.GaussianBlur(d, (0, 0), 1.2)
    m = d > peka
    pct = 100 * m.mean()
    if pct > batas:
        # bukan inpainting (AI menggambar ulang seluruh gambar): pakai cara lembut
        Bc, alpha, area = ambil_lembut(A, B)
        ys, xs = np.where(alpha > 0.01)
        y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
        rgba = np.dstack([Bc, alpha * 255]).round().astype(np.uint8)[y0:y1, x0:x1]
        H, W = A.shape[:2]
        print(f"  {pct:.0f}% gambar berubah (bukan inpainting) → cara lembut: daerah karakter {area:.0f}%")
        return Image.fromarray(rgba, "RGBA"), (x0 / W, y0 / H, (x1 - x0) / W, (y1 - y0) / H), area

    # rapikan: tutup lubang kecil di badan, buang bintik derau JPEG
    m = ndi.binary_closing(m, iterations=3)
    m = ndi.binary_fill_holes(m)
    m = ndi.binary_opening(m, iterations=2)
    lab_, n = ndi.label(m)
    if n == 0:
        sys.exit("Tidak ada perbedaan — gambar kedua sama dengan latar kosong.")
    # bagian utama = daerah berubah terbesar; bagian lain hanya disimpan bila menempel padanya
    # (mis. bayangan, kursi). Perubahan kecil di tempat lain (jendela, lampu jauh) dibuang.
    sz = ndi.sum(m, lab_, range(1, n + 1))
    utama = lab_ == (1 + int(np.argmax(sz)))
    dekat = ndi.binary_dilation(utama, iterations=30)
    keep = [i + 1 for i in range(n) if sz[i] >= 400 and (dekat & (lab_ == i + 1)).any()]
    m = np.isin(lab_, keep)

    # tepi halus 1–2 px supaya menyatu dengan latar
    alpha = cv2.GaussianBlur(ndi.binary_dilation(m, iterations=1).astype(np.float32), (0, 0), 1.0)
    alpha = np.clip(alpha * 1.15, 0, 1)

    ys, xs = np.where(alpha > 0.01)
    y0, y1, x0, x1 = ys.min(), ys.max() + 1, xs.min(), xs.max() + 1
    rgba = np.dstack([B, alpha * 255]).round().astype(np.uint8)[y0:y1, x0:x1]
    H, W = A.shape[:2]
    return Image.fromarray(rgba, "RGBA"), (x0 / W, y0 / H, (x1 - x0) / W, (y1 - y0) / H), pct


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("kosong", help="latar kosong (file di assets/latar)")
    p.add_argument("isi", help="latar yang sama dengan karakter (hasil inpainting)")
    p.add_argument("karakter", help="id karakter, mis. laras")
    p.add_argument("nama", help="nama keping, mis. kamar_laras, ruang_makan_pagi, kamar_laras_tidur, kamar_laras-2")
    p.add_argument("--peka", type=float, default=7.0)
    p.add_argument("--batas", type=float, default=25.0)
    p.add_argument("--tanpa-lembar", action="store_true", help="jangan susun ulang lembar sesudahnya")
    a = p.parse_args()

    img, (x, y, w, h), pct = ambil(a.kosong, a.isi, a.peka, a.batas)
    latar = os.path.splitext(os.path.basename(a.kosong))[0]
    folder = os.path.join(SUMBER, a.karakter)
    os.makedirs(folder, exist_ok=True)
    img.save(os.path.join(folder, a.nama + ".png"), optimize=True)
    with open(os.path.join(folder, a.nama + ".txt"), "w", encoding="utf-8") as f:
        f.write(f"{latar} | {x:.4f}, {y:.4f}, {w:.4f}, {h:.4f}\n")
    print(f"keping {a.karakter}/{a.nama}: berubah {pct:.1f}% · {img.width}x{img.height} px · latar {latar}")

    if not a.tanpa_lembar:
        subprocess.run([sys.executable, os.path.join(ROOT, "tools", "buat_lembar.py"), a.karakter], check=True)


if __name__ == "__main__":
    main()
