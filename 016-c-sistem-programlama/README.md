# guvenli - bounds-checked input and string handling in C11

A small, tested C project showing how to read and process untrusted input without overflowing a buffer. It contains a demo, a reusable library (`guvenli_str.h` / `guvenli_str.c`) and a command-line front end. It is the companion code of the CyberVoaxy video "C ile sistem programlamaya giriş". Standard library only.

## Why it matters

C does not check array sizes for you. One unchecked copy or read writes past the buffer into neighbouring memory, which can crash the program or let an attacker change its behaviour. These are long-known and still common bug classes:

| CWE | Weakness | How this project avoids it |
|---|---|---|
| CWE-120 | Copy without checking input size | `gs_kopyala`, `gs_ekle` take the destination size and report truncation |
| CWE-121 | Stack buffer overflow | `fgets(kutu, sizeof kutu, stdin)`, `gs_satir_oku` |
| CWE-134 | Externally controlled format string | user input is never used as a format string |
| CWE-190 | Integer overflow | `gs_carp`, `gs_dizi_ayir`, `gs_sayi_ayristir` |
| CWE-158 | Embedded NUL byte | `gs_satir_oku` rejects such lines |
| CWE-150 | Terminal escape injection | ASCII control characters (including ESC and CR) are replaced with `?` in text output; JSON output escapes them |

The unsafe versions (`gets(box)`, `strcpy(box, input)`, `printf(input)`, `malloc(n * size)` without a check) are described here and in comments only. Nothing in this project executes them.

## Build and test

Needs `gcc` or `clang`, `make` and a POSIX `sh` (on Windows: MSYS2).

```sh
make            # -std=c11 -Wall -Wextra -Wpedantic -Werror -O2 -Wformat=2 -Wconversion
make test       # unit tests + end-to-end CLI tests, non-zero exit on any failure
make sanitize   # same tests under AddressSanitizer and UBSan (Linux, macOS, WSL)
make clean
```

On Linux the build also sets `-D_FORTIFY_SOURCE=2` and `-fstack-protector-strong`.

## Usage

```text
guvenli                                 the demo from the video (asks for a name)
guvenli [--json] oku [SIZE]             read one line from stdin into a SIZE byte buffer (1-1024, default 10)
guvenli [--json] sayi TEXT [MIN MAX]    parse an integer safely (default range: 32-bit)
guvenli [--json] birlestir SIZE PART... concatenate parts into a SIZE byte buffer
guvenli [--json] carp COUNT SIZE        check whether COUNT*SIZE overflows size_t
guvenli [--json] yaz TEXT               print input without treating it as a format string
guvenli --help | --version
```

### Sample output (real run)

```text
$ echo ABCDEFGHIJKLMNOPQRST | ./guvenli
Adin: Uyari: girdi uzundu, ilk 9 harf alindi.
Merhaba, ABCDEFGHI

$ ./guvenli sayi 101 1 100
Reddedildi: aralik disi (izin verilen 1..100)

$ ./guvenli carp 18446744073709551615 16
Reddedildi: boyut tasmasi, bellek ayrilmadi.

$ ./guvenli yaz '%x %x %n'
%x %x %n

$ echo merhaba | ./guvenli --json oku
{"command":"oku","ok":true,"status":"tamam","value":"merhaba"}

$ ./guvenli birlestir 6 abc def
Sonuc: abcde
Uyari: kutuya sigmadi, kirpildi.
```

With `--json`, results go to stdout as one JSON object; invalid UTF-8 bytes are replaced with U+FFFD. Errors always go to stderr as plain text.

### Exit codes

| Code | Meaning |
|---|---|
| 0 | No problem |
| 1 | Finding: truncated, rejected or overflowing input (subcommands). The demo returns 1 only when there is no input, and 0 even if it truncated |
| 2 | Usage or I/O error |
| 130 | Interrupted with Ctrl+C |

## Library

```c
gs_durum gs_kopyala(char *dst, size_t size, const char *src);          /* strlcpy-like */
gs_durum gs_ekle(char *dst, size_t size, const char *src);             /* strlcat-like */
gs_durum gs_satir_oku(FILE *in, char *dst, size_t size, size_t *len);  /* one line, rest drained */
gs_durum gs_sayi_ayristir(const char *s, long min, long max, long *out);
gs_durum gs_carp(size_t count, size_t size, size_t *out);
void    *gs_dizi_ayir(size_t count, size_t size);                      /* calloc-like, release with free() */
```

The full contract is in `guvenli_str.h`.

## Limitations

- Sizes are in **bytes**, not characters. Truncation can cut a multi-byte UTF-8 character (for example `ş`) in half.
- The library cannot verify that the `size` you pass matches the real buffer. Use `sizeof` on arrays.
- `gs_kopyala` and `gs_ekle` require that source and destination do not overlap.
- Not thread-safe with respect to a shared `FILE *` stream.
- Tests and sanitizers only cover the paths they execute; they are not a proof of memory safety, and no fuzzing is included.
- Tested with MinGW gcc 14.2 (Windows) and gcc 13.3 (Ubuntu). macOS has not been tested.

## Ethics

Defensive and educational only. No exploit code.

## License

MIT, see [LICENSE](LICENSE).

## Türkçe özet

C dizinin boyunu senin yerine kontrol etmez. Bu proje güvenilmeyen girdiyi taşma olmadan okumayı ve işlemeyi gösterir: sınır kontrollü kopyalama ve satır okuma, taşmasız sayı ayrıştırma, boyut çarpımı kontrolü ve biçim dizesi güvenliği. `make` ile derlenir, `make test` ile test edilir. Adım adım anlatım: [REHBER.md](REHBER.md).
