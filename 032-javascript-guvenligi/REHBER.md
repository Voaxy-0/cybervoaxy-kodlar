# Rehber
1. **İndirme:** Klasörü bilgisayarına indir. Ek kurulum gerekmez, bir tarayıcı yeterli.
2. **Çalıştırma:** `index.html` dosyasını tarayıcıda aç.
3. **Deneme:** Kutuya `<b>merhaba</b>` yaz ve "Yorumu ekle" düğmesine bas.
4. **Sonucu okuma:** Ekranda kalın "merhaba" değil, yazdığın metnin aynısı görünür. Tarayıcı gelen yazıyı kod olarak yorumlamamıştır.

## Kendi projende
- Kullanıcı yazısını `textContent` ile göster; `innerHTML` ile ekleme.
- HTML'e izin vermen gerekiyorsa bakımı süren bir temizleme kütüphanesi (ör. DOMPurify) kullan.
- Sunucuda da çıktıyı bağlamına göre kodla, oturum çerezlerini `HttpOnly` yap, içerik güvenlik politikası (CSP) ekle.

Bu örnek veriyi kaydetmez ve internete göndermez. Yalnızca kendi cihazlarında ya da yazılı izinli ortamlarda dene.
