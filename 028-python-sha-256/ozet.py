"""Dosya özeti (SHA-256) hesaplama ve karşılaştırma aracı (CyberVoaxy).

Bir dosyanın ya da metnin SHA-256 özetini hesaplar; istersen sitedeki resmî
özetle karşılaştırır. İnternete bağlanmaz, dosyayı değiştirmez. Yalnızca kendi
cihazlarında ya da yazılı izinli ortamlarda kullan.
"""
import argparse
import hashlib
import sys

PARCA = 1024 * 1024  # dosya 1 MB'lık parçalarla okunur, büyük dosyada bellek dolmaz


def dosya_ozeti(yol):
    h = hashlib.sha256()
    with open(yol, "rb") as f:
        while parca := f.read(PARCA):
            h.update(parca)
    return h.hexdigest()


def metin_ozeti(metin):
    return hashlib.sha256(metin.encode("utf-8")).hexdigest()


def gecerli_ozet(metin):
    """Boşlukları atar, küçük harfe çevirir; 64 onaltılık karakter değilse hata verir."""
    ozet = "".join(metin.split()).lower()
    if len(ozet) != 64 or any(c not in "0123456789abcdef" for c in ozet):
        raise argparse.ArgumentTypeError(
            "SHA-256 özeti 64 karakter olmalı (0-9 ve a-f)")
    return ozet


def main():
    for akis in (sys.stdout, sys.stderr):
        if hasattr(akis, "reconfigure"):
            akis.reconfigure(encoding="utf-8")
    p = argparse.ArgumentParser(description="SHA-256 özeti hesaplar ve karşılaştırır.")
    p.add_argument("dosya", nargs="?", help="özeti alınacak dosya")
    p.add_argument("resmi", nargs="?", type=gecerli_ozet,
                   help="sitede yazan resmî özet (isteğe bağlı)")
    p.add_argument("--metin", help="dosya yerine bu metnin özetini al")
    a = p.parse_args()
    if (a.dosya is None) == (a.metin is None):
        p.error("bir dosya ya da --metin ver (ikisinden yalnızca biri)")

    if a.metin is not None:
        print(f"özet : {metin_ozeti(a.metin)}")
        return 0
    try:
        ozet = dosya_ozeti(a.dosya)
    except OSError as hata:
        print(f"dosya okunamadı: {a.dosya} ({hata.strerror})", file=sys.stderr)
        return 2
    print(f"dosya: {a.dosya}")
    print(f"özet : {ozet}")
    if a.resmi is None:
        return 0
    if ozet == a.resmi:
        print("sonuç: AYNI (dosya değişmemiş)")
        return 0
    print("sonuç: FARKLI (dosya bozulmuş ya da değiştirilmiş, açma)")
    return 1


if __name__ == "__main__":
    sys.exit(main())
