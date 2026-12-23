"""IP adresi türü sınıflaması (IANA özel amaçlı adres kayıtlarına göre).

`ipaddress` modülünün `is_private` / `is_global` sonuçları Python sürümünden
sürümüne değiştiği için tablo burada açıkça tutulur: aynı adres her sürümde
aynı türü alır. En dar (en uzun önekli) blok kazanır.
"""
from __future__ import annotations

import ipaddress
from dataclasses import dataclass
from typing import Dict, Optional, Union

Adres = Union[ipaddress.IPv4Address, ipaddress.IPv6Address]
Ag = Union[ipaddress.IPv4Network, ipaddress.IPv6Network]

# tür kodu -> (kısa ad, açıklama)
TURLER = {
    "public": ("GENEL", "internette yönlendirilebilir"),
    "private": ("ÖZEL", "ev ya da şirket içi ağ, internetten görünmez"),
    "ula": ("ÖZEL (ULA)", "IPv6 yerel ağ, internetten görünmez"),
    "loopback": ("GERİ DÖNÜŞ", "bu cihazın kendisi"),
    "link_local": ("BAĞLANTI-YEREL", "yalnızca aynı kablo/Wi-Fi"),
    "cgnat": ("OPERATÖR NAT (CGNAT)", "internet sağlayıcısının ortak adres alanı"),
    "multicast": ("ÇOK NOKTAYA YAYIN", "bir gruba gönderim"),
    "broadcast": ("YAYIN", "aynı ağdaki herkes"),
    "documentation": ("BELGELEME", "yalnızca örnek ve eğitim metinleri için"),
    "benchmarking": ("BAŞARIM TESTİ", "laboratuvar ölçümleri için"),
    "unspecified": ("BELİRTİLMEMİŞ", "henüz adres yok / tüm arayüzler"),
    "this_network": ("BU AĞ", "yalnızca kaynak adres olarak anlamlı"),
    "protocol": ("PROTOKOL AYRIMI", "IETF protokol kullanımı"),
    "discard": ("ATMA", "trafik bilerek düşürülür"),
    "reserved": ("AYRILMIŞ", "kullanıma açılmamış ya da kaldırılmış"),
    "ipv4_mapped": ("IPv4 EŞLEMELİ", "IPv6 biçiminde yazılmış IPv4"),
    "nat64": ("NAT64", "IPv4 adresine çeviri öneki"),
    "6to4": ("6to4", "IPv4 üzerinden IPv6 tüneli"),
    "teredo": ("TEREDO", "NAT arkasından IPv6 tüneli"),
    "mixed": ("KARIŞIK", "ağ birden çok türde adres içeriyor"),
}

# İç ağdan / cihazın kendisinden gelen trafik sayılan türler
IC_TURLER = frozenset({"private", "ula", "loopback", "link_local", "cgnat"})

_TABLO = (
    ("0.0.0.0/8", "this_network", "RFC 791"),
    ("0.0.0.0/32", "unspecified", "RFC 1122"),
    ("10.0.0.0/8", "private", "RFC 1918"),
    ("100.64.0.0/10", "cgnat", "RFC 6598"),
    ("127.0.0.0/8", "loopback", "RFC 1122"),
    ("169.254.0.0/16", "link_local", "RFC 3927"),
    ("172.16.0.0/12", "private", "RFC 1918"),
    ("192.0.0.0/24", "protocol", "RFC 6890"),
    ("192.0.0.9/32", "public", "RFC 7723"),
    ("192.0.0.10/32", "public", "RFC 8155"),
    ("192.0.2.0/24", "documentation", "RFC 5737"),
    ("192.88.99.0/24", "reserved", "RFC 7526"),
    ("192.168.0.0/16", "private", "RFC 1918"),
    ("198.18.0.0/15", "benchmarking", "RFC 2544"),
    ("198.51.100.0/24", "documentation", "RFC 5737"),
    ("203.0.113.0/24", "documentation", "RFC 5737"),
    ("224.0.0.0/4", "multicast", "RFC 5771"),
    ("240.0.0.0/4", "reserved", "RFC 1112"),
    ("255.255.255.255/32", "broadcast", "RFC 919"),
    # IPv6: 2000::/3 dışı, aşağıda ayrıca yazılmadıysa ayrılmıştır
    ("::/0", "reserved", "RFC 4291"),
    ("2000::/3", "public", "RFC 4291"),
    ("::/128", "unspecified", "RFC 4291"),
    ("::1/128", "loopback", "RFC 4291"),
    ("::ffff:0:0/96", "ipv4_mapped", "RFC 4291"),
    ("64:ff9b::/96", "nat64", "RFC 6052"),
    ("64:ff9b:1::/48", "protocol", "RFC 8215"),
    ("100::/64", "discard", "RFC 6666"),
    ("2001::/23", "protocol", "RFC 2928"),
    ("2001::/32", "teredo", "RFC 4380"),
    ("2001:2::/48", "benchmarking", "RFC 5180"),
    ("2001:db8::/32", "documentation", "RFC 3849"),
    ("2002::/16", "6to4", "RFC 3056"),
    ("3fff::/20", "documentation", "RFC 9637"),
    ("5f00::/16", "reserved", "RFC 9602"),
    ("fc00::/7", "ula", "RFC 4193"),
    ("fe80::/10", "link_local", "RFC 4291"),
    ("fec0::/10", "reserved", "RFC 3879"),
    ("ff00::/8", "multicast", "RFC 4291"),
)

# En dar blok önce denensin diye önek uzunluğuna göre sıralı
BLOKLAR = sorted(
    ((ipaddress.ip_network(a), tur, rfc) for a, tur, rfc in _TABLO),
    key=lambda b: -b[0].prefixlen,
)


@dataclass(frozen=True)
class Sinif:
    tur: str
    dayanak: str
    genel: bool
    gomulu: Dict[str, str]

    @property
    def ad(self) -> str:
        return TURLER[self.tur][0]

    @property
    def aciklama(self) -> str:
        return TURLER[self.tur][1]


def _blok(ip: Adres) -> "tuple[str, str]":
    for ag, tur, rfc in BLOKLAR:
        if ag.version == ip.version and ip in ag:
            return tur, rfc
    return "public", "IANA"


def gomulu_ipv4(ip: Adres) -> Dict[str, ipaddress.IPv4Address]:
    """IPv6 adresinin içine gömülü IPv4 adres(ler)i."""
    if ip.version != 6:
        return {}
    tur, _ = _blok(ip)
    n = int(ip)
    dort = ipaddress.IPv4Address
    if tur in ("ipv4_mapped", "nat64"):
        return {"ipv4": dort(n & 0xFFFFFFFF)}
    if tur == "6to4":
        return {"ipv4": dort((n >> 80) & 0xFFFFFFFF)}
    if tur == "teredo":
        # İstemci adresi bit olarak tersine çevrilip saklanır (RFC 4380)
        return {"teredo_server": dort((n >> 64) & 0xFFFFFFFF),
                "teredo_client": dort((n & 0xFFFFFFFF) ^ 0xFFFFFFFF)}
    return {}


def siniflandir(ip: Adres, belgeleme_genel: bool = False) -> Sinif:
    """Adresin türünü bulur.

    Gömülü IPv4 taşıyan adreslerde `genel`, gömülü adrese göre belirlenir
    (ör. ::ffff:10.0.0.1 internete açık sayılmaz). `belgeleme_genel`, örnek
    loglarla alıştırma yapmak için belgeleme adreslerini genel sayar.
    """
    tur, rfc = _blok(ip)
    gomulu = gomulu_ipv4(ip)
    if gomulu:
        asil = gomulu.get("ipv4") or gomulu["teredo_client"]
        genel = siniflandir(asil, belgeleme_genel).genel
    else:
        genel = tur == "public" or (belgeleme_genel and tur == "documentation")
    return Sinif(tur, rfc, genel, {k: str(v) for k, v in gomulu.items()})


def ag_turu(ag: Ag) -> Optional["tuple[str, str]"]:
    """Ağın tamamı tek türdeyse (tür, dayanak), değilse None."""
    kapsayan = ("public", "IANA")
    ic_turler = set()
    # BLOKLAR dardan genişe sıralı: ilk kapsayan blok en dar olanıdır
    bulundu = False
    for blok, tur, rfc in BLOKLAR:
        if blok.version != ag.version:
            continue
        if not bulundu and ag.subnet_of(blok):
            kapsayan, bulundu = (tur, rfc), True
        elif blok != ag and blok.subnet_of(ag):
            ic_turler.add(tur)
    return kapsayan if ic_turler <= {kapsayan[0]} else None
