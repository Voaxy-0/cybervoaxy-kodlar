"""Birim testleri. Dış ağa hiçbir bağlantı yapılmaz."""
import contextlib
import io
import socket
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import hedef  # noqa: E402
import motor  # noqa: E402
import tarayici  # noqa: E402
from portlar import VARSAYILAN_PORTLAR, YAYGIN_PORTLAR, portlari_coz, servis_adi  # noqa: E402


class PortBelirtimi(unittest.TestCase):
    def test_liste_aralik_ve_tekrar(self):
        self.assertEqual(portlari_coz("443, 22,80,22"), [22, 80, 443])
        self.assertEqual(portlari_coz("20-23,22"), [20, 21, 22, 23])
        self.assertEqual(len(portlari_coz("1-1024")), 1024)
        self.assertEqual(portlari_coz("65535"), [65535])

    def test_servis_adlari(self):
        self.assertEqual(portlari_coz("ssh,TELNET,ftp-data"), [20, 22, 23])

    def test_hatali_girdi(self):
        for girdi in ("", "22,", "0", "65536", "-5", "10-5", "1-", "1-70000",
                      "abcxyz", "22;80", "1-2-3", "²"):
            with self.subTest(girdi=girdi), self.assertRaises(ValueError):
                portlari_coz(girdi)

    def test_tablo(self):
        self.assertGreaterEqual(len(YAYGIN_PORTLAR), 100)
        self.assertEqual(servis_adi(23), "telnet")
        self.assertTrue(set(VARSAYILAN_PORTLAR) <= set(YAYGIN_PORTLAR))


class HedefCozme(unittest.TestCase):
    def test_tek_adres_siniflari(self):
        beklenen = {
            "127.0.0.1": "loopback", "::1": "loopback", "::ffff:127.0.0.1": "loopback",
            "192.168.1.1": "ozel", "10.0.0.5": "ozel", "172.31.255.1": "ozel",
            "fd00::1": "ozel", "fe80::1": "ozel",
            "8.8.8.8": "genel", "172.32.0.1": "genel", "100.64.0.1": "genel",
            "192.0.2.1": "genel", "::ffff:8.8.8.8": "genel", "2001:4860::1": "genel",
        }
        for adres, sinif in beklenen.items():
            with self.subTest(adres=adres):
                self.assertEqual(hedef.hedef_coz(adres).sinif, sinif)

    def test_cidr_siniri(self):
        self.assertEqual(len(hedef.hedef_coz("192.168.1.0/24").adresler), 254)
        self.assertEqual(len(hedef.hedef_coz("192.168.1.77/30").adresler), 2)
        self.assertEqual(hedef.hedef_coz("10.0.0.7/32").adresler, ["10.0.0.7"])
        self.assertEqual(len(hedef.hedef_coz("fd00::/120").adresler), 255)
        for buyuk in ("192.168.0.0/23", "10.0.0.0/8", "0.0.0.0/0", "fd00::/64"):
            with self.subTest(ag=buyuk), self.assertRaises(hedef.HedefHatasi):
                hedef.hedef_coz(buyuk)

    def test_ozel_sinirini_asan_ag_genel_sayilir(self):
        self.assertEqual(hedef.hedef_coz("172.32.0.0/24").sinif, "genel")

    def test_gecersiz_hedefler(self):
        for girdi in ("", "192.168.1", "999.1.1.1", "2130706433", "1.2.3.4/99",
                      "0.0.0.0", "::", "224.0.0.1", "255.255.255.255"):
            with self.subTest(girdi=girdi), self.assertRaises(hedef.HedefHatasi):
                hedef.hedef_coz(girdi)

    def test_ad_cozumlenen_adrese_gore_siniflanir(self):
        sahte = [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("8.8.8.8", 0))]
        with mock.patch("hedef.socket.getaddrinfo", return_value=sahte):
            h = hedef.hedef_coz("evim.example")
        self.assertEqual((h.sinif, h.adresler), ("genel", ["8.8.8.8"]))


class KapsamDosyasi(unittest.TestCase):
    def setUp(self):
        self.klasor = tempfile.TemporaryDirectory()
        self.addCleanup(self.klasor.cleanup)

    def _kapsam(self, metin):
        yol = Path(self.klasor.name) / "kapsam.txt"
        yol.write_text(metin, encoding="utf-8-sig")
        return hedef.kapsam_oku(yol)

    def test_ip_cidr_yorum(self):
        k = self._kapsam("# izinli\n192.168.1.0/25\n192.168.1.128/25  # ikinci yarı\n\n10.0.0.5\n")
        for icinde in ("192.168.1.7", "192.168.1.0/24", "10.0.0.5"):
            self.assertTrue(k.iceriyor(hedef.hedef_coz(icinde)), icinde)
        for disinda in ("192.168.2.1", "10.0.0.6", "10.0.0.4/30", "127.0.0.1", "::1"):
            self.assertFalse(k.iceriyor(hedef.hedef_coz(disinda)), disinda)

    def test_ad(self):
        k = self._kapsam("LocalHost\n")
        self.assertTrue(k.iceriyor(hedef.hedef_coz("localhost")))

    def test_bozuk_satir_ve_eksik_dosya(self):
        for metin in ("192.168.1.0/99\n", "192.168.1\n", "10.0.0.1 10.0.0.2\n"):
            with self.subTest(metin=metin), self.assertRaises(hedef.HedefHatasi):
                self._kapsam(metin)
        with self.assertRaises(hedef.HedefHatasi):
            hedef.kapsam_oku(Path(self.klasor.name) / "yok.txt")

    def test_bos_kapsam_her_seyi_reddeder(self):
        with self.assertRaises(hedef.HedefHatasi):
            hedef.yetki_kontrol(hedef.hedef_coz("127.0.0.1"), self._kapsam("# boş\n"), True)

    def test_kapsam_izinliyim_ile_asilamaz(self):
        with self.assertRaises(hedef.HedefHatasi):
            hedef.yetki_kontrol(hedef.hedef_coz("8.8.8.8"), self._kapsam("10.0.0.0/8\n"), True)


class Yetki(unittest.TestCase):
    def test_genel_adres_izinliyim_ister(self):
        for girdi in ("8.8.8.8", "8.8.8.0/30", "2001:4860::1"):
            h = hedef.hedef_coz(girdi)
            with self.subTest(girdi=girdi):
                with self.assertRaises(hedef.HedefHatasi):
                    hedef.yetki_kontrol(h, None, False)
                self.assertFalse(hedef.yetki_kontrol(h, None, True))

    def test_ozel_onay_loopback_serbest(self):
        self.assertTrue(hedef.yetki_kontrol(hedef.hedef_coz("192.168.1.1"), None, False))
        self.assertFalse(hedef.yetki_kontrol(hedef.hedef_coz("192.168.1.1"), None, True))
        self.assertFalse(hedef.yetki_kontrol(hedef.hedef_coz("127.0.0.1"), None, False))

    def _calistir(self, argv, terminal, cevap=""):
        girdi = io.StringIO(cevap)
        girdi.isatty = lambda: terminal
        with mock.patch("tarayici.tara", return_value=[]) as sahte, \
                mock.patch("sys.stdin", girdi), \
                contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            kod = tarayici.main(argv)
        return kod, sahte.called

    def test_reddedilen_hedefe_hic_baglanilmaz(self):
        self.assertEqual(self._calistir(["8.8.8.8"], terminal=True, cevap="evet\n"), (2, False))
        self.assertEqual(self._calistir(["192.168.1.1"], terminal=False), (2, False))
        self.assertEqual(self._calistir(["192.168.1.1"], True, "hayır\n"), (2, False))
        self.assertEqual(self._calistir(["192.168.1.1"], True, ""), (2, False))

    def test_etkilesimli_onay_ve_bayrak(self):
        self.assertTrue(self._calistir(["192.168.1.1"], True, "evet\n")[1])
        self.assertTrue(self._calistir(["192.168.1.1", "--izinliyim"], False)[1])
        self.assertTrue(self._calistir(["8.8.8.8", "--izinliyim"], False)[1])

    def test_ctrl_c_130(self):
        with mock.patch("tarayici.tara", side_effect=KeyboardInterrupt), \
                contextlib.redirect_stdout(io.StringIO()), \
                contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(tarayici.main([]), 130)

    def test_deneme_siniri(self):
        self.assertEqual(
            self._calistir(["192.168.1.0/24", "-p", "1-1024", "--izinliyim"], False), (2, False))


class HizSiniri(unittest.TestCase):
    def setUp(self):
        self.simdi = 0.0

    def _sinirlayici(self, hiz, patlama=1):
        def uyu(sure):
            self.simdi += sure
        return motor.HizSinirlayici(hiz, patlama, saat=lambda: self.simdi, uyu=uyu)

    def test_saniyede_en_cok_n(self):
        s = self._sinirlayici(10)
        for _ in range(21):
            s.bekle()
        self.assertAlmostEqual(self.simdi, 2.0)

    def test_patlama_ve_dolum(self):
        s = self._sinirlayici(2, patlama=3)
        self.assertEqual([s.bekle() for _ in range(3)], [0, 0, 0])
        self.assertAlmostEqual(s.bekle(), 0.5)
        self.simdi += 100  # uzun boşlukta birikim patlama ile sınırlı
        self.assertEqual([s.bekle() for _ in range(3)], [0, 0, 0])
        self.assertGreater(s.bekle(), 0)

    def test_gecersiz(self):
        with self.assertRaises(ValueError):
            motor.HizSinirlayici(0)


class Siniflandirma(unittest.TestCase):
    def _dene(self, istisna):
        with mock.patch("motor.socket.create_connection", side_effect=istisna):
            return motor.port_dene("127.0.0.1", 1, 1)

    def test_hata_turleri(self):
        self.assertEqual(self._dene(ConnectionRefusedError()), motor.KAPALI)
        self.assertEqual(self._dene(socket.timeout()), motor.FILTRELI)
        self.assertEqual(self._dene(OSError(motor.errno.EHOSTUNREACH, "x")), motor.FILTRELI)
        self.assertEqual(self._dene(OSError(motor.errno.EMFILE, "x")), motor.HATA)


if __name__ == "__main__":
    unittest.main()
