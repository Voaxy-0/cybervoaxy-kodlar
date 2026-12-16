/* guvenli.c - C ile sınırı kendin koyarak güvenli girdi okuma.
 * Zararsız eğitim örneği. MIT Lisansı, CyberVoaxy. */
#include <stdio.h>
#include <string.h>

int main(void) {
    char kutu[10];                         /* 9 harf + sonlandırıcı */

    printf("Adin: ");
    if (fgets(kutu, sizeof kutu, stdin) == NULL)  /* kutudan fazlasını almaz */
        return 1;

    size_t n = strcspn(kutu, "\n");
    if (kutu[n] == '\n') {
        kutu[n] = '\0';                    /* satır sonunu at */
    } else {
        int c;                             /* fazlası kutuya girmedi: */
        while ((c = getchar()) != '\n' && c != EOF) { }  /* kalanını boşalt */
        printf("Uyari: girdi uzundu, ilk %zu harf alindi.\n", strlen(kutu));
    }

    printf("Merhaba, %s\n", kutu);
    return 0;
}
