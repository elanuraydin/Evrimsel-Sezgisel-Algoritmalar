"""Diferansiyel gelişim (DE) ve DE + yerel arama - Storn ve Price (1997).

Ders slaytındaki üç adım (DE/rand/1/bin):
  mutant   v = x_r1 + F * (x_r2 - x_r3)       r1, r2, r3 birbirinden ve x'ten farklı
  deneme   u_j = v_j  eğer rand <= CR ya da j = j_rand;  değilse x_j
  düello   x <- u  eğer f(u) <= f(x)

Problem kesikli olduğu için PSO'daki rastgele anahtar temsili aynen kullanılır
(pso.coz / pso.anahtara_cevir): 40 sıra anahtarı [0, 1] ve 40 araç anahtarı
[0, ARAC_SAYISI). Anahtarlar GA'nın kapasite onarımıyla plana çevrilir.
Mutant sınırın dışına çıkarsa o boyut sınıra çekilir (PSO ile aynı kural).
Her deneme bireyinin planı 1 değerlendirme sayılır (ortak.Butce).

DE + yerel arama (ablasyon): yerel arama hamleleri ve olasılığı PSO + yerel
arama ile aynıdır (memetik_ga.yerel_arama: taşıma ve 2-opt; olasılık 0,05).
Fark yalnızca uygulandığı yerdedir: DE'de düellodan sonra popülasyonda kalan
birey cilalanır ve iyileşen plan anahtarlara çevrilip yerine yazılır. (İlk
denemede yerel arama deneme bireyine, düellodan önce uygulanmıştı; cilalanan
deneme bireyi çoğu zaman hedefi geçemediği için iyileşme kayboluyor ve arama
yaklaşık 15.000 değerlendirmeden sonra duruyordu.) Aramadaki her plan bütçeden
düşer. İki sürüm F ve CR için ayrı ayrı ayarlanır.
"""

import random

import ortak
import memetik_ga as mga
import pso

BOYUT = pso.BOYUT
ALT, UST = pso.ALT, pso.UST

NP = 50         # popülasyon büyüklüğü
F = 0.5         # ölçek katsayısı
CR = 0.9        # çaprazlama oranı
YA_F = 0.2      # DE + yerel arama için ayrı ayarlandı (önceki: 0.5)
YA_CR = 0.9


def _calistir(rng, butce, yerel_aramali):

    if butce.kalan() < NP:
        raise ValueError("Bütçe başlangıç popülasyonu için bile yetmiyor.")
    f_k, cr = (YA_F, YA_CR) if yerel_aramali else (F, CR)
    yerel_arama_sayisi = 0

    X = [[rng.uniform(ALT[d], UST[d]) for d in range(BOYUT)] for _ in range(NP)]
    fx = [butce.degerlendir(pso.coz(x)) for x in X]

    nesil = 0
    while not butce.bitti():
        for i in range(NP):
            if butce.bitti():
                break
            r1, r2, r3 = rng.sample([j for j in range(NP) if j != i], 3)
            a, b, c, x = X[r1], X[r2], X[r3], X[i]
            j_rand = rng.randrange(BOYUT)
            u = x[:]
            for d in range(BOYUT):
                if d == j_rand or rng.random() <= cr:
                    v = a[d] + f_k * (b[d] - c[d])
                    if v < ALT[d]:
                        v = ALT[d]
                    elif v > UST[d]:
                        v = UST[d]
                    u[d] = v
            fu = butce.degerlendir(pso.coz(u))
            if fu <= fx[i]:          # düello
                X[i], fx[i] = u, fu

            # Yerel arama: düellodan sonra popülasyonda kalan birey olasılıkla
            # cilalanır; iyileşen plan anahtarlara çevrilip yerine yazılır.
            if yerel_aramali and rng.random() < mga.YEREL_ARAMA_OLASILIGI and not butce.bitti():
                yeni, yeni_f = mga.yerel_arama(pso.coz(X[i]), fx[i], rng, butce)
                yerel_arama_sayisi += 1
                if yeni_f < fx[i]:
                    X[i], fx[i] = pso.anahtara_cevir(yeni), yeni_f
        nesil += 1

    en_iyi = min(range(NP), key=lambda j: fx[j])
    rotalar = pso.coz(X[en_iyi])
    if not ortak.rotalar_gecerli_mi(rotalar) or abs(ortak.toplam_mesafe(rotalar) - fx[en_iyi]) > 1e-6:
        raise RuntimeError("Geçersiz plan bulundu.")
    bilgi = {"nesil": nesil}
    if yerel_aramali:
        bilgi["yerel_arama"] = yerel_arama_sayisi
    return rotalar, float(fx[en_iyi]), bilgi


def calistir(rng, butce):
    """Saf DE."""
    return _calistir(rng, butce, yerel_aramali=False)


def calistir_ya(rng, butce):
    """DE + yerel arama."""
    return _calistir(rng, butce, yerel_aramali=True)


if __name__ == "__main__":
    for ad, fonk in [("DE", calistir), ("DE + yerel arama", calistir_ya)]:
        b = ortak.Butce(10000)
        rotalar, mesafe, bilgi = fonk(random.Random(1000), b)
        print(f"{ad}: {mesafe:.1f} km, {b.kullanilan} değerlendirme, {bilgi}")
        for r in rotalar:
            print("   " + " -> ".join([ortak.KAYNAK] + r + [ortak.KAYNAK]))
