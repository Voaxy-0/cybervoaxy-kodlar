# Python ile SHA-256 hesaplama aracı: kurulum ve çalıştırma

Bu araç zararsızdır: verdiğin dosyaları yalnızca okur. İnternete bağlanmaz, incelediği dosyaları değiştirmez (yalnızca sen istersen manifest dosyası yazar). Yalnızca kendi cihazlarında ya da yazılı izinli ortamlarda kullan.

## 1. Python'ı kur
- Windows: python.org/downloads adresinden Python 3'ü indir. Kurulumda "Add python.exe to PATH" kutusunu işaretle.
- macOS: python.org/downloads ya da `brew install python`
- Linux (Debian/Ubuntu): `sudo apt install python3`

Kontrol et: `python --version` (macOS/Linux'ta `python3 --version`). Python 3.9 ve üstü gerekir. Ek paket yok.

## 2. Videodaki kullanım
1. Bu klasörün tamamını indir. `ozet.py` ile `ozetleme.py` yan yana durmalı.
2. O klasörde terminal aç.
3. İndirdiğin dosyanın özetini al: `python ozet.py kurulum.exe`
4. Sitede yazan resmî özetle karşılaştır: `python ozet.py kurulum.exe RESMI_OZET`
   (RESMI_OZET yerine sitedeki 64 karakteri yapıştır; büyük/küçük harf fark etmez.)

Dosya başka klasördeyse yolunu yaz; boşluk varsa tırnak içine al: `python ozet.py "C:/indirilenler/kurulum dosyam.exe"`

## 3. Sonucu oku
```
dosya: kurulum.exe
özet : (64 karakter)
sonuç: AYNI (dosya değişmemiş)
```
- **AYNI**: elindeki dosya, sitenin özetini yayınladığı dosyayla aynı.
- **FARKLI**: dosya inerken bozulmuş ya da değiştirilmiş (ya da başka sürümün özetine bakıyorsun). Açma; sil, resmî siteden yeniden indir.
- Çıkış kodu: 0 sorun yok, 1 farklı, 2 dosya okunamadı ya da hatalı kullanım, 130 Ctrl+C.

## 4. Site bir SHA256SUMS dosyası veriyorsa
Listeyi dosyanın yanına indir ve yalnızca kendi dosyanı kontrol ettir:
```
python ozet.py verify kurulum.iso --checksums SHA256SUMS
```
Listedeki bütün dosyalar sende varsa: `python ozet.py verify --checksums SHA256SUMS`

Site SHA-512 ya da başka bir özet veriyorsa: `python ozet.py verify kurulum.iso OZET` (tür uzunluktan anlaşılır).

## 5. Klasörünün değişip değişmediğini izle
Bugün fotoğrafını çek (manifest):
```
python ozet.py manifest create Belgeler -o belgeler.sha256
```
Sonra istediğin zaman karşılaştır:
```
python ozet.py manifest verify Belgeler belgeler.sha256
```
- **DEĞİŞTİ**: içeriği farklı. **EKSİK**: silinmiş ya da adı değişmiş. **YENİ**: sonradan eklenmiş.
- Manifesti başka bir yerde (ör. ayrı bir USB) sakla; klasörü değiştiren biri manifesti de değiştirebilir.
- Bazı dosyaları saymak istemiyorsan iki komuta da aynı şeyi ekle: `--exclude "*.log"`

İki klasörü doğrudan karşılaştırmak (ör. asıl ve yedek): `python ozet.py compare Belgeler Yedek`

## 6. Kendin dene
1. `python ozet.py --metin "merhaba"`, sonra tek harfi değiştirip tekrar çalıştır.
2. Bir deneme klasörü aç, manifest çıkar, bir dosyayı değiştir ve doğrula.

## Sık hatalar
- `python` tanınmıyor: Python'ı PATH'e ekleyerek kur, ya da Windows'ta `py`, macOS/Linux'ta `python3` yaz.
- `No module named 'ozetleme'`: `ozetleme.py` dosyası `ozet.py` yanında değil.
- "64 karakter olmalı": özeti eksik kopyaladın ya da sitedeki özet SHA-256 değil; `verify` komutunu dene.
- "bir klasör": klasör için `python ozet.py hash KLASOR` ya da `manifest` komutlarını kullan.
- "zaten var": manifestin üzerine yazmak için `--force` ekle. Dikkat: eski kayıt silinir.

## Kod nasıl çalışıyor?
- `ozetleme.py`: dosyayı 1 MB'lık tamponla okuyup `hashlib` ile özetler (büyük dosyada bellek dolmaz), listeleri okur, klasörü gezer.
- `ozet.py`: komutları alır ve sonucu yazar.
- Testler: `python -m unittest discover -s tests -v`

## Neyi söylemez?
- Özet virüs taramaz. Zararlı bir dosyanın da özeti vardır; "AYNI" yalnızca dosyanın değişmediğini gösterir.
- Özeti dosyayla aynı sahte siteden alırsan ikisi de sahte olabilir. Özeti resmî siteden al; varsa dijital imzayı da kontrol et.
