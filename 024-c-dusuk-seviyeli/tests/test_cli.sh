#!/bin/sh
# Uçtan uca CLI testleri. Kullanım: sh tests/test_cli.sh ./guvenli_bellek
# MIT, CyberVoaxy.
BIN=$1
gecen=0
kalan=0
CR=$(printf '\r')
NL='
'

# bekle AD BEKLENEN_KOD BEKLENEN_STDOUT ARG...
bekle() {
    ad=$1 kod=$2 beklenen=$3
    shift 3
    cikti=$("$BIN" "$@" 2>/dev/null)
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

printf 'a\nb\nc\n' > test_cli.tmp

bekle "demo" 0 "Oda acildi, ilk deger: 42${NL}Oda kapandi, bellek kendiliginden geri verildi.${NL}Sinir disi erisim yakalandi, tasma yok."
bekle "anahtar" 1 "Oda kiralandi, anahtar calisiyor: 42${NL}Oda geri verildi.${NL}Eski anahtar reddedildi: weak_ptr.lock() bos dondu." anahtar
bekle "anahtar: json" 1 '{"command":"anahtar","before_release":true,"value":42,"after_release":false}' --json anahtar
bekle "sinir: gecerli" 0 "v[3] = 30" sinir 3
bekle "sinir: disarida" 1 "Sinir disi erisim yakalandi: indeks 20, boy 10." sinir 20
bekle "sinir: json" 1 '{"command":"sinir","ok":false,"index":10,"size":10}' --json sinir 10
bekle "sinir: negatif" 2 "" sinir -1
bekle "sinir: cop" 2 "" sinir 3x
bekle "sinir: tasan sayi" 2 "" sinir 99999999999999999999999
bekle "sinir: eksik arguman" 2 "" sinir
bekle "dosya" 0 "Bayt: 6, satir sonu: 3" dosya test_cli.tmp
bekle "dosya: json" 0 '{"command":"dosya","path":"test_cli.tmp","bytes":6,"lines":3}' --json dosya test_cli.tmp
bekle "dosya: yok" 2 "" dosya yok_boyle_dosya
bekle "dosya: klasor" 2 "" dosya tests
bekle "surum" 0 "guvenli_bellek 1.0.0" --version
bekle "bilinmeyen komut" 2 "" sil
bekle "json alt komutsuz" 2 "" --json

rm -f test_cli.tmp
echo
echo "CLI testleri: $gecen gecti, $kalan kaldi"
[ "$kalan" -eq 0 ]
