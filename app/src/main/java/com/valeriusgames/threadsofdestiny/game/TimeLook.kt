package com.valeriusgames.threadsofdestiny.game

/**
 * Pewarnaan latar sesuai jam (pagi / siang / sore / malam).
 *
 * Setiap waktu punya "tampilan" (skala & geser warna per kanal + saturasi) relatif terhadap siang.
 * Untuk gambar yang aslinya pagi lalu ditampilkan malam: kembalikan dulu ke "siang", lalu beri tampilan malam.
 * Hasilnya matriks 4×5 (format android.graphics.ColorMatrix) tanpa bergantung pada Android, agar bisa diuji.
 */
object TimeLook {

    private class Look(val scale: FloatArray, val offset: FloatArray, val sat: Float)

    private val looks = mapOf(
        "pagi" to Look(floatArrayOf(1.02f, 1.0f, 0.96f), floatArrayOf(6f, 4f, 0f), 1.0f),
        "siang" to Look(floatArrayOf(1f, 1f, 1f), floatArrayOf(0f, 0f, 0f), 1.0f),
        "sore" to Look(floatArrayOf(1.08f, 0.9f, 0.72f), floatArrayOf(10f, 0f, -6f), 0.95f),
        "malam" to Look(floatArrayOf(0.42f, 0.48f, 0.70f), floatArrayOf(0f, 4f, 22f), 0.65f),
        // malam di ruang DALAM: lampu kuning menyala (disamakan dengan ruang_tengah_malam.jpg dll.)
        "malam_dalam" to Look(floatArrayOf(0.80f, 0.64f, 0.47f), floatArrayOf(4f, 2f, 0f), 0.9f),
    )

    val IDENTITY: FloatArray get() = floatArrayOf(
        1f, 0f, 0f, 0f, 0f,
        0f, 1f, 0f, 0f, 0f,
        0f, 0f, 1f, 0f, 0f,
        0f, 0f, 0f, 1f, 0f,
    )

    /**
     * Matriks untuk menampilkan gambar berwaktu [base] pada waktu [target]. [dalam] = ruang dalam (malamnya berlampu).
     * null = tidak perlu diubah (sama, "tetap", atau tidak dikenal).
     * Gambar malam tidak dibuat terang (hasilnya akan pucat) — hanya malam→malam yang dipakai apa adanya.
     */
    fun matrix(base: String?, target: String?, dalam: Boolean = false): FloatArray? {
        if (base == null || target == null || base == target || base == "tetap") return null
        val b = looks[base] ?: return null
        // ruang dalam di malam hari: lampu hangat, bukan cahaya bulan kebiruan
        val t = looks[if (dalam && target == "malam") "malam_dalam" else target] ?: return null
        if (base == "malam") return null
        var m = IDENTITY
        // kembalikan ke siang: (c - off) / scale, lalu saturasi 1/sat
        m = concat(diag(FloatArray(3) { 1f / b.scale[it] }, FloatArray(3) { -b.offset[it] / b.scale[it] }), m)
        m = concat(saturation(1f / b.sat), m)
        // tampilan waktu tujuan
        m = concat(saturation(t.sat), m)
        m = concat(diag(t.scale, t.offset), m)
        return m
    }

    /** Perbandingan warna rata-rata latar siang biasa (merah, hijau, biru ÷ kecerahan) dan kecerahannya. */
    private val REF_RATIO = floatArrayOf(1.10f, 0.98f, 0.91f)
    private const val REF_LUM = 140f

    /**
     * Pewarnaan karakter yang mengikuti cahaya LATAR YANG SEDANG TAMPIL, bukan rumus jam yang tetap.
     * [avg] = warna rata-rata latar (0..255, sesudah latar diwarnai jam).
     * Ruang berlampu kuning di malam hari → karakter lebih redup & hangat; dermaga malam → redup & kebiruan;
     * latar siang biasa → karakter hampir tidak berubah. Karakter tidak pernah dibuat lebih terang dari aslinya.
     */
    fun fromBackground(avg: FloatArray, amount: Float = 0.55f): FloatArray {
        val lum = (0.2126f * avg[0] + 0.7152f * avg[1] + 0.0722f * avg[2]).coerceAtLeast(1f)
        val k = (lum / REF_LUM).coerceIn(0.35f, 1f)
        // karakter tetap sedikit lebih terang dari latarnya supaya wajahnya terbaca
        val dim = 1f - (1f - k) * 0.85f
        val scale = FloatArray(3) { i ->
            val tint = (avg[i] / lum / REF_RATIO[i]).coerceIn(0.7f, 1.35f)
            (1f + (dim * tint - 1f) * amount).coerceIn(0.3f, 1.15f)
        }
        return diag(scale, FloatArray(3))
    }

    /** Campuran identitas ↔ [m] (untuk karakter: ikut menyesuaikan, tapi lebih lembut). */
    fun blend(m: FloatArray?, amount: Float): FloatArray? {
        m ?: return null
        val id = IDENTITY
        return FloatArray(20) { id[it] + (m[it] - id[it]) * amount }
    }

    /** Interpolasi dua matriks (untuk animasi perubahan waktu). */
    fun lerp(a: FloatArray?, b: FloatArray?, t: Float): FloatArray {
        val x = a ?: IDENTITY
        val y = b ?: IDENTITY
        return FloatArray(20) { x[it] + (y[it] - x[it]) * t }
    }

    /** Terapkan matriks ke satu warna RGB 0..255 (untuk uji). */
    fun apply(m: FloatArray, rgb: IntArray): IntArray = IntArray(3) { r ->
        val v = m[r * 5] * rgb[0] + m[r * 5 + 1] * rgb[1] + m[r * 5 + 2] * rgb[2] + m[r * 5 + 4]
        v.coerceIn(0f, 255f).toInt()
    }

    private fun diag(scale: FloatArray, offset: FloatArray) = floatArrayOf(
        scale[0], 0f, 0f, 0f, offset[0],
        0f, scale[1], 0f, 0f, offset[1],
        0f, 0f, scale[2], 0f, offset[2],
        0f, 0f, 0f, 1f, 0f,
    )

    /** Sama dengan ColorMatrix.setSaturation. */
    private fun saturation(s: Float): FloatArray {
        val inv = 1f - s
        val r = 0.213f * inv
        val g = 0.715f * inv
        val b = 0.072f * inv
        return floatArrayOf(
            r + s, g, b, 0f, 0f,
            r, g + s, b, 0f, 0f,
            r, g, b + s, 0f, 0f,
            0f, 0f, 0f, 1f, 0f,
        )
    }

    /** Hasil = [second] setelah [first] (sama dengan first.postConcat(second)). */
    private fun concat(second: FloatArray, first: FloatArray): FloatArray {
        val out = FloatArray(20)
        for (i in 0 until 4) {
            for (j in 0 until 5) {
                var v = 0f
                for (k in 0 until 4) v += second[i * 5 + k] * first[k * 5 + j]
                if (j == 4) v += second[i * 5 + 4]
                out[i * 5 + j] = v
            }
        }
        return out
    }
}
