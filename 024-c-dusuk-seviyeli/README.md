# guvenli_bellek - RAII and bounds checking in C++17

A small, tested C++ project showing how ownership types and checked access prevent common memory-safety bugs. It contains a demo, a header-only library (`guvenli_bellek.hpp`) and a command-line front end. It is the companion code of the CyberVoaxy video "C++ ile düşük seviyeli programlama". Standard library only.

## Why it matters

C++ leaves memory management to the programmer. Using memory after releasing it, or indexing past the end of an array, can crash a program or let an attacker control it; browsers, games and drivers have a long history of such bugs.

| CWE | Weakness | How this project addresses it |
|---|---|---|
| CWE-416 | Use after free | `std::unique_ptr` ties lifetime to scope; `std::weak_ptr::lock()` returns empty once the owner releases |
| CWE-415 | Double free | ownership cannot be copied (`unique_ptr`) |
| CWE-401 / CWE-772 | Memory or handle leak | RAII releases on every exit path, including exceptions |
| CWE-125 / CWE-787 | Out-of-bounds read / write | `vector::at`, `gb::Gorunum` |
| CWE-190 | Integer overflow in range checks | `Gorunum::alt` compares with subtraction, not `start + count` |

Unsafe code (using a raw pointer after `delete`, `v[20]` on 10 elements) is described here only. Nothing in this project executes it.

## Build and test

Needs `g++` or `clang++`, `make` and a POSIX `sh` (on Windows: MSYS2).

```sh
make            # -std=c++17 -Wall -Wextra -Wpedantic -Werror -O2 -Wformat=2 -Wconversion
make test       # unit tests + end-to-end CLI tests, non-zero exit on any failure
make sanitize   # same tests under AddressSanitizer and UBSan (Linux, macOS, WSL)
make clean
```

On Linux the build also sets `-D_FORTIFY_SOURCE=2` and `-fstack-protector-strong`.

## Usage

```text
guvenli_bellek                        the demo from the video
guvenli_bellek [--json] anahtar       what a weak_ptr "key" does after the room is released
guvenli_bellek [--json] sinir INDEX   checked access into a 10 element array
guvenli_bellek [--json] dosya PATH    byte and newline count of a file (RAII FILE*)
guvenli_bellek --help | --version
```

### Sample output (real run)

```text
$ ./guvenli_bellek
Oda acildi, ilk deger: 42
Oda kapandi, bellek kendiliginden geri verildi.
Sinir disi erisim yakalandi, tasma yok.

$ ./guvenli_bellek anahtar
Oda kiralandi, anahtar calisiyor: 42
Oda geri verildi.
Eski anahtar reddedildi: weak_ptr.lock() bos dondu.

$ ./guvenli_bellek sinir 20
Sinir disi erisim yakalandi: indeks 20, boy 10.

$ ./guvenli_bellek --json sinir 3
{"command":"sinir","ok":true,"index":3,"value":30}

$ ./guvenli_bellek dosya LICENSE
Bayt: 1067, satir sonu: 21
```

With `--json`, results go to stdout as one JSON object. Errors always go to stderr as plain text.

### Exit codes

| Code | Meaning |
|---|---|
| 0 | No problem (the demo returns 0) |
| 1 | Finding: stale key detected or index out of bounds. `anahtar` returns 1 because detecting the stale key is its expected result |
| 2 | Usage or I/O error |
| 130 | Interrupted with Ctrl+C |

## Library (`namespace gb`)

- `Gorunum<T>`: non-owning view like `std::span`, but every access (`at`, `operator[]`, `alt`) is checked. Cannot be built from a temporary container.
- `Kasa<T>` and `anahtarla(key, f)`: one owner (`shared_ptr`), handed-out keys (`weak_ptr`) that detect release.
- `Dosya`, `dosya_ac`, `dosya_kapat`: `FILE*` owned by a `unique_ptr` with a custom deleter; `dosya_kapat` reports write errors from `fclose`.

## Limitations

- `Gorunum` does not own memory. If the underlying container is destroyed or reallocated, the view dangles. Its iterators are raw pointers and are not checked.
- A reference or raw pointer kept from inside `anahtarla` can still outlive the object.
- `Kasa` is not thread-safe.
- On Windows, file names that do not fit the system code page may fail to open, and non-UTF-8 names appear as U+FFFD in JSON.
- Smart pointers and checks reduce risk; they do not make C++ memory safe by themselves.
- Tested with MinGW g++ 14.2 (Windows) and g++ 13.3 (Ubuntu). macOS has not been tested.

## Ethics

Defensive and educational only. No exploit code.

## License

MIT, see [LICENSE](LICENSE).

## Türkçe özet

C++ belleği sana bırakır. Bu proje, akıllı işaretçiler (`unique_ptr`, `shared_ptr`/`weak_ptr`), sınır kontrollü görünüm ve dosya için RAII ile geri verilmiş belleği kullanma, sınır dışı erişim ve kaynak sızıntısı hatalarının nasıl önlendiğini gösterir. `make` ile derlenir, `make test` ile test edilir. Adım adım anlatım: [REHBER.md](REHBER.md).
