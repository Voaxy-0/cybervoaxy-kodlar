#!/bin/sh
# Uçtan uca CLI testleri. Kullanım: sh tests/test_cli.sh ./guvenli
# MIT, CyberVoaxy.
BIN=$1
gecen=0
kalan=0
CR=$(printf '\r')

# bekle AD BEKLENEN_KOD BEKLENEN_STDOUT STDIN ARG...
bekle() {
    ad=$1 kod=$2 beklenen=$3 girdi=$4
    shift 4
    cikti=$(printf "$girdi" | "$BIN" "$@" 2>/dev/null)
    alinan=$?
    cikti=$(printf '%s' "$cikti" | tr -d "$CR")
    if [ "$alinan" = "$kod" ] && [ "$cikti" = "$beklenen" ]; then
        echo "PASS $ad"
        gecen=$((gecen + 1))
    else
        echo "FAIL $ad (kod $alinan, beklenen $kod)"
        printf '  alinan:   %s\n  beklenen: %s\n' "$cikti" "$beklenen"
        kalan=$((kalan + 1))
    fi
}

NL='
'

bekle "demo: kisa ad" 0 "Adin: Merhaba, Ali" 'Ali\n'
bekle "demo: 20 harf kirpilir" 0 "Adin: Uyari: girdi uzundu, ilk 9 harf alindi.${NL}Merhaba, ABCDEFGHI" 'ABCDEFGHIJKLMNOPQRST\n'
bekle "demo: tam 9 harfte uyari yok" 0 "Adin: Merhaba, ABCDEFGHI" 'ABCDEFGHI\n'
bekle "demo: satir sonu olmayan girdi" 0 "Adin: Merhaba, Ali" 'Ali'
bekle "demo: bos girdi" 1 "Adin: " ''
bekle "demo: yuzde isaretleri veri sayilir" 0 'Adin: Merhaba, %x%x%n' '%%x%%x%%n\n'
bekle "demo: NUL bayti yanlis uyari vermez" 0 "Adin: Merhaba, ab" 'ab\0cd\nikinci\n'
bekle "demo: CRLF" 0 "Adin: Merhaba, Ali" 'Ali\r\n'
bekle "demo: 8 harf ve CRLF" 0 "Adin: Merhaba, ABCDEFGH" 'ABCDEFGH\r\n'
bekle "demo: 9 harf ve CRLF" 0 "Adin: Merhaba, ABCDEFGHI" 'ABCDEFGHI\r\n'
bekle "demo: ANSI kacisi etkisiz" 0 "Adin: Merhaba, x?[31my" 'x\033[31my\n'
bekle "oku: varsayilan kutu" 1 "Sonuc: ABCDEFGHI${NL}Uyari: kutuya sigmadi, kirpildi." 'ABCDEFGHIJKL\n' oku
bekle "oku: ozel boy" 0 "Sonuc: merhaba dunya" 'merhaba dunya\n' oku 64
bekle "oku: ANSI kacisi etkisiz" 0 "Sonuc: ?[31mx" '\033[31mx\n' oku
bekle "oku: json" 0 '{"command":"oku","ok":true,"status":"tamam","value":"a\"b\\c\u0009"}' 'a"b\\c\t\n' --json oku
bekle "oku: json bozuk UTF-8" 0 '{"command":"oku","ok":true,"status":"tamam","value":"a\ufffd"}' 'a\377\n' --json oku
bekle "oku: girdi yok" 2 "" '' oku
bekle "oku: gecersiz boy" 2 "" '' oku 0
bekle "sayi: gecerli" 0 "Sayi: 123" '' sayi 123
bekle "sayi: cop" 1 "Reddedildi: gecersiz bicim (izin verilen -2147483648..2147483647)" '' sayi 12abc
bekle "sayi: aralik" 1 "Reddedildi: aralik disi (izin verilen 1..100)" '' sayi 101 1 100
bekle "sayi: json" 0 '{"command":"sayi","ok":true,"status":"tamam","value":-7}' '' --json sayi -7
bekle "sayi: ters aralik" 2 "" '' sayi 1 9 3
bekle "birlestir: sigar" 0 "Sonuc: abcdef" '' birlestir 10 abc def
bekle "birlestir: kirpar" 1 "Sonuc: abcde${NL}Uyari: kutuya sigmadi, kirpildi." '' birlestir 6 abc def
bekle "carp: normal" 0 "Toplam: 40 bayt" '' carp 10 4
bekle "carp: tasma" 1 "Reddedildi: boyut tasmasi, bellek ayrilmadi." '' carp 18446744073709551615 16 
bekle "carp: negatif reddedilir" 2 "" '' carp -1 4
bekle "yaz: bicim dizesi yorumlanmaz" 0 '%s%s%n' '' yaz '%s%s%n'
bekle "yaz: ANSI kacisi etkisiz" 0 'x?[31my' '' yaz "$(printf 'x\033[31my')"
bekle "yaz: CR etkisiz" 0 'a?b' '' yaz "$(printf 'a\rb')"
bekle "surum" 0 "guvenli 1.0.0" '' --version
bekle "bilinmeyen komut" 2 "" '' sil
bekle "json alt komutsuz" 2 "" '' --json

echo
echo "CLI testleri: $gecen gecti, $kalan kaldi"
[ "$kalan" -eq 0 ]
