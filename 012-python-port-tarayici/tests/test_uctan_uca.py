"""Gerçek soketlerle 127.0.0.1 üzerinde test. Dış ağ kullanılmaz."""
import csv
import io
import json
import socket
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

KOK = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(KOK))

import motor  # noqa: E402


def bos_port() -> int:
    """Şu anda dinleyen olmayan bir port."""
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


def calistir(*args):
    return subprocess.run(
        [sys.executable, "-B", str(KOK / "tarayici.py"), *args],
        capture_output=True, encoding="utf-8", stdin=subprocess.DEVNULL, timeout=120)


class YerelTarama(unittest.TestCase):
    def setUp(self):
        self.sunucu = socket.socket()
        self.addCleanup(self.sunucu.close)
        self.sunucu.bind(("127.0.0.1", 0))
        self.sunucu.listen(16)
        self.acik = self.sunucu.getsockname()[1]
        self.kapali = bos_port()
        self.portlar = f"{self.acik},{self.kapali}"

    def test_motor_acik_ve_kapali(self):
        sonuclar = motor.tara(["127.0.0.1"], [self.acik, self.kapali], sure=5)
        self.assertEqual([s.durum for s in sonuclar], [motor.ACIK, motor.KAPALI])

    def test_cli_json(self):
        r = calistir("127.0.0.1", "-p", self.portlar, "--json")
        self.assertEqual(r.returncode, 1, r.stderr)
        veri = json.loads(r.stdout)
        self.assertEqual({x["port"]: x["state"] for x in veri["results"]},
                         {self.acik: "open", self.kapali: "closed"})
        self.assertEqual(veri["summary"]["open"], 1)
        self.assertEqual(veri["summary"]["probes"], 2)
        self.assertIn("UYARI", r.stderr)

    def test_cli_acik_port_yoksa_sifir(self):
        r = calistir("-p", str(self.kapali))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("0 açık kapı bulundu", r.stdout)
        self.assertIn("kapalı", r.stdout)

    def test_cli_tablo(self):
        r = calistir("127.0.0.1", "-p", self.portlar)
        self.assertEqual(r.returncode, 1, r.stderr)
        for parca in ("hedef: 127.0.0.1", "PORT", "AÇIK", "1 açık kapı bulundu", "süre"):
            self.assertIn(parca, r.stdout)

    def test_cli_csv_dosyaya(self):
        with tempfile.TemporaryDirectory() as klasor:
            yol = Path(klasor) / "rapor.csv"
            r = calistir("-p", self.portlar, "--csv", "--cikti", str(yol))
            self.assertEqual(r.returncode, 1, r.stderr)
            self.assertEqual(r.stdout, "")
            satirlar = list(csv.DictReader(io.StringIO(yol.read_text(encoding="utf-8"))))
        self.assertEqual({s["state"] for s in satirlar}, {"open", "closed"})

    def test_cli_kapsam_disi(self):
        with tempfile.TemporaryDirectory() as klasor:
            yol = Path(klasor) / "kapsam.txt"
            yol.write_text("10.0.0.0/8\n", encoding="utf-8")
            r = calistir("-p", self.portlar, "--kapsam", str(yol), "--json")
        self.assertEqual((r.returncode, r.stdout), (2, ""))
        self.assertIn("kapsam", r.stderr)


class Cli(unittest.TestCase):
    def test_genel_adres_bayraksiz_reddedilir(self):
        r = calistir("8.8.8.8")
        self.assertEqual((r.returncode, r.stdout), (2, ""))
        self.assertIn("--izinliyim", r.stderr)

    def test_kullanim_hatalari(self):
        for args in (["-p", "0"], ["--workers", "0"], ["--rate", "5000"],
                     ["--timeout", "nan"], ["-p", "80", "--top"], ["10.0.0.0/8"]):
            with self.subTest(args=args):
                r = calistir(*args)
                self.assertEqual(r.returncode, 2, r.stderr)
                self.assertNotIn("Traceback", r.stderr)

    def test_help_ve_version(self):
        self.assertIn("--izinliyim", calistir("--help").stdout)
        self.assertIn("1.0.0", calistir("--version").stdout)


if __name__ == "__main__":
    unittest.main()
