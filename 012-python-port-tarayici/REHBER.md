# Python ile port tarayıcı: kurulum ve çalıştırma

Yalnızca kendi cihazlarında ya da yazılı izinli ortamlarda kullan.

## 1. Python'ı kur
- Windows: python.org/downloads adresinden indir. Kurulumun ilk ekranında "Add python.exe to PATH" kutusunu işaretle.
- macOS: python.org/downloads adresinden indir ve kur.
- Linux: çoğu dağıtımda hazır gelir.

Kontrol et: terminale `python --version` yaz (macOS ve Linux'ta `python3 --version`).

## 2. socket kütüphanesi
Ayrıca indirmen gerekmez. `socket` Python ile birlikte gelir, `pip install` yapma.

## 3. Kodu çalıştır
1. Kodu `tarayici.py` adıyla kaydet.
2. Dosyanın olduğu klasörde terminal aç.
3. Kendi bilgisayarını tara: `python tarayici.py`
4. Kendi modemini tara: `python tarayici.py 192.168.1.1`

Modeminin adresi farklı olabilir. Windows'ta `ipconfig` yaz, "Varsayılan Ağ Geçidi" satırına bak.

## 4. Sonucu oku
- AÇIK: o kapıda çalışan bir servis var. Her açık kapı tehlikeli değildir, örneğin modemde 53 ve 80 açık olabilir.
- 23 (Telnet) açıksa ve kullanmıyorsan modem ayarlarından kapat.
- Kapalı: bağlantı kabul edilmedi ya da cevap gelmedi.

## Kod nasıl çalışıyor?
`connect_ex` bir kapıya bağlanmayı dener. 0 dönerse bağlantı kurulmuştur, yani kapı açıktır. Kod bunu listedeki her kapı için sırayla yapar.
