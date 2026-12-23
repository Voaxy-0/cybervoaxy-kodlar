/* guvenli_str.h - sınır kontrollü küçük string / girdi kütüphanesi (C11).
 * MIT Lisansı, CyberVoaxy.
 *
 * Ortak sözleşme:
 *  - Hedef boyutu (boy) her zaman bayt olarak ve sonlandırıcı dahil verilir.
 *  - boy > 0 ise hedef her durumda '\0' ile sonlanır.
 *  - Kırpma sessizce geçmez: GS_KIRPILDI döner.
 */
#ifndef GUVENLI_STR_H
#define GUVENLI_STR_H

#include <stddef.h>
#include <stdio.h>

typedef enum {
    GS_OK = 0,
    GS_KIRPILDI,     /* sonuç hedefe sığmadı, kırpıldı */
    GS_BITTI,        /* girdi sonu: okunacak satır yok */
    GS_HATA_ARG,     /* NULL işaretçi, sıfır boy, sonlandırıcısız hedef */
    GS_HATA_IO,      /* okuma hatası */
    GS_GECERSIZ,     /* biçim bozuk (sayı değil, satırda NUL baytı) */
    GS_ARALIK,       /* sayı izin verilen aralığın dışında */
    GS_TASMA         /* boyut çarpımı size_t'ye sığmıyor */
} gs_durum;

/* Durumun kısa Türkçe açıklaması. */
const char *gs_mesaj(gs_durum durum);

/* strlcpy benzeri. Kaynak ve hedef örtüşmemeli. */
gs_durum gs_kopyala(char *hedef, size_t boy, const char *kaynak);

/* strlcat benzeri. hedef, boy içinde sonlanmış olmalı; değilse GS_HATA_ARG.
 * Örtüşen tamponlar desteklenmez: kaynak, hedefin içini gösteremez. */
gs_durum gs_ekle(char *hedef, size_t boy, const char *kaynak);

/* Bir satır okur; satır sonunu (LF veya CRLF) atar. Sığmayan kısmı tüketir,
 * böylece sonraki okumaya karışmaz. uzunluk NULL olabilir. */
gs_durum gs_satir_oku(FILE *akis, char *hedef, size_t boy, size_t *uzunluk);

/* Onluk tam sayı ayrıştırır. Boşluk, ek karakter ve boş metin kabul edilmez.
 * *sonuc yalnızca GS_OK durumunda değişir. */
gs_durum gs_sayi_ayristir(const char *metin, long en_az, long en_cok, long *sonuc);

/* adet * boyut; taşarsa GS_TASMA ve *sonuc değişmez. */
gs_durum gs_carp(size_t adet, size_t boyut, size_t *sonuc);

/* Taşma kontrollü, sıfırlanmış dizi. Taşma, sıfır boy veya bellek
 * yetersizliğinde NULL. free() ile bırakılır. */
void *gs_dizi_ayir(size_t adet, size_t boyut);

#endif
