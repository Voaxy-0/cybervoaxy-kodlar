# C++ ile güvenli bellek yönetimi: kurulum ve çalıştırma

Bu örnek zararsızdır: yalnızca kendi ayırdığı küçük bir belleği kullanır ve sınır dışı bir erişimi yakalar. Kendi bilgisayarında dene.

## 1. Derleyiciyi kur
- Windows: msys2.org adresinden MSYS2'yi kur. "MSYS2 UCRT64" terminalinde `pacman -S mingw-w64-ucrt-x86_64-gcc` yaz (g++ de gelir).
- macOS: terminalde `xcode-select --install` yaz (clang++ gelir, `g++` komutu da çalışır).
- Linux (Debian/Ubuntu): `sudo apt install build-essential`

Kontrol et: `g++ --version`

## 2. Derle
1. Kodu `guvenli_bellek.cpp` adıyla kaydet.
2. Dosyanın olduğu klasörde terminal aç.
3. Uyarıları açarak derle: `g++ -std=c++17 -Wall -Wextra -o guvenli_bellek guvenli_bellek.cpp`

Uyarı çıkarsa görmezden gelme, düzelt. Bu örnek uyarısız derlenir.

## 3. Çalıştır
- Windows: `guvenli_bellek.exe`  ·  macOS/Linux: `./guvenli_bellek`

Beklenen çıktı:
```
Oda acildi, ilk deger: 42
Oda kapandi, bellek kendiliginden geri verildi.
Sinir disi erisim yakalandi, tasma yok.
```

## 4. Kod nasıl çalışıyor?
- `std::make_unique<int[]>(10)` 10 sayılık bir bellek ("oda") ayırır. Süslü parantezli blok bitince bellek kendiliğinden geri verilir; `delete` yazmayı unutma ya da iki kez yazma derdi olmaz.
- Blok bittikten sonra o belleği gösteren bir değişken kalmaz. Böylece geri verilmiş belleği yanlışlıkla kullanma (use-after-free) hatası yapılamaz.
- `v.at(20)` dizinin boyunu kontrol eder; 10 elemanlı dizide 20. sıra olmadığı için `std::out_of_range` hatası atar, program bunu yakalar. `v[20]` ise kontrol etmez ve dizinin dışına yazar.

## Neden önemli?
C++ hızlıdır çünkü belleği sana bırakır. Geri verilmiş belleği kullanmaya devam etmek ya da dizinin dışına yazmak, tarayıcı ve oyunlardaki en tehlikeli açıkların kaynağıdır. Kural: belleği elle değil akıllı işaretçiyle yönet, dizilere sınırı kontrol ederek eriş, derleyici uyarılarını açık tut.
