package com.valeriusgames.threadsofdestiny

import com.valeriusgames.threadsofdestiny.game.KepingAtlas
import com.valeriusgames.threadsofdestiny.game.Panggung
import com.valeriusgames.threadsofdestiny.game.Panggung.Orang
import org.junit.Assert.assertEquals
import org.junit.Assert.assertNotNull
import org.junit.Assert.assertNull
import org.junit.Test

class KepingTest {

    private val laras = KepingAtlas.parse(
        "laras",
        """
        # komentar
        kamar_laras | kamar_laras | 0.5260, 0.3451, 0.1764, 0.2231 | 0, 0, 166, 373
        kamar_laras-2 | kamar_laras | 0.5260, 0.3451, 0.1764, 0.2231 | 170, 0, 166, 373
        kamar_laras-3 | kamar_laras | 0.5260, 0.3451, 0.1764, 0.2231 | 340, 0, 166, 373
        kamar_laras_malam | kamar_laras_malam | 0.43, 0.35, 0.42, 0.22 | 0, 380, 399, 365
        kamar_laras_tidur | kamar_laras_malam | 0.05, 0.50, 0.40, 0.20 | 400, 380, 300, 200
        ruang_makan_pagi | ruang_makan_pagi | 0.20, 0.40, 0.20, 0.30 | 0, 800, 200, 300
        """.trimIndent()
    )
    private val ayah = KepingAtlas.parse(
        "ayah",
        """
        ruang_makan_pagi | ruang_makan_pagi | 0.05, 0.38, 0.25, 0.40 | 0, 0, 250, 400
        ruang_makan | ruang_makan | 0.05, 0.38, 0.25, 0.40 | 260, 0, 250, 400
        """.trimIndent()
    )
    private val atlas = mapOf("laras" to laras, "ayah" to ayah)

    @Test
    fun parseReadsAllFieldsAndSkipsBadLines() {
        val errors = ArrayList<String>()
        val list = KepingAtlas.parse("x", "a | l | 0.1, 0.2, 0.3, 0.4 | 1, 2, 3, 4\nrusak | l | 1, 2\n", errors::add)
        assertEquals(1, list.size)
        val k = list[0]
        assertEquals("a", k.name); assertEquals("l", k.latar)
        assertEquals(0.3f, k.w, 0.0001f); assertEquals(4, k.sh)
        assertEquals(1, errors.size)
        assertEquals(6, laras.size)
    }

    @Test
    fun poseNameParts() {
        val k = laras.first { it.name == "kamar_laras-2" }
        assertEquals("kamar_laras", k.base)
        assertEquals(2, k.pose)
        assertEquals(1, laras.first { it.name == "kamar_laras" }.pose)
    }

    @Test
    fun timeSpecificPieceWinsOverPlain() {
        val s = Panggung.susun("kamar_laras", "malam", false, listOf(Orang("laras")), atlas)
        assertNotNull(s)
        assertEquals("kamar_laras_malam", s!!.of("laras")!!.name)
        assertEquals("kamar_laras_malam", s.latar)
    }

    @Test
    fun plainPieceUsedWhenNoTimeVersion() {
        val s = Panggung.susun("kamar_laras", "pagi", false, listOf(Orang("laras")), atlas)!!
        assertEquals("kamar_laras", s.of("laras")!!.name)
        assertEquals("kamar_laras", s.latar)
    }

    @Test
    fun sleepingUsesSleepPieceOnly() {
        val s = Panggung.susun("kamar_laras", "malam", false, listOf(Orang("laras", tidur = true)), atlas)!!
        assertEquals("kamar_laras_tidur", s.of("laras")!!.name)
        // tidur di lokasi tanpa keping tidur → cara lama
        assertNull(Panggung.susun("ruang_makan", "pagi", false, listOf(Orang("laras", tidur = true)), atlas))
    }

    @Test
    fun everyoneNeedsAPieceOtherwiseFallback() {
        assertNull(Panggung.susun("ruang_makan", "pagi", false, listOf(Orang("ayah"), Orang("ibu")), atlas))
        assertNull(Panggung.susun("ruang_makan", "pagi", false, emptyList(), atlas))
    }

    @Test
    fun severalPeopleFromSameBackgroundAreCombinedFrontToBack() {
        val s = Panggung.susun("ruang_makan", "pagi", false, listOf(Orang("laras"), Orang("ayah")), atlas)!!
        assertEquals("ruang_makan_pagi", s.latar)
        // ayah: y+h = 0.78, laras: 0.70 → laras digambar dulu, ayah di depan
        assertEquals(listOf("laras", "ayah"), s.keping.map { it.owner })
    }

    @Test
    fun piecesFromDifferentBackgroundsCannotBeCombined() {
        // jam siang: laras tak punya keping ruang makan siang/biasa, ayah punya "ruang_makan" → laras tak ada
        assertNull(Panggung.susun("ruang_makan", "siang", false, listOf(Orang("laras"), Orang("ayah")), atlas))
    }

    @Test
    fun poseSwapsToTurnFrameWhenAvailable() {
        val s = Panggung.susun("kamar_laras", "pagi", false, listOf(Orang("laras")), atlas, pose = "laras" to 3)!!
        assertEquals("kamar_laras-3", s.of("laras")!!.name)
        val none = Panggung.susun("kamar_laras", "pagi", false, listOf(Orang("laras")), atlas, pose = "laras" to 5)!!
        assertEquals("kamar_laras", none.of("laras")!!.name)
        assertEquals(listOf(2, 3), Panggung.poseFrames(s.of("laras")!!, atlas))
    }

    @Test
    fun liburCandidatesOrder() {
        assertEquals(
            listOf("dapur_pagi_libur", "dapur_pagi", "dapur_libur", "dapur"),
            Panggung.candidates("dapur", "pagi", libur = true, tidur = false)
        )
        assertEquals(listOf("dapur"), Panggung.candidates("dapur", null, libur = false, tidur = false))
    }

    @Test
    fun keyChangesWithPose() {
        val a = Panggung.susun("kamar_laras", "pagi", false, listOf(Orang("laras")), atlas)!!
        val b = Panggung.susun("kamar_laras", "pagi", false, listOf(Orang("laras")), atlas, pose = "laras" to 2)!!
        assert(a.key != b.key)
        assertEquals("kamar_laras+laras:kamar_laras", a.key)
    }
}
