"""CyberVoaxy 012 - sorumlu TCP connect port tarayıcı (açık servis envanteri).

Yalnızca kendi cihazlarında ya da yazılı izinli ortamlarda kullan.

Kullanım:
  python tarayici.py                -> kendi bilgisayarını tarar
  python tarayici.py 192.168.1.1    -> kendi modemini tarar (onay ister)
  python tarayici.py --help         -> bütün seçenekler
"""
import argparse
import math
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

from hedef import Hedef, HedefHatasi, LOOPBACK, hedef_coz, kapsam_oku, yetki_kontrol
from motor import tara
from portlar import VARSAYILAN_PORTLAR, YAYGIN_PORTLAR, portlari_coz
from rapor import csv_metni, json_metni, rapor_olustur, tablo_metni

SURUM = "1.0.0"
AZAMI_DENEME = 70_000  # tek çalıştırmadaki en fazla adres x port
AZAMI_ISCI = 128
AZAMI_HIZ = 1000.0

CIKIS_TEMIZ, CIKIS_ACIK_VAR, CIKIS_HATA, CIKIS_KESILDI = 0, 1, 2, 130

ETIK_UYARI = ("UYARI: Yalnızca kendi cihazlarını ya da yazılı izin aldığın sistemleri "
              "tara. İzinsiz tarama suç sayılabilir.")


def _aralikta(tur, alt, ust):
    def cevir(metin: str):
        try:
            deger = tur(metin)
        except ValueError:
            raise argparse.ArgumentTypeError(f"sayı değil: {metin!r}") from None
        if not (math.isfinite(deger) and alt <= deger <= ust):
            raise argparse.ArgumentTypeError(f"{alt} ile {ust} arasında olmalı: {metin}")
        return deger
    return cevir


def arguman_cozucu() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="tarayici.py",
        description="TCP connect port tarayıcı: kendi açık servislerinin envanterini çıkar.",
        epilog="Çıkış kodları: 0 açık port yok, 1 açık port bulundu, "
               "2 hata / yetki reddi / eksik sonuç, 130 Ctrl+C.")
    p.add_argument("hedef", nargs="?", default="127.0.0.1",
                   help="IP, ana bilgisayar adı ya da CIDR (en fazla /24). Varsayılan: 127.0.0.1")
    secim = p.add_mutually_exclusive_group()
    secim.add_argument("-p", "--ports", metavar="LİSTE",
                       help="ör. 22,80,443 ya da 1-1024 ya da ssh,telnet")
    secim.add_argument("--top", action="store_true",
                       help=f"yaygın {len(YAYGIN_PORTLAR)} portu tara")
    p.add_argument("--timeout", type=_aralikta(float, 0.1, 30), default=3.0, metavar="SN",
                   help="bağlantı zaman aşımı (varsayılan 3; Windows kapalı portu ~2 sn'de bildirir)")
    p.add_argument("--workers", type=_aralikta(int, 1, AZAMI_ISCI), default=32, metavar="N",
                   help=f"eşzamanlı bağlantı sayısı (1-{AZAMI_ISCI}, varsayılan 32)")
    p.add_argument("--rate", type=_aralikta(float, 0.1, AZAMI_HIZ), default=200.0, metavar="N",
                   help=f"saniyede en fazla bağlantı (en çok {AZAMI_HIZ:g}, varsayılan 200)")
    p.add_argument("--izinliyim", action="store_true",
                   help="hedefi taramaya yetkin olduğunu beyan et (genel adreslerde zorunlu)")
    p.add_argument("--kapsam", metavar="DOSYA", type=Path,
                   help="izinli IP/CIDR/ad listesi; dışındaki hedef reddedilir")
    bicim = p.add_mutually_exclusive_group()
    bicim.add_argument("--json", action="store_true", help="JSON çıktısı")
    bicim.add_argument("--csv", action="store_true", help="CSV çıktısı")
    p.add_argument("--hepsi", action="store_true",
                   help="tabloda kapalı ve filtreli portları da göster")
    p.add_argument("--cikti", metavar="DOSYA", type=Path,
                   help="raporu ekran yerine dosyaya yaz (var olan dosyanın üzerine yazar)")
    p.add_argument("--version", action="version", version=f"%(prog)s {SURUM}")
    return p


def onay_al(hedef: Hedef) -> bool:
    """Özel ağ hedefi için etkileşimli onay. Etkileşim yoksa False."""
    if sys.stdin is None or not sys.stdin.isatty():
        return False
    sys.stderr.write(f"{hedef.girdi} bu bilgisayarın dışında bir hedef. Senin cihazın mı ya da "
                     "yazılı iznin var mı? (evet/hayır): ")
    sys.stderr.flush()
    return sys.stdin.readline().strip().lower() == "evet"


def calistir(args: argparse.Namespace) -> int:
    if args.ports is not None:
        portlar = portlari_coz(args.ports)
    else:
        portlar = sorted(YAYGIN_PORTLAR) if args.top else VARSAYILAN_PORTLAR
    hedef = hedef_coz(args.hedef)
    kapsam = kapsam_oku(args.kapsam) if args.kapsam else None
    deneme = len(hedef.adresler) * len(portlar)
    if deneme > AZAMI_DENEME:
        raise HedefHatasi(f"çok fazla deneme ({deneme}); en fazla {AZAMI_DENEME}. "
                          "Port listesini ya da ağı küçült.")
    if args.cikti is not None:
        # Hata varsa uzun taramadan önce söyle.
        if args.cikti.is_dir() or not args.cikti.parent.is_dir():
            raise HedefHatasi(f"çıktı dosyası yazılamaz: {args.cikti}")
        if args.kapsam and args.cikti.resolve() == args.kapsam.resolve():
            raise HedefHatasi("--cikti kapsam dosyasının üzerine yazamaz")

    if yetki_kontrol(hedef, kapsam, args.izinliyim):
        if not onay_al(hedef):
            raise HedefHatasi("onay verilmedi. Cihaz seninse ya da yazılı iznin varsa "
                              "--izinliyim ekle.")
    if hedef.sinif != LOOPBACK:
        print(f"not: {hedef.girdi} bu bilgisayarın dışında ({hedef.sinif} adres); "
              "bağlantı denemeleri hedefin kayıtlarında görünebilir.", file=sys.stderr)
    if hedef.ad is not None:
        print(f"not: {hedef.ad} -> {hedef.adresler[0]}", file=sys.stderr)

    metin_modu = not (args.json or args.csv or args.cikti)
    if metin_modu:
        print("kapılar sırayla deneniyor...\n", flush=True)

    baslangic = datetime.now(timezone.utc)
    t0 = time.monotonic()
    sonuclar = tara(hedef.adresler, portlar, args.timeout, args.workers, args.rate)
    rapor = rapor_olustur(sonuclar, {
        "tool": "cybervoaxy-port-tarayici",
        "version": SURUM,
        "target": hedef.girdi,
        "started": baslangic.isoformat(timespec="seconds"),
        "duration_s": round(time.monotonic() - t0, 2),
        "ports_per_host": len(portlar),
    })

    if args.json:
        metin = json_metni(rapor)
    elif args.csv:
        metin = csv_metni(rapor)
    else:
        metin = tablo_metni(rapor, args.hepsi)

    ozet = rapor["summary"]
    kod = CIKIS_ACIK_VAR if ozet["open"] else CIKIS_TEMIZ
    if ozet["error"]:
        print(f"uyarı: {ozet['error']} deneme ağ hatasıyla sonuçlandı (ör. ağa erişim yok); "
              "sonuç eksik olabilir.", file=sys.stderr)
        if not ozet["open"]:
            kod = CIKIS_HATA
    if ozet["filtered"] == ozet["probes"]:
        print("uyarı: hiç cevap alınamadı. Cihaz kapalı olabilir, güvenlik duvarı engelliyor "
              "olabilir ya da --timeout kısa.", file=sys.stderr)

    if args.cikti is None:
        sys.stdout.write(metin)
    else:
        try:
            args.cikti.write_text(metin, encoding="utf-8")
        except OSError as hata:
            sys.stdout.write(metin)  # sonuç kaybolmasın
            print(f"hata: rapor dosyaya yazılamadı: {hata}", file=sys.stderr)
            return CIKIS_HATA
        print(f"rapor yazıldı: {args.cikti} ({ozet['open']} açık port)", file=sys.stderr)
    return kod


def main(argv: Optional[List[str]] = None) -> int:
    for akis in (sys.stdout, sys.stderr):
        if hasattr(akis, "reconfigure"):
            akis.reconfigure(encoding="utf-8", errors="replace")
    args = arguman_cozucu().parse_args(argv)
    print(ETIK_UYARI, file=sys.stderr, flush=True)
    try:
        return calistir(args)
    except (ValueError, OSError) as hata:
        print(f"hata: {hata}", file=sys.stderr)
        return CIKIS_HATA
    except KeyboardInterrupt:
        print("\ndurduruldu (Ctrl+C)", file=sys.stderr)
        return CIKIS_KESILDI


if __name__ == "__main__":
    sys.exit(main())
