import gzip
import io
import ipaddress
import unittest

from log_tarama import Tarama, adresleri_bul, metin_akisi, ozet


def bul(satir):
    return [str(a) for a in adresleri_bul(satir)[0]]


class CikarmaTesti(unittest.TestCase):
    def test_bicimler(self):
        durumlar = {
            "from 1.2.3.4:80 ok": ["1.2.3.4"],
            "SRC=1.2.3.4 DST=10.0.0.1": ["1.2.3.4", "10.0.0.1"],
            "son istemci 1.2.3.4.": ["1.2.3.4"],
            "http://192.0.2.1/x": ["192.0.2.1"],
            "[2001:db8::1]:443": ["2001:db8::1"],
            "client=2001:DB8:0:0:0:0:0:1,": ["2001:db8::1"],
            "addr:2001:db8::2 done": ["2001:db8::2"],
            "peer 2001:db8::3: reset": ["2001:db8::3"],
            "peer 2001:db8::.": ["2001:db8::"],
            "lo ::1 up": ["::1"],
            "iface fe80::1%eth0": ["fe80::1"],
            "v4 ::ffff:192.0.2.7": ["192.0.2.7"],
            "ip:1.2.3.4": ["1.2.3.4"],
            "1.2.3.4 - 2001:db8::1 - 5.6.7.8": ["1.2.3.4", "2001:db8::1", "5.6.7.8"],
        }
        for satir, beklenen in durumlar.items():
            with self.subTest(satir=satir):
                self.assertEqual(bul(satir), beklenen)

    def test_yanlis_pozitifler(self):
        for satir in (
            "999.1.1.1", "256.1.1.1", "1.2.3", "1.2.3.4.5", "v1.2.3.4",
            "010.001.001.001", "4.3.2.1.in-addr.arpa",
            "Chrome/120.0.0.0 Safari/537.36", "Edg/120.0.2210.91",
            "version 4.8.1.2", "Version: 10.0.0.1", "sürüm=2.3.4.5",
            "[23/Dec/2026:10:15:32 +0300]", "12:34:56", "aa:bb:cc:dd:ee:ff",
            "std::vector", "Bee::add", "x :: y", "a::b::c1",
        ):
            with self.subTest(satir=satir):
                self.assertEqual(bul(satir), [])

    def test_elenen_sayilir(self):
        self.assertEqual(adresleri_bul("999.1.1.1 ve 10.0.0.1")[1], 1)


class AkisTesti(unittest.TestCase):
    def oku(self, ham):
        with metin_akisi(io.BytesIO(ham)) as akis:
            return list(akis)

    def test_gzip(self):
        self.assertEqual(self.oku(gzip.compress(b"10.0.0.1\n10.0.0.2\n")),
                         ["10.0.0.1\n", "10.0.0.2\n"])

    def test_bom_ve_bozuk_bayt(self):
        self.assertEqual(self.oku("10.0.0.1".encode("utf-16")), ["10.0.0.1"])
        self.assertEqual(self.oku(b"\xef\xbb\xbf10.0.0.1"), ["10.0.0.1"])
        self.assertIn("10.0.0.1", self.oku(b"\xff\x00 10.0.0.1")[0])
        self.assertEqual(self.oku(b""), [])


class OzetTesti(unittest.TestCase):
    def setUp(self):
        self.t = Tarama()
        self.t.tara(["8.8.8.8 10.0.0.1", "8.8.8.8", "1.1.1.1 ::ffff:8.8.8.8"])

    def test_sayim_ve_sira(self):
        o = ozet(self.t)
        self.assertEqual([(a["address"], a["count"]) for a in o["addresses"]],
                         [("8.8.8.8", 3), ("1.1.1.1", 1), ("10.0.0.1", 1)])
        self.assertEqual(o["summary"]["public"], {"total": 4, "unique": 2})
        self.assertEqual(o["summary"]["non_public"], {"total": 1, "unique": 1})
        self.assertEqual(o["summary"]["types"], {"public": 4, "private": 1})

    def test_suzgecler(self):
        o = ozet(self.t, yalniz_genel=True, min_sayi=2)
        self.assertEqual([a["address"] for a in o["addresses"]], ["8.8.8.8"])
        self.assertEqual((o["summary"]["total"], o["summary"]["filtered_out"]), (4, 1))
        o = ozet(self.t, haric=[ipaddress.ip_network("8.8.8.0/24")])
        self.assertEqual(o["summary"]["filtered_out"], 3)


if __name__ == "__main__":
    unittest.main()
