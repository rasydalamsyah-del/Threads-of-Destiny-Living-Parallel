package com.valeriusgames.threadsofdestiny.game

/**
 * Keping = karakter yang sedang beraktivitas (duduk makan, memasak, belajar, tidur, ...) sebagai
 * LAPISAN 2 di atas latar kosong (lapisan 1). Bisa dipasang & dilepas tanpa mengubah latarnya.
 *
 * Semua keping seorang karakter ada di satu lembar (spritesheet): assets/keping/<id>.png,
 * letaknya di assets/keping/<id>.txt (dibuat tools/buat_lembar.py):
 *   nama | latar | x, y, lebar, tinggi (di latar, 0..1) | x, y, lebar, tinggi (di lembar, piksel)
 *
 * Nama keping menentukan kapan dipakai (lihat docs/KEPING.md):
 *   <lokasi>, <lokasi>_<jam>, <lokasi>_libur, <lokasi>_<jam>_libur, <lokasi>_tidur, dan pose <nama>-2 .. -5
 */
data class Keping(
    val owner: String,
    val name: String,
    /** File latar tempat keping ini diambil (posisi & cahayanya cocok dengan latar ini). */
    val latar: String,
    val x: Float, val y: Float, val w: Float, val h: Float,
    val sx: Int, val sy: Int, val sw: Int, val sh: Int,
) {
    /** Nama tanpa nomor pose ("kamar_laras-2" → "kamar_laras"). */
    val base: String get() = name.substringBefore('-')
    val pose: Int get() = name.substringAfter('-', "1").toIntOrNull() ?: 1
}

object KepingAtlas {
    /** Baca isi <id>.txt. Baris rusak dilewati (dilaporkan lewat [onError] bila diberikan). */
    fun parse(owner: String, text: String, onError: ((String) -> Unit)? = null): List<Keping> =
        text.lines().mapNotNull { raw ->
            val line = raw.substringBefore('#').trim()
            if (line.isEmpty()) return@mapNotNull null
            val parts = line.split('|').map { it.trim() }
            val pos = parts.getOrNull(2)?.split(',')?.mapNotNull { it.trim().toFloatOrNull() }
            val src = parts.getOrNull(3)?.split(',')?.mapNotNull { it.trim().toIntOrNull() }
            if (parts.size < 4 || parts[0].isEmpty() || parts[1].isEmpty() || pos?.size != 4 || src?.size != 4) {
                onError?.invoke("keping/$owner.txt: baris tidak dikenali: $raw")
                return@mapNotNull null
            }
            Keping(owner, parts[0], parts[1], pos[0], pos[1], pos[2], pos[3], src[0], src[1], src[2], src[3])
        }
}

/**
 * Menyusun panggung: latar mana yang dipakai dan keping siapa yang dipasang di atasnya.
 * Tanpa Android, supaya bisa diuji.
 */
object Panggung {

    data class Orang(val id: String, val tidur: Boolean = false)

    data class Susunan(val latar: String, val keping: List<Keping>) {
        /** Kunci unik untuk membandingkan apakah tampilan berubah. */
        val key: String get() = if (keping.isEmpty()) latar else latar + keping.joinToString("") { "+${it.owner}:${it.name}" }
        fun of(id: String): Keping? = keping.firstOrNull { it.owner == id }
    }

    /** Urutan nama keping yang dicari untuk seseorang di lokasi [base]. */
    fun candidates(base: String, jam: String?, libur: Boolean, tidur: Boolean): List<String> {
        if (tidur) return listOfNotNull(jam?.let { "${base}_${it}_tidur" }, "${base}_tidur")
        val out = ArrayList<String>()
        if (jam != null) {
            if (libur) out += "${base}_${jam}_libur"
            out += "${base}_$jam"
        }
        if (libur) out += "${base}_libur"
        out += base
        return out
    }

    /**
     * @param base     id lokasi / file latar dasar (kosong), mis. "ruang_makan"
     * @param jam      pagi / siang / sore / malam, atau null (kenangan, waktu belum berjalan)
     * @param orang    siapa saja yang ada di lokasi ini
     * @param pose     (id, nomor pose) yang diminta: tokoh menoleh ke pemain. Diabaikan bila tak ada.
     * @return susunan, atau null bila tidak semua orang punya keping yang cocok (pakai cara lama).
     */
    fun susun(
        base: String,
        jam: String?,
        libur: Boolean,
        orang: List<Orang>,
        atlas: Map<String, List<Keping>>,
        pose: Pair<String, Int>? = null,
    ): Susunan? {
        if (orang.isEmpty()) return null
        val chosen = orang.map { o ->
            val list = atlas[o.id] ?: return null
            val names = candidates(base, jam, libur, o.tidur)
            names.firstNotNullOfOrNull { n -> list.firstOrNull { it.name == n } } ?: return null
        }
        // Latar = latar sumber keping. Bila itu bukan versi khusus jam sekarang, kode mewarnainya sesuai jam
        // bersama kepingnya (satu gambar gabungan), jadi cahaya latar & karakter selalu senada.
        val sources = chosen.map { it.latar }.distinct()
        // keping dari latar berbeda tidak bisa digabung dalam satu gambar
        val latar = sources.singleOrNull() ?: return null
        val placed = chosen.map { k ->
            if (pose != null && pose.first == k.owner && pose.second > 1) {
                atlas[k.owner]?.firstOrNull { it.name == "${k.base}-${pose.second}" && it.latar == latar } ?: k
            } else k
        }
        // yang kakinya lebih bawah = lebih dekat ke kamera → digambar paling akhir (di depan)
        return Susunan(latar, placed.sortedBy { it.y + it.h })
    }

    /** Nomor pose (2, 3, ...) yang tersedia untuk keping [k]. */
    fun poseFrames(k: Keping, atlas: Map<String, List<Keping>>): List<Int> =
        atlas[k.owner].orEmpty().filter { it.base == k.base && it.latar == k.latar && it.pose > 1 }
            .map { it.pose }.distinct().sorted()
}
