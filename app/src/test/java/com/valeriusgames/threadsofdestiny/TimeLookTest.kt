package com.valeriusgames.threadsofdestiny

import com.valeriusgames.threadsofdestiny.game.TimeLook
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Assert.assertTrue
import org.junit.Test
import java.io.File

/** Pewarnaan latar sesuai jam. */
class TimeLookTest {

    private fun bright(rgb: IntArray) = rgb.sum()

    @Test fun nightIsDarkAndBluish() {
        val m = TimeLook.matrix("pagi", "malam")!!
        val sky = TimeLook.apply(m, intArrayOf(200, 210, 230))
        assertTrue("malam lebih gelap", bright(sky) < 0.7 * (200 + 210 + 230))
        assertTrue("malam kebiruan", sky[2] > sky[0])
    }

    private fun scales(avg: FloatArray): FloatArray { val m = TimeLook.fromBackground(avg); return floatArrayOf(m[0], m[6], m[12]) }

    @Test fun characterBarelyChangesInDaylight() {
        // rata-rata latar siang (ruang_tengah_siang.jpg)
        scales(floatArrayOf(175f, 150f, 134f)).forEach { assertTrue("siang ≈ asli ($it)", it in 0.93f..1.07f) }
    }

    @Test fun characterFollowsWarmLampLitRoomAtNight() {
        // ruang_tengah_malam.jpg: lampu kuning → karakter redup & hangat, BUKAN kebiruan
        val s = scales(floatArrayOf(119f, 73f, 51f))
        assertTrue("lebih redup", s.all { it < 1f })
        assertTrue("hangat: merah > biru", s[0] > s[2] + 0.1f)
    }

    @Test fun characterFollowsBlueMoonlight() {
        // dermaga_malam.jpg: cahaya bulan → redup & kebiruan
        val s = scales(floatArrayOf(55f, 50f, 64f))
        assertTrue("lebih redup", s.all { it < 0.85f })
        assertTrue("kebiruan", s[2] > s[0])
    }

    @Test fun characterNeverBrighterThanOriginal() {
        // latar sangat terang tidak membuat karakter silau
        scales(floatArrayOf(250f, 250f, 250f)).forEach { assertTrue(it <= 1.15f) }
        val m = TimeLook.fromBackground(floatArrayOf(250f, 245f, 240f))
        val c = TimeLook.apply(m, intArrayOf(120, 120, 120))
        assertTrue(c.all { it <= 135 })
    }

    @Test fun indoorNightIsLampLitWarmOutdoorIsMoonlight() {
        val room = intArrayOf(200, 190, 175)
        val dalam = TimeLook.apply(TimeLook.matrix("sore", "malam", dalam = true)!!, room)
        val luar = TimeLook.apply(TimeLook.matrix("sore", "malam", dalam = false)!!, room)
        assertTrue("dalam lebih gelap dari aslinya", bright(dalam) < 0.85 * room.sum())
        assertTrue("dalam hangat: merah > biru", dalam[0] > dalam[2] + 20)
        assertTrue("luar kebiruan", luar[2] > luar[0])
        // siang/pagi/sore tidak terpengaruh dalam/luar
        val a = TimeLook.matrix("sore", "pagi", dalam = true)!!
        val b = TimeLook.matrix("sore", "pagi", dalam = false)!!
        assertTrue(a.contentEquals(b))
    }

    @Test fun eveningIsWarm() {
        val c = TimeLook.apply(TimeLook.matrix("siang", "sore")!!, intArrayOf(180, 180, 180))
        assertTrue(c[0] > c[2] + 30)
    }

    @Test fun sameTimeOrFixedNotChanged() {
        assertNull(TimeLook.matrix("pagi", "pagi"))
        assertNull(TimeLook.matrix("tetap", "malam"))
        assertNull(TimeLook.matrix(null, "malam"))
        assertNull(TimeLook.matrix("pagi", null))
        // gambar malam tidak dipaksa jadi terang (hasilnya pucat)
        assertNull(TimeLook.matrix("malam", "siang"))
    }

    @Test fun roundTripBackToDay() {
        // gambar sore yang ditampilkan siang: warna jingga dikurangi
        val m = TimeLook.matrix("sore", "siang")!!
        val c = TimeLook.apply(m, intArrayOf(200, 160, 110))
        assertTrue(c[2] > 110 && c[0] < 200)
    }

    @Test fun charactersTintedSofterThanBackground() {
        val full = TimeLook.apply(TimeLook.matrix("siang", "malam")!!, intArrayOf(220, 200, 180))
        val soft = TimeLook.apply(TimeLook.blend(TimeLook.matrix("siang", "malam"), 0.45f)!!, intArrayOf(220, 200, 180))
        assertTrue(bright(soft) > bright(full))
        assertNotNull(TimeLook.lerp(null, TimeLook.matrix("siang", "sore"), 0.5f))
    }

    @Test fun everyBackgroundHasTime() {
        val listed = File("src/main/assets/data/latar.txt").readLines().map { it.trim() }
            .filter { it.startsWith("[") }.map { it.trim('[', ']') }.toSet()
        val times = File("src/main/assets/data/latar.txt").readLines().map { it.trim() }
            .filter { it.startsWith("waktu") }.map { it.substringAfter('=').trim() }
        times.forEach { assertTrue(it, it in setOf("pagi", "siang", "sore", "malam", "tetap")) }
        val files = File("src/main/assets/latar").listFiles()!!.map { it.nameWithoutExtension }
            .filterNot { n -> listOf("_pagi", "_siang", "_sore", "_malam").any { n.endsWith(it) && n != "kamar_pagi" && n != "dermaga_malam" } }
            .filterNot { it.contains('-') } // gambar pose "<nama>-<id><n>" mengikuti waktu gambar dasarnya
        files.forEach { assertTrue("latar $it belum ada di data/latar.txt", it in listed) }
    }
}
