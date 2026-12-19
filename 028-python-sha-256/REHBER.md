# Python ile SHA-256 hesaplama aracı: kurulum ve çalıştırma

Bu araç zararsızdır: verdiğin dosyayı yalnızca okur, özetini hesaplar ve karşılaştırır. İnternete bağlanmaz, dosyayı değiştirmez. Yalnızca kendi cihazlarında ya da yazılı izinli ortamlarda kullan.

## 1. Python'ı kur
- Windows: python.org/downloads adresinden Python 3'ü indir. Kurulumda "Add python.exe to PATH" kutusunu işaretle.
- macOS: python.org/downloads ya da `brew install python`
- Linux (Debian/Ubuntu): `sudo apt install python3`

Kontrol et: `python --version` (macOS/Linux'ta `python3 --version`). Python 3.8 ve üstü yeter. Ek paket gerekmez; `hashlib` Python'la birlikte gelir.

## 2. Çalıştır
1. Kodu `ozet.py` adıyla kaydet, o klasörde terminal aç.
2. Bir dosyanın özetini al: `python ozet.py kurulum.exe`
3. Sitede yazan resmî özetle karşılaştır: `python ozet.py kurulum.exe RESMI_OZET`
   (RESMI_OZET yerine sitedeki 64 karakteri yapıştır; büyük/küçük harf fark etmez.)
4. Bir metinle dene: `python ozet.py --metin "merhaba"`, sonra tek harfi değiştirip tekrar çalıştır.

Dosya adında boşluk varsa tırnak içine al: `python ozet.py "kurulum dosyam.exe"`

## 3. Sonucu oku
```
dosya: kurulum.exe
özet : (64 karakter)
sonuç: AYNI (dosya değişmemiş)
```
- **AYNI**: elindeki dosya, sitenin özetini yayınladığı dosyayla aynı.
- **FARKLI**: dosya inerken bozulmuş ya da değiştirilmiş (ya da başka sürümün özetine bakıyorsun). Açma; sil, resmî siteden yeniden indir.
- Çıkış kodu: 0 sorun yok, 1 farklı, 2 dosya okunamadı ya da hatalı kullanım.

## 4. Kod nasıl çalışıyor?
- `hashlib.sha256()` özet nesnesini kurar; dosya 1 MB'lık parçalarla okunup `update` ile eklenir, böylece büyük dosyada bellek dolmaz.
- `hexdigest()` sonucu 64 onaltılık karakter olarak verir.

## Neyi söylemez?
- Özet virüs taramaz. Zararlı bir dosyanın da özeti vardır; "AYNI" yalnızca dosyanın değişmediğini gösterir.
- Özeti dosyayla aynı sahte siteden alırsan ikisi de sahte olabilir. Özeti resmî siteden al; varsa dijital imzayı da kontrol et.
