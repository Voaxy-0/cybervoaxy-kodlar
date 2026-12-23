# C ile güvenli girdi okuma: adım adım

Bu örnek zararsızdır: yalnızca klavyeden yazdığını okur ve kutunun boyunu aşan kısmı almaz. Kendi bilgisayarında dene.

## 1. Araçları kur

**Windows (MSYS2)**
1. msys2.org adresinden MSYS2'yi kur.
2. Başlat menüsünden "MSYS2 UCRT64" terminalini aç.
3. `pacman -S mingw-w64-ucrt-x86_64-gcc make` yaz.

**Windows (WSL, sanitizer için önerilir)**
1. PowerShell'i yönetici olarak aç, `wsl --install` yaz, bilgisayarı yeniden başlat.
2. Açılan Ubuntu'da `sudo apt update && sudo apt install build-essential` yaz.

**Linux (Debian/Ubuntu):** `sudo apt install build-essential`

**macOS:** `xcode-select --install` (clang ve make gelir).

Kontrol et: `gcc --version` ve `make --version`

## 2. Derle

1. Klasörün tamamını indir (tek dosya yetmez).
2. Klasörün içinde terminal aç. MSYS2'de `C:\Kodlar` klasörü `/c/Kodlar` diye yazılır.
3. `make` yaz.

Uyarılar açık ve hata sayılır (`-Werror`): uyarı varsa program derlenmez.

`make` olmadan: `gcc -Wall -Wextra -o guvenli guvenli.c guvenli_str.c`

## 3. İlk çalıştırma

- Windows: `./guvenli.exe` · Linux/macOS: `./guvenli`
- Kısa bir ad yaz: `Merhaba, Ali`
- 20 harf yaz: `Uyari: girdi uzundu, ilk 9 harf alindi.` ve ardından yalnızca ilk 9 harf.

Alt komutları dene:

```sh
./guvenli --help
./guvenli sayi 123
./guvenli sayi 12abc
./guvenli carp 18446744073709551615 16
./guvenli yaz '%x %x %n'
```

## 4. Sonucu okuma

- `Sonuc:` / `Sayi:` / `Toplam:` → girdi kabul edildi.
- `Uyari: ... kirpildi` → sığmayan kısım atıldı.
- `Reddedildi:` → girdi güvenli değil, hiç kullanılmadı.
- Son komutun çıkış kodunu görmek için: `echo $?` (0 sorun yok, 1 bulgu, 2 kullanım/okuma hatası).

## 5. Testler ve sanitizer

```sh
make test       # her test PASS ya da FAIL yazar
make sanitize   # Linux, macOS, WSL
```

**Sanitizer ne yapar?** Programı ek denetçilerle derler. AddressSanitizer dizinin dışına okuma/yazmayı, geri verilmiş belleği kullanmayı ve (Linux'ta) bellek sızıntısını; UndefinedBehaviorSanitizer işaretli sayı taşması gibi tanımsız davranışları çalışma anında yakalar, yerini gösterip programı durdurur. Yalnızca çalışan kod yolunu denetler; "her şey güvenli" demek değildir. MinGW'de bulunmadığı için Windows'ta WSL kullan.

## 6. Kod nasıl çalışıyor?

- `char kutu[10];` 10 baytlık kutu: 9 harf + sonlandırıcı `\0`.
- `fgets(kutu, sizeof kutu, stdin)` kutunun boyunu bilir, fazlasını almaz.
- Fazla kalan harfler okunup atılır, sonraki girdiye karışmaz.
- Yazdığın metin asla biçim dizesi olmaz; kontrol karakterleri (ör. terminal renk kodları) ekrana `?` olarak basılır.

## Sık hatalar

- `make: command not found` → 1. adımdaki `make` kurulmamış.
- `gcc: command not found` (Windows) → "MSYS2 UCRT64" terminalini açtığından emin ol.
- `undefined reference to gs_...` → derlerken `guvenli_str.c` dosyasını da ver.
- Türkçe harfler 2 bayt yer kaplar; kutu dolarken son harf yarım görünebilir.

## Neden önemli?

Boyutu kontrol etmeyen bir okuma, kutudan fazlasını yan belleğe yazar; buna bellek taşması (buffer overflow) denir. Kural: boyutu her zaman kendin sınırla, derleyici uyarılarını açık tut.
