# ip_analiz.py - IP / CIDR triage tool for defenders

A small, dependency-free command line tool that answers the questions that come up while reading logs: *What kind of address is this? Which addresses hit us the most? Is it inside our network? Does my block list contradict my allow list?*

It is the code of the CyberVoaxy episode "Python ile IP adresi analiz aracı".

**Privacy:** the tool never opens a network connection. No geolocation, no WHOIS, no reputation lookups, no tracking. It only inspects the text you give it.

## Features

- **Classification** from an explicit IANA special-purpose table, so results do not change between Python versions: public, RFC 1918, loopback, link-local, CGNAT (100.64.0.0/10), multicast, broadcast, reserved, documentation, benchmarking, unspecified, IPv6 ULA and more.
- **Embedded IPv4** extraction from IPv4-mapped, NAT64, 6to4 and Teredo addresses.
- **CIDR math:** network and broadcast address, netmask, wildcard, host count, first and last host, membership test.
- **Log triage:** extracts IPv4 and IPv6 from any text log, validates every candidate with `ipaddress`, counts and ranks them. Streams line by line; reads gzip and BOM-marked UTF-16 transparently; reads stdin.
- **List hygiene:** collapses CIDR lists, reports duplicates, covered entries and overlaps between two lists.
- Human readable, `--json` and `--csv` output.

## Requirements

Python 3.9 or newer. Standard library only. Keep the `.py` files of this folder together.

## Usage

```bash
# Analyse addresses or networks ("analiz" is the default command)
python ip_analiz.py 192.168.1.10
python ip_analiz.py 192.168.1.130/25 2001:db8::1

# Is the address inside one of these networks?
python ip_analiz.py icinde 192.168.1.10 192.168.1.0/24 10.0.0.0/8

# Summarise a log (plain, .gz or stdin)
python ip_analiz.py log ornek/erisim.log
python ip_analiz.py log access.log access.log.2.gz --yalniz-genel --min-sayi 100
journalctl -u ssh | python ip_analiz.py log --haric 10.0.0.0/8 --json

# Collapse a block list and check it against an allow list
python ip_analiz.py ozetle -f ornek/blok_listesi.txt --karsi ornek/izin_listesi.txt
```

| `log` option | Meaning |
|---|---|
| `--ust N` | show the N most frequent addresses (table default 10; JSON/CSV default all; 0 = all) |
| `--min-sayi K` | list only addresses seen at least K times |
| `--yalniz-genel` | keep only public addresses |
| `--haric CIDR` | ignore a network (your own ranges); repeatable |
| `--esik N` | exit code 1 if any address is seen N or more times |
| `--belgeleme-genel` | training only: treat documentation ranges as public, so the bundled sample works with `--yalniz-genel` |

`ozetle` (alias `birlestir`) reads CIDRs from arguments, `-f FILE` or stdin; `#` and `;` start a comment.

## SOC scenario

A web server is noisy and you want to know who is doing it:

```bash
python ip_analiz.py log ornek/erisim.log --haric 10.0.0.0/8 --ust 5 --esik 20
```

Real output on the bundled sample (all addresses are fake or documentation ranges):

```
satır            : 69
adres geçişi     : 64 (8 farklı)
genel            : 0 geçiş, 0 farklı
genel olmayan    : 64 geçiş, 8 farklı
elenen aday      : 65
süzülen geçiş    : 6

Tür dağılımı
      56  BELGELEME
       4  ÖZEL
       3  GERİ DÖNÜŞ
       1  BAĞLANTI-YEREL

En çok görülen adresler (5/8)
      26  203.0.113.45  BELGELEME
      13  198.51.100.7  BELGELEME
      10  192.0.2.10    BELGELEME
       6  2001:db8::1   BELGELEME
       4  192.168.1.10  ÖZEL
EŞİK: 1 adres 20 ya da daha fazla kez görüldü
```

The 65 rejected candidates are browser version strings such as `Chrome/120.0.0.0`, an application version number and `999.1.1.1`. The last line goes to stderr and the exit code is 1, so the command can be used in a scheduled check. (On a real server log, public clients appear as `GENEL`; the sample counts none because documentation ranges are not routable.)

The next step would be to verify the top talker, then add it to a block list and run `ozetle --karsi` so you do not block something on your allow list.

## Exit codes

| Code | Meaning |
|---|---|
| 0 | success |
| 1 | `analiz`: an argument is not a valid address; `icinde`: the address is in none of the networks; `log`: `--esik` reached; `ozetle`: invalid entry or overlap with the `--karsi` list |
| 2 | usage or read error (including an invalid argument to `icinde` or `--haric`) |
| 130 | interrupted with Ctrl+C |

Duplicates and covered entries inside one list are reported by `ozetle` but do not change the exit code.

## Tests

```bash
python -m unittest discover -s tests -v
```

## Limits

- An address is not an identity: it can be shared (NAT, CGNAT, VPN, proxy) or spoofed. Investigate before you block.
- The tool cannot say where an address is or whether it is malicious.
- Text extraction is heuristic. A four-part version number without a recognised prefix (`version`, `Chrome/` ...) is indistinguishable from IPv4. IPv4 glued to letters or `_` is skipped, as are IPv4 octets with leading zeros and IPv6 candidates without any digit.
- IPv4-mapped IPv6 addresses are counted as their IPv4 address in `log`.
- Memory grows with the number of distinct addresses (not with file size); a single extremely long line is loaded whole.
- Classification covers the main IANA special-purpose blocks, not every small assignment inside `2001::/23`, and is fixed at the time of writing.

## Ethics

For defence and learning. Analyse only logs and systems that are yours or that you have written permission to examine; logs contain personal data, so do not share them carelessly.

## Türkçe özet

`ip_analiz.py`, savunma ve log incelemesi için bir IP/CIDR aracıdır. Bir adresin türünü (özel, genel, CGNAT, belgeleme vb.) söyler, ağ hesabı yapar, log dosyasındaki adresleri sayar ve izin/blok listelerindeki çakışmaları bulur. İnternete bağlanmaz, coğrafi konum sorgulamaz, kimseyi izlemez. Adım adım anlatım: [REHBER.md](REHBER.md).

Lisans: MIT ([LICENSE](LICENSE)).
