"""CIDR hesapları, üyelik denetimi ve liste birleştirme."""
from __future__ import annotations

import ipaddress
from typing import Dict, Iterable, List, Optional, Sequence

from siniflandirma import TURLER, Adres, Ag, ag_turu, siniflandir


def ag_olustur(metin: str) -> Ag:
    """CIDR metnini ağa çevirir (host bitleri sıfırlanır). Geçersizse ValueError.

    "%eth0" gibi bölge ekleri atılır: `ipaddress` bloklar arası karşılaştırmada
    bölgeyi de hesaba kattığı için tür ve kapsama sonuçları bozulurdu.
    """
    adres, ayrac, onek = metin.strip().partition("/")
    return ipaddress.ip_network(adres.split("%", 1)[0] + ayrac + onek, strict=False)


def ag_bilgisi(ag: Ag) -> Dict[str, object]:
    """Bir ağın adres aralığı bilgisi.

    IPv4 /31 (RFC 3021) ve /32 ağlarında tüm adresler host sayılır; IPv6'da
    yayın adresi yoktur.
    """
    klasik = ag.version == 4 and ag.prefixlen <= 30
    ilk = ag.network_address + 1 if klasik else ag.network_address
    son = ag.broadcast_address - 1 if klasik else ag.broadcast_address
    return {
        "cidr": str(ag),
        "prefix": ag.prefixlen,
        "network_address": str(ag.network_address),
        "broadcast_address": str(ag.broadcast_address) if klasik else None,
        "netmask": str(ag.netmask),
        "wildcard": str(ag.hostmask),
        "num_addresses": ag.num_addresses,
        "num_hosts": ag.num_addresses - 2 if klasik else ag.num_addresses,
        "first_host": str(ilk),
        "last_host": str(son),
    }


def analiz_et(metin: str) -> Dict[str, object]:
    """Tek bir adres ya da CIDR metnini inceler. Geçersizse ValueError."""
    metin = metin.strip()
    if "/" in metin:
        ag = ag_olustur(metin)
        ip = ag.network_address
        sonuc = _adres_bilgisi(metin, ip)
        tek = ag_turu(ag)
        tur, rfc = tek if tek else ("mixed", None)
        if tur != sonuc["type"]:
            sonuc["type"], sonuc["reference"] = tur, rfc
        sonuc["type_name"] = TURLER[tur][0]
        sonuc["description"] = TURLER[tur][1]
        if tek is None:
            sonuc["is_public"] = None
        sonuc["network"] = ag_bilgisi(ag)
        verilen = ipaddress.ip_address(metin.split("/", 1)[0].split("%", 1)[0])
        sonuc["host_bits_set"] = verilen != ag.network_address
        return sonuc
    ip = ipaddress.ip_address(metin)
    sonuc = _adres_bilgisi(metin, ip)
    if sonuc["version"] == 4 and sonuc["type"] == "private":
        sonuc["lan_guess"] = str(ipaddress.ip_network(f"{ip}/24", strict=False))
    return sonuc


def _adres_bilgisi(girdi: str, ip: Adres) -> Dict[str, object]:
    sinif = siniflandir(ip)
    return {
        "input": girdi,
        "address": str(ip),
        "version": ip.version,
        "type": sinif.tur,
        "type_name": sinif.ad,
        "description": sinif.aciklama,
        "reference": sinif.dayanak,
        "is_public": sinif.genel,
        "embedded_ipv4": sinif.gomulu or None,
    }


def icinde_mi(ip: Adres, ag: Ag) -> bool:
    """Adres ağda mı? IPv4 eşlemeli IPv6 adresi IPv4 ağıyla da eşleşir."""
    if ag.version == 4 and ip.version == 6:
        if ip.ipv4_mapped is None:
            return False
        ip = ip.ipv4_mapped
    return ip.version == ag.version and ip in ag


def birlestir(aglar: Iterable[Ag]) -> List[Ag]:
    """Çakışan ve bitişik ağları en kısa listeye indirger (önce IPv4)."""
    liste = list(aglar)
    sonuc: List[Ag] = []
    for surum in (4, 6):
        sonuc.extend(ipaddress.collapse_addresses(
            a for a in liste if a.version == surum))
    return sonuc


def cakismalar(aglar: Sequence[Ag],
               karsi: Optional[Sequence[Ag]] = None) -> List[Dict[str, str]]:
    """Listede tekrar eden / kapsanan girdiler ve karşı listeyle kesişimler.

    İki CIDR bloğu ya ayrıktır ya da biri ötekini kapsar; bu yüzden sıralı
    tek geçiş ve bir "kapsayan bloklar" yığını yeterlidir.
    """
    girdiler = [(a, 0) for a in aglar] + [(a, 1) for a in (karsi or [])]
    girdiler.sort(key=lambda g: (g[0].version, int(g[0].network_address),
                                 g[0].prefixlen, g[1]))
    yigin: List["tuple[Ag, int]"] = []
    bulgular: List[Dict[str, str]] = []
    for ag, taraf in girdiler:
        while yigin and not (yigin[-1][0].version == ag.version
                             and ag.subnet_of(yigin[-1][0])):
            yigin.pop()
        ayni_taraf = None
        for ust, ust_taraf in reversed(yigin):
            if ust_taraf != taraf:
                liste_agi, karsi_agi = (ag, ust) if taraf == 0 else (ust, ag)
                bulgular.append({"kind": "cross", "network": str(liste_agi),
                                 "other": str(karsi_agi)})
            elif ayni_taraf is None:
                ayni_taraf = ust
        # Karşı listenin kendi içindeki tekrarlar raporlanmaz
        if ayni_taraf is not None and taraf == 0:
            bulgular.append({
                "kind": "duplicate" if ayni_taraf == ag else "contained",
                "network": str(ag), "other": str(ayni_taraf)})
        yigin.append((ag, taraf))
    # Girdi iki kez yazıldıysa aynı bulgu bir kez gösterilsin
    return list({tuple(b.values()): b for b in bulgular}.values())
