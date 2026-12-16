# C ile güvenli girdi okuma: kurulum ve çalıştırma

Bu örnek zararsızdır: yalnızca klavyeden ad okur ve kutunun boyunu aşan kısmı almaz. Kendi bilgisayarında dene.

## 1. Derleyiciyi kur
- Windows: msys2.org adresinden MSYS2'yi kur. "MSYS2 UCRT64" terminalinde `pacman -S mingw-w64-ucrt-x86_64-gcc` yaz.
- macOS: terminalde `xcode-select --install` yaz (clang gelir, `gcc` komutu da çalışır).
- Linux (Debian/Ubuntu): `sudo apt install build-essential`

Kontrol et: `gcc --version`

## 2. Derle
1. Kodu `guvenli.c` adıyla kaydet.
2. Dosyanın olduğu klasörde terminal aç.
3. Uyarıları açarak derle: `gcc -Wall -Wextra -o guvenli guvenli.c`

Uyarı çıkarsa görmezden gelme, düzelt. Bu örnek uyarısız derlenir.

## 3. Çalıştır
- Windows: `guvenli.exe`  ·  macOS/Linux: `./guvenli`
- Kısa bir ad yaz: `Merhaba, Ali`
- 20 harflik bir şey yaz: `Uyari: girdi uzundu, ilk 9 harf alindi.` ve ardından yalnızca ilk 9 harf.

## 4. Kod nasıl çalışıyor?
- `char kutu[10];` 10 baytlık bir kutu ayırır (9 harf + sonlandırıcı `\0`).
- `fgets(kutu, sizeof kutu, stdin)` kutunun boyunu bilir ve fazlasını almaz. Bellek taşması olmaz.
- Fazla kalan harfler okunup atılır, programın sonraki girdisine karışmaz.

## Neden önemli?
C, dizinin boyunu senin yerine kontrol etmez. Boyutu kontrol etmeyen bir okuma, kutudan fazlasını yan belleğe yazar; buna bellek taşması (buffer overflow) denir. Kural: boyutu her zaman kendin sınırla, derleyici uyarılarını açık tut.
