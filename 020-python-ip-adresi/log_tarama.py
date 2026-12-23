"""Log metninden IPv4 / IPv6 adresi çıkarma ve sayma.

Regex yalnızca aday bulur; her aday `ipaddress` ile doğrulanır. Dosyalar satır
satır okunur, gzip ve UTF-16 (BOM'lu) girdiler kendiliğinden tanınır.
"""
from __future__ import annotations

import codecs
import gzip
import io
import ipaddress
import re
from collections import Counter
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import BinaryIO, Iterable, Iterator, List, Sequence

from ag_islemleri import icinde_mi
from siniflandirma import Adres, Ag, siniflandir

# IPv6 adayı: harf, rakam, ':' ve '.' dizisi (isteğe bağlı %bölge)
_PARCA = re.compile(r"[0-9A-Za-z_.:]+(?:%[0-9A-Za-z_.\-]+)?")
# IPv4 adayı: öncesinde harf/nokta, sonrasında ".x" ya da harf olmamalı
_IPV4 = re.compile(r"(?<![\w.])\d{1,3}(?:\.\d{1,3}){3}(?!\.?\w)")
_ONALTILIK = re.compile(r"[0-9A-Fa-f]{0,4}\Z")
# Hemen öncesinde bunlar varsa dört parçalı sayı adres değil sürüm numarasıdır
_SURUM_ONEKI = re.compile(
    r"(?:\b(?:chrome|chromium|crios|edg|edga|edgios|edge|opr|firefox|fxios|"
    r"safari|version|applewebkit|samsungbrowser|yabrowser|vivaldi|ucbrowser)/"
    r"|\b(?:version|ver|sürüm)\s*[:=]?\s*)\Z",
    re.IGNORECASE,
)


def _ipv6_coz(parca: str) -> "ipaddress.IPv6Address | None":
    """Bir parçayı IPv6 adresine çevirmeyi dener ("addr:2001:db8::1" dahil)."""
    govde = parca.split("%", 1)[0].rstrip(".")
    adaylar = [govde]
    bas, _, kalan = govde.partition(":")
    if not _ONALTILIK.match(bas):
        adaylar.append(kalan)  # baştaki etiket atılır
    for aday in adaylar:
        if aday.endswith(":") and not aday.endswith("::"):
            aday = aday[:-1]
        # Rakamsız adaylar ("::", "Bee::add") kod metnidir, adres sayılmaz
        if aday.count(":") < 2 or not any(c.isdigit() for c in aday):
            continue
        try:
            return ipaddress.IPv6Address(aday)
        except ValueError:
            continue
    return None


def adresleri_bul(satir: str) -> "tuple[List[Adres], int]":
    """Satırdaki geçerli adresler ve elenen aday sayısı."""
    bulunan: "List[tuple[int, Adres]]" = []
    elenen = 0
    if satir.count(":") >= 2:
        kalan = list(satir)
        for e in _PARCA.finditer(satir):
            if e.group().count(":") < 2:
                continue
            ip = _ipv6_coz(e.group())
            if ip is None:
                continue
            # ::ffff:1.2.3.4 ile 1.2.3.4 aynı istemcidir
            bulunan.append((e.start(), ip.ipv4_mapped or ip))
            kalan[e.start():e.end()] = " " * len(e.group())
        satir = "".join(kalan)  # IPv4 taraması bunları ikinci kez saymasın
    for e in _IPV4.finditer(satir):
        if _SURUM_ONEKI.search(satir[max(0, e.start() - 24):e.start()]):
            elenen += 1
            continue
        try:
            bulunan.append((e.start(), ipaddress.IPv4Address(e.group())))
        except ValueError:  # 999.1.1.1, baştaki sıfır vb.
            elenen += 1
    bulunan.sort(key=lambda b: b[0])
    return [ip for _, ip in bulunan], elenen


@contextmanager
def metin_akisi(ham: BinaryIO) -> Iterator[Iterable[str]]:
    """İkili akışı satır satır metne çevirir (gzip ve BOM tanıma)."""
    tampon = ham if hasattr(ham, "peek") else io.BufferedReader(ham)
    if tampon.peek(2)[:2] == b"\x1f\x8b":
        tampon = io.BufferedReader(gzip.GzipFile(fileobj=tampon))
    bas = tampon.peek(2)[:2]
    utf16 = bas in (codecs.BOM_UTF16_LE, codecs.BOM_UTF16_BE)
    metin = io.TextIOWrapper(tampon, encoding="utf-16" if utf16 else "utf-8-sig",
                             errors="replace")
    try:
        yield metin
    finally:
        metin.detach()  # dıştaki akışı çağıran kapatır


@dataclass
class Tarama:
    satir: int = 0
    elenen: int = 0
    sayim: "Counter[Adres]" = field(default_factory=Counter)

    def tara(self, satirlar: Iterable[str]) -> None:
        for satir in satirlar:
            self.satir += 1
            adresler, elenen = adresleri_bul(satir)
            self.elenen += elenen
            self.sayim.update(adresler)


def ozet(tarama: Tarama, yalniz_genel: bool = False, min_sayi: int = 1,
         haric: Sequence[Ag] = (), belgeleme_genel: bool = False) -> dict:
    """Sayımı süzüp özetler.

    `yalniz_genel` ve `haric` toplamları da etkiler; `min_sayi` yalnızca
    adres listesini kısaltır. Liste sayıya göre azalan, eşitlikte adrese göre.
    """
    adresler = []
    turler: "Counter[str]" = Counter()
    genel = {"total": 0, "unique": 0}
    diger = {"total": 0, "unique": 0}
    suzulen = 0
    sirali = sorted(tarama.sayim.items(),
                    key=lambda k: (-k[1], k[0].version, int(k[0]), str(k[0])))
    for ip, sayi in sirali:
        sinif = siniflandir(ip, belgeleme_genel)
        if (yalniz_genel and not sinif.genel) or any(icinde_mi(ip, a) for a in haric):
            suzulen += sayi
            continue
        turler[sinif.tur] += sayi
        kova = genel if sinif.genel else diger
        kova["total"] += sayi
        kova["unique"] += 1
        if sayi >= min_sayi:
            adresler.append({"address": str(ip), "version": ip.version,
                             "type": sinif.tur, "is_public": sinif.genel,
                             "count": sayi})
    return {
        "summary": {
            "lines": tarama.satir,
            "total": genel["total"] + diger["total"],
            "unique": genel["unique"] + diger["unique"],
            "rejected_candidates": tarama.elenen,
            "filtered_out": suzulen,
            "public": genel,
            "non_public": diger,
            "types": dict(turler.most_common()),
        },
        "addresses": adresler,
    }
