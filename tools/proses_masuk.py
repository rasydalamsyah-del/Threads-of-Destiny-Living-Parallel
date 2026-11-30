#!/usr/bin/env python3
"""
Proses semua gambar baru di seni/masuk/ sekaligus.

Taruh gambar dengan nama seperti ini (unggah lewat GitHub: Add file → Upload files ke folder seni/masuk/):

  seni/masuk/latar/<nama_latar>.jpg
      versi jam / latar baru, mis. kos_kamar_pagi.jpg, dapur_pagi.jpg, kota_besar_siang.jpg
      → disalin ke app/src/main/assets/latar/ (menimpa yang lama bila namanya sama)

  seni/masuk/<id_karakter>__<nama_keping>.jpg
      hasil inpainting karakter di atas latar kosong, mis. ayah__ruang_makan_pagi.jpg, ibu__dapur_pagi-2.jpg,
      laras__kamar_laras_tidur.jpg  → dipotong jadi keping (tools/ambil_keping.py)

Latar kosong pembandingnya dicari otomatis dari nama keping:
  ruang_makan_pagi-2 → ruang_makan_pagi · dapur_libur → dapur · kamar_laras_tidur → kamar_laras_malam (bila ada)
Bisa juga ditulis sendiri: <id>__<nama_keping>__<latar_kosong>.jpg

Sesudahnya: cahaya latar baru disamakan (tools/samakan_cahaya.py --semua --hanya ...), file yang berhasil diproses
dipindah ke seni/masuk/selesai/, dan ringkasan dicetak. File yang gagal tetap di tempatnya dengan alasannya.

Pemakaian:  python3 tools/proses_masuk.py
"""
import glob
import os
import re
import shutil
import subprocess
import sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MASUK = os.path.join(ROOT, "seni", "masuk")
SELESAI = os.path.join(MASUK, "selesai")
LATAR = os.path.join(ROOT, "app", "src", "main", "assets", "latar")
EXT = (".jpg", ".jpeg", ".png", ".webp")


def ada(n):
    return os.path.exists(os.path.join(LATAR, n + ".jpg"))


def latar_sumber(nama: str):
    n = nama.split("-")[0]
    n = re.sub(r"_libur$", "", n)
    if n.endswith("_tidur"):
        b = n[: -len("_tidur")]
        for c in (b + "_malam", b):
            if ada(c):
                return c
        return None
    if ada(n):
        return n
    b = re.sub(r"_(pagi|siang|sore|malam)$", "", n)
    return b if ada(b) else None


def pindah(f):
    os.makedirs(SELESAI, exist_ok=True)
    shutil.move(f, os.path.join(SELESAI, os.path.basename(f)))


def main():
    ok, gagal, latar_baru = [], [], []
    # 1) latar
    for f in sorted(glob.glob(os.path.join(MASUK, "latar", "*"))):
        if not f.lower().endswith(EXT):
            continue
        from PIL import Image
        n = os.path.splitext(os.path.basename(f))[0]
        Image.open(f).convert("RGB").save(os.path.join(LATAR, n + ".jpg"), quality=90, optimize=True)
        ok.append(f"latar {n}")
        latar_baru.append(n)
        pindah(f)
    # 2) keping
    for f in sorted(glob.glob(os.path.join(MASUK, "*"))):
        if not f.lower().endswith(EXT) or "__" not in os.path.basename(f):
            continue
        parts = os.path.splitext(os.path.basename(f))[0].split("__")
        karakter, nama = parts[0], parts[1]
        src = parts[2] if len(parts) > 2 else latar_sumber(nama)
        if not src or not ada(src):
            gagal.append(f"{os.path.basename(f)}: latar kosong untuk '{nama}' tidak ditemukan")
            continue
        r = subprocess.run([sys.executable, os.path.join(ROOT, "tools", "ambil_keping.py"),
                            os.path.join(LATAR, src + ".jpg"), f, karakter, nama],
                           capture_output=True, text=True)
        if r.returncode == 0:
            ok.append(f"keping {karakter}/{nama} (dari {src})")
            pindah(f)
        else:
            gagal.append(f"{os.path.basename(f)}: {'  '.join((r.stderr or r.stdout).strip().splitlines()[-2:])}")
    if latar_baru:
        # hanya latar baru yang disamakan cahayanya (keping diambil dari latar yang sudah disamakan)
        subprocess.run([sys.executable, os.path.join(ROOT, "tools", "samakan_cahaya.py"), "--semua", "--hanya", *latar_baru],
                       check=True, capture_output=True)
    print("Berhasil:" if ok else "Tidak ada gambar baru yang berhasil diproses.")
    for x in ok:
        print("  ✔", x)
    if gagal:
        print("Gagal:")
        for x in gagal:
            print("  ✘", x)


if __name__ == "__main__":
    main()
