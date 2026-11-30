# Daftar gambar baru, prosesnya, dan prompt-nya

Panduan praktis untuk dua perbaikan: **cahaya sinkron** dan **karakter beraktivitas sebagai keping**.
Latar belakang & aturannya: [KEPING.md](KEPING.md). Gaya gambar & deskripsi karakter: [PROMPT_GAMBAR.md](PROMPT_GAMBAR.md).

Prompt ditulis dalam bahasa Inggris (AI gambar lebih akurat). Salin isi kotak kode.

---

## 0. Ringkasnya

Ada **dua jenis** gambar yang dibuat, dan urutannya penting:

| Urutan | Jenis | Dari apa | Cara di alat AI | Hasilnya |
|---|---|---|---|---|
| 1 | **Versi jam latar** (pagi / siang / sore / malam) | gambar latar yang sudah ada | *edit gambar / image-to-image* dengan gambar terlampir | latar kosong untuk jam itu |
| 2 | **Keping aktivitas** (Ayah makan, Ibu memasak, ...) | latar kosong jam itu (hasil langkah 1 atau yang sudah ada) | *inpainting / edit area / generative fill*: tandai area, isi 1 karakter | keping karakter |

Kenapa urut: keping diambil dari latar kosongnya. Kalau latarnya nanti diganti, kepingnya harus dibuat ulang.

**Cara mengirim:** unggah hasil ke GitHub → repo ini → folder `seni/masuk/` (*Add file → Upload files*), lalu bilang
"proses gambar baru". Atau jalankan sendiri `python3 tools/proses_masuk.py`. Penamaan file:

```
seni/masuk/latar/kos_kamar_pagi.jpg          ← versi jam latar (nama = nama file latar)
seni/masuk/ayah__ruang_makan_pagi.jpg        ← keping: <id karakter>__<nama keping>
seni/masuk/ayah__ruang_makan_pagi-2.jpg      ← pose menoleh dari keping yang sama
```

Ukuran: biarkan apa adanya asal **tidak dipotong** (rasio tetap 9:16); alat menyesuaikan ukurannya.

---

## 1. Versi jam latar

### Proses
1. Ambil gambar latar yang ada dari `app/src/main/assets/latar/` (unduh dari GitHub: buka file → *Download*).
2. Di alat AI, pilih **edit gambar** dengan gambar terlampir (bukan membuat gambar baru dari teks).
   Bila ada pengaturan *strength / image influence / creativity*: **rendah, ±0.35–0.45** (supaya susunan tetap sama).
3. Tempel **prompt kunci** + **blok jam** yang sesuai (di bawah).
4. Periksa: perabot/bangunan **di tempat yang sama persis**? Kalau ada yang pindah atau bertambah, ulangi.
5. Simpan sebagai `seni/masuk/latar/<nama>.jpg`.

### Prompt kunci (selalu di depan)
```
Use the attached image as the exact base image.
Keep the SAME place, same camera angle, same framing and composition, every object and building in exactly
the same position, size and shape, same art style, same lineart and colors of objects.
Do not add or remove anything. No people, no characters, no text.
Change ONLY the time of day and the lighting, as described below.
Style: modern Japanese anime visual novel background, clean thin lineart, soft cel shading, detailed but clean.
```

### Blok jam — ruang DALAM
**Pagi**
```
Time: early morning, about 7 AM. Soft golden sunlight enters through the windows from the LEFT side of the image,
long soft shadows fall to the right. Windows show a pale blue morning sky. Ceiling lamps and table lamps are OFF.
Fresh, warm, gentle mood.
```
**Siang**
```
Time: midday, about 12 noon. Bright even daylight, sunlight from high above, short shadows directly under objects.
Windows show a clear blue sky with a few white clouds. Neutral white light, lamps are OFF. Clean bright mood.
```
**Sore**
```
Time: late afternoon, about 5 PM. Warm orange sunlight enters from the RIGHT side of the image,
long shadows fall to the left. Windows show a golden-orange sky. Lamps are still OFF. Warm nostalgic mood.
```
**Malam**
```
Time: night, about 8 PM. Windows show a dark navy-blue night sky, no sunlight at all.
All ceiling lamps and table lamps are switched ON, giving warm yellow light and soft warm pools of light on the floor.
Cozy, calm mood.
```

### Blok jam — LUAR ruangan
**Pagi**
```
Time: early morning, about 7 AM. Low golden sun from the LEFT side of the image, long soft shadows falling to the right,
pale blue sky with light morning haze, fresh air. Street lamps OFF.
```
**Siang**
```
Time: midday, about 12 noon. Bright sun high above, short shadows, clear deep-blue sky with white clouds,
vivid natural colors. Street lamps OFF.
```
**Sore**
```
Time: late afternoon, about 5 PM. Warm orange sun low on the RIGHT side of the image, long shadows falling to the left,
golden-orange and pink sky. Street lamps OFF.
```
**Malam**
```
Time: night, about 8 PM. Dark navy-blue sky with the moon and stars, cool blue moonlight,
street lamps and house windows glowing warm yellow. No sunlight.
```

### Daftar yang perlu dibuat

| Simpan sebagai | Dari gambar | Blok jam | Alasan |
|---|---|---|---|
| `kos_kamar_pagi.jpg` | `kos_kamar.jpg` | dalam · pagi | gambar malam dipakai sepanjang hari |
| `kos_kamar_siang.jpg` | `kos_kamar.jpg` | dalam · siang | 〃 |
| `kos_kamar_sore.jpg` | `kos_kamar.jpg` | dalam · sore | 〃 |
| `toko_buku_pagi.jpg` | `toko_buku.jpg` | dalam · pagi | 〃 |
| `toko_buku_siang.jpg` | `toko_buku.jpg` | dalam · siang | 〃 |
| `toko_buku_sore.jpg` | `toko_buku.jpg` | dalam · sore | 〃 |
| `kota_besar_pagi.jpg` | `kota_besar.jpg` | luar · pagi | langit biru senja di semua jam |
| `kota_besar_siang.jpg` | `kota_besar.jpg` | luar · siang | 〃 |
| `kota_besar_malam.jpg` | `kota_besar.jpg` | luar · malam | 〃 |
| `taman_kota_pagi.jpg`, `taman_kota_siang.jpg` | `taman_kota.jpg` | luar · pagi / siang | langit matahari terbenam saat pagi & siang |
| `pelabuhan_pagi.jpg`, `pelabuhan_siang.jpg` | `pelabuhan.jpg` | luar · pagi / siang | 〃 |
| `kos_cendana_pagi.jpg`, `kos_cendana_siang.jpg` | `kos_cendana.jpg` | dalam · pagi / siang | langit senja di jendela |
| `kos_pusat_pagi.jpg`, `kos_pusat_siang.jpg` | `kos_pusat.jpg` | dalam · pagi / siang | 〃 |
| `stasiun_besar_pagi.jpg`, `stasiun_besar_siang.jpg` | `stasiun_besar.jpg` | dalam · pagi / siang | 〃 |
| `dapur_pagi.jpg` (ganti) | **`dapur.jpg`** | dalam · pagi | jendela `dapur_pagi` sekarang menampilkan malam |

Opsional (agar ruangan tidak "melompat" saat jam berganti): buat ulang `ruang_makan_pagi/_siang/_malam`,
`ruang_tengah_pagi/_siang/_malam`, `dapur_siang/_malam`, `halaman_belakang_pagi/_siang/_malam`,
`kamar_laras_pagi/_siang/_malam` dari gambar dasarnya (`ruang_makan.jpg`, dst.). Kalau ini dikerjakan,
kerjakan **sebelum** keping ruangan itu.

---

## 2. Keping aktivitas

### Proses (satu karakter per gambar)
1. Ambil **latar kosong** yang tertulis di tabel (mis. `ruang_makan_pagi.jpg`).
2. Di alat AI pilih **inpainting / edit area / generative fill**. Lampirkan juga gambar karakter
   (`app/src/main/assets/karakter/ayah.png`) sebagai referensi wajah & baju bila alatnya bisa.
3. **Tandai area** tempat karakter akan berada: badannya + kursi yang diduduki / meja di depannya.
   Jangan terlalu luas — semakin kecil area, semakin bersih kepingnya.
4. Tempel **prompt keping** di bawah, ganti bagian `<...>`.
5. Periksa: bagian di luar area **tidak berubah** (lantai, dinding, cahaya sama)? Ukuran karakter wajar
   dibanding kursi/pintu? Kalau tidak, ulangi.
6. Simpan sebagai `seni/masuk/<id>__<nama keping>.jpg`.
7. Untuk orang kedua di ruangan yang sama: **mulai lagi dari latar kosong** (bukan dari gambar yang sudah ada Ayah),
   supaya tiap orang jadi keping sendiri.

### Prompt keping
```
Inpaint ONLY inside the masked area. Everything outside the mask must stay exactly the same.
Add exactly ONE person: <NAMA & DESKRIPSI — salin dari tabel karakter di bawah>.
Use the attached character image as the exact reference for the face, hair, body proportions and outfit.
Activity: <BARIS AKTIVITAS dari tabel>.
Match the existing scene perfectly: same perspective and camera angle, correct size compared to the furniture and doors,
same light direction and light color as the rest of the image (<pagi / siang / sore / malam>),
natural contact shadows where the body touches the chair, table or floor.
Style: modern Japanese anime visual novel art, clean thin lineart, soft cel shading, same style as the background.
No other people, no text.
```

### Supaya wajah & postur sama persis dengan karakter aslinya
- Lampirkan **dua** referensi: gambar karakter seluruh badan **dan** potongan wajahnya (close-up).
  AI paling sering mengubah wajah bila hanya melihat badan kecil.
- Tulis ciri wajib + larangan. Contoh Ayah: `lean wiry build (NOT muscular), narrow long face, fine age lines,
  clearly visible grey strands at the temples, short stubble beard and thin mustache. Do NOT make him younger or more muscular.`
  Ciri semua karakter ada di `tools/buat_gambar.py` (bagian `KARAKTER`).
- Buat 2–3 versi, pilih yang paling mirip. Otomatis: `python3 tools/buat_gambar.py --hanya ayah --kandidat 3`,
  lalu `--pilih seni/hasil_ai/<file>`.

### Prompt pose menoleh (opsional, untuk saat karakter diketuk / berbicara)
Buka **hasil keping** (gambar yang sudah ada karakternya), tandai **kepala dan bahu saja**, lalu:
```
Inpaint ONLY inside the masked area (head and shoulders). Keep everything else exactly the same.
The same person turns their head toward the viewer and looks at the camera with a gentle smile.
Same face, same hair, same clothes, same lighting, same style.
```
Simpan sebagai `<id>__<nama keping>-2.jpg`. Tahap ketiga (badan ikut berbalik, senyum lebar) → `-3`.

### Deskripsi karakter (untuk `<NAMA & DESKRIPSI>`)
| id | Tempel |
|---|---|
| `ayah` | `the father, Indonesian man, 44, fisherman, tanned skin, short black hair with a few grey strands, light stubble, lean strong build` |
| `ibu` | `the mother, Indonesian woman, 41, warm motherly face, black hair in a low bun, small gold earrings, light tan skin` |
| `laras` | `the little sister Laras, Indonesian girl, 11, black hair in two short pigtails with straight bangs, light tan skin, child-appropriate` |
| `bayu` | salin deskripsi Bayu dari PROMPT_GAMBAR.md bagian 3 |
| `sekar` | salin deskripsi Sekar dari PROMPT_GAMBAR.md bagian 3 |

### Daftar keping (mengikuti jadwal di `data/karakter.txt`)

Semua orang yang tampil **bersamaan** di satu tempat harus diambil dari **latar kosong yang sama**.
Keping baru dipakai game setelah **semua** orang yang sedang ada di tempat itu punya keping; sebelum itu gambar lama tetap tampil.

**Ruang makan — sarapan (06:15–07:15) · latar `ruang_makan_pagi.jpg` · pagi**
| Simpan sebagai | Aktivitas |
|---|---|
| `ayah__ruang_makan_pagi.jpg` | `sitting on the left chair at the dining table, eating rice with fried fish, wearing a plain navy t-shirt and a blue plaid sarong, barefoot` |
| `ibu__ruang_makan_pagi.jpg` | `sitting on the right chair at the dining table, scooping rice onto a plate, wearing a pink floral blouse and cream apron` |
| `laras__ruang_makan_pagi.jpg` | `sitting on the middle chair, eating breakfast quickly, wearing an Indonesian elementary school uniform: white short-sleeve shirt, red skirt, small red tie` |
| `laras__ruang_makan_pagi_libur.jpg` | sama, tapi `wearing a plain orange t-shirt and shorts, sleepy face` (hari Minggu / libur) |

**Ruang makan — makan siang (12:00–14:00) · latar `ruang_makan_siang.jpg` · siang**
| Simpan sebagai | Aktivitas |
|---|---|
| `ayah__ruang_makan_siang.jpg` | `sitting at the dining table eating lunch, faded blue work shirt with rolled-up sleeves, towel over one shoulder` |
| `laras__ruang_makan_siang.jpg` | `sitting at the dining table eating lunch, plain orange t-shirt` |

**Ruang makan — makan malam (17:45–18:30)** · buat dua set: latar `ruang_makan.jpg` (sore) **dan** `ruang_makan_malam.jpg` (malam)
| Simpan sebagai | Aktivitas |
|---|---|
| `ayah__ruang_makan.jpg` / `ayah__ruang_makan_malam.jpg` | `sitting at the dining table having dinner, relaxed, plain t-shirt and sarong` |
| `ibu__ruang_makan.jpg` / `ibu__ruang_makan_malam.jpg` | `sitting at the dining table, pouring tea for the family` |
| `laras__ruang_makan.jpg` / `laras__ruang_makan_malam.jpg` | `sitting at the dining table, chatting cheerfully while eating, orange t-shirt` |

**Dapur — Ibu memasak**
| Simpan sebagai | Aktivitas |
|---|---|
| `ibu__dapur_pagi.jpg` (05:00–06:15, latar `dapur_pagi.jpg` **yang baru**) | `standing at the stove, back half-turned to the viewer, stirring a wok with a spatula, cooking breakfast` |
| `ibu__dapur.jpg` (17:15–17:45, latar `dapur.jpg`) | `standing at the counter cutting vegetables on a wooden board, cooking dinner` |

**Halaman belakang — Ayah (05:30–06:15) · latar `halaman_belakang_pagi.jpg`**
| Simpan sebagai | Aktivitas |
|---|---|
| `ayah__halaman_belakang_pagi.jpg` | `standing by the well, bending forward, washing his face with water from a metal bucket, towel over his shoulder, rubber boots` |

**Ruang tengah**
| Simpan sebagai | Aktivitas |
|---|---|
| `ayah__ruang_tengah.jpg` (16:00–17:45, latar `ruang_tengah.jpg`) | `sitting on the wooden sofa, leaning back, listening to a small old radio on the side table, holding a glass of black coffee` |
| `ibu__ruang_tengah_malam.jpg` (18:30–21:00, latar `ruang_tengah_malam.jpg`) | `sitting on the sofa folding laundry, a small pile of clothes beside her, glancing at the TV` |
| `laras__ruang_tengah_malam.jpg` (18:30–20:30) | `sitting on the floor mat near the low table, drawing in an old notebook with crayons, wearing pink pajamas` |

**Kamar Laras** (`kamar_laras` & `kamar_laras_malam` sudah jadi)
| Simpan sebagai | Aktivitas |
|---|---|
| `laras__kamar_laras_siang.jpg` (14:00–15:00, latar `kamar_laras_siang.jpg`) | `sitting at her desk with her back to the viewer, drawing in a notebook, school bag hanging on the chair` |
| `laras__kamar_laras_tidur.jpg` (21:00–06:15, latar `kamar_laras_malam.jpg`) | `sleeping in her bed under the floral blanket, hugging a teddy bear, pink pajamas, desk lamp OFF` |

**Rumah & warung · latar `rumah_warung.jpg`**
| Simpan sebagai | Aktivitas |
|---|---|
| `ibu__rumah_warung.jpg` (07:15–17:15) | `standing behind the snack stall table, frying bananas in a wok, arranging fried snacks on trays` |
| `ayah__rumah_warung.jpg` (13:00–16:00) | `sitting on a low plastic stool beside the stall, mending a fishing net on his lap, a small old radio next to him` |
| `laras__rumah_warung.jpg` (16:00–17:15, Minggu pagi) | `helping at the stall, carrying a tray of fried snacks, orange t-shirt` |

**Lapangan · latar `lapangan.jpg`**
| Simpan sebagai | Aktivitas |
|---|---|
| `laras__lapangan.jpg` (Minggu / libur 14:00–16:00) | `flying a kite, holding the string with both hands, looking up and laughing, orange t-shirt` |
| `bayu__lapangan.jpg` (15:00–17:30) | `playing football, about to kick the ball` |

**Dermaga**
| Simpan sebagai | Aktivitas |
|---|---|
| `sekar__dermaga_sore.jpg` (15:30–17:15, latar `dermaga_sore.jpg`) | `sitting on the edge of the pier, legs hanging, reading a book` |
| `bayu__dermaga_sore.jpg` / `bayu__dermaga_malam.jpg` (17:30–18:30) | `standing on the pier, throwing small stones into the sea` |
| `ayah__dermaga_malam.jpg` (18:30–19:15, latar `dermaga_malam.jpg`) | `standing next to his small wooden fishing boat, coiling a rope, an oil lantern at his feet` |

Prioritas bila waktunya terbatas: **ruang makan pagi (3 keping)** → **Ibu di dapur pagi** → **Laras tidur** →
**ruang tengah malam (Ibu & Laras)** → sisanya.

---

## 3. Kalau hasilnya bermasalah

| Pesan / masalah | Artinya | Solusi |
|---|---|---|
| `xx% gambar berubah ... bukan inpainting` | AI menggambar ulang seluruh gambar | pakai fitur *edit area / inpaint*, tandai area lebih kecil; jangan pakai "buat gambar baru" |
| `Bentuk gambar berbeda` | hasil dipotong / rasio berubah | simpan tanpa crop, rasio 9:16 |
| Keping ada bercak lantai/dinding | cahaya di luar area ikut berubah sedikit | ulangi; bila alat punya "preserve unmasked area", nyalakan |
| Karakter terlalu besar/kecil | AI tidak memperhatikan skala | tambahkan ke prompt: `the person's height should match the doorway / chair` |
| Wajah berbeda dari karakter | referensi tidak terbaca | lampirkan `karakter/<id>.png`, tambahkan kalimat pengunci dari PROMPT_GAMBAR.md bagian 3b |
| Versi jam: perabot bergeser | kekuatan edit terlalu tinggi | turunkan strength; tambahkan `keep every object pixel-aligned with the base image` |
