# C++ ile güvenli bellek yönetimi: adım adım

Bu örnek zararsızdır: yalnızca kendi ayırdığı küçük belleği kullanır ve sınır dışı erişimi yakalar. Kendi bilgisayarında dene.

## 1. Araçları kur

**Windows (MSYS2)**
1. msys2.org adresinden MSYS2'yi kur.
2. Başlat menüsünden "MSYS2 UCRT64" terminalini aç.
3. `pacman -S mingw-w64-ucrt-x86_64-gcc make` yaz (g++ de gelir).

**Windows (WSL, sanitizer için önerilir)**
1. PowerShell'i yönetici olarak aç, `wsl --install` yaz, bilgisayarı yeniden başlat.
2. Açılan Ubuntu'da `sudo apt update && sudo apt install build-essential` yaz.

**Linux (Debian/Ubuntu):** `sudo apt install build-essential`

**macOS:** `xcode-select --install` (clang++ ve make gelir).

Kontrol et: `g++ --version` ve `make --version`

## 2. Derle

1. Klasörün tamamını indir (tek dosya yetmez).
2. Klasörün içinde terminal aç. MSYS2'de `C:\Kodlar` klasörü `/c/Kodlar` diye yazılır.
3. `make` yaz.

Uyarılar açık ve hata sayılır (`-Werror`): uyarı varsa program derlenmez.

`make` olmadan: `g++ -std=c++17 -Wall -Wextra -o guvenli_bellek guvenli_bellek.cpp`

## 3. İlk çalıştırma

- Windows: `./guvenli_bellek.exe` · Linux/macOS: `./guvenli_bellek`

Beklenen çıktı:

```
Oda acildi, ilk deger: 42
Oda kapandi, bellek kendiliginden geri verildi.
Sinir disi erisim yakalandi, tasma yok.
```

Alt komutları dene:

```sh
./guvenli_bellek --help
./guvenli_bellek anahtar
./guvenli_bellek sinir 3
./guvenli_bellek sinir 20
./guvenli_bellek dosya README.md
```

## 4. Sonucu okuma

- `Eski anahtar reddedildi` → geri verilen belleğe eski yoldan erişilemedi.
- `Sinir disi erisim yakalandi` → program dizinin dışına çıkmadan durdu.
- Çıkış kodunu görmek için: `echo $?` (0 sorun yok, 1 bulgu, 2 kullanım/okuma hatası).

## 5. Testler ve sanitizer

```sh
make test       # her test PASS ya da FAIL yazar
make sanitize   # Linux, macOS, WSL
```

**Sanitizer ne yapar?** Programı ek denetçilerle derler. AddressSanitizer dizinin dışına okuma/yazmayı, geri verilmiş belleği kullanmayı ve (Linux'ta) bellek sızıntısını; UndefinedBehaviorSanitizer işaretli sayı taşması gibi tanımsız davranışları çalışma anında yakalar, yerini gösterip programı durdurur. Yalnızca çalışan kod yolunu denetler; "her şey güvenli" demek değildir. MinGW'de bulunmadığı için Windows'ta WSL kullan.

## 6. Kod nasıl çalışıyor?

- `std::make_unique<int[]>(10)` 10 sayılık bir bellek ("oda") ayırır. Blok bitince kendiliğinden geri verilir; `delete` unutma ya da iki kez yazma derdi olmaz.
- Blok bittikten sonra o belleği gösteren değişken kalmaz.
- `v.at(20)` boyu kontrol eder ve `std::out_of_range` atar. `v[20]` kontrol etmez.
- `weak_ptr` "anahtar" gibidir: `lock()` oda geri verildiyse boş döner.
- Dosya `unique_ptr` içinde tutulur; hata olsa da kapanır.

## Sık hatalar

- `make: command not found` → 1. adımdaki `make` kurulmamış.
- `g++: command not found` (Windows) → "MSYS2 UCRT64" terminalini açtığından emin ol.
- `guvenli_bellek.hpp: No such file` → klasörün tamamını indir.

## Neden önemli?

Geri verilmiş belleği kullanmaya devam etmek (use-after-free) ya da dizinin dışına yazmak, tarayıcı ve oyunlardaki en tehlikeli açıkların kaynaklarındandır. Kural: belleği elle değil akıllı işaretçiyle yönet, dizilere sınırı kontrol ederek eriş, derleyici uyarılarını açık tut.
