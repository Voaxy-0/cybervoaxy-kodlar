/* Birim testleri. Güvensiz davranış çalıştırılmaz: her test yalnızca
 * kütüphanenin sınır içinde kaldığını doğrular. MIT, CyberVoaxy. */
#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "guvenli_str.h"

static int gecen, kalan;

static void kontrol(int kosul, const char *ad) {
    printf("%s %s\n", kosul ? "PASS" : "FAIL", ad);
    if (kosul)
        gecen++;
    else
        kalan++;
}

/* MinGW'de tmpfile() C:\\ köküne yazmaya çalıştığı için çalışma klasöründe
 * sabit adlı geçici bir dosya kullanılır; testlerin sonunda silinir. */
#define GECICI "test_girdi.tmp"

/* Verilen baytları geçici bir akışa yazar ve başa sarar. */
static FILE *akis(const char *veri, size_t n) {
    FILE *f = fopen(GECICI, "wb+");
    if (f == NULL || fwrite(veri, 1, n, f) != n) {
        perror(GECICI);
        exit(2);
    }
    rewind(f);
    return f;
}
#define AKIS(s) akis(s, sizeof(s) - 1)

static void test_kopyala_ekle(void) {
    /* Kutunun iki yanına nöbetçi: taşma olsaydı bozulurdu. */
    struct { char once[4]; char kutu[10]; char sonra[4]; } y;
    memset(&y, 'X', sizeof y);

    kontrol(gs_kopyala(y.kutu, sizeof y.kutu, "Ali") == GS_OK &&
            strcmp(y.kutu, "Ali") == 0, "kopyala: kisa metin");
    kontrol(gs_kopyala(y.kutu, sizeof y.kutu, "123456789") == GS_OK &&
            strcmp(y.kutu, "123456789") == 0, "kopyala: tam sigan (9 harf)");
    kontrol(gs_kopyala(y.kutu, sizeof y.kutu, "1234567890") == GS_KIRPILDI &&
            strcmp(y.kutu, "123456789") == 0, "kopyala: bir fazla kirpilir");
    kontrol(gs_kopyala(y.kutu, sizeof y.kutu, "ABCDEFGHIJKLMNOPQRST") == GS_KIRPILDI &&
            memcmp(y.once, "XXXX", 4) == 0 && memcmp(y.sonra, "XXXX", 4) == 0,
            "kopyala: 20 harf komsu bellege dokunmaz");
    kontrol(gs_kopyala(y.kutu, 1, "a") == GS_KIRPILDI && y.kutu[0] == '\0',
            "kopyala: boy 1");
    kontrol(gs_kopyala(y.kutu, 0, "a") == GS_HATA_ARG &&
            gs_kopyala(NULL, 4, "a") == GS_HATA_ARG, "kopyala: boy 0 ve NULL hedef");
    kontrol(gs_kopyala(y.kutu, sizeof y.kutu, NULL) == GS_HATA_ARG && y.kutu[0] == '\0',
            "kopyala: NULL kaynak hedefi bos birakir");

    gs_kopyala(y.kutu, sizeof y.kutu, "abc");
    kontrol(gs_ekle(y.kutu, sizeof y.kutu, "def") == GS_OK &&
            strcmp(y.kutu, "abcdef") == 0, "ekle: sigan parca");
    kontrol(gs_ekle(y.kutu, sizeof y.kutu, "ghijkl") == GS_KIRPILDI &&
            strcmp(y.kutu, "abcdefghi") == 0 && memcmp(y.sonra, "XXXX", 4) == 0,
            "ekle: kirpar, tasmaz");
    kontrol(gs_ekle(y.kutu, sizeof y.kutu, "z") == GS_KIRPILDI &&
            strlen(y.kutu) == 9, "ekle: dolu kutu");
    memset(y.kutu, 'a', sizeof y.kutu);
    kontrol(gs_ekle(y.kutu, sizeof y.kutu, "b") == GS_HATA_ARG,
            "ekle: sonlandiricisiz hedef reddedilir");
}

static void test_satir_oku(void) {
    char k[10];
    size_t n = 99;
    FILE *f = AKIS("Ali\nVeli\n");
    kontrol(gs_satir_oku(f, k, sizeof k, &n) == GS_OK && strcmp(k, "Ali") == 0 && n == 3,
            "oku: satir sonu atilir");
    kontrol(gs_satir_oku(f, k, sizeof k, NULL) == GS_OK && strcmp(k, "Veli") == 0,
            "oku: ikinci satir");
    kontrol(gs_satir_oku(f, k, sizeof k, &n) == GS_BITTI && k[0] == '\0' && n == 0,
            "oku: girdi bitti");
    fclose(f);

    f = AKIS("ABCDEFGHIJKLMNOPQRST\nsonraki\n");
    kontrol(gs_satir_oku(f, k, sizeof k, &n) == GS_KIRPILDI &&
            strcmp(k, "ABCDEFGHI") == 0 && n == 9, "oku: 20 harf kirpilir");
    kontrol(gs_satir_oku(f, k, sizeof k, NULL) == GS_OK && strcmp(k, "sonraki") == 0,
            "oku: fazlalik sonraki okumaya karismaz");
    fclose(f);

    f = AKIS("123456789\n");
    kontrol(gs_satir_oku(f, k, sizeof k, NULL) == GS_OK, "oku: tam 9 harf kirpilma degil");
    fclose(f);

    f = AKIS("123456789\r\nx\r\n");
    kontrol(gs_satir_oku(f, k, sizeof k, NULL) == GS_OK && strcmp(k, "123456789") == 0,
            "oku: CRLF atilir");
    fclose(f);

    f = AKIS("a\rb\n");
    kontrol(gs_satir_oku(f, k, sizeof k, NULL) == GS_OK && strcmp(k, "a\rb") == 0,
            "oku: satir ici CR korunur");
    fclose(f);

    f = AKIS("son");
    kontrol(gs_satir_oku(f, k, sizeof k, NULL) == GS_OK && strcmp(k, "son") == 0,
            "oku: satir sonu olmadan");
    fclose(f);

    f = AKIS("ali\0gizli\nok\n");
    kontrol(gs_satir_oku(f, k, sizeof k, NULL) == GS_GECERSIZ && k[0] == '\0',
            "oku: gomulu NUL reddedilir");
    kontrol(gs_satir_oku(f, k, sizeof k, NULL) == GS_OK && strcmp(k, "ok") == 0,
            "oku: reddedilen satir tuketilmis");
    fclose(f);

    kontrol(gs_satir_oku(NULL, k, sizeof k, NULL) == GS_HATA_ARG &&
            gs_satir_oku(stdin, k, 0, NULL) == GS_HATA_ARG, "oku: gecersiz arguman");
}

static void test_sayi(void) {
    long v = 7;
    kontrol(gs_sayi_ayristir("123", 0, 1000, &v) == GS_OK && v == 123, "sayi: gecerli");
    kontrol(gs_sayi_ayristir("-5", -10, 10, &v) == GS_OK && v == -5, "sayi: negatif");
    kontrol(gs_sayi_ayristir("+8", 0, 10, &v) == GS_OK && v == 8, "sayi: arti isareti");
    v = 7;
    kontrol(gs_sayi_ayristir("", 0, 10, &v) == GS_GECERSIZ, "sayi: bos");
    kontrol(gs_sayi_ayristir("-", -9, 9, &v) == GS_GECERSIZ, "sayi: yalniz isaret");
    kontrol(gs_sayi_ayristir("12abc", 0, 100, &v) == GS_GECERSIZ, "sayi: sondaki cop");
    kontrol(gs_sayi_ayristir(" 12", 0, 100, &v) == GS_GECERSIZ, "sayi: bastaki bosluk");
    kontrol(gs_sayi_ayristir("0x10", 0, 100, &v) == GS_GECERSIZ, "sayi: onaltilik kabul edilmez");
    kontrol(gs_sayi_ayristir("999999999999999999999999", LONG_MIN, LONG_MAX, &v) == GS_ARALIK,
            "sayi: strtol tasmasi (ERANGE)");
    kontrol(gs_sayi_ayristir("11", 0, 10, &v) == GS_ARALIK, "sayi: ust sinir");
    kontrol(gs_sayi_ayristir("-1", 0, 10, &v) == GS_ARALIK, "sayi: alt sinir");
    kontrol(v == 7, "sayi: hata durumunda sonuc degismez");
    kontrol(gs_sayi_ayristir("1", 10, 0, &v) == GS_HATA_ARG &&
            gs_sayi_ayristir(NULL, 0, 1, &v) == GS_HATA_ARG, "sayi: gecersiz arguman");
}

static void test_carp_ayir(void) {
    size_t t = 5;
    kontrol(gs_carp(10, 4, &t) == GS_OK && t == 40, "carp: normal");
    kontrol(gs_carp(SIZE_MAX, 0, &t) == GS_OK && t == 0, "carp: sifir boyut");
    kontrol(gs_carp(SIZE_MAX, 1, &t) == GS_OK && t == SIZE_MAX, "carp: tam sinir");
    t = 5;
    kontrol(gs_carp(SIZE_MAX / 2 + 1, 2, &t) == GS_TASMA && t == 5, "carp: tasma yakalanir");
    kontrol(gs_carp(1, 1, NULL) == GS_HATA_ARG, "carp: NULL sonuc");

    int *d = gs_dizi_ayir(8, sizeof *d);
    kontrol(d != NULL && d[0] == 0 && d[7] == 0, "ayir: sifirlanmis dizi");
    free(d);
    kontrol(gs_dizi_ayir(SIZE_MAX, 16) == NULL, "ayir: tasan istek NULL");
    kontrol(gs_dizi_ayir(0, 4) == NULL, "ayir: sifir boy NULL");
}

int main(void) {
    test_kopyala_ekle();
    test_satir_oku();
    test_sayi();
    test_carp_ayir();
    remove(GECICI);
    printf("\nBirim testleri: %d gecti, %d kaldi\n", gecen, kalan);
    return kalan == 0 ? 0 : 1;
}
