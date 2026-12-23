/* guvenli.c - C ile sınırı kendin koyarak güvenli girdi okuma.
 * Zararsız eğitim örneği. MIT Lisansı, CyberVoaxy.
 *
 * Argümansız: videodaki demo. Alt komutlar: guvenli --help
 */
#include <signal.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "guvenli_str.h"

#define SURUM "1.0.0"
#define EN_BUYUK_KUTU 1024

enum { CIKIS_TAMAM = 0, CIKIS_BULGU = 1, CIKIS_HATA = 2, CIKIS_KESILDI = 130 };

static void kesildi(int sinyal) {
    (void)sinyal;
    _Exit(CIKIS_KESILDI);
}

/* Metni terminale basarken kontrol karakterlerini (ör. ANSI kaçışları) etkisizleştirir. */
static void ekrana_metin(const char *metin) {
    for (const unsigned char *s = (const unsigned char *)metin; *s != '\0'; s++)
        putchar(*s < 0x20 || *s == 0x7F ? '?' : *s);
}

/* ---- Videodaki demo -------------------------------------------------- */
static int demo(void) {
    char kutu[10] = {0};                   /* 9 harf + sonlandırıcı */

    printf("Adin: ");
    fflush(stdout);
    if (fgets(kutu, sizeof kutu, stdin) == NULL)  /* kutudan fazlasını almaz */
        return 1;

    /* Satır sonu strcspn ile aranmaz: girdideki NUL baytında durur ve satır
     * kutuya sığdığı hâlde sonraki satırı yutardı. */
    char *satir_sonu = memchr(kutu, '\n', sizeof kutu);
    int fazla = 0;
    if (satir_sonu != NULL) {
        *satir_sonu = '\0';                /* satır sonunu at */
    } else {
        int c;                             /* kalanını boşalt */
        while ((c = getchar()) != '\n' && c != EOF) {
            if (c == '\r') {               /* CRLF fazlalık sayılmaz */
                int sonraki = getchar();
                if (sonraki == '\n' || sonraki == EOF)
                    break;
                ungetc(sonraki, stdin);
            }
            fazla = 1;                     /* tam 9 harf kırpılma sayılmaz */
        }
    }

    size_t n = strlen(kutu);
    if (fazla)
        printf("Uyari: girdi uzundu, ilk %zu harf alindi.\n", n);
    else if (n > 0 && kutu[n - 1] == '\r')
        kutu[n - 1] = '\0';                /* CRLF'in '\r' baytı */

    /* Girdi asla biçim dizesi olmaz (printf(kutu) yazılmaz) ve kontrol
     * karakterleri terminale ham gitmez. */
    fputs("Merhaba, ", stdout);
    ekrana_metin(kutu);
    putchar('\n');
    return 0;
}

/* ---- JSON ------------------------------------------------------------ */
/* s'nin başındaki geçerli UTF-8 dizisinin bayt sayısı; geçersizse 0. */
static size_t utf8_boy(const unsigned char *s) {
    unsigned char b = s[0];
    size_t n;
    unsigned char alt = 0x80, ust = 0xBF;
    if (b < 0x80)
        return 1;
    if (b >= 0xC2 && b <= 0xDF) {
        n = 2;
    } else if (b >= 0xE0 && b <= 0xEF) {
        n = 3;
        if (b == 0xE0) alt = 0xA0;
        if (b == 0xED) ust = 0x9F;
    } else if (b >= 0xF0 && b <= 0xF4) {
        n = 4;
        if (b == 0xF0) alt = 0x90;
        if (b == 0xF4) ust = 0x8F;
    } else {
        return 0;
    }
    if (s[1] < alt || s[1] > ust)          /* '\0' de burada elenir */
        return 0;
    for (size_t i = 2; i < n; i++)
        if (s[i] < 0x80 || s[i] > 0xBF)
            return 0;
    return n;
}

static void json_metin(const char *metin) {
    const unsigned char *s = (const unsigned char *)metin;
    putchar('"');
    while (*s != '\0') {
        size_t n = utf8_boy(s);
        if (n == 0) {                      /* bozuk bayt: U+FFFD */
            fputs("\\ufffd", stdout);
            s++;
            continue;
        }
        if (*s == '"' || *s == '\\')
            printf("\\%c", *s);
        else if (*s < 0x20 || *s == 0x7F)
            printf("\\u%04x", (unsigned)*s);
        else
            fwrite(s, 1, n, stdout);
        s += n;
    }
    putchar('"');
}

/* ---- Alt komutlar ---------------------------------------------------- */
static void yardim(void) {
    puts("guvenli " SURUM " - sinir kontrollu girdi ve string ornekleri\n"
         "\n"
         "Kullanim:\n"
         "  guvenli                          videodaki demo (ad sorar)\n"
         "  guvenli [--json] oku [BOY]       stdin'den bir satir oku (kutu BOY bayt, 1-1024, varsayilan 10)\n"
         "  guvenli [--json] sayi METIN [EN_AZ EN_COK]\n"
         "                                   tam sayiyi tasmasiz ayristir\n"
         "  guvenli [--json] birlestir BOY PARCA...\n"
         "                                   parcalari BOY baytlik kutuda birlestir\n"
         "  guvenli [--json] carp ADET BOYUT ADET*BOYUT tasiyor mu?\n"
         "  guvenli [--json] yaz METIN       girdiyi bicim dizesi yapmadan yazdir\n"
         "  guvenli --help | --version\n"
         "\n"
         "Cikis kodu: 0 sorun yok, 1 bulgu (kirpildi / reddedildi / tasma),\n"
         "            2 kullanim veya okuma hatasi, 130 Ctrl+C.");
}

static int kullanim_hatasi(const char *mesaj) {
    fprintf(stderr, "Hata: %s. Yardim icin: guvenli --help\n", mesaj);
    return CIKIS_HATA;
}

static void json_bas(const char *komut, gs_durum d) {
    printf("{\"command\":\"%s\",\"ok\":%s,\"status\":\"%s\"",
           komut, d == GS_OK ? "true" : "false", gs_mesaj(d));
}

/* Metin üreten komutların ortak çıktısı. */
static int metin_sonucu(const char *komut, gs_durum d, const char *metin, int json) {
    if (json) {
        json_bas(komut, d);
        fputs(",\"value\":", stdout);
        json_metin(metin);
        puts("}");
    } else if (d == GS_OK || d == GS_KIRPILDI) {
        fputs("Sonuc: ", stdout);
        ekrana_metin(metin);
        putchar('\n');
        if (d == GS_KIRPILDI)
            puts("Uyari: kutuya sigmadi, kirpildi.");
    } else {
        printf("Reddedildi: %s\n", gs_mesaj(d));
    }
    return d == GS_OK ? CIKIS_TAMAM : CIKIS_BULGU;
}

static int boy_al(const char *metin, size_t *boy) {
    long deger = 0;
    if (gs_sayi_ayristir(metin, 1, EN_BUYUK_KUTU, &deger) != GS_OK)
        return 0;
    *boy = (size_t)deger;
    return 1;
}

static int komut_oku(int argc, char **argv, int json) {
    size_t boy = 10;
    if (argc > 1 || (argc == 1 && !boy_al(argv[0], &boy)))
        return kullanim_hatasi("kullanim: oku [BOY], BOY 1-1024");

    char kutu[EN_BUYUK_KUTU];
    gs_durum d = gs_satir_oku(stdin, kutu, boy, NULL);
    if (d == GS_BITTI || d == GS_HATA_IO) {
        fprintf(stderr, "Hata: %s\n", gs_mesaj(d));
        return CIKIS_HATA;
    }
    return metin_sonucu("oku", d, kutu, json);
}

static int komut_sayi(int argc, char **argv, int json) {
    long en_az = INT32_MIN, en_cok = INT32_MAX, deger = 0;
    if (argc != 1 && argc != 3)
        return kullanim_hatasi("kullanim: sayi METIN [EN_AZ EN_COK]");
    if (argc == 3 &&
        (gs_sayi_ayristir(argv[1], INT32_MIN, INT32_MAX, &en_az) != GS_OK ||
         gs_sayi_ayristir(argv[2], INT32_MIN, INT32_MAX, &en_cok) != GS_OK ||
         en_az > en_cok))
        return kullanim_hatasi("EN_AZ ve EN_COK gecerli bir aralik olmali");

    gs_durum d = gs_sayi_ayristir(argv[0], en_az, en_cok, &deger);
    if (json) {
        json_bas("sayi", d);
        if (d == GS_OK)
            printf(",\"value\":%ld", deger);
        puts("}");
    } else if (d == GS_OK) {
        printf("Sayi: %ld\n", deger);
    } else {
        printf("Reddedildi: %s (izin verilen %ld..%ld)\n", gs_mesaj(d), en_az, en_cok);
    }
    return d == GS_OK ? CIKIS_TAMAM : CIKIS_BULGU;
}

static int komut_birlestir(int argc, char **argv, int json) {
    size_t boy = 0;
    if (argc < 2 || !boy_al(argv[0], &boy))
        return kullanim_hatasi("kullanim: birlestir BOY PARCA..., BOY 1-1024");

    char kutu[EN_BUYUK_KUTU];
    gs_durum d = gs_kopyala(kutu, boy, "");
    for (int i = 1; i < argc && d == GS_OK; i++)
        d = gs_ekle(kutu, boy, argv[i]);
    return metin_sonucu("birlestir", d, kutu, json);
}

/* Negatif olmayan onluk size_t. */
static int size_al(const char *metin, size_t *sonuc) {
    size_t deger = 0;
    if (*metin == '\0')
        return 0;
    for (; *metin != '\0'; metin++) {
        if (*metin < '0' || *metin > '9')
            return 0;
        size_t rakam = (size_t)(*metin - '0');
        if (deger > (SIZE_MAX - rakam) / 10)
            return 0;
        deger = deger * 10 + rakam;
    }
    *sonuc = deger;
    return 1;
}

static int komut_carp(int argc, char **argv, int json) {
    size_t adet = 0, boyut = 0, toplam = 0;
    if (argc != 2 || !size_al(argv[0], &adet) || !size_al(argv[1], &boyut))
        return kullanim_hatasi("kullanim: carp ADET BOYUT (size_t'ye sigan, negatif olmayan)");

    gs_durum d = gs_carp(adet, boyut, &toplam);
    if (json) {
        json_bas("carp", d);
        if (d == GS_OK)
            printf(",\"value\":%zu", toplam);
        puts("}");
    } else if (d == GS_OK) {
        printf("Toplam: %zu bayt\n", toplam);
    } else {
        puts("Reddedildi: boyut tasmasi, bellek ayrilmadi.");
    }
    return d == GS_OK ? CIKIS_TAMAM : CIKIS_BULGU;
}

static int komut_yaz(int argc, char **argv, int json) {
    if (argc != 1)
        return kullanim_hatasi("kullanim: yaz METIN");
    if (json)
        return metin_sonucu("yaz", GS_OK, argv[0], 1);
    /* GÜVENSİZ olan: printf(argv[0]);  -> "%x %n" belleği okur/yazar (CWE-134).
     * Doğrusu: girdi yalnızca veri olarak işlenir; kontrol karakterleri de
     * etkisizleştirilir (CWE-150). */
    ekrana_metin(argv[0]);
    putchar('\n');
    return CIKIS_TAMAM;
}

int main(int argc, char **argv) {
    signal(SIGINT, kesildi);

    int json = 0;
    if (argc > 1 && strcmp(argv[1], "--json") == 0) {
        json = 1;
        argc--;
        argv++;
    }
    if (argc < 2)
        return json ? kullanim_hatasi("--json bir alt komut ister") : demo();

    const char *komut = argv[1];
    int kalan = argc - 2;
    char **args = argv + 2;
    int sonuc;

    if (strcmp(komut, "--help") == 0 || strcmp(komut, "-h") == 0) {
        yardim();
        sonuc = CIKIS_TAMAM;
    } else if (strcmp(komut, "--version") == 0) {
        puts("guvenli " SURUM);
        sonuc = CIKIS_TAMAM;
    } else if (strcmp(komut, "oku") == 0) {
        sonuc = komut_oku(kalan, args, json);
    } else if (strcmp(komut, "sayi") == 0) {
        sonuc = komut_sayi(kalan, args, json);
    } else if (strcmp(komut, "birlestir") == 0) {
        sonuc = komut_birlestir(kalan, args, json);
    } else if (strcmp(komut, "carp") == 0) {
        sonuc = komut_carp(kalan, args, json);
    } else if (strcmp(komut, "yaz") == 0) {
        sonuc = komut_yaz(kalan, args, json);
    } else {
        sonuc = kullanim_hatasi("bilinmeyen komut");
    }

    if (fflush(stdout) != 0 || ferror(stdout))
        return CIKIS_HATA;
    return sonuc;
}
