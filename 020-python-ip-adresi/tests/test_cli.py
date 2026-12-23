import csv
import gzip
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parent.parent
BETIK = str(KOK / "ip_analiz.py")
ORNEK = str(KOK / "ornek" / "erisim.log")


def kos(*args, girdi=b""):
    p = subprocess.run([sys.executable, "-B", BETIK, *args], input=girdi,
                       capture_output=True, timeout=60)
    return (p.returncode, p.stdout.decode("utf-8").replace("\r\n", "\n"),
            p.stderr.decode("utf-8"))


class CliTesti(unittest.TestCase):
    def setUp(self):
        self.gecici = tempfile.TemporaryDirectory()
        self.addCleanup(self.gecici.cleanup)

    def dosya(self, ad, veri):
        yol = Path(self.gecici.name) / ad
        yol.write_bytes(veri)
        return str(yol)

    def test_videodaki_komut(self):
        kod, cikti, _ = kos("192.168.1.10")
        self.assertEqual(kod, 0)
        self.assertRegex(cikti, r"sürüm +: IPv4")
        self.assertIn("ÖZEL", cikti)
        self.assertIn("192.168.1.0/24", cikti)

    def test_komutsuz_adres_sorar(self):
        kod, cikti, _ = kos(girdi=b"127.0.0.1\n")
        self.assertEqual(kod, 0)
        self.assertIn("GERİ DÖNÜŞ", cikti)
        self.assertEqual(kos()[0], 2)

    def test_json_ve_gecersiz(self):
        kod, cikti, hata = kos("--json", "10.0.0.0/30", "999.1.1.1")
        self.assertEqual(kod, 1)
        sonuc = json.loads(cikti)["results"]
        self.assertEqual(sonuc[0]["network"]["num_hosts"], 2)
        self.assertEqual(sonuc[1]["error"], "geçersiz adres")
        self.assertIn("999.1.1.1", hata)

    def test_csv(self):
        kod, cikti, _ = kos("analiz", "--csv", "8.8.8.8", "=1+1")
        self.assertEqual(kod, 1)
        satirlar = list(csv.DictReader(cikti.splitlines()))
        self.assertEqual(satirlar[0]["type"], "public")
        self.assertEqual(satirlar[1]["input"], "'=1+1")

    def test_icinde(self):
        self.assertEqual(kos("icinde", "10.1.1.1", "10.0.0.0/8")[0], 0)
        self.assertEqual(kos("icinde", "11.1.1.1", "10.0.0.0/8")[0], 1)
        self.assertEqual(kos("icinde", "bozuk", "10.0.0.0/8")[0], 2)
        self.assertEqual(kos("icinde", "10.1.1.1", "bozuk")[0], 2)
        kod, cikti, _ = kos("icinde", "--json", "10.1.1.1", "192.0.2.0/24", "10.0.0.0/8")
        self.assertEqual(kod, 0)
        self.assertTrue(json.loads(cikti)["inside_any"])

    def test_log_ornek(self):
        kod, cikti, _ = kos("log", ORNEK, "--json")
        self.assertEqual(kod, 0)
        rapor = json.loads(cikti)
        self.assertEqual(rapor["summary"]["unique"], 10)
        self.assertEqual(rapor["addresses"][0],
                         {"address": "203.0.113.45", "version": 4,
                          "type": "documentation", "is_public": False, "count": 26})

    def test_log_esik(self):
        self.assertEqual(kos("log", ORNEK, "--esik", "27")[0], 0)
        kod, cikti, hata = kos("log", ORNEK, "--esik", "20", "--min-sayi", "100", "--json")
        self.assertEqual(kod, 1)
        self.assertEqual(json.loads(cikti)["summary"]["over_threshold"], ["203.0.113.45"])
        self.assertIn("EŞİK", hata)

    def test_log_stdin_gzip_ve_coklu_dosya(self):
        veri = gzip.compress(b"10.0.0.1 8.8.8.8\n8.8.8.8\n")
        for args, girdi in ((("log", "--json"), veri),
                            (("log", "-", "--json"), veri),
                            (("log", self.dosya("a.log.gz", veri), "--json"), b"")):
            with self.subTest(args=args):
                kod, cikti, _ = kos(*args, girdi=girdi)
                self.assertEqual(kod, 0)
                self.assertEqual(json.loads(cikti)["addresses"][0]["count"], 2)
        yol = self.dosya("b.log", b"8.8.8.8\n")
        kod, cikti, _ = kos("log", yol, yol, "--csv", "--yalniz-genel")
        self.assertEqual(cikti, "address,version,type,is_public,count\n8.8.8.8,4,public,True,2\n")

    def test_io_hatalari(self):
        yok = str(Path(self.gecici.name) / "yok.log")
        bozuk = self.dosya("bozuk.gz", gzip.compress(b"10.0.0.1\n" * 50)[:20])
        for args in (("log", yok), ("log", bozuk), ("log", self.gecici.name),
                     ("ozetle", "-f", yok), ("log", "--haric", "x", ORNEK),
                     ("log", "--esik", "0", ORNEK)):
            with self.subTest(args=args):
                kod, _, hata = kos(*args)
                self.assertEqual(kod, 2)
                self.assertNotIn("Traceback", hata)

    def test_ozetle(self):
        blok = str(KOK / "ornek" / "blok_listesi.txt")
        izin = str(KOK / "ornek" / "izin_listesi.txt")
        kod, cikti, _ = kos("ozetle", "-f", blok, "--json")
        self.assertEqual(kod, 0)
        self.assertEqual(json.loads(cikti)["collapsed"],
                         ["198.51.100.7/32", "203.0.113.0/24", "2001:db8:bad::/48"])
        kod, cikti, _ = kos("ozetle", "-f", blok, "--karsi", izin)
        self.assertEqual(kod, 1)
        self.assertEqual(cikti.count("KARŞI LİSTEYLE"), 1)
        kod, cikti, hata = kos("birlestir", "-f", "-", "--csv",
                               girdi=b"10.0.0.0/25\n10.0.0.128/25\nbozuk\n")
        self.assertEqual((kod, cikti), (1, "network\n10.0.0.0/24\n"))
        self.assertIn("-:3", hata)

    def test_yardim_ve_surum(self):
        self.assertEqual(kos("--version")[1].strip(), "ip_analiz.py 2.0.0")
        kod, cikti, _ = kos("--help")
        self.assertEqual(kod, 0)
        self.assertIn("ozetle", cikti)


if __name__ == "__main__":
    unittest.main()
