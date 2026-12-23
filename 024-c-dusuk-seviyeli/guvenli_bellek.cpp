// guvenli_bellek.cpp - C++ ile belleği akıllı işaretçi ve sınır kontrolüyle yönetmek.
// Zararsız eğitim örneği. MIT Lisansı, CyberVoaxy.
//
// Argümansız: videodaki demo. Alt komutlar: guvenli_bellek --help
#include <charconv>
#include <csignal>
#include <cstdint>
#include <cstdlib>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <string>
#include <string_view>
#include <system_error>
#include <vector>

#include "guvenli_bellek.hpp"

namespace {

constexpr const char* SURUM = "1.0.0";
enum Cikis { TAMAM = 0, BULGU = 1, HATA = 2, KESILDI = 130 };

extern "C" void kesildi(int) { std::_Exit(KESILDI); }

// ---- Videodaki demo ---------------------------------------------------------
int demo() {
    // 1) Akıllı işaretçi: 10 sayılık "oda". Kapsam bitince kendiliğinden silinir.
    {
        auto oda = std::make_unique<int[]>(10);
        oda[0] = 42;
        std::cout << "Oda acildi, ilk deger: " << oda[0] << "\n";
    }   // burada bellek geri verildi; elde kullanılabilecek "anahtar" kalmadı
    std::cout << "Oda kapandi, bellek kendiliginden geri verildi.\n";

    // 2) Sınır kontrolü: at() dizinin boyunu kontrol eder.
    std::vector<int> v(10, 0);
    try {
        v.at(20) = 1;  // 10 elemanlı dizide 20. sıra yok
    } catch (const std::out_of_range&) {
        std::cout << "Sinir disi erisim yakalandi, tasma yok.\n";
    }
    return TAMAM;
}

// ---- JSON -------------------------------------------------------------------
// s'nin başındaki geçerli UTF-8 dizisinin bayt sayısı; geçersizse 0.
std::size_t utf8_boy(std::string_view s) {
    const auto bayt = [&](std::size_t i) {
        return i < s.size() ? static_cast<unsigned char>(s[i]) : 0u;
    };
    const unsigned b = bayt(0);
    std::size_t n = 0;
    unsigned alt = 0x80, ust = 0xBF;
    if (b < 0x80) return 1;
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
    if (bayt(1) < alt || bayt(1) > ust) return 0;
    for (std::size_t i = 2; i < n; ++i)
        if (bayt(i) < 0x80 || bayt(i) > 0xBF) return 0;
    return n;
}

std::string json_metin(std::string_view s) {
    constexpr char onalti[] = "0123456789abcdef";
    std::string c = "\"";
    while (!s.empty()) {
        std::size_t n = utf8_boy(s);
        const auto b = static_cast<unsigned char>(s.front());
        if (n == 0) {
            c += "\\ufffd";
            n = 1;
        } else if (b == '"' || b == '\\') {
            c += '\\';
            c += s.front();
        } else if (b < 0x20 || b == 0x7F) {
            c += "\\u00";
            c += onalti[b >> 4];
            c += onalti[b & 0xF];
        } else {
            c += s.substr(0, n);
        }
        s.remove_prefix(n);
    }
    return c + '"';
}

// ---- Alt komutlar -----------------------------------------------------------
void yardim() {
    std::cout << "guvenli_bellek " << SURUM << " - RAII ve sinir kontrolu ornekleri\n"
        "\n"
        "Kullanim:\n"
        "  guvenli_bellek                        videodaki demo\n"
        "  guvenli_bellek [--json] anahtar       geri verilen odanin anahtari (weak_ptr) ne yapar?\n"
        "  guvenli_bellek [--json] sinir INDEKS  10 elemanli dizide kontrollu erisim\n"
        "  guvenli_bellek [--json] dosya YOL     dosyanin bayt ve satir sayisi (RAII FILE*)\n"
        "  guvenli_bellek --help | --version\n"
        "\n"
        "Cikis kodu: 0 sorun yok, 1 bulgu (bayat anahtar / sinir disi),\n"
        "            2 kullanim veya okuma hatasi, 130 Ctrl+C.\n";
}

int kullanim_hatasi(std::string_view mesaj) {
    std::cerr << "Hata: " << mesaj << ". Yardim icin: guvenli_bellek --help\n";
    return HATA;
}

// Bayat anahtarın yakalanması bu komutun beklenen sonucudur: çıkış 1 (bulgu).
int komut_anahtar(bool json) {
    gb::Kasa<std::vector<int>> kasa;
    const auto anahtar = kasa.kirala(std::size_t{10}, 42);

    int ilk = 0;
    const bool once = gb::anahtarla(anahtar, [&](const std::vector<int>& oda) { ilk = oda.at(0); });
    kasa.geri_ver();
    const bool sonra = gb::anahtarla(anahtar, [](const std::vector<int>&) {});

    if (json) {
        std::cout << "{\"command\":\"anahtar\",\"before_release\":" << (once ? "true" : "false")
                  << ",\"value\":" << ilk
                  << ",\"after_release\":" << (sonra ? "true" : "false") << "}\n";
    } else {
        std::cout << "Oda kiralandi, anahtar calisiyor: " << ilk << "\n"
                  << "Oda geri verildi.\n"
                  << (sonra ? "HATA: anahtar hala aciyor.\n"
                            : "Eski anahtar reddedildi: weak_ptr.lock() bos dondu.\n");
    }
    return sonra ? HATA : BULGU;  // anahtar hâlâ açıyorsa program hatalı
}

int komut_sinir(std::string_view metin, bool json) {
    // from_chars: "-1" sessizce dev bir sayıya dönmez, ek karakter kalmaz.
    std::size_t i = 0;
    const char* son = metin.data() + metin.size();
    const auto [p, hata] = std::from_chars(metin.data(), son, i);
    if (hata != std::errc{} || p != son)
        return kullanim_hatasi("INDEKS negatif olmayan bir tam sayi olmali");

    std::vector<int> v{0, 10, 20, 30, 40, 50, 60, 70, 80, 90};
    const gb::Gorunum<const int> g(v);
    try {
        const int deger = g.at(i);
        if (json)
            std::cout << "{\"command\":\"sinir\",\"ok\":true,\"index\":" << i
                      << ",\"value\":" << deger << "}\n";
        else
            std::cout << "v[" << i << "] = " << deger << "\n";
        return TAMAM;
    } catch (const std::out_of_range&) {
        if (json)
            std::cout << "{\"command\":\"sinir\",\"ok\":false,\"index\":" << i
                      << ",\"size\":" << g.boy() << "}\n";
        else
            std::cout << "Sinir disi erisim yakalandi: indeks " << i << ", boy " << g.boy() << ".\n";
        return BULGU;
    }
}

int komut_dosya(const std::string& yol, bool json) {
    // Her çıkış yolunda (istisna dahil) dosya Dosya silicisiyle kapanır.
    const gb::Dosya f = gb::dosya_ac(yol, "rb");
    std::uint64_t bayt = 0, satir = 0;
    char tampon[4096];
    std::size_t n = 0;
    while ((n = std::fread(tampon, 1, sizeof tampon, f.get())) > 0) {
        for (char c : gb::Gorunum<const char>(tampon, n))
            satir += c == '\n';
        bayt += n;
    }
    if (std::ferror(f.get()))
        throw std::runtime_error("dosya okunamadi: " + yol);

    if (json)
        std::cout << "{\"command\":\"dosya\",\"path\":" << json_metin(yol)
                  << ",\"bytes\":" << bayt << ",\"lines\":" << satir << "}\n";
    else
        std::cout << "Bayt: " << bayt << ", satir sonu: " << satir << "\n";
    return TAMAM;
}

int calistir(std::vector<std::string> args) {
    bool json = false;
    if (!args.empty() && args.front() == "--json") {
        json = true;
        args.erase(args.begin());
    }
    if (args.empty())
        return json ? kullanim_hatasi("--json bir alt komut ister") : demo();

    const std::string& komut = args[0];
    if (komut == "--help" || komut == "-h") {
        yardim();
        return TAMAM;
    }
    if (komut == "--version") {
        std::cout << "guvenli_bellek " << SURUM << "\n";
        return TAMAM;
    }
    if (komut == "anahtar")
        return args.size() == 1 ? komut_anahtar(json) : kullanim_hatasi("anahtar arguman almaz");
    if (komut == "sinir")
        return args.size() == 2 ? komut_sinir(args[1], json) : kullanim_hatasi("kullanim: sinir INDEKS");
    if (komut == "dosya")
        return args.size() == 2 ? komut_dosya(args[1], json) : kullanim_hatasi("kullanim: dosya YOL");
    return kullanim_hatasi("bilinmeyen komut");
}

}  // namespace

int main(int argc, char** argv) {
    std::signal(SIGINT, kesildi);
    try {
        const int sonuc = calistir(std::vector<std::string>(argv + (argc > 0), argv + argc));
        std::cout.flush();
        return std::cout ? sonuc : HATA;
    } catch (const std::exception& e) {
        std::cerr << "Hata: " << e.what() << "\n";
        return HATA;
    }
}
