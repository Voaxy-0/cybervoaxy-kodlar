"""IP adresi analiz aracı (CyberVoaxy).

Yalnızca verilen adresi Python'ın standart `ipaddress` modülüyle inceler:
sürüm, tür (özel/genel/...) ve ağ bilgisi. İnternete bağlanmaz, kimseyi
izlemez, konum sorgulamaz. Yalnızca kendi cihazlarında ya da yazılı izinli
ortamlarda kullan.
"""
import ipaddress
import sys

# Ev ve şirket ağlarında kullanılan özel adres blokları (RFC 1918, RFC 4193)
YEREL_AGLAR = [ipaddress.ip_network(a) for a in
               ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16", "fc00::/7")]


def yerel_mi(ip):
    return any(ip.version == ag.version and ip in ag for ag in YEREL_AGLAR)


def tur(ip):
    if ip.is_loopback:
        return "GERİ DÖNÜŞ (bu cihazın kendisi)"
    if ip.is_link_local:
        return "BAĞLANTI-YEREL (yalnızca aynı kablo/Wi-Fi)"
    if ip.is_multicast:
        return "ÇOK NOKTAYA YAYIN"
    if ip.is_reserved or ip.is_unspecified:
        return "AYRILMIŞ (kullanılmaz)"
    if yerel_mi(ip):
        return "ÖZEL (ev ya da şirket içi ağ, internetten görünmez)"
    if ip.is_global:
        return "GENEL (internette herkese görünür)"
    return "ÖZEL KULLANIM (test, belgeleme ya da operatör ağı)"


def analiz(metin):
    metin = metin.strip()
    if "/" in metin:
        ag = ipaddress.ip_network(metin, strict=False)
        ip = ag.network_address
        satirlar = [f"ağ      : {ag}", f"adres sayısı: {ag.num_addresses}"]
    else:
        ip = ipaddress.ip_address(metin)
        satirlar = []
    satirlar = [f"adres   : {ip}", f"sürüm   : IPv{ip.version}", f"tür     : {tur(ip)}"] + satirlar
    if "/" not in metin and ip.version == 4 and yerel_mi(ip):
        satirlar.append(f"ağ (/24): {ipaddress.ip_network(f'{ip}/24', strict=False)}")
    return satirlar


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    adresler = sys.argv[1:] or [input("IP adresi: ")]
    for a in adresler:
        try:
            print("\n".join(analiz(a)))
        except ValueError:
            print(f"geçersiz adres: {a}")
        print()


if __name__ == "__main__":
    main()
