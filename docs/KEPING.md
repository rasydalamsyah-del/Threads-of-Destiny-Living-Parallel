# Keping karakter & aturan cahaya

> 📋 **Daftar gambar yang perlu dibuat, prosesnya, dan prompt-nya:** [PROMPT_KEPING_CAHAYA.md](PROMPT_KEPING_CAHAYA.md)

Panduan untuk dua hal:
1. **Keping**: karakter yang sedang beraktivitas (duduk makan, memasak, belajar, tidur, mencuci, ...) dipisah dari latar,
   supaya bisa **dipasang & dilepas** seperti puzzle.
2. **Cahaya**: semua gambar dari jam yang sama (pagi / siang / sore / malam) terlihat senada, dan karakter ikut cahaya ruangannya.

Karakter **berdiri** untuk percakapan (pojok kanan bawah, di samping kotak teks) **tidak berubah**:
tetap memakai `assets/karakter/<id>.png` dan ekspresinya.

---

## 1. Cara kerja lapisan

```
lapisan 1  latar kosong          assets/latar/ruang_makan_pagi.jpg
lapisan 2  keping karakter       assets/keping/ayah.png  (satu lembar berisi semua keping Ayah)
                                 assets/keping/ibu.png
                                 assets/keping/laras.png
```

- Game memeriksa siapa yang sedang ada di lokasi (jadwal di `karakter.txt`). Bila **semua** orang di situ punya keping
  untuk lokasi & jam itu, latar kosong dipakai dan keping mereka ditempel di atasnya.
- Bila ada yang belum punya keping, game memakai cara lama (gambar `latar/<lokasi>__<orang>.jpg`) — jadi gambar lama
  tetap jalan selama keping baru dibuat satu per satu.
- Latar dan keping digabung menjadi satu gambar sebelum diwarnai jam, jadi **cahaya keduanya selalu sama persis**.
- Area sentuh orang (untuk menyapa) otomatis mengikuti letak kepingnya.
- Satu karakter = satu lembar (spritesheet). Adegan sarapan bertiga cukup **3 keping** (Ayah, Ibu, Laras);
  kombinasi apa pun (Ayah saja, Ibu & Laras, ...) tersusun sendiri. Tidak perlu lagi satu gambar per kombinasi orang.

### Nama keping = kapan dipakai

| Nama keping | Dipakai saat |
|---|---|
| `ruang_makan` | orangnya ada di ruang makan (kegiatan biasa) |
| `ruang_makan_pagi` | khusus pagi (juga `_siang`, `_sore`, `_malam`) |
| `ruang_makan_libur` / `ruang_makan_pagi_libur` | hari Minggu / orang itu sedang libur (mis. Laras berbaju rumah) |
| `kamar_laras_tidur` | sedang tidur di lokasi itu |
| `ruang_makan_pagi-2`, `-3`, ... | pose menoleh ke pemain (diputar berurutan saat diketuk; pose terakhir dipakai saat dia berbicara) |

Urutan pencarian: `<lokasi>_<jam>_libur` → `<lokasi>_<jam>` → `<lokasi>_libur` → `<lokasi>`.

Penting: semua keping yang tampil bersamaan harus diambil dari **latar yang sama**
(mis. Ayah, Ibu, Laras semuanya dari `ruang_makan_pagi.jpg`).

---

## 2. Membuat keping baru (langkah demi langkah)

1. Buka **latar kosong** ruangan itu, mis. `app/src/main/assets/latar/ruang_makan_pagi.jpg`.
2. Di alat AI, pakai fitur **inpainting / edit area / generative fill** — **bukan** membuat gambar baru dari prompt.
3. Tandai **hanya** area tempat karakter akan berada (termasuk kursi yang didudukinya / kompor di depannya).
4. Prompt (contoh):
   > Ayah (lihat gambar referensi karakter) duduk di kursi kiri meja makan, menyendok nasi, menghadap ke kanan.
   > Gaya, cahaya, dan sudut kamera sama persis dengan gambar ini. Jangan mengubah bagian lain.
   Lampirkan `karakter/ayah.png` sebagai referensi wajah & baju.
5. Simpan hasilnya **tanpa mengubah ukuran** (harus sama persis dengan latar kosong, mis. 941×1672).
6. Satu gambar = **satu karakter**. Untuk adegan bertiga, ulangi dari latar kosong untuk Ibu, lalu Laras
   (tandai area masing-masing), supaya tiap orang jadi keping sendiri.
7. Jalankan:
   ```
   python3 tools/ambil_keping.py app/src/main/assets/latar/ruang_makan_pagi.jpg hasil/ayah_makan.jpg ayah ruang_makan_pagi
   ```
   Alat ini memotong keping, menyimpan sumbernya di `seni/keping/ayah/`, lalu menyusun ulang lembar
   `assets/keping/ayah.png` + `ayah.txt`.
   Bila lebih dari 25% gambar berubah, alat menolak: artinya AI menggambar ulang seluruh ruangan
   (lantai/dinding/cahaya ikut berubah) dan keping akan bercak. Ulangi inpainting dengan area yang lebih kecil.
8. Pose menoleh: dari gambar hasil langkah 5, inpaint lagi **hanya kepala/badan atas** ("menoleh ke kamera, tersenyum"),
   lalu ambil sebagai `ruang_makan_pagi-2` (dan `-3` bila ada tahap ketiga). Tetap gunakan latar kosong sebagai pembanding:
   ```
   python3 tools/ambil_keping.py app/src/main/assets/latar/ruang_makan_pagi.jpg hasil/ayah_menoleh.jpg ayah ruang_makan_pagi-2
   ```

Lihat isi lembar: buka `assets/keping/<id>.png`. Menyusun ulang semua lembar: `python3 tools/buat_lembar.py --semua`.

---

## 3. Aturan cahaya

Masalah lama: tiap gambar dibuat AI terpisah, jadi "pagi" di dapur bisa lebih gelap dari "malam",
arah matahari berbeda-beda, dan versi jam satu ruangan **bergeser** satu sama lain
(mis. `ruang_makan.jpg` vs `ruang_makan_pagi.jpg` bergeser ±60 px), sehingga ruangan "melompat" saat jam berganti.

Aturan untuk gambar baru:

1. **Satu induk per ruangan.** Buat satu latar kosong yang bagus (mis. `dapur.jpg`).
2. **Versi jam dibuat DARI induk**, dengan image-to-image kekuatan rendah (±0.3–0.45) atau fitur "relight",
   bukan prompt baru. Susunan perabot harus tetap sama persis; yang berubah hanya cahaya.
3. **Arah matahari rumah desa** (supaya semua ruangan cocok):
   - pagi: matahari dari **kiri gambar**, cahaya kuning keemasan rendah, bayangan panjang ke kanan;
   - siang: terang merata dari atas, bayangan pendek, warna netral;
   - sore: dari **kanan gambar**, jingga, bayangan panjang ke kiri;
   - malam: lampu kuning di dalam rumah menyala, jendela gelap biru tua, tidak ada sinar matahari.
   Tulis kalimat ini di setiap prompt versi jam.
4. **Keping dibuat dari versi jam yang dipakai.** Keping `ruang_makan_pagi` dari `ruang_makan_pagi.jpg`, dst.
   Bila hanya ada keping tanpa jam (`ruang_makan`), game memakai latar sumbernya dan mewarnainya sesuai jam
   bersama kepingnya — tetap senada.
5. **Karakter percakapan** (berdiri) otomatis diwarnai mengikuti warna rata-rata latar yang tampil:
   ruangan berlampu kuning → karakter lebih redup & hangat, cahaya bulan → redup & kebiruan, siang → hampir tidak berubah.
6. Gambar karakter baru sebaiknya dibuat di **latar polos abu-abu atau hijau**, bukan putih,
   supaya potongannya bersih (baju putih tidak ikut terhapus).

Alat bantu: `tools/samakan_cahaya.py` menyamakan terang & warna semua gambar satu jam ke satu gambar acuan
(beserta gambar berisi orang dari ruangan & jam yang sama, dan keping yang diambil dari latar itu).
Ia **tidak** bisa memindahkan arah matahari atau mengganti langit di jendela.

---

## 4. Status gambar sekarang (30 Nov 2026)

Cek kapan saja: `python3 tools/cek_cahaya.py --gambar cek.jpg` → angka terang/hangat semua lokasi di keempat jam
dan gambar perbandingannya (persis seperti yang tampil di game).

**Sudah dikerjakan**
- `data/latar.txt` punya `tempat = dalam / luar`. Malam di ruang **dalam** = lampu kuning hangat
  (sama dengan ruang_tengah_malam.jpg), malam di **luar** = cahaya bulan kebiruan. Dulu semua malam biru,
  jadi kamarmu, kamar Ayah-Ibu, kos, kelas, dan stasiun tampak beda dengan ruang tengah/dapur/kamar Laras.
- Semua latar disamakan ke target terang & kehangatan per jam (`tools/samakan_cahaya.py --semua`), termasuk gambar
  berisi orang dan keping dari ruangan & jam yang sama. Hasil (terang / hangat):

  | jam | ruang dalam | luar |
  |---|---|---|
  | pagi | 49–55 / +9…+16 | 45–58 / +9…+15 |
  | siang | 47–61 / +4…+11 | 43–58 / +2…+10 |
  | sore | 46–51 / +23…+29 | 42–54 / +21…+27 |
  | malam | 34–38 / +18…+23 | 23–30 / −7…−27 |

- Keping: **Laras belajar** (`kamar_laras`, `kamar_laras_malam`).

**Masih perlu gambar baru** (warna tidak bisa dibetulkan, isi gambarnya yang salah jam):

| Gambar | Masalah | Yang dibuat |
|---|---|---|
| `kos_kamar`, `toko_buku` | gambar malam dipakai sepanjang hari | versi `_pagi` / `_siang` (dari gambar yang sama, image-to-image) |
| `kota_besar` | langit biru senja di semua jam (dilewati alat) | versi `_pagi` / `_siang` / `_malam` |
| `taman_kota`, `pelabuhan`, `kos_cendana`, `kos_pusat`, `stasiun_besar` | langit matahari terbenam di jendela/latar saat pagi & siang | versi `_pagi` / `_siang` |
| `dapur_pagi` | jendela menampilkan langit malam | buat ulang dari induk `dapur.jpg` |
| ruang dengan sinar matahari dari jendela (`kamar_ayah_ibu`, `kamar_pagi`, `kelas_sma`, ...) | arah & panjang bayangan sama di semua jam | versi jam bila ingin sempurna (aturan arah matahari di bagian 3) |

Gambar aktivitas yang perlu dibuat ulang dengan inpainting (AI dulu menggambar ulang seluruh ruangan, jadi tidak bisa dipotong bersih):

| Gambar lama | Jadi keping |
|---|---|
| `ruang_makan__ayah_ibu_laras_pagi` (+ `_libur`, pose `-ibu2`, `-laras2`, `-ayah2`) | `ayah`, `ibu`, `laras` → `ruang_makan_pagi` (+ `_libur`, `-2`) |
| `ruang_makan__ayah`, `__laras`, `__ayah_ibu`, `__ayah_ibu_laras` (+ pose) | `ayah`, `ibu`, `laras` → `ruang_makan` |
| `dapur__ibu`, `dapur__ibu_pagi` (+ `-ibu2`, `-ibu3`) | `ibu` → `dapur`, `dapur_pagi` (+ `-2`, `-3`) |
| `halaman_belakang__ayah` | `ayah` → `halaman_belakang` |
| `ruang_tengah__ayah`, `__ibu`, `__ibu_laras` | `ayah`, `ibu`, `laras` → `ruang_tengah` |
| `kamar_laras__laras_siang` | `laras` → `kamar_laras_siang` |
| `kamar_laras__laras_tidur` | `laras` → `kamar_laras_tidur` (dari `kamar_laras_malam.jpg`) |

Juga perlu diselaraskan (versi jam bergeser dari induknya): `ruang_makan` ↔ `ruang_makan_pagi/_siang/_malam`,
`dapur` ↔ `dapur_pagi/_siang/_malam`, `halaman_belakang` ↔ versi jamnya, `ruang_tengah` ↔ versi jamnya.

Setelah gambar baru masuk: jalankan `python3 tools/samakan_cahaya.py --semua` lagi, lalu cek dengan `tools/cek_cahaya.py`.
Setelah keping sebuah lokasi lengkap, gambar lama `latar/<lokasi>__*.jpg` boleh dihapus.
