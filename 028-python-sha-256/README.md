# ozet.py: file hashing and integrity verification

A small command-line tool that answers one security question: **is this file still the file it is supposed to be?** It hashes files and folders, checks a download against the publisher's digest or checksum list, and detects changed, missing and added files in a folder using a manifest.

Pure Python standard library (3.9+), no dependencies, no network access. It never modifies the files it inspects. It is the code of the CyberVoaxy episode "Python ile SHA-256 hesaplama aracı".

## Why it matters
A download can be corrupted in transit or swapped on a mirror or compromised server. Comparing its digest with the one published by the vendor catches that. The same technique shows what changed in a backup, a USB drive or a web folder between two points in time.

## Features
- SHA-256 (default), SHA-512, SHA3-256, BLAKE2b; SHA-1 and MD5 for compatibility only, with a warning
- Files are streamed through a fixed 1 MiB buffer; optional `--progress` on stderr
- `verify` against a pasted digest (spaces, upper case and `sha256:` prefixes are accepted) or a `SHA256SUMS` file, in both GNU and BSD formats
- Folder manifests compatible with `sha256sum -c`: reports changed, missing and new files
- `compare` two files or two folders
- Constant-time digest comparison (`hmac.compare_digest`)
- Symbolic links and Windows junctions are not followed during folder walks unless `--follow-symlinks` is given
- Checksum entries with absolute paths or `..` are rejected, so an untrusted list cannot make the tool read files outside its folder
- `--exclude` glob patterns, `--json` output, documented exit codes

## Install
Copy the folder; `ozet.py` needs `ozetleme.py` next to it. On Linux and macOS use `python3`.

## Usage
```
python ozet.py FILE                      # SHA-256 of a file
python ozet.py FILE DIGEST               # compare with the published SHA-256
python ozet.py --metin "text"            # SHA-256 of a text

python ozet.py hash PATH... [--algo sha512]
python ozet.py verify FILE DIGEST [--algo sha3_256]
python ozet.py verify --checksums SHA256SUMS [--ignore-missing] [--base-dir DIR]
python ozet.py verify FILE --checksums SHA256SUMS      # only this file's entry
python ozet.py manifest create DIR -o FILE [--exclude "*.log"] [--force]
python ozet.py manifest verify DIR FILE [--exclude "*.log"]
python ozet.py compare A B
python ozet.py COMMAND --help
```
To hash a file that is literally called `hash`, `verify`, `manifest` or `compare`, write `./hash`.

`--exclude` patterns are matched against the relative path and against each name in it; `*` also matches `/`. Pass the same patterns to `create` and `verify`.

Paths in a checksum list are resolved against the folder that contains the list (`sha256sum -c` uses the current directory); override with `--base-dir`.

## Example output
```
$ python ozet.py manifest create Belgeler -o belgeler.sha256
3 dosya yazıldı: belgeler.sha256
```
After editing `a.txt`, deleting `c.txt` and adding `yeni.txt`:
```
$ python ozet.py manifest verify Belgeler belgeler.sha256
DEĞİŞTİ  a.txt
EKSİK    c.txt
YENİ     yeni.txt
toplam: 1 aynı, 1 değişti, 1 eksik, 1 yeni, 0 hata
sonuç: FARKLI (klasör manifestle eşleşmiyor)
```
Messages are in Turkish (the channel's language); JSON keys are in English.

The manifest works with GNU coreutils too:
```
$ cd Belgeler && sha256sum -c ../belgeler.sha256
a.txt: OK
alt/b.txt: OK
c.txt: OK
```

## Exit codes
| Code | Meaning |
|---|---|
| 0 | Success, everything matches |
| 1 | Mismatch: a file differs, is missing, or is new |
| 2 | Usage or read/write error, including unreadable files and malformed checksum lines |
| 130 | Interrupted with Ctrl+C |

If there are both differences and errors, the code is 1 and the errors are still printed to stderr.

## Tests
```
python -m unittest discover -s tests -v
```
Covers known test vectors, streamed versus one-shot hashing, checksum parsing, manifest create/verify, link handling and end-to-end CLI behaviour. The `sha256sum` cross-check is skipped where that program is not available.

## Limitations
- It is not an antivirus. A matching digest only means the file equals the one the digest was made from.
- A digest taken from the same compromised site as the file proves nothing. Signatures are **not** checked (no GPG or Authenticode); verify a signature when the publisher provides one.
- Manifests are not signed. Keep them somewhere an attacker cannot rewrite them.
- Only file contents are tracked: not permissions, timestamps, owners, NTFS alternate data streams or empty folders.
- Skipped symbolic links are listed as warnings (and in `skipped_links`) but do not by themselves change the exit code. A manifest entry that has turned into a link is reported as changed.
- Clear-signed (PGP) checksum files are not parsed cleanly; their extra lines are reported as errors.
- Files that change while being read give a digest of whatever was read.

## Ethics
For defensive and educational use, on your own systems or with written permission.

## License
MIT, see [LICENSE](LICENSE).

---

## Türkçe özet
`ozet.py`, bir dosyanın değişip değişmediğini özetinden (hash) anlamaya yarayan bir araçtır: indirdiğin dosyayı resmî özetle ya da `SHA256SUMS` listesiyle karşılaştırır, bir klasörün manifestini çıkarıp sonradan değişen, silinen ve eklenen dosyaları gösterir. Standart kütüphaneden başka bir şey istemez, internete bağlanmaz. Virüs taramaz; özeti güvenilir kaynaktan alman gerekir. Adım adım anlatım: [REHBER.md](REHBER.md).
