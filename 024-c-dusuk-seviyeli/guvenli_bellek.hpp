// guvenli_bellek.hpp - RAII ve sınır kontrolü için küçük C++17 başlık kütüphanesi.
// MIT Lisansı, CyberVoaxy.
#ifndef GUVENLI_BELLEK_HPP
#define GUVENLI_BELLEK_HPP

#include <cstddef>
#include <cstdio>
#include <memory>
#include <stdexcept>
#include <string>
#include <type_traits>
#include <utility>

namespace gb {

// ---- Sınır kontrollü görünüm ------------------------------------------------
// Belleğin sahibi DEĞİLDİR (C++20 std::span gibi), ama her erişim kontrollüdür.
// Görünüm, gösterdiği kaptan uzun yaşamamalıdır; kap yeniden boyutlanırsa
// (ör. vector::push_back) görünüm geçersizleşir.
template <class T>
class Gorunum {
public:
    constexpr Gorunum() noexcept = default;
    constexpr Gorunum(T* veri, std::size_t boy) : veri_(veri), boy_(boy) {
        if (veri == nullptr && boy != 0)
            throw std::invalid_argument("Gorunum: bos isaretci, sifir olmayan boy");
    }
    template <std::size_t N>
    constexpr Gorunum(T (&dizi)[N]) noexcept : veri_(dizi), boy_(N) {}

    // data()/size() sunan kaplar (vector, array, string). Yalnızca lvalue:
    // geçici bir kaptan görünüm almak sarkan işaretçi üretirdi, derlenmez.
    template <class Kap,
              class = std::enable_if_t<std::is_convertible_v<
                  std::remove_pointer_t<decltype(std::declval<Kap&>().data())> (*)[],
                  T (*)[]>>,
              class = decltype(std::declval<Kap&>().size())>
    constexpr Gorunum(Kap& kap) noexcept : veri_(kap.data()), boy_(kap.size()) {}

    constexpr std::size_t boy() const noexcept { return boy_; }
    constexpr bool bos() const noexcept { return boy_ == 0; }
    constexpr T* begin() const noexcept { return veri_; }
    constexpr T* end() const noexcept { return veri_ + boy_; }

    constexpr T& at(std::size_t i) const {
        if (i >= boy_)
            throw std::out_of_range("Gorunum::at: indeks " + std::to_string(i) +
                                    ", boy " + std::to_string(boy_));
        return veri_[i];
    }
    // Bilerek kontrollü: bu sınıfta denetimsiz erişim yolu yok.
    constexpr T& operator[](std::size_t i) const { return at(i); }

    // bas + adet toplamı taşabileceği için karşılaştırma çıkarma ile yapılır.
    constexpr Gorunum alt(std::size_t bas, std::size_t adet) const {
        if (bas > boy_ || adet > boy_ - bas)
            throw std::out_of_range("Gorunum::alt: aralik disi");
        return Gorunum(veri_ + bas, adet);
    }

private:
    T* veri_ = nullptr;
    std::size_t boy_ = 0;
};

// ---- Sahiplik ve "anahtar" (weak_ptr) ---------------------------------------
// Videodaki benzetme: oda = bellek, anahtar = işaretçi. Ham işaretçi oda geri
// verildikten sonra da aynı adresi tutar; weak_ptr ise bunu fark eder.
template <class T>
class Kasa {
public:
    template <class... A>
    std::weak_ptr<T> kirala(A&&... a) {
        oda_ = std::make_shared<T>(std::forward<A>(a)...);
        return oda_;
    }
    void geri_ver() noexcept { oda_.reset(); }
    bool dolu() const noexcept { return static_cast<bool>(oda_); }

private:
    std::shared_ptr<T> oda_;
};

// Anahtar hâlâ geçerliyse f(nesne) çalışır ve true döner. lock() ile alınan
// geçici sahiplik, f çalışırken nesnenin silinmesini engeller.
template <class T, class F>
bool anahtarla(const std::weak_ptr<T>& anahtar, F&& f) {
    if (auto oda = anahtar.lock()) {
        std::forward<F>(f)(*oda);
        return true;
    }
    return false;
}

// ---- FILE* için RAII --------------------------------------------------------
struct DosyaKapat {
    void operator()(std::FILE* f) const noexcept { std::fclose(f); }
};
using Dosya = std::unique_ptr<std::FILE, DosyaKapat>;

inline Dosya dosya_ac(const std::string& yol, const char* kip) {
    Dosya f(std::fopen(yol.c_str(), kip));
    if (!f)
        throw std::runtime_error("dosya acilamadi: " + yol);
    return f;
}

// Yazılan dosyada tampon boşaltma hatası ancak fclose'da görülür; silici bunu
// bildiremez. Yazma sonrası bu işlevle kapatın.
inline void dosya_kapat(Dosya f) {
    if (f && std::fclose(f.release()) != 0)
        throw std::runtime_error("dosya kapatilirken yazma hatasi");
}

}  // namespace gb

#endif
