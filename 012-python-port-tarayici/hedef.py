"""Hedef çözümleme, adres sınıflandırma ve yetki (kapsam) kontrolü."""
import ipaddress
import socket
from dataclasses import dataclass
from pathlib import Path
from typing import List, Optional, Set, Union

Adres = Union[ipaddress.IPv4Address, ipaddress.IPv6Address]
Ag = Union[ipaddress.IPv4Network, ipaddress.IPv6Network]

AZAMI_HOST = 256  # en fazla /24 (IPv4) ya da /120 (IPv6)

LOOPBACK, OZEL, GENEL = "loopback", "ozel", "genel"

_LOOPBACK_AGLARI = [ipaddress.ip_network(a) for a in ("127.0.0.0/8", "::1/128")]
# Sürüme göre değişen ipaddress.is_private yerine açık liste.
_OZEL_AGLAR = [ipaddress.ip_network(a) for a in (
    "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16",  # RFC1918
    "169.254.0.0/16", "fe80::/10",                    # bağlantı-yerel
    "fc00::/7",                                       # IPv6 benzersiz yerel
)]


class HedefHatasi(ValueError):
    """Geçersiz ya da izin verilmeyen hedef."""


@dataclass
class Hedef:
    girdi: str            # kullanıcının yazdığı
    adresler: List[str]   # taranacak IP adresleri
    ag: Ag                # yetki kontrolünde kullanılan ağ
    sinif: str            # loopback / ozel / genel
    ad: Optional[str] = None  # ana bilgisayar adı verildiyse


def _duzle(ag: Ag) -> Ag:
    """::ffff:a.b.c.d biçimindeki adresleri IPv4 olarak değerlendirir."""
    if ag.version == 6 and ag.prefixlen >= 96:
        ipv4 = ag.network_address.ipv4_mapped
        if ipv4 is not None:
            return ipaddress.ip_network(f"{ipv4}/{ag.prefixlen - 96}", strict=False)
    return ag


def _icinde(ag: Ag, listedekiler: List[Ag]) -> bool:
    return any(ag.version == o.version and ag.subnet_of(o) for o in listedekiler)


def siniflandir(ag: Ag) -> str:
    """Ağın tamamı loopback/özel değilse 'genel' sayılır."""
    ag = _duzle(ag)
    if _icinde(ag, _LOOPBACK_AGLARI):
        return LOOPBACK
    if _icinde(ag, _OZEL_AGLAR):
        return OZEL
    return GENEL


def _taranamaz_mi(ip: Adres) -> bool:
    return ip.is_unspecified or ip.is_multicast or str(ip) == "255.255.255.255"


def _ad_coz(ad: str) -> str:
    if all(c.isdigit() or c == "." for c in ad):
        raise HedefHatasi(f"geçerli bir IP adresi değil: {ad!r} (örnek: 192.168.1.1)")
    try:
        bilgiler = socket.getaddrinfo(ad, None, type=socket.SOCK_STREAM)
    except (OSError, UnicodeError):
        raise HedefHatasi(f"hedef çözümlenemedi: {ad!r}") from None
    # IPv4 varsa onu seç.
    bilgiler.sort(key=lambda b: b[0] != socket.AF_INET)
    return bilgiler[0][4][0]


def hedef_coz(girdi: str) -> Hedef:
    """Tek IP, ana bilgisayar adı ya da küçük CIDR ağını çözer."""
    girdi = girdi.strip()
    if not girdi:
        raise HedefHatasi("hedef boş olamaz")
    if "/" in girdi:
        try:
            ag = ipaddress.ip_network(girdi, strict=False)
        except ValueError:
            raise HedefHatasi(f"geçersiz CIDR: {girdi!r}") from None
        if ag.num_addresses > AZAMI_HOST:
            raise HedefHatasi(
                f"ağ çok büyük: {ag} ({ag.num_addresses} adres). En fazla "
                f"{AZAMI_HOST} adres taranır (IPv4 /24, IPv6 /120).")
        ipler = list(ag.hosts()) or [ag.network_address]
        if any(_taranamaz_mi(ip) for ip in ipler):
            raise HedefHatasi(f"bu ağ taranamaz (çok noktaya yayın / belirsiz): {ag}")
        return Hedef(girdi, [str(ip) for ip in ipler], ag, siniflandir(ag))

    ad = None
    try:
        ip = ipaddress.ip_address(girdi)
    except ValueError:
        ad = girdi.lower().rstrip(".")
        ip = ipaddress.ip_address(_ad_coz(girdi))
    if _taranamaz_mi(ip):
        raise HedefHatasi(f"bu adres taranamaz (çok noktaya yayın / belirsiz): {ip}")
    tur = ipaddress.IPv4Network if ip.version == 4 else ipaddress.IPv6Network
    ag = tur((int(ip), ip.max_prefixlen))
    return Hedef(girdi, [str(ip)], ag, siniflandir(ag), ad)


@dataclass
class Kapsam:
    aglar: List[Ag]
    adlar: Set[str]

    def iceriyor(self, hedef: Hedef) -> bool:
        if hedef.ad is not None and hedef.ad in self.adlar:
            return True
        ag = _duzle(hedef.ag)
        ayni_surum = [a for a in self.aglar if a.version == ag.version]
        return _icinde(ag, list(ipaddress.collapse_addresses(ayni_surum)))


def kapsam_oku(yol: Path) -> Kapsam:
    """Satır başına bir IP, CIDR ya da ana bilgisayar adı; '#' sonrası yorum."""
    try:
        metin = Path(yol).read_text(encoding="utf-8-sig")
    except (OSError, UnicodeError) as hata:
        raise HedefHatasi(f"kapsam dosyası okunamadı: {yol} ({hata})") from None
    aglar: List[Ag] = []
    adlar: Set[str] = set()
    for no, satir in enumerate(metin.splitlines(), 1):
        deger = satir.split("#", 1)[0].strip()
        if not deger:
            continue
        try:
            aglar.append(_duzle(ipaddress.ip_network(deger, strict=False)))
            continue
        except ValueError:
            pass
        ad = deger.lower().rstrip(".")
        gecerli = all(c.isalnum() or c in "-._" for c in ad)
        if not gecerli or all(c.isdigit() or c == "." for c in ad):
            raise HedefHatasi(f"kapsam dosyası satır {no} geçersiz: {deger!r}")
        adlar.add(ad)
    return Kapsam(aglar, adlar)


def yetki_kontrol(hedef: Hedef, kapsam: Optional[Kapsam], izinliyim: bool) -> bool:
    """Taramaya izin yoksa HedefHatasi yükseltir.

    Dönüş: True ise (özel ağ, bayraksız) kullanıcıdan ayrıca onay istenmeli.
    """
    if kapsam is not None and not kapsam.iceriyor(hedef):
        raise HedefHatasi(f"hedef kapsam dosyasının dışında: {hedef.girdi}")
    if izinliyim or hedef.sinif == LOOPBACK:
        return False
    if hedef.sinif == GENEL:
        raise HedefHatasi(
            f"genel (internet) adresi: {hedef.girdi}. Yalnızca sahibi olduğun ya da "
            "yazılı izin aldığın sistemleri --izinliyim ile tarayabilirsin.")
    return True
