/* guvenli_str.c - MIT Lisansı, CyberVoaxy. Sözleşme: guvenli_str.h */
#include "guvenli_str.h"

#include <errno.h>
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

const char *gs_mesaj(gs_durum durum) {
    switch (durum) {
    case GS_OK:       return "tamam";
    case GS_KIRPILDI: return "kirpildi";
    case GS_BITTI:    return "girdi bitti";
    case GS_HATA_ARG: return "gecersiz arguman";
    case GS_HATA_IO:  return "okuma hatasi";
    case GS_GECERSIZ: return "gecersiz bicim";
    case GS_ARALIK:   return "aralik disi";
    case GS_TASMA:    return "boyut tasmasi";
    }
    return "bilinmeyen durum";
}

gs_durum gs_kopyala(char *hedef, size_t boy, const char *kaynak) {
    if (hedef == NULL || boy == 0)
        return GS_HATA_ARG;
    if (kaynak == NULL) {
        hedef[0] = '\0';
        return GS_HATA_ARG;
    }
    size_t n = strlen(kaynak);
    size_t al = n < boy ? n : boy - 1;
    memcpy(hedef, kaynak, al);
    hedef[al] = '\0';
    return n < boy ? GS_OK : GS_KIRPILDI;
}

gs_durum gs_ekle(char *hedef, size_t boy, const char *kaynak) {
    if (hedef == NULL || kaynak == NULL || boy == 0)
        return GS_HATA_ARG;
    /* strlen yerine memchr: sonlandırıcı yoksa kutunun dışını okumayız. */
    const char *son = memchr(hedef, '\0', boy);
    if (son == NULL)
        return GS_HATA_ARG;
    size_t dolu = (size_t)(son - hedef);
    return gs_kopyala(hedef + dolu, boy - dolu, kaynak);
}

gs_durum gs_satir_oku(FILE *akis, char *hedef, size_t boy, size_t *uzunluk) {
    if (uzunluk != NULL)
        *uzunluk = 0;
    if (hedef == NULL || boy == 0)
        return GS_HATA_ARG;
    hedef[0] = '\0';
    if (akis == NULL)
        return GS_HATA_ARG;

    size_t n = 0;
    int kirpildi = 0, nul_var = 0, okundu = 0;
    int c;
    while ((c = getc(akis)) != EOF) {
        okundu = 1;
        if (c == '\n')
            break;
        if (c == '\r') {                 /* CRLF: '\r' veriden sayılmaz */
            int sonraki = getc(akis);
            if (sonraki == '\n' || sonraki == EOF)
                break;
            ungetc(sonraki, akis);
        }
        if (c == '\0')
            nul_var = 1;
        if (n + 1 < boy)
            hedef[n++] = (char)c;
        else
            kirpildi = 1;                /* okumaya devam: satırı tüket */
    }
    hedef[n] = '\0';

    if (ferror(akis)) {
        hedef[0] = '\0';
        return GS_HATA_IO;
    }
    if (!okundu)
        return GS_BITTI;
    if (nul_var) {                       /* "ali\0gizli" gibi girdiyi reddet */
        hedef[0] = '\0';
        return GS_GECERSIZ;
    }
    if (uzunluk != NULL)
        *uzunluk = n;
    return kirpildi ? GS_KIRPILDI : GS_OK;
}

gs_durum gs_sayi_ayristir(const char *metin, long en_az, long en_cok, long *sonuc) {
    if (metin == NULL || sonuc == NULL || en_az > en_cok)
        return GS_HATA_ARG;
    /* strtol baştaki boşluğu atlar; biz kabul etmiyoruz. */
    const char *p = metin;
    if (*p == '+' || *p == '-')
        p++;
    if (*p < '0' || *p > '9')
        return GS_GECERSIZ;

    char *son = NULL;
    errno = 0;
    long deger = strtol(metin, &son, 10);
    if (*son != '\0')
        return GS_GECERSIZ;
    if (errno == ERANGE || deger < en_az || deger > en_cok)
        return GS_ARALIK;
    *sonuc = deger;
    return GS_OK;
}

gs_durum gs_carp(size_t adet, size_t boyut, size_t *sonuc) {
    if (sonuc == NULL)
        return GS_HATA_ARG;
    if (boyut != 0 && adet > SIZE_MAX / boyut)
        return GS_TASMA;
    *sonuc = adet * boyut;
    return GS_OK;
}

void *gs_dizi_ayir(size_t adet, size_t boyut) {
    size_t toplam = 0;
    if (gs_carp(adet, boyut, &toplam) != GS_OK || toplam == 0)
        return NULL;
    return calloc(1, toplam);
}
