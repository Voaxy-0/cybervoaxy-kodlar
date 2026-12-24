"""Dosya özeti (SHA-256 ve diğerleri) ve dosya bütünlüğü aracı (CyberVoaxy).

Dosya, klasör ya da metin özeti hesaplar; resmî özetle, checksum dosyasıyla ya da
kendi oluşturduğun manifestle karşılaştırır. İnternete bağlanmaz, incelediği
dosyaları değiştirmez. Yalnızca kendi cihazlarında ya da yazılı izinli ortamlarda
kullan.

Çıkış kodları: 0 başarılı/eşleşti, 1 uyuşmazlık, 2 kullanım ya da okuma/yazma
hatası, 130 Ctrl+C.
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
from pathlib import Path

import ozetleme as oz

__version__ = "2.0.0"

ESLESTI, UYUSMAZLIK, HATA, KESILDI = 0, 1, 2, 130
KOMUTLAR = ("hash", "verify", "manifest", "compare")

ORNEKLER = """\
komutlar (her biri için: python ozet.py KOMUT --help):
  hash      dosya ve klasörlerin özetini listeler
  verify    dosyayı beklenen özetle ya da checksum dosyasıyla doğrular
  manifest  klasör için manifest oluşturur / doğrular
  compare   iki dosyayı ya da iki klasörü karşılaştırır

örnekler:
  python ozet.py kurulum.exe
  python ozet.py kurulum.exe RESMI_OZET
  python ozet.py verify --checksums SHA256SUMS
  python ozet.py manifest create Belgeler -o belgeler.sha256
  python ozet.py manifest verify Belgeler belgeler.sha256

"hash", "verify", "manifest" ya da "compare" adlı bir dosya için ./hash gibi yaz.
"""

CIKIS_NOTU = ("çıkış kodları: 0 başarılı/eşleşti, 1 uyuşmazlık, "
              "2 kullanım ya da okuma hatası, 130 Ctrl+C")


def guvenli(metin: str) -> str:
    """Dosya adındaki kontrol karakterlerinin terminali yönlendirmesini engeller."""
    return "".join(c if c.isprintable() else repr(c)[1:-1] for c in metin)


def uyar(ileti: str) -> None:
    print(guvenli(ileti), file=sys.stderr)


def hata_metni(hata: Exception) -> str:
    return getattr(hata, "strerror", None) or str(hata)


def zayif_uyarisi(algoritmalar) -> list:
    uyarilar = []
    for ad in sorted(set(algoritmalar) & oz.ZAYIF):
        ileti = (f"uyarı: {ad.upper()} yalnızca uyumluluk içindir, güvenli değil "
                 "(çakışma üretilebilir); mümkünse sha256 kullan")
        uyar(ileti)
        uyarilar.append(ileti)
    return uyarilar


class Calisma:
    """Bir komutun ortak durumu: hatalar, atlananlar ve ilerleme çıktısı."""

    def __init__(self, a: argparse.Namespace):
        self.a = a
        self.hatalar: list = []
        self.baglantilar: list = []

    def hata(self, yol: str, ileti: str) -> None:
        self.hatalar.append({"path": yol, "message": ileti})
        uyar(f"hata: {yol}: {ileti}")

    def ozet(self, yol, ad: str, algoritma: str):
        """Dosya özetini döndürür; okunamazsa hatayı kaydedip None döndürür."""
        ilerleme = None
        if self.a.progress:
            son = [-1]

            def ilerleme(okunan: int, toplam: int) -> None:
                yuzde = min(100, okunan * 100 // toplam) if toplam else 100
                if yuzde != son[0]:
                    son[0] = yuzde
                    sys.stderr.write(f"\r{guvenli(ad)}: %{yuzde}")
                    sys.stderr.flush()
        try:
            return oz.dosya_ozeti(yol, algoritma, ilerleme)
        except OSError as hata:
            self.hata(ad, hata_metni(hata))
            return None
        finally:
            if ilerleme and son[0] >= 0:
                sys.stderr.write("\n")

    def gez(self, kok, on_ek: str = "") -> oz.Gezinti:
        g = oz.klasor_gez(kok, self.a.exclude, self.a.follow_symlinks)
        for yol, ileti in g.hatalar:
            self.hata(on_ek + yol, ileti)
        for yol in g.baglantilar:
            self.baglantilar.append(on_ek + yol)
            uyar(f"atlandı (sembolik bağlantı): {on_ek + yol}")
        for yol in g.ozel:
            uyar(f"atlandı (normal dosya değil): {on_ek + yol}")
        return g

    def klasor_ozetleri(self, dosyalar: dict, algoritma: str, on_ek: str = "") -> dict:
        sonuc = {}
        for goreli, yol in dosyalar.items():
            ozet = self.ozet(yol, on_ek + goreli, algoritma)
            if ozet is not None:
                sonuc[goreli] = ozet
        return sonuc

    def json_yaz(self, komut: str, kod: int, **alanlar) -> None:
        veri = {"command": komut, "exit_code": kod, **alanlar,
                "skipped_links": self.baglantilar, "errors": self.hatalar}
        print(json.dumps(veri, ensure_ascii=False, indent=2))


# --- hash ---------------------------------------------------------------

def komut_hash(a: argparse.Namespace) -> int:
    c = Calisma(a)
    uyarilar = zayif_uyarisi([a.algo])
    sonuclar = []
    for arguman in a.yollar:
        yol = Path(arguman)
        if yol.is_dir():
            on_ek = "" if yol == Path(".") else yol.as_posix().rstrip("/") + "/"
            hedefler = [(on_ek + g, y) for g, y in c.gez(yol, on_ek).dosyalar.items()]
        elif yol.is_file():
            hedefler = [(yol.as_posix(), yol)]
        else:
            c.hata(arguman, "dosya ya da klasör bulunamadı")
            continue
        for ad, hedef in hedefler:
            ozet = c.ozet(hedef, ad, a.algo)
            if ozet is None:
                continue
            sonuclar.append({"path": ad, "digest": ozet})
            if not a.json:
                print(oz.satir_yaz(a.algo, ozet, ad, a.algo in oz.ETIKETLI_YAZILAN))
    if not sonuclar and not c.hatalar:
        uyar("özetlenecek dosya bulunamadı")
    kod = HATA if c.hatalar else ESLESTI
    if a.json:
        c.json_yaz("hash", kod, algorithm=a.algo, results=sonuclar, warnings=uyarilar)
    return kod


# --- verify -------------------------------------------------------------

def komut_verify(a: argparse.Namespace) -> int:
    if a.checksums:
        if a.beklenen is not None:
            raise oz.OzetHatasi("--checksums ile birlikte beklenen özet verilmez")
        return verify_listeden(a)
    if a.dosya is None or a.beklenen is None:
        raise oz.OzetHatasi("DOSYA ve BEKLENEN_OZET ver, ya da --checksums kullan")
    if a.base_dir or a.ignore_missing:
        raise oz.OzetHatasi("--base-dir ve --ignore-missing yalnızca --checksums ile")
    algoritma, beklenen = oz.ozet_coz(a.beklenen, a.algo)
    c = Calisma(a)
    uyarilar = zayif_uyarisi([algoritma])
    ozet = c.ozet(a.dosya, a.dosya, algoritma)
    if ozet is None:
        kod = HATA
    else:
        kod = ESLESTI if oz.ozetler_esit(ozet, beklenen) else UYUSMAZLIK
    if a.json:
        c.json_yaz("verify", kod, algorithm=algoritma, path=a.dosya, digest=ozet,
                   expected=beklenen, match=kod == ESLESTI, warnings=uyarilar)
    elif ozet is not None:
        yazdir_sonuc(a.dosya, ozet, kod == ESLESTI, algoritma)
    return kod


def listeden_sec(kayitlar: list, dosya: Path, taban: Path) -> list:
    """Checksum listesinden tek bir dosyaya ait satırları seçer."""
    adlar = [(k, oz.guvenli_yol(k.yol)) for k in kayitlar]
    try:
        tam = Path(os.path.abspath(dosya)).relative_to(os.path.abspath(taban)).as_posix()
    except ValueError:
        tam = None
    secilen = [k for k, ad in adlar if ad is not None and ad == tam]
    if not secilen:
        secilen = [k for k, ad in adlar
                   if ad is not None and ad.split("/")[-1] == dosya.name]
    if not secilen:
        raise oz.OzetHatasi(f"checksum dosyasında {dosya.name} için satır yok")
    if len({k.yol for k in secilen}) > 1 and len({k.ozet for k in secilen}) > 1:
        raise oz.OzetHatasi(f"{dosya.name} adıyla birden çok farklı kayıt var; "
                            "--base-dir ile hangisi olduğunu netleştir")
    return secilen


def verify_listeden(a: argparse.Namespace) -> int:
    liste = Path(a.checksums)
    kayitlar, bozuk = oz.checksum_oku(liste, a.algo)
    c = Calisma(a)
    for no, ileti in bozuk:
        c.hata(f"{a.checksums} satır {no}", ileti)
    if not kayitlar:
        raise oz.OzetHatasi(f"{a.checksums}: geçerli checksum satırı yok")
    taban = Path(a.base_dir) if a.base_dir else liste.parent
    if a.dosya is not None:
        hedefler = [(a.dosya, Path(a.dosya), k)
                    for k in listeden_sec(kayitlar, Path(a.dosya), taban)]
    else:
        hedefler = []
        for k in kayitlar:
            ad = oz.guvenli_yol(k.yol)
            if ad is None:
                c.hata(k.yol, "güvensiz yol (mutlak ya da '..'), okunmadı")
            else:
                hedefler.append((ad, taban / ad, k))
    uyarilar = zayif_uyarisi(k.algoritma for _, _, k in hedefler)
    sonuclar = []
    for ad, yol, kayit in hedefler:
        ozet = None
        if not os.path.exists(yol):
            if a.ignore_missing:
                continue
            durum = "missing"
        elif not os.path.isfile(yol):
            c.hata(ad, "normal bir dosya değil")
            continue
        else:
            ozet = c.ozet(yol, ad, kayit.algoritma)
            if ozet is None:
                continue
            durum = "ok" if oz.ozetler_esit(ozet, kayit.ozet) else "mismatch"
        sonuclar.append({"path": ad, "status": durum, "algorithm": kayit.algoritma,
                         "digest": ozet, "expected": kayit.ozet})
        if not a.json:
            etiket = {"ok": "AYNI", "mismatch": "FARKLI", "missing": "EKSİK"}[durum]
            print(f"{etiket:<7} {guvenli(ad)}")
    sayilar = {d: sum(s["status"] == d for s in sonuclar)
               for d in ("ok", "mismatch", "missing")}
    if sayilar["mismatch"] or sayilar["missing"]:
        kod = UYUSMAZLIK
    elif c.hatalar or not sonuclar:
        kod = HATA
        if not sonuclar:
            uyar("hata: doğrulanacak hiçbir dosya bulunamadı")
    else:
        kod = ESLESTI
    if a.json:
        c.json_yaz("verify", kod, checksums=a.checksums, results=sonuclar,
                   summary=sayilar, warnings=uyarilar)
    else:
        print(f"toplam: {sayilar['ok']} aynı, {sayilar['mismatch']} farklı, "
              f"{sayilar['missing']} eksik, {len(c.hatalar)} hata")
    return kod


# --- manifest -----------------------------------------------------------

def ayni_dosyayi_cikar(dosyalar: dict, hedef: Path) -> dict:
    """Manifest dosyasının kendisi klasörün içindeyse listeden çıkarır."""
    if not hedef.exists():
        return dosyalar
    return {g: y for g, y in dosyalar.items() if not os.path.samefile(y, hedef)}


def atomik_yaz(hedef: Path, metin: str) -> None:
    gecici = None
    try:
        with tempfile.NamedTemporaryFile(
                "w", dir=hedef.parent, delete=False, encoding="utf-8",
                errors="surrogateescape", newline="\n") as f:
            gecici = f.name
            f.write(metin)
        os.replace(gecici, hedef)
        gecici = None
    finally:
        if gecici:
            os.unlink(gecici)


def komut_manifest_create(a: argparse.Namespace) -> int:
    kok = Path(a.klasor)
    if not kok.is_dir():
        raise oz.OzetHatasi(f"klasör bulunamadı: {a.klasor}")
    hedef = Path(a.output) if a.output else None
    if hedef and hedef.exists() and not a.force:
        raise oz.OzetHatasi(f"{a.output} zaten var; üzerine yazmak için --force")
    c = Calisma(a)
    uyarilar = zayif_uyarisi([a.algo])
    dosyalar = c.gez(kok).dosyalar
    if hedef:
        dosyalar = ayni_dosyayi_cikar(dosyalar, hedef)
    ozetler = c.klasor_ozetleri(dosyalar, a.algo)
    etiketli = a.algo in oz.ETIKETLI_YAZILAN
    metin = "".join(oz.satir_yaz(a.algo, o, g, etiketli) + "\n"
                    for g, o in ozetler.items())
    kod = ESLESTI
    if c.hatalar:
        uyar("hata: bazı dosyalar okunamadı; eksik manifest yazılmadı")
        kod = HATA
    elif not ozetler:
        uyar("hata: klasörde özetlenecek dosya yok")
        kod = HATA
    elif hedef:
        atomik_yaz(hedef, metin)
    if a.json:
        c.json_yaz("manifest create", kod, algorithm=a.algo, output=a.output,
                   results=[{"path": g, "digest": o} for g, o in ozetler.items()],
                   warnings=uyarilar)
    elif kod == ESLESTI:
        if hedef:
            print(f"{len(ozetler)} dosya yazıldı: {guvenli(a.output)}")
        else:
            sys.stdout.write(metin)
    return kod


def komut_manifest_verify(a: argparse.Namespace) -> int:
    kok = Path(a.klasor)
    if not kok.is_dir():
        raise oz.OzetHatasi(f"klasör bulunamadı: {a.klasor}")
    kayitlar, bozuk = oz.checksum_oku(a.manifest, a.algo)
    c = Calisma(a)
    for no, ileti in bozuk:
        c.hata(f"{a.manifest} satır {no}", ileti)
    if not kayitlar:
        raise oz.OzetHatasi(f"{a.manifest}: geçerli manifest satırı yok")

    beklenen: dict = {}
    for k in kayitlar:
        ad = oz.guvenli_yol(k.yol)
        if ad is None:
            c.hata(k.yol, "güvensiz yol (mutlak ya da '..'), okunmadı")
        elif not oz.haric_mi(ad, a.exclude):
            beklenen.setdefault(ad, []).append(k)
    uyarilar = zayif_uyarisi(k.algoritma for k in kayitlar)

    g = c.gez(kok)
    diskte = ayni_dosyayi_cikar(g.dosyalar, Path(a.manifest))
    degisen, eksik, ayni = [], [], []
    for ad, liste in sorted(beklenen.items()):
        yol = diskte.get(ad)
        if yol is None:
            aday = kok / ad
            # listedeki dosya klasör taramasında yoksa: bağlantı mı, okunamıyor mu?
            if not a.follow_symlinks and oz.yolda_baglanti_var(kok, ad):
                degisen.append(ad)
            elif any(ad == h or ad.startswith(h + "/") for h, _ in g.hatalar):
                pass  # hata zaten kaydedildi
            elif aday.is_file() and aday.name in os.listdir(aday.parent):
                yol = aday  # ör. manifest kendini listeliyor
            else:
                eksik.append(ad)
            if yol is None:
                continue
        sonuclar = []
        for k in liste:
            ozet = c.ozet(yol, ad, k.algoritma)
            if ozet is None:
                break
            sonuclar.append(oz.ozetler_esit(ozet, k.ozet))
        else:
            (ayni if all(sonuclar) else degisen).append(ad)
    yeni = sorted(set(diskte) - set(beklenen))

    if degisen or eksik or yeni:
        kod = UYUSMAZLIK
    else:
        kod = HATA if c.hatalar else ESLESTI
    if a.json:
        c.json_yaz("manifest verify", kod, ok=ayni, changed=degisen, missing=eksik,
                   new=yeni, warnings=uyarilar)
        return kod
    for etiket, liste in (("DEĞİŞTİ", degisen), ("EKSİK", eksik), ("YENİ", yeni)):
        for ad in liste:
            print(f"{etiket:<8} {guvenli(ad)}")
    print(f"toplam: {len(ayni)} aynı, {len(degisen)} değişti, {len(eksik)} eksik, "
          f"{len(yeni)} yeni, {len(c.hatalar)} hata")
    print({ESLESTI: "sonuç: AYNI (klasör manifestle eşleşiyor)",
           UYUSMAZLIK: "sonuç: FARKLI (klasör manifestle eşleşmiyor)",
           HATA: "sonuç: DOĞRULANAMADI (yukarıdaki hatalara bak)"}[kod])
    return kod


# --- compare ------------------------------------------------------------

def komut_compare(a: argparse.Namespace) -> int:
    ilk, ikinci = Path(a.birinci), Path(a.ikinci)
    for yol, arguman in ((ilk, a.birinci), (ikinci, a.ikinci)):
        if not yol.is_file() and not yol.is_dir():
            raise oz.OzetHatasi(f"dosya ya da klasör bulunamadı: {arguman}")
    if ilk.is_dir() != ikinci.is_dir():
        raise oz.OzetHatasi("iki dosya ya da iki klasör ver (biri dosya, biri klasör)")
    c = Calisma(a)
    uyarilar = zayif_uyarisi([a.algo])
    if not ilk.is_dir():
        o1 = c.ozet(ilk, a.birinci, a.algo)
        o2 = c.ozet(ikinci, a.ikinci, a.algo)
        if o1 is None or o2 is None:
            kod = HATA
        else:
            kod = ESLESTI if oz.ozetler_esit(o1, o2) else UYUSMAZLIK
        if a.json:
            c.json_yaz("compare", kod, algorithm=a.algo, type="file",
                       match=kod == ESLESTI, digests=[o1, o2], warnings=uyarilar)
        elif kod != HATA:
            print(f"{o1}  {guvenli(a.birinci)}")
            print(f"{o2}  {guvenli(a.ikinci)}")
            print("sonuç: AYNI" if kod == ESLESTI else "sonuç: FARKLI")
        return kod

    g1, g2 = c.gez(ilk, "1:"), c.gez(ikinci, "2:")
    fark = oz.fark_bul(c.klasor_ozetleri(g1.dosyalar, a.algo, "1:"),
                       c.klasor_ozetleri(g2.dosyalar, a.algo, "2:"))
    # okunamayan dosya "yalnız bir tarafta" gibi görünmesin
    fark["only_first"] = [y for y in fark["only_first"] if y not in g2.dosyalar]
    fark["only_second"] = [y for y in fark["only_second"] if y not in g1.dosyalar]
    if fark["changed"] or fark["only_first"] or fark["only_second"]:
        kod = UYUSMAZLIK
    else:
        kod = HATA if c.hatalar else ESLESTI
    if a.json:
        c.json_yaz("compare", kod, algorithm=a.algo, type="directory",
                   match=kod == ESLESTI, **fark, warnings=uyarilar)
        return kod
    for etiket, anahtar in (("FARKLI", "changed"), ("YALNIZ 1", "only_first"),
                            ("YALNIZ 2", "only_second")):
        for ad in fark[anahtar]:
            print(f"{etiket:<9} {guvenli(ad)}")
    print(f"toplam: {len(fark['same'])} aynı, {len(fark['changed'])} farklı, "
          f"{len(fark['only_first'])} yalnız birincide, "
          f"{len(fark['only_second'])} yalnız ikincide, {len(c.hatalar)} hata")
    print({ESLESTI: "sonuç: AYNI", UYUSMAZLIK: "sonuç: FARKLI",
           HATA: "sonuç: DOĞRULANAMADI (yukarıdaki hatalara bak)"}[kod])
    return kod


# --- temel kullanım (alt komutsuz) ---------------------------------------

def yazdir_sonuc(ad: str, ozet: str, ayni, algoritma: str = "sha256") -> None:
    print(f"dosya: {guvenli(ad)}")
    print(f"özet : {ozet}")
    if algoritma != "sha256":
        print(f"tür  : {algoritma}")
    if ayni is True:
        print("sonuç: AYNI (dosya değişmemiş)")
    elif ayni is False:
        print("sonuç: FARKLI (dosya bozulmuş ya da değiştirilmiş, açma)")


def komut_temel(a: argparse.Namespace) -> int:
    if (a.dosya is None) == (a.metin is None):
        raise oz.OzetHatasi("bir dosya ya da --metin ver (ikisinden yalnızca biri)")
    c = Calisma(a)
    if a.metin is not None:
        ozet = oz.metin_ozeti(a.metin)
        if a.json:
            c.json_yaz("text", ESLESTI, algorithm="sha256", digest=ozet)
        else:
            print(f"özet : {ozet}")
        return ESLESTI
    beklenen = None
    if a.resmi is not None:
        beklenen = oz.ozet_coz(a.resmi, "sha256")[1]
    if os.path.isdir(a.dosya):
        raise oz.OzetHatasi(f"{a.dosya} bir klasör; python ozet.py hash KLASOR kullan")
    ozet = c.ozet(a.dosya, a.dosya, "sha256")
    ayni = None
    if ozet is None:
        kod = HATA
    elif beklenen is None:
        kod = ESLESTI
    else:
        ayni = oz.ozetler_esit(ozet, beklenen)
        kod = ESLESTI if ayni else UYUSMAZLIK
    if a.json:
        c.json_yaz("file", kod, algorithm="sha256", path=a.dosya, digest=ozet,
                   expected=beklenen, match=ayni)
    elif ozet is not None:
        yazdir_sonuc(a.dosya, ozet, ayni)
    return kod


# --- komut satırı ---------------------------------------------------------

def temel_ayristirici() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="ozet.py", formatter_class=argparse.RawDescriptionHelpFormatter,
        description="Dosya özeti (SHA-256) hesaplar ve dosya bütünlüğünü doğrular.",
        epilog=ORNEKLER + "\n" + CIKIS_NOTU)
    p.add_argument("dosya", nargs="?", help="özeti alınacak dosya")
    p.add_argument("resmi", nargs="?", help="sitede yazan resmî SHA-256 özeti (isteğe bağlı)")
    p.add_argument("--metin", help="dosya yerine bu metnin özetini al")
    p.add_argument("--json", action="store_true", help="JSON çıktısı ver")
    p.add_argument("--progress", action="store_true", help="ilerlemeyi stderr'e yaz")
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    p.set_defaults(islev=komut_temel)
    return p


def komut_ayristirici() -> argparse.ArgumentParser:
    ortak = argparse.ArgumentParser(add_help=False)
    ortak.add_argument("--json", action="store_true", help="JSON çıktısı ver")
    ortak.add_argument("--progress", action="store_true", help="ilerlemeyi stderr'e yaz")

    gezme = argparse.ArgumentParser(add_help=False)
    gezme.add_argument("--exclude", action="append", default=[], metavar="DESEN",
                       help="hariç tutulacak glob deseni (tekrarlanabilir)")
    gezme.add_argument("--follow-symlinks", action="store_true",
                       help="klasör içindeki sembolik bağlantıları izle")

    def algo(varsayilan):
        ek = f"varsayılan: {varsayilan}" if varsayilan else "varsayılan: dosyadan/uzunluktan"
        ust = argparse.ArgumentParser(add_help=False)
        ust.add_argument("--algo", choices=list(oz.ALGORITMALAR), default=varsayilan,
                         help=f"özet algoritması ({ek}); sha1/md5 güvenli değil")
        return ust

    p = argparse.ArgumentParser(prog="ozet.py", epilog=CIKIS_NOTU)
    p.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    alt = p.add_subparsers(dest="komut", required=True)

    def ekle(yer, ad, aciklama, ustler, islev):
        s = yer.add_parser(ad, help=aciklama, description=aciklama,
                           parents=ustler, epilog=CIKIS_NOTU)
        s.set_defaults(islev=islev)
        return s

    s = ekle(alt, "hash", "dosya ve klasörlerin özetini listeler",
             [algo("sha256"), gezme, ortak], komut_hash)
    s.add_argument("yollar", nargs="+", metavar="YOL")

    s = ekle(alt, "verify", "beklenen özetle ya da checksum dosyasıyla doğrular",
             [algo(None), ortak], komut_verify)
    s.add_argument("dosya", nargs="?", metavar="DOSYA")
    s.add_argument("beklenen", nargs="?", metavar="BEKLENEN_OZET")
    s.add_argument("--checksums", metavar="LISTE", help="SHA256SUMS benzeri dosya")
    s.add_argument("--base-dir", metavar="KLASOR",
                   help="listedeki yolların tabanı (varsayılan: listenin klasörü)")
    s.add_argument("--ignore-missing", action="store_true",
                   help="listede olup diskte olmayan dosyaları atla")

    s = alt.add_parser("manifest", help="klasör manifesti oluşturur / doğrular")
    islemler = s.add_subparsers(dest="islem", required=True)
    s = ekle(islemler, "create", "klasör için manifest oluşturur",
             [algo("sha256"), gezme, ortak], komut_manifest_create)
    s.add_argument("klasor", metavar="KLASOR")
    s.add_argument("-o", "--output", metavar="DOSYA", help="yazılacak dosya (yoksa stdout)")
    s.add_argument("--force", action="store_true", help="var olan dosyanın üzerine yaz")
    s = ekle(islemler, "verify", "klasörü manifestle karşılaştırır",
             [algo(None), gezme, ortak], komut_manifest_verify)
    s.add_argument("klasor", metavar="KLASOR")
    s.add_argument("manifest", metavar="MANIFEST")

    s = ekle(alt, "compare", "iki dosyayı ya da iki klasörü karşılaştırır",
             [algo("sha256"), gezme, ortak], komut_compare)
    s.add_argument("birinci", metavar="BIRINCI")
    s.add_argument("ikinci", metavar="IKINCI")
    return p


def main(argv=None) -> int:
    argv = sys.argv[1:] if argv is None else list(argv)
    for akis in (sys.stdout, sys.stderr):
        if hasattr(akis, "reconfigure"):
            akis.reconfigure(encoding="utf-8", errors="backslashreplace")
    komutlu = bool(argv) and argv[0] in KOMUTLAR
    p = komut_ayristirici() if komutlu else temel_ayristirici()
    a = p.parse_args(argv)
    try:
        return a.islev(a)
    except oz.OzetHatasi as hata:
        uyar(f"hata: {hata}")
        return HATA
    except (OSError, UnicodeError) as hata:
        ad = getattr(hata, "filename", None)
        uyar(f"hata: {ad + ': ' if ad else ''}{hata_metni(hata)}")
        return HATA
    except KeyboardInterrupt:
        uyar("\niptal edildi")
        return KESILDI


if __name__ == "__main__":
    sys.exit(main())
