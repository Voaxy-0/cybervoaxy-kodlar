// Birim testleri. Gerçek use-after-free veya taşma TETİKLENMEZ: yalnızca
// korumaların devreye girdiği doğrulanır. MIT, CyberVoaxy.
#include <array>
#include <cstdint>
#include <cstdio>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <string>
#include <type_traits>
#include <vector>

#include "guvenli_bellek.hpp"

// Geçici kaptan görünüm alınamamalı (sarkan işaretçi derleme zamanında engellenir).
static_assert(!std::is_constructible_v<gb::Gorunum<const int>, std::vector<int>&&>);
// const kaptan yazılabilir görünüm alınamamalı.
static_assert(!std::is_constructible_v<gb::Gorunum<int>, const std::vector<int>&>);
// Dosya sahipliği kopyalanamaz: çift fclose derlenmez.
static_assert(!std::is_copy_constructible_v<gb::Dosya>);

namespace {

int gecen = 0, kalan = 0;

void kontrol(bool kosul, const char* ad) {
    std::cout << (kosul ? "PASS " : "FAIL ") << ad << "\n";
    ++(kosul ? gecen : kalan);
}

template <class Istisna, class F>
bool atar(F&& f) {
    try {
        f();
    } catch (const Istisna&) {
        return true;
    } catch (...) {
    }
    return false;
}

void test_gorunum() {
    std::vector<int> v{1, 2, 3, 4, 5};
    gb::Gorunum<int> g(v);
    kontrol(g.boy() == 5 && g.at(0) == 1 && g[4] == 5, "gorunum: gecerli erisim");
    g[1] = 20;
    kontrol(v[1] == 20, "gorunum: ayni bellege yazar");
    kontrol(atar<std::out_of_range>([&] { (void)g.at(5); }), "gorunum: at(boy) atar");
    kontrol(atar<std::out_of_range>([&] { (void)g[100]; }), "gorunum: operator[] de kontrollu");
    kontrol(atar<std::out_of_range>([&] { (void)g.at(SIZE_MAX); }), "gorunum: at(SIZE_MAX) atar");

    const auto a = g.alt(1, 3);
    kontrol(a.boy() == 3 && a[0] == 20 && a[2] == 4, "alt: parca");
    kontrol(atar<std::out_of_range>([&] { (void)a.at(3); }), "alt: kendi siniri gecerli");
    kontrol(g.alt(5, 0).bos(), "alt: sondaki bos parca");
    kontrol(atar<std::out_of_range>([&] { (void)g.alt(6, 0); }), "alt: bas disarida");
    kontrol(atar<std::out_of_range>([&] { (void)g.alt(4, 2); }), "alt: adet disarida");
    kontrol(atar<std::out_of_range>([&] { (void)g.alt(2, SIZE_MAX); }),
            "alt: bas+adet tasmasi yakalanir");

    int dizi[3] = {7, 8, 9};
    std::array<int, 2> sabit{1, 2};
    const std::string metin = "abc";
    int toplam = 0;
    for (int x : gb::Gorunum<int>(dizi)) toplam += x;
    kontrol(toplam == 24, "gorunum: C dizisi ve range-for");
    kontrol(gb::Gorunum<int>(sabit).boy() == 2 && gb::Gorunum<const char>(metin).boy() == 3,
            "gorunum: array ve string");
    kontrol(gb::Gorunum<int>().bos() &&
            atar<std::out_of_range>([] { (void)gb::Gorunum<int>().at(0); }),
            "gorunum: bos gorunum");
    kontrol(atar<std::invalid_argument>([] { gb::Gorunum<int> x(nullptr, 3); (void)x; }),
            "gorunum: nullptr ve boy reddedilir");
}

struct Sayac {
    int* silinen;
    explicit Sayac(int* s) : silinen(s) {}
    ~Sayac() { ++*silinen; }
};

void test_sahiplik() {
    int silinen = 0;
    {
        auto p = std::make_unique<Sayac>(&silinen);
        auto q = std::move(p);
        kontrol(p == nullptr && q != nullptr && silinen == 0,
                "unique_ptr: tasinan isaretci nullptr olur");
    }
    kontrol(silinen == 1, "unique_ptr: kapsam bitince bir kez silinir");

    silinen = 0;
    try {
        auto p = std::make_unique<Sayac>(&silinen);
        throw std::runtime_error("deneme");
    } catch (const std::runtime_error&) {
    }
    kontrol(silinen == 1, "RAII: istisnada da silinir");

    silinen = 0;
    gb::Kasa<Sayac> kasa;
    const auto anahtar = kasa.kirala(&silinen);
    kontrol(kasa.dolu() && !anahtar.expired(), "kasa: anahtar gecerli");
    kontrol(gb::anahtarla(anahtar, [&](Sayac&) { kasa.geri_ver(); kontrol(silinen == 0,
            "anahtarla: kullanim sirasinda nesne yasar"); }),
            "anahtarla: gecerli anahtar calisir");
    kontrol(silinen == 1 && anahtar.expired() && anahtar.lock() == nullptr,
            "weak_ptr: geri verilince lock() bos doner");
    bool cagrildi = false;
    kontrol(!gb::anahtarla(anahtar, [&](Sayac&) { cagrildi = true; }) && !cagrildi,
            "anahtarla: bayat anahtarda islev cagrilmaz");

    const auto yeni = kasa.kirala(&silinen);
    kontrol(anahtar.expired() && !yeni.expired(),
            "kasa: yeni kiraci eski anahtari diriltmez");
}

void test_dosya() {
    const char* yol = "test_dosya.tmp";
    {
        gb::Dosya f = gb::dosya_ac(yol, "wb");
        const bool yazildi = std::fputs("bir\niki\n", f.get()) >= 0;
        gb::dosya_kapat(std::move(f));
        kontrol(yazildi && f == nullptr, "dosya: yaz ve kapat, sahiplik devredilir");
    }
    {
        const gb::Dosya f = gb::dosya_ac(yol, "rb");
        char t[16] = {};
        kontrol(std::fread(t, 1, sizeof t - 1, f.get()) == 8 && std::string(t) == "bir\niki\n",
                "dosya: geri oku");
    }
    kontrol(std::remove(yol) == 0, "dosya: kapsam bitince kapanmis, silinebilir");
    kontrol(atar<std::runtime_error>([] { (void)gb::dosya_ac("yok_klasor/yok.txt", "rb"); }),
            "dosya: acilamayan yol istisna atar");
}

}  // namespace

int main() {
    test_gorunum();
    test_sahiplik();
    test_dosya();
    std::cout << "\nBirim testleri: " << gecen << " gecti, " << kalan << " kaldi\n";
    return kalan == 0 ? 0 : 1;
}
