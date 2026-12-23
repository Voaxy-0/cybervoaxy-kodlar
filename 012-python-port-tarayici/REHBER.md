# Python ile port tarayıcı: adım adım rehber

Yalnızca **kendi cihazlarında** ya da **yazılı izin aldığın** ortamlarda kullan.
Port, cihazının kapısıdır. Bu araç kapılara sırayla bağlanmayı dener; cevap veren
kapı açıktır. İçeri girmez, veri göndermez.

## 1. Python'ı kur
- Windows: python.org/downloads adresinden indir. Kurulumun ilk ekranında "Add python.exe to PATH" kutusunu işaretle.
- macOS: python.org/downloads adresinden indir ve kur.
- Linux: çoğu dağıtımda hazır gelir.

Kontrol et: terminale `python --version` yaz (macOS ve Linux'ta `python3 --version`). 3.9 ya da üstü olmalı.
`pip install` gerekmez.

## 2. Kodu indir
`012-python-port-tarayici` klasörünün **tamamını** indir. `tarayici.py` yanındaki
`portlar.py`, `hedef.py`, `motor.py` ve `rapor.py` dosyalarını kullanır; tek başına çalışmaz.
Sonra bu klasörde terminal aç.

## 3. Önce kendi bilgisayarını tara
```
python tarayici.py
```

## 4. Modemini tara
Modemin adresini bul:
- Windows: `ipconfig` yaz, "Varsayılan Ağ Geçidi" satırına bak.
- macOS: `route -n get default` yaz, "gateway" satırına bak.
- Linux: `ip route` yaz, "default via" satırına bak.

```
python tarayici.py 192.168.1.1
```
Araç "Senin cihazın mı?" diye sorar. Modem seninse `evet` yaz.
(İş yeri, okul, otel ya da kafe ağındaki cihazlar senin değildir; tarama.)

## 5. Sonucu oku
| Durum | Anlamı |
|---|---|
| AÇIK | O kapıda çalışan bir servis var. |
| kapalı | Cihaz cevap verdi ama o kapıda servis yok. |
| filtreli | Hiç cevap gelmedi (güvenlik duvarı ya da kapalı cihaz). |

Her açık kapı tehlikeli değildir. Modemde 53 (DNS) ve 80/443 (yönetim paneli) açık olması olağandır.
Servis adı port numarasından tahmin edilir; kesin bilgi değildir.

## 6. Gereksiz servisi kapat
Sıra şu: **ne işe yaradığını öğren → kullanmıyorsan kapat → tekrar tara.**

- **23 (Telnet), 21 (FTP):** Modem arayüzünde "Uzaktan yönetim", "Telnet" ya da "FTP/USB paylaşımı" ayarını kapat.
- **445 / 139 (dosya paylaşımı):** Windows'ta paylaşım kullanmıyorsan Ayarlar > Ağ ve İnternet > Gelişmiş paylaşım ayarlarından kapat.
- **3389 (Uzak Masaüstü):** Ayarlar > Sistem > Uzak Masaüstü'nden kapat.
- **5900 (VNC), 6379 (Redis) ve veritabanı portları:** kullanmıyorsan programı kapat ya da kaldır; asla internete açma.
- Modemde ayrıca: yönetici şifresini değiştir, yazılımı güncelle, gereksiz port yönlendirmelerini ve UPnP'yi kapat.

Ne olduğunu bilmediğin bir ayarı kapatmadan önce araştır. Sonra aynı komutu tekrar çalıştırıp kapandığını doğrula.

## Faydalı seçenekler
```
python tarayici.py 192.168.1.1 --top                  # yaygın 100 port
python tarayici.py 192.168.1.1 -p 1-1024 --hepsi      # aralık, hepsini göster
python tarayici.py --top --csv --cikti rapor.csv      # raporu dosyaya yaz
python tarayici.py 192.168.1.1 --kapsam kapsam.txt    # yalnızca listedeki hedefler
```
`kapsam.txt` içine her satıra bir izinli adres ya da ağ yaz (ör. `192.168.1.0/24`).
Bütün ev ağı için `192.168.1.0/24` hedefini kullanabilirsin (en fazla /24).

## Sık hatalar
- **"onay verilmedi"**: soruya `evet` yaz ya da cihaz seninse komuta `--izinliyim` ekle.
- **"genel (internet) adresi"**: yazdığın adres ev ağında değil. Yalnızca sana aitse ya da yazılı iznin varsa `--izinliyim` kullan.
- **Her şey "filtreli"**: adres yanlış, cihaz kapalı ya da güvenlik duvarı engelliyor.
- **"ModuleNotFoundError"**: dosyaların hepsi aynı klasörde değil.
- **`python` bulunamadı**: kurulumda PATH kutusunu işaretle ya da Windows'ta `py` yaz.

## Kod nasıl çalışıyor?
`socket.create_connection` bir kapıya tam TCP bağlantısı kurmayı dener. Kurulursa kapı açıktır ve
hemen kapatılır; reddedilirse kapalıdır; süre dolarsa filtrelidir. `motor.py` bunu aynı anda birkaç
kapı için yapar ve saniyedeki bağlantı sayısını sınırlar.
