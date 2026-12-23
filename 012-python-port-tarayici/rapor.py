"""Tarama sonucunu tablo, JSON ve CSV olarak biçimlendirir."""
import csv
import io
import json
from collections import Counter
from typing import Any, Dict, List

from motor import ACIK, FILTRELI, HATA, KAPALI, Sonuc
from portlar import NOTLAR, servis_adi

DURUM_ADI = {ACIK: "AÇIK", KAPALI: "kapalı", FILTRELI: "filtreli", HATA: "hata"}

# Bu kadar ya da daha az port taranırsa kapalı olanlar da tabloda gösterilir.
HEPSINI_GOSTER_SINIRI = 25


def rapor_olustur(sonuclar: List[Sonuc], meta: Dict[str, Any]) -> Dict[str, Any]:
    sayim = Counter(s.durum for s in sonuclar)
    return {
        **meta,
        "summary": {
            "probes": len(sonuclar),
            "open": sayim[ACIK], "closed": sayim[KAPALI],
            "filtered": sayim[FILTRELI], "error": sayim[HATA],
        },
        "results": [
            {"host": s.host, "port": s.port, "state": s.durum,
             "service": servis_adi(s.port),
             "note": NOTLAR.get(s.port, "") if s.durum == ACIK else ""}
            for s in sonuclar
        ],
    }


def json_metni(rapor: Dict[str, Any]) -> str:
    return json.dumps(rapor, ensure_ascii=False, indent=2) + "\n"


def csv_metni(rapor: Dict[str, Any]) -> str:
    cikti = io.StringIO()
    yazici = csv.DictWriter(cikti, ["host", "port", "state", "service", "note"],
                            lineterminator="\n")
    yazici.writeheader()
    yazici.writerows(rapor["results"])
    return cikti.getvalue()


def tablo_metni(rapor: Dict[str, Any], hepsi: bool = False) -> str:
    sonuclar = rapor["results"]
    hostlar = list(dict.fromkeys(r["host"] for r in sonuclar))
    hepsi = hepsi or rapor["ports_per_host"] <= HEPSINI_GOSTER_SINIRI
    satirlar: List[str] = []
    for host in hostlar:
        gosterilecek = [r for r in sonuclar
                        if r["host"] == host and (hepsi or r["state"] == ACIK)]
        # Ağ taramasında açık portu olmayan adresleri listeleme.
        if len(hostlar) > 1 and not any(r["state"] == ACIK for r in gosterilecek):
            continue
        satirlar.append(f"\nhedef: {host}")
        if not gosterilecek:
            satirlar.append("açık port bulunamadı")
            continue
        satirlar.append(f"{'PORT':>5}  {'DURUM':<8}  {'SERVİS':<14}  NOT")
        for r in gosterilecek:
            satirlar.append(
                f"{r['port']:>5}  {DURUM_ADI[r['state']]:<8}  {r['service']:<14}  "
                f"{r['note']}".rstrip())
    o = rapor["summary"]
    satirlar.append("")
    satirlar.append(f"{o['open']} açık kapı bulundu")
    satirlar.append(
        f"özet: {len(hostlar)} adres, {o['probes']} deneme | açık {o['open']}, "
        f"kapalı {o['closed']}, filtreli {o['filtered']}, hata {o['error']} | "
        f"süre {rapor['duration_s']:.1f} sn")
    return "\n".join(satirlar).lstrip("\n") + "\n"
