# Python ile IP adresi analiz aracı: adım adım rehber

Bu araç zararsızdır: yalnızca verdiğin metni inceler. İnternete bağlanmaz, konum sorgulamaz, kimseyi izlemez. Yalnızca kendi cihazlarında ve kayıtlarında ya da yazılı izinli ortamlarda kullan.

## 1. Kurulum
- Windows: python.org/downloads adresinden Python 3'ü indir. Kurulumda "Add python.exe to PATH" kutusunu işaretle.
- macOS: python.org/downloads ya da `brew install python`
- Linux (Debian/Ubuntu): `sudo apt install python3`

Kontrol et: `python --version` (macOS/Linux'ta `python3 --version`). 3.9 ve üstü gerekir. Ek paket yok.

Bu klasörün **tamamını** indir (tek dosya yetmez: `ip_analiz.py` yanındaki diğer `.py` dosyalarını kullanır). Sonra klasörün içinde terminal aç.

## 2. İlk çalıştırma
```
python ip_analiz.py 192.168.1.10
```
```
adres            : 192.168.1.10
sürüm            : IPv4
tür              : ÖZEL (ev ya da şirket içi ağ, internetten görünmez)
dayanak          : RFC 1918
genel mi         : hayır
ağ (/24)         : 192.168.1.0/24
```

## 3. Kendi IP adresini incele
1. Cihazının adresini bul: Windows `ipconfig`, Linux `ip addr`, macOS `ifconfig`.
2. Gördüğün adresi ver: `python ip_analiz.py <adresin>`
3. Modem arayüzündeki "WAN" (internet) adresine de bak. Araç bunu senin yerine öğrenmez, çünkü internete çıkmaz.
   - **GENEL**: internette herkesin gördüğü adres.
   - **OPERATÖR NAT (CGNAT)**: internet sağlayıcın bu adresi başka abonelerle paylaşımlı bir yapıda kullanıyor; dışarıdan sana doğrudan erişilemez.

## 4. Sonucu okuma
| Tür | Anlamı |
|---|---|
| ÖZEL | modemin evde dağıttığı adres (192.168..., 10..., 172.16-31...) |
| GENEL | internette görünen adres; kabaca şehrini ve internet şirketini ele verebilir |
| GERİ DÖNÜŞ | 127.0.0.1 ya da ::1, cihazın kendisi |
| BAĞLANTI-YEREL | yalnızca aynı kablo/Wi-Fi içinde geçerli |
| BELGELEME | yalnızca örnek metinlerde kullanılır (192.0.2..., 2001:db8::) |

Ağ da inceleyebilirsin: `python ip_analiz.py 192.168.1.0/24` (ağ adresi, yayın adresi, maske, kaç cihaz sığar).

## 5. Modemdeki cihaz listesini kontrol et
1. Modem arayüzüne gir (adres genellikle 192.168.1.1; modemin etiketinde yazar).
2. "Bağlı cihazlar" listesini kopyalayıp `cihazlar.txt` adlı bir dosyaya yapıştır.
3. Çalıştır: `python ip_analiz.py log cihazlar.txt --ust 0`
4. Listede tanımadığın cihaz var mı bak. Araç cihazın kime ait olduğunu bilemez; adı ve MAC adresini modemden kontrol et.

Tek bir adresin ev ağında olup olmadığını sormak için:
```
python ip_analiz.py icinde 192.168.1.57 192.168.1.0/24
```

## 6. Örnek log'u özetle
`ornek/erisim.log` uydurma bir web sunucusu kaydıdır.
```
python ip_analiz.py log ornek/erisim.log
```
En üstte `203.0.113.45` çıkar: çok sayıda istek atan adres. Kendi ağını saymamak için `--haric 10.0.0.0/8`, yalnızca 20 ve üstünü görmek için `--min-sayi 20` ekle.

Örnekteki adresler "belgeleme" adresi olduğu için `--yalniz-genel` tek başına boş liste verir. Alıştırma için:
```
python ip_analiz.py log ornek/erisim.log --yalniz-genel --belgeleme-genel
```
Gerçek loglarda `--belgeleme-genel` kullanma.

## 7. İzin ve blok listeni temizle
```
python ip_analiz.py ozetle -f ornek/blok_listesi.txt --karsi ornek/izin_listesi.txt
```
Bitişik ağlar birleşir, tekrarlar gösterilir, hem engellediğin hem izin verdiğin adresler "KARŞI LİSTEYLE KESİŞİYOR" diye işaretlenir.

## 8. Kod nasıl çalışıyor?
Videodaki üç satır işin özüdür:
```python
import ipaddress
ip = ipaddress.ip_address("192.168.1.10")
print(ip.version, ip.is_global)
```
Araç bunun üzerine kendi tür tablosunu (`siniflandirma.py`), ağ hesaplarını (`ag_islemleri.py`) ve log taramasını (`log_tarama.py`) ekler.

## Sık hatalar
- `python` bulunamadı: Windows'ta `py ip_analiz.py ...`, macOS/Linux'ta `python3` dene.
- `ModuleNotFoundError`: klasördeki `.py` dosyalarının hepsi yan yana olmalı.
- `geçersiz adres`: her bölüm 0-255 arasında olmalı ve başında sıfır olmamalı (`192.168.001.010` kabul edilmez).
- `okunamadı`: dosya adını ve klasörü kontrol et.
- Tüm seçenekler: `python ip_analiz.py --help` ya da `python ip_analiz.py log --help`

## Korunma
Modeminin cihaz listesine ara sıra bak, halka açık ağda dosya paylaşımını kapat, modeminin varsayılan şifresini değiştir.
