# Python ile IP adresi analiz aracı: kurulum ve çalıştırma

Bu araç zararsızdır: yalnızca yazdığın adresi inceler. İnternete bağlanmaz, konum sorgulamaz, kimseyi izlemez. Yalnızca kendi cihazlarında ya da yazılı izinli ortamlarda kullan.

## 1. Python'ı kur
- Windows: python.org/downloads adresinden Python 3'ü indir. Kurulumda "Add python.exe to PATH" kutusunu işaretle.
- macOS: python.org/downloads ya da `brew install python`
- Linux (Debian/Ubuntu): `sudo apt install python3`

Kontrol et: `python --version` (macOS/Linux'ta `python3 --version`). Python 3.8 ve üstü yeter. Ek paket gerekmez; `ipaddress` Python'la birlikte gelir.

## 2. Çalıştır
1. Kodu `ip_analiz.py` adıyla kaydet.
2. Dosyanın olduğu klasörde terminal aç.
3. Bir ya da birkaç adres ver:
   `python ip_analiz.py 192.168.1.10 8.8.8.8`
   Adres vermezsen program sorar: `IP adresi:`
4. Bir ağı da inceleyebilirsin: `python ip_analiz.py 192.168.1.0/24`

## 3. Sonucu oku
```
adres   : 192.168.1.10
sürüm   : IPv4
tür     : ÖZEL (ev ya da şirket içi ağ, internetten görünmez)
ağ (/24): 192.168.1.0/24
```
- **sürüm**: IPv4 (dört sayı, noktalı) ya da IPv6 (iki nokta üst üsteli, uzun).
- **tür**:
  - ÖZEL: modeminin evde dağıttığı adres (192.168..., 10..., 172.16-31...). İnternetten doğrudan görünmez.
  - GENEL: internette herkesin gördüğü adres. Girdiğin siteler bunu görür; kabaca şehrini ve internet şirketini ele verebilir.
  - GERİ DÖNÜŞ: 127.0.0.1, cihazın kendisi.
  - BAĞLANTI-YEREL: yalnızca aynı kablo ya da Wi-Fi içinde geçerli adres.
  - ÖZEL KULLANIM: test, belgeleme ya da operatör ağına ayrılmış adres.
- **ağ (/24)**: aynı ev ağındaki cihazların ortak bloğu. Modemin cihaz listesinde bu bloğun dışında ya da tanımadığın bir cihaz görürsen incele.

## 4. Kod nasıl çalışıyor?
- `ipaddress.ip_address("192.168.1.10")` metni adres nesnesine çevirir; geçersizse `ValueError` verir, program "geçersiz adres" yazar.
- `ip.version` sürümü, `ip.is_global`, `ip.is_loopback`, `ip.is_link_local` gibi alanlar türü söyler.
- Ev ve şirket ağı blokları (RFC 1918 ve IPv6 fc00::/7) kodda listelenir; adres bunlardan birindeyse ÖZEL sayılır.

## Güvenlikte ne işe yarar?
- Modemin bağlı cihaz listesinde yabancı bir adresi fark edersin.
- Paylaştığın bir ekran görüntüsünde genel adresin görünüyorsa gizlersin.
- Kafe ya da otel ağında yanındakilerle aynı özel ağda olduğunu anlarsın: dosya paylaşımını kapat.

Korunma: modeminin cihaz listesine ara sıra bak, halka açık ağda dosya paylaşımını kapat, modeminin varsayılan şifresini değiştir.
