# Responsible TCP Port Scanner (open-service inventory)

A small, dependency-free Python tool that answers one defensive question:
**which TCP services are listening on my own devices?**

> **Legal notice.** Scan only systems you own or have **written permission** to
> test. Unauthorized scanning may be illegal and may violate your provider's
> terms. The `--izinliyim` ("I am authorized") flag is your own declaration; it
> does not grant any permission. You are responsible for how you use this tool.

## Why keep your own inventory

Every open port is a running service, and every service you forgot about is one
you do not patch or monitor: a Telnet daemon on an old router, a database bound
to all interfaces, a remote-desktop port left on. Knowing what is open is the
first step to closing it.

[Nmap](https://nmap.org) is the mature, full-featured tool for this job, and you
should use it for serious assessments. This project is not a replacement. It is
a readable implementation of the core idea (a TCP connect scan) with guard rails
built in: target limits, authorization checks, a rate limit and defensive advice.

## Features

- Full TCP connect scan only (connects, then closes; sends and reads no data)
- Single IP (IPv4/IPv6), host name, or CIDR up to 256 addresses (IPv4 /24, IPv6 /120)
- Ports as `22,80,443`, `1-1024`, `ssh,telnet`, or `--top` (100 common ports)
- Three states: open, closed (refused), filtered (no answer)
- Defensive notes for risky services (Telnet, FTP, SMB, RDP, VNC, Redis, ...)
- Bounded concurrency (`--workers`), token-bucket rate limit (`--rate`), `--timeout`
- Table, `--json` or `--csv` output, optional `--cikti FILE`

## Install

Python 3.9+, standard library only. Download the whole folder (the script
imports the modules next to it). No `pip install`.

## Usage

```
python tarayici.py                          # this computer, 11 common ports
python tarayici.py 192.168.1.1              # your router (asks for confirmation)
python tarayici.py 192.168.1.1 --izinliyim -p 1-1024
python tarayici.py 192.168.1.0/24 --izinliyim --top --kapsam kapsam.txt
python tarayici.py ::1 -p ssh,http --json
python tarayici.py --top --csv --cikti rapor.csv
python tarayici.py --help
```

On macOS/Linux use `python3`.

### Authorization rules

| Target | Without `--izinliyim` |
|---|---|
| Loopback (`127.0.0.0/8`, `::1`) | scanned |
| Private / link-local (RFC1918, `fc00::/7`, `169.254/16`, `fe80::/10`) | asks you to type `evet` (yes) on each run; refused if there is no interactive terminal |
| Anything else (public) | refused, exit code 2 |

A scope file limits targets further. A target outside it is refused even with
`--izinliyim`:

```
# kapsam.txt : one IP, CIDR or host name per line
192.168.1.0/24
127.0.0.1
```

Host names are resolved once and the resolved address is what gets classified
and scanned. A host name listed in the scope file is matched by name.

## Example output

A real run of `python tarayici.py` against localhost on Windows. Ports 23 and 80
were opened by temporary demo listeners; 445 is the system's own file sharing.
The ethics warning goes to stderr.

```
UYARI: Yalnızca kendi cihazlarını ya da yazılı izin aldığın sistemleri tara. İzinsiz tarama suç sayılabilir.
kapılar sırayla deneniyor...

hedef: 127.0.0.1
 PORT  DURUM     SERVİS          NOT
   21  kapalı    ftp
   22  kapalı    ssh
   23  AÇIK      telnet          Telnet şifresizdir; kullanmıyorsan KAPAT, yerine SSH kullan
   53  kapalı    dns
   80  AÇIK      http
  443  kapalı    https
  445  AÇIK      smb             SMB dosya paylaşımı; internete ASLA açma, kullanmıyorsan kapat
  554  kapalı    rtsp
 3389  kapalı    rdp
 8080  kapalı    http-proxy
 9100  kapalı    jetdirect

3 açık kapı bulundu
özet: 1 adres, 11 deneme | açık 3, kapalı 8, filtreli 0, hata 0 | süre 2.1 sn
```

With more than 25 ports only open ones are listed; add `--hepsi` to see all.
JSON and CSV always contain every probe, with states `open`, `closed`,
`filtered`, `error`.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | scan finished, no open port found |
| 1 | scan finished, at least one open port found |
| 2 | usage error, refused (authorization/scope), I/O error, or network errors with no open port found (incomplete result) |
| 130 | interrupted with Ctrl+C |

## Tests

```
python -m unittest discover -s tests -v
```

The tests open temporary listeners on `127.0.0.1`. Nothing connects to an
external network.

## Limitations

- TCP only; no UDP scan. No SYN/stealth scan, banner grabbing, version or OS
  detection, or evasion of any kind, by design.
- The service name and note are **guesses from the port number**, not proof of
  what is listening.
- "filtered" may mean a firewall, a powered-off host, or a timeout that is too
  short. A /24 scan does no host discovery, so silent addresses cost time.
- Windows reports a refused connection after about 2 seconds. Keep `--timeout`
  above that (default 3), or closed ports show as filtered.
- The default rate is 200 connections/s (maximum 1000); one run is limited to
  70,000 address/port probes. Slow timeouts and `--workers` also bound speed.
- A scan from inside your network does not show what is reachable from the
  internet; check your router's port-forwarding and UPnP settings too.

## License

MIT, see [LICENSE](LICENSE).

---

## Türkçe özet

Kendi bilgisayarında ya da ağında hangi TCP servislerinin açık olduğunu gösteren,
yalnızca standart kütüphane kullanan bir araç. Unutulmuş bir servis güncellenmez
ve izlenmez; önce neyin açık olduğunu bil, sonra gereksiz olanı kapat.
Tarayıcı içeri girmez, veri göndermez; yalnızca bağlantı kurup kapatır.
**Yalnızca kendi cihazlarında ya da yazılı izinli ortamlarda kullan.** Genel
(internet) adresleri `--izinliyim` olmadan reddedilir. Adım adım anlatım için
[REHBER.md](REHBER.md).
