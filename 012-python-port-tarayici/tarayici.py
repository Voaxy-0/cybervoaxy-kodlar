"""CyberVoaxy 012 - Python ile basit port tarayıcı
Yalnızca kendi cihazlarında ya da yazılı izinli ortamlarda kullan.

Kullanım:
  python tarayici.py                -> kendi bilgisayarını tarar
  python tarayici.py 192.168.1.1    -> kendi modemini tarar
"""
import ipaddress
import socket
import sys

PORTLAR = {
    21: "FTP (dosya aktarımı)",
    22: "SSH (uzak erişim)",
    23: "Telnet (şifresiz uzak erişim, kullanmıyorsan kapat)",
    53: "DNS",
    80: "HTTP (web paneli)",
    443: "HTTPS (güvenli web paneli)",
    445: "Windows dosya paylaşımı",
    554: "RTSP (kamera yayını)",
    3389: "Uzak Masaüstü",
    8080: "HTTP (alternatif web paneli)",
    9100: "Yazıcı",
}


def port_acik_mi(adres, port):
    """Kapıya bağlanmayı dener. Cevap gelirse kapı açıktır."""
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.settimeout(0.5)
        return s.connect_ex((adres, port)) == 0


def main():
    adres = sys.argv[1] if len(sys.argv) > 1 else "127.0.0.1"
    try:
        ip = ipaddress.IPv4Address(adres)
    except ValueError:
        sys.exit("Geçerli bir IP adresi yaz. Örnek: 192.168.1.1")
    if not ip.is_private:
        sys.exit("Bu araç yalnızca ev ağındaki (yerel) adresleri tarar.")

    print(f"hedef: {adres}")
    acik = 0
    for port, servis in PORTLAR.items():
        if port_acik_mi(adres, port):
            acik += 1
            print(f"{port:>5}  AÇIK    {servis}")
        else:
            print(f"{port:>5}  kapalı")
    print(f"\n{acik} açık kapı bulundu")


if __name__ == "__main__":
    main()
