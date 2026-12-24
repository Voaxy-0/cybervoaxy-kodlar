"""ozet.py komut satırı için uçtan uca testler."""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

BETIK = str(Path(__file__).resolve().parents[1] / "ozet.py")
ABC = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
ABC_MD5 = "900150983cd24fb0d6963f7d28e17f72"


class Temel(unittest.TestCase):
    def setUp(self):
        gecici = tempfile.TemporaryDirectory()
        self.addCleanup(gecici.cleanup)
        self.kok = Path(gecici.name)
        self.yaz("kurulum.exe", "abc")

    def yaz(self, ad, icerik):
        yol = self.kok / ad
        yol.parent.mkdir(parents=True, exist_ok=True)
        yol.write_bytes(icerik.encode("utf-8"))
        return yol

    def calistir(self, *args, kod=0):
        s = subprocess.run([sys.executable, "-B", BETIK, *args], cwd=self.kok,
                           capture_output=True, encoding="utf-8", timeout=60)
        self.assertEqual(s.returncode, kod, f"{args}\n{s.stdout}\n{s.stderr}")
        self.assertNotIn("Traceback", s.stderr)
        return s

    def calistir_json(self, *args, kod=0):
        veri = json.loads(self.calistir(*args, "--json", kod=kod).stdout)
        self.assertEqual(veri["exit_code"], kod)
        return veri


class GeriyeUyumTestleri(Temel):
    def test_tek_dosya(self):
        self.assertEqual(self.calistir("kurulum.exe").stdout,
                         f"dosya: kurulum.exe\nözet : {ABC}\n")

    def test_resmi_ozet_ayni_ve_farkli(self):
        cikti = self.calistir("kurulum.exe", ABC.upper()).stdout
        self.assertEqual(cikti, f"dosya: kurulum.exe\nözet : {ABC}\n"
                                "sonuç: AYNI (dosya değişmemiş)\n")
        self.assertIn("sonuç: FARKLI",
                      self.calistir("kurulum.exe", "0" * 64, kod=1).stdout)

    def test_metin(self):
        self.assertEqual(self.calistir("--metin", "abc").stdout, f"özet : {ABC}\n")

    def test_hatalar(self):
        self.assertIn("64 karakter", self.calistir("kurulum.exe", "abc123", kod=2).stderr)
        self.calistir("yok.exe", kod=2)
        self.calistir(kod=2)
        self.calistir("kurulum.exe", "--metin", "x", kod=2)
        self.assertIn("klasör", self.calistir(".", kod=2).stderr)

    def test_json_yardim_surum(self):
        self.assertIs(self.calistir_json("kurulum.exe", ABC)["match"], True)
        self.assertIn("manifest", self.calistir("--help").stdout)
        self.assertIn("2.0.0", self.calistir("--version").stdout)
        self.calistir("manifest", "create", "--help")


class HashVeVerifyTestleri(Temel):
    def test_hash_klasor_ve_haric(self):
        self.yaz("veri/a b.txt", "abc")
        self.yaz("veri/alt/c.tmp", "abc")
        cikti = self.calistir("hash", "veri", "--exclude", "*.tmp").stdout
        self.assertEqual(cikti, f"{ABC}  veri/a b.txt\n")
        veri = self.calistir_json("hash", "veri", "kurulum.exe")
        self.assertEqual(len(veri["results"]), 3)

    def test_hash_zayif_uyarisi_ve_eksik(self):
        s = self.calistir("hash", "--algo", "md5", "kurulum.exe")
        self.assertIn("güvenli değil", s.stderr)
        self.assertEqual(s.stdout, f"{ABC_MD5}  kurulum.exe\n")
        veri = self.calistir_json("hash", "kurulum.exe", "yok", kod=2)
        self.assertEqual(len(veri["errors"]), 1)

    def test_progress_stderre_gider(self):
        s = self.calistir("hash", "--progress", "kurulum.exe")
        self.assertIn("%100", s.stderr)
        self.assertEqual(s.stdout, f"{ABC}  kurulum.exe\n")

    def test_verify_tek_dosya(self):
        self.calistir("verify", "kurulum.exe", ABC)
        self.calistir("verify", "kurulum.exe", ABC_MD5)
        self.calistir("verify", "kurulum.exe", "0" * 64, kod=1)
        self.calistir("verify", "kurulum.exe", ABC_MD5, "--algo", "sha256", kod=2)
        self.calistir("verify", "kurulum.exe", kod=2)

    def test_verify_checksums(self):
        self.yaz("indirme/a.iso", "abc")
        self.yaz("indirme/SHA256SUMS", f"{ABC} *a.iso\n{ABC}  yok.iso\n")
        cikti = self.calistir("verify", "--checksums", "indirme/SHA256SUMS", kod=1).stdout
        self.assertIn("AYNI    a.iso", cikti)
        self.assertIn("EKSİK   yok.iso", cikti)
        self.calistir("verify", "--checksums", "indirme/SHA256SUMS", "--ignore-missing")
        self.calistir("verify", "indirme/a.iso", "--checksums", "indirme/SHA256SUMS")
        self.calistir("verify", "kurulum.exe", "--checksums", "indirme/SHA256SUMS", kod=2)
        self.yaz("indirme/a.iso", "bozuk")
        veri = self.calistir_json("verify", "--checksums", "indirme/SHA256SUMS", kod=1)
        self.assertEqual(veri["summary"], {"ok": 0, "mismatch": 1, "missing": 1})

    def test_verify_checksums_guvensiz_ve_bozuk(self):
        self.yaz("d/SHA256SUMS", f"{ABC}  ../kurulum.exe\n")
        s = self.calistir("verify", "--checksums", "d/SHA256SUMS", kod=2)
        self.assertIn("güvensiz yol", s.stderr)
        self.yaz("bozuk", "bu bir liste değil\n")
        self.calistir("verify", "--checksums", "bozuk", kod=2)
        self.calistir("verify", "--checksums", "yok", kod=2)
        # geçerli satırların yanındaki bozuk satır sessizce geçilmez
        self.yaz("karisik", f"{ABC}  kurulum.exe\nbozuk satır\n")
        self.calistir("verify", "--checksums", "karisik", kod=2)


class ManifestTestleri(Temel):
    def setUp(self):
        super().setUp()
        self.yaz("veri/a.txt", "bir")
        self.yaz("veri/alt/iki boşluk.txt", "iki")

    def olustur(self, *ek):
        self.calistir("manifest", "create", "veri", "-o", "liste.sha256", *ek)

    def dogrula(self, kod=0, *ek):
        return self.calistir_json("manifest", "verify", "veri", "liste.sha256", *ek, kod=kod)

    def test_olustur_ve_dogrula(self):
        self.olustur()
        ham = (self.kok / "liste.sha256").read_bytes()
        self.assertNotIn(b"\r", ham)
        self.assertIn("  alt/iki boşluk.txt\n".encode("utf-8"), ham)
        self.assertEqual(len(self.dogrula()["ok"]), 2)
        self.assertIn("sonuç: AYNI",
                      self.calistir("manifest", "verify", "veri", "liste.sha256").stdout)

    def test_degisen_eksik_yeni(self):
        self.olustur()
        self.yaz("veri/a.txt", "değişti")
        (self.kok / "veri/alt/iki boşluk.txt").unlink()
        self.yaz("veri/yeni.bin", "3")
        veri = self.dogrula(kod=1)
        self.assertEqual((veri["changed"], veri["missing"], veri["new"]),
                         (["a.txt"], ["alt/iki boşluk.txt"], ["yeni.bin"]))
        cikti = self.calistir("manifest", "verify", "veri", "liste.sha256", kod=1).stdout
        for parca in ("DEĞİŞTİ  a.txt", "EKSİK    alt/", "YENİ     yeni.bin"):
            self.assertIn(parca, cikti)

    def test_manifest_klasorun_icinde(self):
        self.calistir("manifest", "create", "veri", "-o", "veri/SHA256SUMS")
        self.calistir("manifest", "create", "veri", "-o", "veri/SHA256SUMS", kod=2)
        self.calistir("manifest", "create", "veri", "-o", "veri/SHA256SUMS", "--force")
        veri = self.calistir_json("manifest", "verify", "veri", "veri/SHA256SUMS")
        self.assertEqual(len(veri["ok"]), 2)

    def test_tum_algoritmalar(self):
        for algoritma in ("sha512", "sha1", "md5", "blake2b", "sha3_256"):
            with self.subTest(algoritma=algoritma):
                self.olustur("--algo", algoritma, "--force")
                self.dogrula()

    def test_haric(self):
        self.olustur("--exclude", "alt")
        self.dogrula(1)
        self.dogrula(0, "--exclude", "alt")

    def test_hatali_kullanim(self):
        (self.kok / "bos").mkdir()
        self.calistir("manifest", "create", "bos", "-o", "x", kod=2)
        self.assertFalse((self.kok / "x").exists())
        self.calistir("manifest", "create", "yok", kod=2)
        self.calistir("manifest", "verify", "veri", "yok", kod=2)
        self.calistir("manifest", "create", "veri", "-o", "yok/x", kod=2)

    @unittest.skipUnless(shutil.which("sha256sum"), "sha256sum yok")
    def test_sha256sum_ile_capraz_kontrol(self):
        self.olustur()
        s = subprocess.run([shutil.which("sha256sum"), "-c", "../liste.sha256"],
                           cwd=self.kok / "veri", capture_output=True, timeout=60)
        self.assertEqual(s.returncode, 0, s.stderr)
        s = subprocess.run([shutil.which("sha256sum"), "a.txt", "alt/iki boşluk.txt"],
                           cwd=self.kok / "veri", capture_output=True, timeout=60)
        (self.kok / "liste.sha256").write_bytes(s.stdout)
        self.dogrula()


class CompareTestleri(Temel):
    def test_dosya(self):
        self.yaz("kopya", "abc")
        self.assertIn("sonuç: AYNI", self.calistir("compare", "kurulum.exe", "kopya").stdout)
        self.yaz("kopya", "abd")
        self.calistir("compare", "kurulum.exe", "kopya", kod=1)
        self.calistir("compare", "kurulum.exe", ".", kod=2)
        self.calistir("compare", "kurulum.exe", "yok", kod=2)

    def test_klasor(self):
        for ad in ("x/ayni", "y/ayni"):
            self.yaz(ad, "1")
        self.assertIs(self.calistir_json("compare", "x", "y")["match"], True)
        self.yaz("x/fark", "1")
        self.yaz("y/fark", "2")
        self.yaz("x/bir", "1")
        self.yaz("y/iki", "1")
        veri = self.calistir_json("compare", "x", "y", kod=1)
        self.assertEqual((veri["changed"], veri["only_first"], veri["only_second"]),
                         (["fark"], ["bir"], ["iki"]))


if __name__ == "__main__":
    unittest.main()
