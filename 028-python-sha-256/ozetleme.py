"""Özet (hash) hesaplama, checksum dosyası okuma/yazma ve klasör gezme işlevleri.

Bu modül ekrana yazmaz ve programı sonlandırmaz; komut satırı katmanı ozet.py'dir.
"""
from __future__ import annotations

import fnmatch
import hashlib
import hmac
import os
import re
import stat
from pathlib import Path, PurePosixPath
from typing import Callable, Iterable, NamedTuple, Optional

PARCA = 1024 * 1024  # dosya 1 MB'lık parçalarla okunur, büyük dosyada bellek dolmaz

# algoritma adı -> onaltılık özet uzunluğu
ALGORITMALAR = {"sha256": 64, "sha512": 128, "sha1": 40, "md5": 32,
                "blake2b": 128, "sha3_256": 64}
ZAYIF = {"sha1", "md5"}
# algoritma belirtilmediyse uzunluktan seçilen varsayılan
UZUNLUKTAN = {32: "md5", 40: "sha1", 64: "sha256", 128: "sha512"}
# BSD ("SHA256 (dosya) = hex") biçimindeki etiketler
ETIKETLER = {"sha256": "SHA256", "sha512": "SHA512", "sha1": "SHA1", "md5": "MD5",
             "blake2b": "BLAKE2b", "sha3_256": "SHA3-256"}
ETIKETTEN = {etiket: ad for ad, etiket in ETIKETLER.items()}
# GNU biçiminde uzunluktan ayırt edilemeyenler manifestte etiketli yazılır
ETIKETLI_YAZILAN = {"sha3_256", "blake2b"}

ONALTILIK = frozenset("0123456789abcdef")
GNU_SATIR = re.compile(r"^([0-9a-fA-F]+) [ *](.+)$")
BSD_SATIR = re.compile(r"^([A-Za-z0-9-]+) \((.+)\) = ([0-9a-fA-F]+)$")

Ilerleme = Callable[[int, int], None]


class OzetHatasi(ValueError):
    """Kullanıcıya aynen gösterilebilecek girdi hatası."""


class Kayit(NamedTuple):
    algoritma: str
    ozet: str
    yol: str


class Gezinti(NamedTuple):
    dosyalar: dict  # göreli yol ("/" ayraçlı) -> Path
    baglantilar: list  # izlenmeyen sembolik bağlantılar / junction'lar
    ozel: list  # normal dosya olmayanlar (FIFO, soket, aygıt)
    hatalar: list  # (göreli yol, ileti)


def _yeni(algoritma: str):
    if algoritma not in ALGORITMALAR:
        raise OzetHatasi(f"bilinmeyen algoritma: {algoritma}")
    try:
        return hashlib.new(algoritma)
    except ValueError as hata:  # ör. FIPS kipinde md5 kapalı olabilir
        raise OzetHatasi(f"{algoritma} bu sistemde kullanılamıyor: {hata}") from hata


def dosya_ozeti(yol, algoritma: str = "sha256", ilerleme: Optional[Ilerleme] = None,
                parca: int = PARCA) -> str:
    """Dosyayı sabit boyutlu tamponla okuyup özetini döndürür."""
    h = _yeni(algoritma)
    tampon = bytearray(parca)
    gorunum = memoryview(tampon)
    okunan = 0
    with open(yol, "rb", buffering=0) as f:
        toplam = os.fstat(f.fileno()).st_size
        while adet := f.readinto(tampon):
            h.update(gorunum[:adet])
            okunan += adet
            if ilerleme:
                ilerleme(okunan, toplam)
    return h.hexdigest()


def metin_ozeti(metin: str, algoritma: str = "sha256") -> str:
    h = _yeni(algoritma)
    h.update(metin.encode("utf-8"))
    return h.hexdigest()


def ozet_coz(metin: str, algoritma: Optional[str] = None) -> tuple:
    """Yapıştırılan özeti düzeltir; (algoritma, küçük harfli özet) döndürür.

    Boşlukları atar, "sha256:" gibi bir ön eki tanır. Özet onaltılık değilse ya da
    uzunluğu algoritmaya uymuyorsa OzetHatasi verir.
    """
    temiz = "".join(metin.split()).lower()
    if ":" in temiz:
        onek, temiz = temiz.split(":", 1)
        onek = {"sha3-256": "sha3_256"}.get(onek, onek.replace("sha-", "sha"))
        if onek not in ALGORITMALAR:
            raise OzetHatasi(f"bilinmeyen özet ön eki: {onek}")
        if algoritma and algoritma != onek:
            raise OzetHatasi(f"özet {onek} olarak etiketlenmiş, sen {algoritma} istedin")
        algoritma = onek
    if not temiz or not set(temiz) <= ONALTILIK:
        raise OzetHatasi("özet yalnızca 0-9 ve a-f karakterlerinden oluşmalı")
    if algoritma is None:
        algoritma = UZUNLUKTAN.get(len(temiz))
        if algoritma is None:
            raise OzetHatasi(
                f"{len(temiz)} karakterlik özet tanınmadı (md5 32, sha1 40, "
                "sha256 64, sha512 128); eksik ya da fazla kopyalamış olabilirsin")
    elif len(temiz) != ALGORITMALAR[algoritma]:
        olasi = [ad for ad, n in ALGORITMALAR.items() if n == len(temiz)]
        ipucu = f"; bu uzunluk {' / '.join(olasi)} özetine uyuyor" if olasi else ""
        raise OzetHatasi(f"{algoritma} özeti {ALGORITMALAR[algoritma]} karakter olmalı, "
                         f"verilen {len(temiz)} karakter{ipucu}")
    return algoritma, temiz


def ozetler_esit(a: str, b: str) -> bool:
    return hmac.compare_digest(a.encode("ascii"), b.encode("ascii"))


def _kacir(ad: str) -> str:
    return ad.replace("\\", "\\\\").replace("\n", "\\n").replace("\r", "\\r")


def _kacisi_coz(ad: str) -> str:
    return re.sub(r"\\([\\nr])",
                  lambda m: {"\\": "\\", "n": "\n", "r": "\r"}[m.group(1)], ad)


def satir_yaz(algoritma: str, ozet: str, yol: str, etiketli: bool = False) -> str:
    """sha256sum uyumlu satır (satır sonu olmadan). Özel karakterli adlar kaçırılır."""
    ad = _kacir(yol)
    onek = "\\" if ad != yol else ""
    if etiketli:
        return f"{onek}{ETIKETLER[algoritma]} ({ad}) = {ozet}"
    return f"{onek}{ozet}  {ad}"


def satir_coz(satir: str, algoritma: Optional[str] = None) -> Kayit:
    """GNU ("<hex>  yol", "<hex> *yol") ya da BSD satırını çözer."""
    kacisli = satir.startswith("\\")
    if kacisli:
        satir = satir[1:]
    if m := BSD_SATIR.match(satir):
        etiket, yol, ozet = m.groups()
        if etiket not in ETIKETTEN:
            raise OzetHatasi(f"desteklenmeyen etiket: {etiket}")
        if algoritma and algoritma != ETIKETTEN[etiket]:
            raise OzetHatasi(f"satır {etiket}, istenen {algoritma}")
        algoritma = ETIKETTEN[etiket]
    elif m := GNU_SATIR.match(satir):
        ozet, yol = m.groups()
    else:
        raise OzetHatasi("tanınmayan satır biçimi")
    algoritma, ozet = ozet_coz(ozet, algoritma)
    return Kayit(algoritma, ozet, _kacisi_coz(yol) if kacisli else yol)


def checksum_coz(metin: str, algoritma: Optional[str] = None) -> tuple:
    """Checksum dosyasının içeriğini (kayıtlar, [(satır no, ileti)]) olarak döndürür."""
    kayitlar, bozuk = [], []
    for no, satir in enumerate(metin.lstrip("\ufeff").split("\n"), 1):
        satir = satir.rstrip("\r")
        if not satir.strip() or satir.startswith("#"):
            continue
        try:
            kayitlar.append(satir_coz(satir, algoritma))
        except OzetHatasi as hata:
            bozuk.append((no, str(hata)))
    return kayitlar, bozuk


def checksum_oku(yol, algoritma: Optional[str] = None) -> tuple:
    with open(yol, "r", encoding="utf-8", errors="surrogateescape", newline="") as f:
        return checksum_coz(f.read(), algoritma)


def guvenli_yol(ad: str, windows: bool = os.name == "nt") -> Optional[str]:
    """Checksum dosyasındaki yolu göreli "/" yoluna çevirir.

    Mutlak yollar, sürücü harfleri ve ".." içeren yollar için None döner; böylece
    başkasından gelen bir liste, klasörün dışındaki dosyaları okutamaz.
    """
    if windows:
        ad = ad.replace("\\", "/")
        if ":" in ad:
            return None
    yol = PurePosixPath(ad)
    if not yol.parts or yol.is_absolute() or ".." in yol.parts or "\0" in ad:
        return None
    return str(yol)


def baglanti_mi(yol) -> bool:
    """Sembolik bağlantı ya da Windows junction'ı mı?"""
    try:
        bilgi = os.lstat(yol)
    except OSError:
        return False
    if stat.S_ISLNK(bilgi.st_mode):
        return True
    junction = getattr(stat, "IO_REPARSE_TAG_MOUNT_POINT", None)
    return junction is not None and getattr(bilgi, "st_reparse_tag", None) == junction


def yolda_baglanti_var(kok: Path, goreli: str) -> bool:
    """Kök altındaki yolun herhangi bir parçası bağlantı mı?"""
    yol = Path(kok)
    for parca in PurePosixPath(goreli).parts:
        yol = yol / parca
        if baglanti_mi(yol):
            return True
    return False


def haric_mi(goreli: str, desenler: Iterable) -> bool:
    """Desen, göreli yolun tamamına ya da herhangi bir klasör/dosya adına uyarsa True."""
    parcalar = goreli.split("/")
    for desen in desenler:
        desen = desen.replace("\\", "/").rstrip("/")
        if fnmatch.fnmatch(goreli, desen):
            return True
        if "/" not in desen and any(fnmatch.fnmatch(p, desen) for p in parcalar):
            return True
        if any(fnmatch.fnmatch("/".join(parcalar[:i]), desen)
               for i in range(1, len(parcalar))):
            return True
    return False


def klasor_gez(kok, haric: Iterable = (), baglanti_izle: bool = False) -> Gezinti:
    """Klasörü özyinelemeli gezer. Sıralama belirlenimlidir (göreli yola göre)."""
    haric = tuple(haric)
    dosyalar, baglantilar, ozel, hatalar = {}, [], [], []
    # yığın: (klasör, göreli ön ek, üst klasörlerin gerçek yolları - döngü koruması)
    yigin = [(Path(kok), "", frozenset([os.path.realpath(kok)]))]
    while yigin:
        klasor, onek, atalar = yigin.pop()
        try:
            with os.scandir(klasor) as it:
                girdiler = sorted(it, key=lambda g: g.name)
        except OSError as hata:
            hatalar.append((onek.rstrip("/") or ".", hata.strerror or str(hata)))
            continue
        for girdi in girdiler:
            goreli = onek + girdi.name
            if haric_mi(goreli, haric):
                continue
            yol = klasor / girdi.name
            if baglanti_mi(yol) and not baglanti_izle:
                baglantilar.append(goreli)
                continue
            try:
                mod = os.stat(yol).st_mode
            except OSError as hata:
                hatalar.append((goreli, hata.strerror or str(hata)))
                continue
            if stat.S_ISDIR(mod):
                gercek = os.path.realpath(yol)
                if gercek in atalar:
                    hatalar.append((goreli, "bağlantı döngüsü, atlandı"))
                else:
                    yigin.append((yol, goreli + "/", atalar | {gercek}))
            elif stat.S_ISREG(mod):
                dosyalar[goreli] = yol
            else:
                ozel.append(goreli)
    return Gezinti(dict(sorted(dosyalar.items())), sorted(baglantilar),
                   sorted(ozel), sorted(hatalar))


def fark_bul(a: dict, b: dict) -> dict:
    """İki {yol: özet} sözlüğünü karşılaştırır."""
    ortak = a.keys() & b.keys()
    return {
        "same": sorted(y for y in ortak if ozetler_esit(a[y], b[y])),
        "changed": sorted(y for y in ortak if not ozetler_esit(a[y], b[y])),
        "only_first": sorted(a.keys() - b.keys()),
        "only_second": sorted(b.keys() - a.keys()),
    }
