#!/usr/bin/env python3
"""IP / CIDR analiz aracı (CyberVoaxy) - savunma ve log incelemesi için.

Yalnızca verilen metni Python'ın standart `ipaddress` modülüyle inceler.
İnternete bağlanmaz, kimseyi izlemez, konum sorgulamaz. Yalnızca kendi
cihazlarında ya da yazılı izinli ortamlarda kullan.
"""
from __future__ import annotations

import argparse
import csv
import io
import ipaddress
import json
import os
import sys
import zlib
from typing import List, Optional, Sequence

from ag_islemleri import ag_olustur, analiz_et, birlestir, cakismalar, icinde_mi
from log_tarama import Tarama, metin_akisi, ozet
from siniflandirma import TURLER, Ag

SURUM = "2.0.0"
KOMUTLAR = ("analiz", "icinde", "log", "ozetle", "birlestir")


class KullanimHatasi(Exception):
    """Çıkış kodu 2 ile bitmesi gereken kullanım ya da okuma hatası."""


def hata(mesaj: str) -> None:
    print(mesaj, file=sys.stderr)


def json_yaz(veri: object) -> None:
    print(json.dumps(veri, ensure_ascii=False, indent=2))


def csv_yaz(basliklar: Sequence[str], satirlar: Sequence[dict]) -> None:
    tampon = io.StringIO()
    yazici = csv.DictWriter(tampon, basliklar, extrasaction="ignore",
                            lineterminator="\n")
    yazici.writeheader()
    for satir in satirlar:
        # Elektronik tabloda formül olarak çalışmasın (CSV enjeksiyonu)
        yazici.writerow({
            k: "'" + v if isinstance(v, str) and v.startswith(("=", "+", "-", "@")) else v
            for k, v in satir.items()})
    sys.stdout.write(tampon.getvalue())


def dosya_satirlari(yol: str) -> List[str]:
    try:
        if yol == "-":
            with metin_akisi(sys.stdin.buffer) as akis:
                return list(akis)
        with open(yol, "rb") as ham, metin_akisi(ham) as akis:
            return list(akis)
    except (OSError, EOFError, zlib.error) as e:
        raise KullanimHatasi(f"okunamadı: {yol}: {getattr(e, 'strerror', None) or e}") from e


def ag_coz(metin: str) -> Ag:
    try:
        return ag_olustur(metin)
    except ValueError as e:
        raise KullanimHatasi(f"geçersiz ağ: {metin}") from e


# --- analiz ---------------------------------------------------------------

def analiz_metni(s: dict) -> str:
    satirlar = [("adres", s["address"]), ("sürüm", f"IPv{s['version']}"),
                ("tür", f"{s['type_name']} ({s['description']})")]
    if s["reference"]:
        satirlar.append(("dayanak", s["reference"]))
    genel = {True: "evet", False: "hayır", None: "kısmen"}[s["is_public"]]
    satirlar.append(("genel mi", genel))
    adlar = {"ipv4": "gömülü IPv4", "teredo_server": "Teredo sunucusu",
             "teredo_client": "Teredo istemcisi"}
    for anahtar, deger in (s["embedded_ipv4"] or {}).items():
        satirlar.append((adlar[anahtar], deger))
    if "lan_guess" in s:
        satirlar.append(("ağ (/24)", s["lan_guess"]))
    if "network" in s:
        ag = s["network"]
        satirlar += [("ağ", ag["cidr"]), ("ağ adresi", ag["network_address"])]
        if ag["broadcast_address"]:
            satirlar.append(("yayın adresi", ag["broadcast_address"]))
        satirlar += [("maske", f"{ag['netmask']} (/{ag['prefix']})"),
                     ("wildcard", ag["wildcard"]),
                     ("ilk host", ag["first_host"]), ("son host", ag["last_host"]),
                     ("adres sayısı", ag["num_addresses"]),
                     ("host sayısı", ag["num_hosts"])]
        if s["host_bits_set"]:
            satirlar.append(("not", f"{s['input']} ağın başlangıcı değil; ağ {ag['cidr']}"))
    return "\n".join(f"{ad:<17}: {deger}" for ad, deger in satirlar)


def komut_analiz(args: argparse.Namespace) -> int:
    sonuclar, gecersiz = [], 0
    for metin in args.adres:
        try:
            sonuclar.append(analiz_et(metin))
        except ValueError:
            gecersiz += 1
            sonuclar.append({"input": metin, "error": "geçersiz adres"})
            hata(f"geçersiz adres: {metin}")
    if args.json:
        json_yaz({"results": sonuclar})
    elif args.csv:
        duz = [{**s, **s.get("network", {})} for s in sonuclar]
        csv_yaz(["input", "address", "version", "type", "is_public", "reference",
                 "cidr", "netmask", "wildcard", "network_address",
                 "broadcast_address", "first_host", "last_host", "num_hosts",
                 "error"], duz)
    else:
        for s in sonuclar:
            if "error" not in s:
                print(analiz_metni(s) + "\n")
    return 1 if gecersiz else 0


# --- icinde ---------------------------------------------------------------

def komut_icinde(args: argparse.Namespace) -> int:
    try:
        ip = ipaddress.ip_address(args.ip.strip())
    except ValueError as e:
        raise KullanimHatasi(f"geçersiz adres: {args.ip}") from e
    sonuclar = []
    for ag in map(ag_coz, args.ag):
        sonuclar.append({"address": str(ip), "network": str(ag),
                         "inside": icinde_mi(ip, ag)})
    bulundu = any(s["inside"] for s in sonuclar)
    if args.json:
        json_yaz({"address": str(ip), "inside_any": bulundu, "results": sonuclar})
    elif args.csv:
        csv_yaz(["address", "network", "inside"], sonuclar)
    else:
        for s in sonuclar:
            durum = "İÇİNDE" if s["inside"] else "DIŞINDA"
            print(f"{s['address']} -> {s['network']}: {durum}")
    return 0 if bulundu else 1


# --- log ------------------------------------------------------------------

def komut_log(args: argparse.Namespace) -> int:
    haric = [ag_coz(a) for a in args.haric]
    dosyalar = args.dosya or ["-"]
    if dosyalar == ["-"] and sys.stdin.isatty():
        hata("standart girdiden okunuyor; bitirmek için Ctrl+Z, Enter (Windows) "
             "ya da Ctrl+D")
    tarama = Tarama()
    for yol in dosyalar:
        try:
            if yol == "-":
                with metin_akisi(sys.stdin.buffer) as akis:
                    tarama.tara(akis)
            else:
                with open(yol, "rb") as ham, metin_akisi(ham) as akis:
                    tarama.tara(akis)
        except (OSError, EOFError, zlib.error) as e:
            raise KullanimHatasi(
                f"okunamadı: {yol}: {getattr(e, 'strerror', None) or e}") from e
    rapor = ozet(tarama, args.yalniz_genel, args.min_sayi, haric,
                 args.belgeleme_genel)
    asanlar = []
    if args.esik:
        asanlar = [a["address"] for a in rapor["addresses"] if a["count"] >= args.esik]
        # --min-sayi eşikten büyük olsa bile eşik aşımı gözden kaçmasın
        if args.min_sayi > args.esik:
            tumu = ozet(tarama, args.yalniz_genel, args.esik, haric,
                        args.belgeleme_genel)["addresses"]
            asanlar = [a["address"] for a in tumu]
        rapor["summary"]["threshold"] = args.esik
        rapor["summary"]["over_threshold"] = asanlar

    # --ust verilmezse tabloda 10 satır, JSON/CSV'de hepsi
    ust = args.ust
    if ust is None:
        ust = 0 if (args.json or args.csv) else 10
    eslesen = len(rapor["addresses"])
    if ust:
        rapor["addresses"] = rapor["addresses"][:ust]

    if args.json:
        json_yaz(rapor)
    elif args.csv:
        csv_yaz(["address", "version", "type", "is_public", "count"],
                rapor["addresses"])
    else:
        log_metni(rapor, eslesen)
    if asanlar:
        hata(f"EŞİK: {len(asanlar)} adres {args.esik} ya da daha fazla kez görüldü")
        return 1
    return 0


def log_metni(rapor: dict, eslesen: int) -> None:
    o = rapor["summary"]
    print(f"satır            : {o['lines']}")
    print(f"adres geçişi     : {o['total']} ({o['unique']} farklı)")
    print(f"genel            : {o['public']['total']} geçiş, {o['public']['unique']} farklı")
    print(f"genel olmayan    : {o['non_public']['total']} geçiş, {o['non_public']['unique']} farklı")
    print(f"elenen aday      : {o['rejected_candidates']}")
    if o["filtered_out"]:
        print(f"süzülen geçiş    : {o['filtered_out']}")
    if o["types"]:
        print("\nTür dağılımı")
        for tur, sayi in o["types"].items():
            print(f"  {sayi:>6}  {TURLER[tur][0]}")
    if not rapor["addresses"]:
        print("\nListelenecek adres yok.")
        return
    gosterilen = len(rapor["addresses"])
    print(f"\nEn çok görülen adresler ({gosterilen}/{eslesen})")
    en = max(len(a["address"]) for a in rapor["addresses"])
    for a in rapor["addresses"]:
        print(f"  {a['count']:>6}  {a['address']:<{en}}  {TURLER[a['type']][0]}")


# --- ozetle ---------------------------------------------------------------

def liste_oku(dogrudan: Sequence[str], dosyalar: Sequence[str]) -> "tuple[List[Ag], list, list]":
    """(ağlar, geçersiz girdiler, host biti düzeltilen girdiler)."""
    girdiler = [("komut satırı", m) for m in dogrudan]
    for yol in dosyalar:
        for no, satir in enumerate(dosya_satirlari(yol), 1):
            temiz = satir.split("#", 1)[0].split(";", 1)[0].strip()
            if temiz:
                girdiler.append((f"{yol}:{no}", temiz.split()[0].rstrip(",")))
    aglar, gecersiz, duzeltilen = [], [], []
    for kaynak, metin in girdiler:
        try:
            ag = ag_olustur(metin)
        except ValueError:
            gecersiz.append({"source": kaynak, "value": metin})
            continue
        aglar.append(ag)
        if "/" in metin and ipaddress.ip_address(metin.split("/")[0].split("%")[0]) != ag.network_address:
            duzeltilen.append({"value": metin, "network": str(ag)})
    return aglar, gecersiz, duzeltilen


def komut_ozetle(args: argparse.Namespace) -> int:
    dosyalar = list(args.dosya)
    if not args.ag and not dosyalar:
        if sys.stdin.isatty():
            raise KullanimHatasi("ağ listesi ver: CIDR yaz ya da -f DOSYA kullan")
        dosyalar = ["-"]
    aglar, gecersiz, duzeltilen = liste_oku(args.ag, dosyalar)
    karsi: List[Ag] = []
    if args.karsi:
        karsi, karsi_gecersiz, _ = liste_oku([], args.karsi)
        gecersiz += karsi_gecersiz
    for g in gecersiz:
        hata(f"geçersiz girdi ({g['source']}): {g['value']}")
    birlesik = [str(a) for a in birlestir(aglar)]
    bulgular = cakismalar(aglar, karsi)
    kesisim = [b for b in bulgular if b["kind"] == "cross"]

    if args.json:
        json_yaz({"input_count": len(aglar), "collapsed": birlesik,
                  "findings": bulgular, "normalized": duzeltilen,
                  "invalid": gecersiz})
    elif args.csv:
        csv_yaz(["network"], [{"network": a} for a in birlesik])
    else:
        print(f"girdi: {len(aglar)} ağ, birleşik: {len(birlesik)} ağ")
        for a in birlesik:
            print(f"  {a}")
        adlar = {"duplicate": "tekrar", "contained": "kapsanıyor",
                 "cross": "KARŞI LİSTEYLE KESİŞİYOR"}
        if bulgular:
            print("\nBulgular")
            for b in bulgular:
                print(f"  {b['network']} -> {b['other']}: {adlar[b['kind']]}")
        if duzeltilen:
            print("\nDüzeltilen girdiler (host biti doluydu)")
            for d in duzeltilen:
                print(f"  {d['value']} -> {d['network']}")
    # CSV yalnızca listeyi taşır; kesişim sessiz kalmasın
    if args.csv and kesisim:
        hata(f"karşı listeyle {len(kesisim)} kesişim var")
    return 1 if gecersiz or kesisim else 0


# --- CLI ------------------------------------------------------------------

def _pozitif(metin: str) -> int:
    sayi = int(metin)
    if sayi < 1:
        raise argparse.ArgumentTypeError("1 ya da daha büyük olmalı")
    return sayi


def _negatif_olmayan(metin: str) -> int:
    sayi = int(metin)
    if sayi < 0:
        raise argparse.ArgumentTypeError("0 ya da daha büyük olmalı")
    return sayi


def ayristirici() -> argparse.ArgumentParser:
    ortak = argparse.ArgumentParser(add_help=False)
    bicim = ortak.add_mutually_exclusive_group()
    bicim.add_argument("--json", action="store_true", help="JSON çıktı")
    bicim.add_argument("--csv", action="store_true", help="CSV çıktı")

    p = argparse.ArgumentParser(
        prog="ip_analiz.py",
        description="IP / CIDR analiz aracı. İnternete bağlanmaz, konum sorgulamaz.",
        epilog="Komut yazmazsan 'analiz' çalışır: python ip_analiz.py 192.168.1.10\n"
               "Çıkış kodları: 0 başarılı, 1 bulgu (README), 2 kullanım/okuma hatası.",
        formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--version", action="version", version=f"%(prog)s {SURUM}")
    alt = p.add_subparsers(dest="komut", metavar="KOMUT")

    a = alt.add_parser("analiz", parents=[ortak], help="adres ya da CIDR incele (varsayılan)")
    a.add_argument("adres", nargs="+", help="ör. 192.168.1.10 ya da 10.0.0.0/22")
    a.set_defaults(islev=komut_analiz)

    i = alt.add_parser("icinde", parents=[ortak], help="adres ağın içinde mi")
    i.add_argument("ip", help="adres")
    i.add_argument("ag", nargs="+", help="bir ya da çok CIDR")
    i.set_defaults(islev=komut_icinde)

    g = alt.add_parser("log", parents=[ortak], help="log dosyasındaki adresleri özetle")
    g.add_argument("dosya", nargs="*", help="log ya da .gz; boş ya da '-' ise stdin")
    g.add_argument("--ust", type=_negatif_olmayan, metavar="N",
                   help="en çok görülen N adres (tabloda 10, 0 = hepsi)")
    g.add_argument("--min-sayi", type=_pozitif, default=1, metavar="K",
                   help="en az K kez görülenleri listele")
    g.add_argument("--yalniz-genel", action="store_true", help="yalnızca genel adresler")
    g.add_argument("--haric", action="append", default=[], metavar="CIDR",
                   help="bu ağı sayma (izin listesi); tekrarlanabilir")
    g.add_argument("--esik", type=_pozitif, metavar="N",
                   help="bir adres N+ kez görülürse çıkış kodu 1")
    g.add_argument("--belgeleme-genel", action="store_true",
                   help="alıştırma: belgeleme adreslerini genel say")
    g.set_defaults(islev=komut_log)

    o = alt.add_parser("ozetle", aliases=["birlestir"], parents=[ortak],
                       help="CIDR listesini birleştir, çakışmaları bul")
    o.add_argument("ag", nargs="*", help="CIDR ya da adres")
    o.add_argument("-f", "--dosya", action="append", default=[],
                   help="satır başına bir CIDR ('#' yorum, '-' stdin)")
    o.add_argument("--karsi", action="append", default=[], metavar="DOSYA",
                   help="bu listeyle kesişenleri bul (ör. izin ve blok listesi)")
    o.set_defaults(islev=komut_ozetle)
    return p


def calistir(argv: List[str]) -> int:
    if not argv:
        # Komutsuz çalıştırma: eski davranış, adresi sor
        try:
            argv = input("IP adresi: ").split()
        except EOFError:
            argv = []
        if not argv:
            hata("adres verilmedi (yardım: python ip_analiz.py --help)")
            return 2
    if argv[0] not in ("-h", "--help", "--version") and not set(argv) & set(KOMUTLAR):
        argv = ["analiz"] + argv
    args = ayristirici().parse_args(argv)
    try:
        return args.islev(args)
    except KullanimHatasi as e:
        hata(str(e))
        return 2


def main(argv: Optional[List[str]] = None) -> int:
    for akis in (sys.stdout, sys.stderr):
        if hasattr(akis, "reconfigure"):
            akis.reconfigure(encoding="utf-8")
    try:
        kod = calistir(sys.argv[1:] if argv is None else argv)
        sys.stdout.flush()
        return kod
    except KeyboardInterrupt:
        return 130
    except BrokenPipeError:
        # Çıktı `head` gibi bir araca bağlanıp erken kapandı
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        return 0


if __name__ == "__main__":
    sys.exit(main())
