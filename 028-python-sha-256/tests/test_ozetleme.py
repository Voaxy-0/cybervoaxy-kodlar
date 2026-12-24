"""ozetleme.py için birim testleri."""
import hashlib
import os
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import ozetleme as oz  # noqa: E402

BOS_SHA256 = "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
ABC_SHA256 = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"


class VektorTestleri(unittest.TestCase):
    def test_bilinen_vektorler(self):
        self.assertEqual(oz.metin_ozeti(""), BOS_SHA256)
        self.assertEqual(oz.metin_ozeti("abc"), ABC_SHA256)
        self.assertEqual(oz.metin_ozeti("abc", "md5"), "900150983cd24fb0d6963f7d28e17f72")
        self.assertEqual(oz.metin_ozeti("abc", "sha1"),
                         "a9993e364706816aba3e25717850c26c9cd0d89d")
        self.assertTrue(oz.metin_ozeti("abc", "sha512").startswith("ddaf35a193617aba"))
        self.assertTrue(oz.metin_ozeti("abc", "sha3_256").startswith("3a985da74fe225b2"))
        self.assertTrue(oz.metin_ozeti("abc", "blake2b").startswith("ba80a53f981c4d0d"))

    def test_akisla_okuma_tek_seferle_ayni(self):
        with tempfile.TemporaryDirectory() as d:
            yol = Path(d) / "buyuk.bin"
            veri = os.urandom(3 * oz.PARCA + 12345)
            yol.write_bytes(veri)
            adimlar = []
            for algoritma in oz.ALGORITMALAR:
                self.assertEqual(oz.dosya_ozeti(yol, algoritma),
                                 hashlib.new(algoritma, veri).hexdigest())
            self.assertEqual(oz.dosya_ozeti(yol, parca=7919,
                                            ilerleme=lambda o, t: adimlar.append((o, t))),
                             hashlib.sha256(veri).hexdigest())
            self.assertEqual(adimlar[-1], (len(veri), len(veri)))

    def test_bos_dosya(self):
        with tempfile.TemporaryDirectory() as d:
            yol = Path(d) / "bos"
            yol.write_bytes(b"")
            self.assertEqual(oz.dosya_ozeti(yol), BOS_SHA256)


class OzetCozmeTestleri(unittest.TestCase):
    def test_bosluk_buyuk_harf_ve_onek(self):
        dagınık = "  " + ABC_SHA256[:32].upper() + " " + ABC_SHA256[32:].upper() + "\n"
        self.assertEqual(oz.ozet_coz(dagınık), ("sha256", ABC_SHA256))
        self.assertEqual(oz.ozet_coz("sha256:" + ABC_SHA256), ("sha256", ABC_SHA256))
        self.assertEqual(oz.ozet_coz("SHA-256:" + ABC_SHA256), ("sha256", ABC_SHA256))

    def test_uyumsuzluklar(self):
        for metin, algoritma in (("abc", None), ("z" * 64, None), ("", None),
                                 ("a" * 40, "sha256"), ("sha1:" + "a" * 40, "sha256"),
                                 ("crc32:abcd", None)):
            with self.subTest(metin=metin), self.assertRaises(oz.OzetHatasi):
                oz.ozet_coz(metin, algoritma)
        with self.assertRaisesRegex(oz.OzetHatasi, "sha1"):
            oz.ozet_coz("a" * 40, "sha256")

    def test_karsilastirma(self):
        self.assertTrue(oz.ozetler_esit(ABC_SHA256, ABC_SHA256))
        self.assertFalse(oz.ozetler_esit(ABC_SHA256, BOS_SHA256))


class ChecksumBicimTestleri(unittest.TestCase):
    def test_gnu_ikili_isareti_ve_bosluklu_ad(self):
        metin = (f"\ufeff# yorum\r\n{ABC_SHA256}  iki  boşluklu ad.txt\r\n"
                 f"{BOS_SHA256.upper()} *alt/kurulum.exe\n\n")
        kayitlar, bozuk = oz.checksum_coz(metin)
        self.assertEqual(bozuk, [])
        self.assertEqual([k.yol for k in kayitlar],
                         ["iki  boşluklu ad.txt", "alt/kurulum.exe"])
        self.assertEqual(kayitlar[1].ozet, BOS_SHA256)

    def test_bsd_bicimi(self):
        kayitlar, bozuk = oz.checksum_coz(
            f"SHA256 (dosya (1) = x.iso) = {ABC_SHA256}\n"
            f"SHA3-256 (b) = {BOS_SHA256}\n")
        self.assertEqual(bozuk, [])
        self.assertEqual(kayitlar[0], oz.Kayit("sha256", ABC_SHA256, "dosya (1) = x.iso"))
        self.assertEqual(kayitlar[1].algoritma, "sha3_256")

    def test_bozuk_satirlar_raporlanir(self):
        kayitlar, bozuk = oz.checksum_coz(f"merhaba\nCRC32 (a) = ab\n{ABC_SHA256}  a\n")
        self.assertEqual(len(kayitlar), 1)
        self.assertEqual([no for no, _ in bozuk], [1, 2])

    def test_ozel_karakterli_ad_gidis_donus(self):
        for etiketli in (False, True):
            for ad in ("a\\b", "satir\nsonu", "duz ad", "a\\nb"):
                with self.subTest(ad=ad, etiketli=etiketli):
                    satir = oz.satir_yaz("sha256", ABC_SHA256, ad, etiketli)
                    self.assertNotIn("\n", satir)
                    self.assertEqual(oz.satir_coz(satir).yol, ad)

    def test_guvensiz_yollar(self):
        for ad in ("/etc/passwd", "../x", "a/../../x", "", "."):
            self.assertIsNone(oz.guvenli_yol(ad, windows=False), ad)
        for ad in ("C:/x", "C:x", "\\\\sunucu\\paylasim", "..\\x", "\\x"):
            self.assertIsNone(oz.guvenli_yol(ad, windows=True), ad)
        self.assertEqual(oz.guvenli_yol("./a//b", windows=False), "a/b")
        self.assertEqual(oz.guvenli_yol("a\\b", windows=True), "a/b")


class GezmeTestleri(unittest.TestCase):
    def setUp(self):
        self.gecici = tempfile.TemporaryDirectory()
        self.addCleanup(self.gecici.cleanup)
        self.kok = Path(self.gecici.name) / "kok"
        for ad in ("a.txt", "b.log", "alt/c.txt", "node_modules/x/y.js"):
            yol = self.kok / ad
            yol.parent.mkdir(parents=True, exist_ok=True)
            yol.write_text(ad, encoding="utf-8")

    def test_ozyineleme_ve_haric(self):
        self.assertEqual(list(oz.klasor_gez(self.kok).dosyalar),
                         ["a.txt", "alt/c.txt", "b.log", "node_modules/x/y.js"])
        g = oz.klasor_gez(self.kok, ["*.log", "node_modules/"])
        self.assertEqual(list(g.dosyalar), ["a.txt", "alt/c.txt"])
        g = oz.klasor_gez(self.kok, ["alt/*", "node_modules/x"])
        self.assertEqual(list(g.dosyalar), ["a.txt", "b.log"])

    def test_sembolik_baglanti_varsayilan_izlenmez(self):
        dis = Path(self.gecici.name) / "dis"
        dis.mkdir()
        (dis / "gizli.txt").write_text("x", encoding="utf-8")
        try:
            os.symlink(dis, self.kok / "bag", target_is_directory=True)
        except OSError:
            if os.name != "nt":
                self.skipTest("sembolik bağlantı oluşturulamıyor")
            import _winapi  # yetki gerektirmeyen junction
            _winapi.CreateJunction(str(dis), str(self.kok / "bag"))
        g = oz.klasor_gez(self.kok)
        self.assertIn("bag", g.baglantilar)
        self.assertNotIn("bag/gizli.txt", g.dosyalar)
        self.assertTrue(oz.yolda_baglanti_var(self.kok, "bag/gizli.txt"))
        self.assertIn("bag/gizli.txt",
                      oz.klasor_gez(self.kok, baglanti_izle=True).dosyalar)
        os.rmdir(self.kok / "bag") if os.name == "nt" else os.unlink(self.kok / "bag")

    def test_fark(self):
        f = oz.fark_bul({"a": "1", "b": "2", "c": "3"}, {"a": "1", "b": "9", "d": "4"})
        self.assertEqual(f, {"same": ["a"], "changed": ["b"],
                             "only_first": ["c"], "only_second": ["d"]})


if __name__ == "__main__":
    unittest.main()
