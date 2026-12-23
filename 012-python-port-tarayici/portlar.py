"""Port tablosu, savunma notları ve port belirtimi çözümleme."""
import socket
from typing import Dict, List

# Ağlarda sık görülen portlar. Ad, port numarasına göre tahmindir.
YAYGIN_PORTLAR: Dict[int, str] = {
    7: "echo", 20: "ftp-data", 21: "ftp", 22: "ssh", 23: "telnet", 25: "smtp",
    37: "time", 53: "dns", 79: "finger", 80: "http", 81: "http-alt", 88: "kerberos",
    110: "pop3", 111: "rpcbind", 113: "ident", 119: "nntp", 135: "msrpc",
    139: "netbios-ssn", 143: "imap", 179: "bgp", 389: "ldap", 427: "slp",
    443: "https", 444: "snpp", 445: "smb", 465: "smtps", 502: "modbus",
    512: "rexec", 513: "rlogin", 514: "rsh", 515: "lpd", 548: "afp", 554: "rtsp",
    587: "submission", 631: "ipp", 636: "ldaps", 873: "rsync", 902: "vmware",
    990: "ftps", 993: "imaps", 995: "pop3s", 1025: "msrpc-alt", 1080: "socks",
    1194: "openvpn", 1433: "mssql", 1521: "oracle", 1723: "pptp", 1883: "mqtt",
    1900: "upnp", 2049: "nfs", 2082: "cpanel", 2083: "cpanel-ssl",
    2181: "zookeeper", 2222: "ssh-alt", 2323: "telnet-alt", 2375: "docker",
    2376: "docker-tls", 3000: "http-dev", 3128: "squid", 3268: "ldap-gc",
    3306: "mysql", 3389: "rdp", 3690: "svn", 4443: "https-alt", 4444: "tcp-4444",
    5000: "http-dev", 5060: "sip", 5222: "xmpp", 5357: "wsdapi", 5432: "postgresql",
    5555: "adb", 5601: "kibana", 5672: "amqp", 5900: "vnc", 5901: "vnc-1",
    5985: "winrm", 5986: "winrm-ssl", 6000: "x11", 6379: "redis",
    6443: "kubernetes", 6667: "irc", 7001: "weblogic", 7547: "tr-069",
    8000: "http-alt", 8008: "http-alt", 8080: "http-proxy", 8081: "http-alt",
    8443: "https-alt", 8834: "nessus", 8883: "mqtts", 8888: "http-alt", 9000: "http-alt",
    9090: "http-alt", 9100: "jetdirect", 9200: "elasticsearch", 10000: "webmin",
    11211: "memcached", 15672: "rabbitmq-web", 27017: "mongodb", 49152: "upnp-alt",
}

# Parametre verilmeden taranan portlar (videodaki ilk sürümle aynı liste).
VARSAYILAN_PORTLAR: List[int] = [21, 22, 23, 53, 80, 443, 445, 554, 3389, 8080, 9100]

# Yalnızca port AÇIK bulunduğunda gösterilen savunma notları.
NOTLAR: Dict[int, str] = {
    21: "Şifresiz dosya aktarımı; kullanmıyorsan kapat, yerine SFTP kullan",
    23: "Telnet şifresizdir; kullanmıyorsan KAPAT, yerine SSH kullan",
    25: "E-posta sunucusu değilsen kapat",
    110: "Şifresiz e-posta; TLS'li sürümü (995) kullan",
    135: "Windows RPC; internete açma",
    139: "Eski Windows paylaşımı; internete açma",
    143: "Şifresiz e-posta; TLS'li sürümü (993) kullan",
    389: "Dizin servisi; internete açma, TLS kullan",
    445: "SMB dosya paylaşımı; internete ASLA açma, kullanmıyorsan kapat",
    512: "Eski r-servisi; kapat",
    513: "Eski r-servisi; kapat",
    514: "Eski r-servisi; kapat",
    554: "Kamera yayını; parola koy, internete açma",
    1433: "Veritabanı; yalnızca uygulama sunucusuna aç",
    1521: "Veritabanı; yalnızca uygulama sunucusuna aç",
    1883: "Şifresiz MQTT; parola ve TLS kullan",
    1900: "UPnP; gerekmiyorsa modemden kapat",
    2049: "NFS paylaşımı; internete açma",
    2323: "Alternatif Telnet (IoT cihazlarında görülür); kapat",
    2375: "Şifresiz Docker API; hemen kapat",
    3306: "Veritabanı; internete açma",
    3389: "Uzak Masaüstü; internete açma, gerekiyorsa VPN arkasında kullan",
    5432: "Veritabanı; internete açma",
    5555: "Android hata ayıklama (ADB); kapat",
    5900: "VNC uzak ekran; internete açma, güçlü parola koy",
    5985: "Windows uzaktan yönetim; yalnızca gerekiyorsa aç",
    6379: "Redis; internete açma, parola koy",
    7547: "Modem uzaktan yönetimi (TR-069); servis sağlayıcına danış",
    9100: "Yazıcı portu; internete açma",
    9200: "Elasticsearch; internete açma, kimlik doğrulaması aç",
    11211: "Memcached; internete açma",
    27017: "MongoDB; internete açma, kimlik doğrulaması aç",
}


def servis_adi(port: int) -> str:
    """Port numarasından servis adı tahmini: önce yerleşik tablo, sonra sistem."""
    if port in YAYGIN_PORTLAR:
        return YAYGIN_PORTLAR[port]
    try:
        return socket.getservbyport(port, "tcp")
    except (OSError, OverflowError):
        return "?"


def _ad_ile_port(ad: str) -> int:
    for port, servis in YAYGIN_PORTLAR.items():
        if servis == ad:
            return port
    try:
        return socket.getservbyname(ad, "tcp")
    except OSError:
        raise ValueError(f"tanınmayan port ya da servis adı: {ad!r}") from None


def _sayi(metin: str) -> int:
    if not (metin.isascii() and metin.isdigit()) or len(metin) > 5:
        raise ValueError(f"geçersiz port: {metin!r}")
    port = int(metin)
    if not 1 <= port <= 65535:
        raise ValueError(f"port 1-65535 aralığında olmalı: {port}")
    return port


def portlari_coz(belirtim: str) -> List[int]:
    """'22,80,443', '1-1024', 'ssh,telnet' biçimlerini sıralı port listesine çevirir."""
    portlar = set()
    for parca in belirtim.split(","):
        parca = parca.strip().lower()
        if not parca:
            raise ValueError(f"boş port öğesi: {belirtim!r}")
        bas, tire, son = parca.partition("-")
        if tire and bas.strip().isdigit():
            ilk, sonuncu = _sayi(bas.strip()), _sayi(son.strip())
            if ilk > sonuncu:
                raise ValueError(f"ters port aralığı: {parca!r}")
            portlar.update(range(ilk, sonuncu + 1))
        elif parca.lstrip("-").isdigit():
            portlar.add(_sayi(parca))
        else:
            portlar.add(_ad_ile_port(parca))  # 'ftp-data' gibi tireli adlar dahil
    return sorted(portlar)
