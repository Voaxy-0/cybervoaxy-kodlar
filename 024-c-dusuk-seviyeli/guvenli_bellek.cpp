// guvenli_bellek.cpp - C++ ile belleği akıllı işaretçi ve sınır kontrolüyle yönetmek.
// Zararsız eğitim örneği. MIT Lisansı, CyberVoaxy.
#include <iostream>
#include <memory>
#include <stdexcept>
#include <vector>

int main() {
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
    return 0;
}
