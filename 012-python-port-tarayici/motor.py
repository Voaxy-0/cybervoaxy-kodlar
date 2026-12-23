"""TCP connect tarama motoru: hız sınırı ve sınırlı eşzamanlılık."""
import errno
import socket
import threading
import time
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from dataclasses import dataclass
from typing import Callable, List, Sequence

ACIK, KAPALI, FILTRELI, HATA = "open", "closed", "filtered", "error"

# "Ulaşılamıyor" türü hatalar: cevap alınamadı (POSIX ve Windows kodları).
_ULASILAMIYOR = {
    errno.EHOSTUNREACH, errno.ETIMEDOUT, getattr(errno, "EHOSTDOWN", 64),
    10060, 10064, 10065,
}


class HizSinirlayici:
    """Token bucket: saniyede en çok 'hiz' bağlantı; 'patlama' kadar birikir."""

    def __init__(self, hiz: float, patlama: int = 1,
                 saat: Callable[[], float] = time.monotonic,
                 uyu: Callable[[float], None] = time.sleep) -> None:
        if hiz <= 0 or patlama < 1:
            raise ValueError("hız ve patlama pozitif olmalı")
        self.hiz = float(hiz)
        self.patlama = patlama
        self._saat = saat
        self._uyu = uyu
        self._jeton = float(patlama)
        self._son = saat()
        self._kilit = threading.Lock()

    def bekle(self) -> float:
        """Bir jeton alır; gerekirse bekler. Beklenen süreyi döndürür."""
        with self._kilit:
            simdi = self._saat()
            self._jeton = min(self.patlama, self._jeton + (simdi - self._son) * self.hiz)
            self._son = simdi
            self._jeton -= 1  # eksiye düşerse sıra ayrılmış olur
            sure = max(0.0, -self._jeton / self.hiz)
        if sure:
            self._uyu(sure)
        return sure


def port_dene(adres: str, port: int, sure: float) -> str:
    """Tam TCP bağlantısı dener ve hemen kapatır; veri göndermez/okumaz."""
    try:
        with socket.create_connection((adres, port), timeout=sure):
            return ACIK
    except ConnectionRefusedError:
        return KAPALI
    except socket.timeout:  # 3.9'da TimeoutError'dan ayrı bir sınıf
        return FILTRELI
    except OSError as hata:
        return FILTRELI if hata.errno in _ULASILAMIYOR else HATA


@dataclass
class Sonuc:
    host: str
    port: int
    durum: str


def tara(adresler: Sequence[str], portlar: Sequence[int], sure: float = 3.0,
         isci: int = 32, hiz: float = 200.0) -> List[Sonuc]:
    """Her adres/port çiftini dener; sonuçlar girdi sırasıyla döner."""
    sinirlayici = HizSinirlayici(hiz)
    dur = threading.Event()

    def is_yap(adres: str, port: int) -> str:
        if dur.is_set():
            return HATA
        sinirlayici.bekle()
        return port_dene(adres, port, sure)

    havuz = ThreadPoolExecutor(max_workers=isci)
    isler = []
    try:
        for a in adresler:
            for p in portlar:
                isler.append((a, p, havuz.submit(is_yap, a, p)))
        bekleyen = {i for _, _, i in isler}
        while bekleyen:
            # Kısa aralıklarla bekle ki Ctrl+C Windows'ta da hemen işlensin.
            _, bekleyen = wait(bekleyen, timeout=0.2, return_when=FIRST_COMPLETED)
        return [Sonuc(a, p, i.result()) for a, p, i in isler]
    except BaseException:
        dur.set()
        for _, _, i in isler:
            i.cancel()
        raise
    finally:
        havuz.shutdown(wait=True)
