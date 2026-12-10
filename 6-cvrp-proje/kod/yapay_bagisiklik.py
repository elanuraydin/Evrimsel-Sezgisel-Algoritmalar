"""Yapay bağışıklık: klonal seçilim (CLONALG) - de Castro ve Von Zuben (2002).

Ders slaytındaki beş adım:
  1. Değerlendir: her antikorun afinitesini (planın kısalığını) ölç.
  2. Klonla: iyi olanı çok, kötü olanı az kopyala.
       klon sayısı = yuvarla(BETA * N / sıra)   (sıra: en iyi 1, en kötü N)
  3. Hipermutasyon: iyinin kopyalarını az, kötününkileri çok değiştir.
       hamle sayısı = tavan(EN_FAZLA_HAMLE * e^(-RHO * a))
       a = normalize afinite (en iyi 1, en kötü 0)
  4. Seç ve hatırla: her antikor en iyi klonuyla yer değiştirir (klon daha
     kısaysa); en iyi plan ayrıca saklanır.
  5. Tazele: en kötü D antikor rastgele yenileriyle değiştirilir.

CVRP'ye uyarlama: antikor doğrudan plandır (her aracın il listesi), rastgele
anahtar gerekmez. Hipermutasyondaki her hamle memetik_ga.rastgele_hamle ile
yapılır (taşıma ya da 2-opt, kapasiteyi aşmayan). Yeni antikorlar GA'nın
rastgele birey üretimiyle (kapasite onarımlı) oluşturulur.
Her klonun ve her yeni antikorun planı 1 değerlendirme sayılır (ortak.Butce).
"""

import math
import random

import ortak
import genetik_algoritma as ga
import memetik_ga as mga

N = 20           # antikor (popülasyon) sayısı
BETA = 1.0       # klon çarpanı
RHO = 5.0        # hipermutasyon düşüş hızı; parametre ayarıyla seçildi (önceki: 3.0)
D = 2            # her nesilde tazelenen en kötü antikor sayısı
EN_FAZLA_HAMLE = max(2, round(0.25 * ga.SEHIR_SAYISI))   # en kötü antikorun hamle sayısı


def rastgele_plan(rng):
    return ga.rotalari_olustur(ga.rastgele_birey_olustur(rng))


def hipermutasyon(plan, hamle_sayisi, rng):
    yeni = plan
    for _ in range(hamle_sayisi):
        h = mga.rastgele_hamle(yeni, rng)
        if h is not None:
            yeni = h
    return yeni


def calistir(rng, butce):

    if butce.kalan() < N:
        raise ValueError("Bütçe başlangıç popülasyonu için bile yetmiyor.")

    pop = [rastgele_plan(rng) for _ in range(N)]
    f = [butce.degerlendir(p) for p in pop]
    i0 = min(range(N), key=lambda i: f[i])
    en_iyi, en_iyi_f = [r[:] for r in pop[i0]], f[i0]
    nesil = 0

    while not butce.bitti():
        sira = sorted(range(N), key=lambda i: f[i])            # en iyi başta
        f_min, f_max = f[sira[0]], f[sira[-1]]
        for derece, i in enumerate(sira, start=1):
            if butce.bitti():
                break
            a = 1.0 if f_max == f_min else (f_max - f[i]) / (f_max - f_min)
            klon_sayisi = max(1, round(BETA * N / derece))
            hamle = max(1, math.ceil(EN_FAZLA_HAMLE * math.exp(-RHO * a)))
            for _ in range(klon_sayisi):
                if butce.bitti():
                    break
                klon = hipermutasyon(pop[i], hamle, rng)
                fk = butce.degerlendir(klon)
                if fk < f[i]:                                  # en iyi klonla yer değiştir
                    pop[i], f[i] = klon, fk
                    if fk < en_iyi_f:
                        en_iyi, en_iyi_f = [r[:] for r in klon], fk

        # Tazele: en kötü D antikor rastgele yenileriyle değişir
        for i in sorted(range(N), key=lambda j: f[j], reverse=True)[:D]:
            if butce.bitti():
                break
            pop[i] = rastgele_plan(rng)
            f[i] = butce.degerlendir(pop[i])
            if f[i] < en_iyi_f:
                en_iyi, en_iyi_f = [r[:] for r in pop[i]], f[i]
        nesil += 1

    if not ortak.rotalar_gecerli_mi(en_iyi) or abs(ortak.toplam_mesafe(en_iyi) - en_iyi_f) > 1e-6:
        raise RuntimeError("Geçersiz plan bulundu.")
    return en_iyi, float(en_iyi_f), {"nesil": nesil}


if __name__ == "__main__":
    b = ortak.Butce(10000)
    rotalar, mesafe, bilgi = calistir(random.Random(1000), b)
    print(f"Yapay bağışıklık: {mesafe:.1f} km, {b.kullanilan} değerlendirme, {bilgi}")
    for r in rotalar:
        print("   " + " -> ".join([ortak.KAYNAK] + r + [ortak.KAYNAK]))
