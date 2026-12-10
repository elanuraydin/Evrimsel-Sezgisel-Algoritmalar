"""Memetik genetik algoritma: genetik algoritma + yerel arama.

genetik_algoritma.py hiç değiştirilmeden kullanılır. Seçim, çaprazlama,
mutasyon, elitizm, popülasyon ve olasılıklar onunla aynıdır. Tek fark:
  - Her çocuk YEREL_ARAMA_OLASILIGI ile kısa bir yerel aramadan geçer.
  - Yerel arama: rastgele bir taşıma (bir ili başka araca ya da aynı
    rotada başka yere koyma) ya da 2-opt (bir rota parçasını ters çevirme)
    denenir. Plan kısalırsa kabul edilir. Arka arkaya YEREL_ARAMA_DENEME
    deneme iyileşme getirmezse arama durur.
  - Yerel aramada hesaplanan her plan da ortak.Butce ile sayılır; yani
    memetik GA'ya fazladan bütçe verilmez.
  - İyileşen plan tekrar kromozoma çevrilir (araç ataması + ziyaret sırası),
    böylece yerel aramanın bulduğu iyileşme sonraki nesillere aktarılır.
"""

import random

import ortak
import genetik_algoritma as ga

YEREL_ARAMA_OLASILIGI = 0.05   # parametre ayarıyla seçildi (önceki: 0.1)
YEREL_ARAMA_DENEME = 50   # parametre ayarıyla seçildi (önceki: 20)

ARAC_SAYISI = ortak.ARAC_SAYISI
ARAC_KAPASITESI = ortak.ARAC_KAPASITESI
TALEPLER = ortak.TALEPLER
SEHIR_INDEKS = {s: i for i, s in enumerate(ga.TESLIMAT_SEHIRLERI)}


# --------------------------------------------------
# 1. PLAN <-> KROMOZOM
# --------------------------------------------------

def bireye_cevir(rotalar):
    """Rotalardan kromozom: sıra = rotalar arka arkaya, atama = araç no."""
    sira, atamalar = [], [0] * ga.SEHIR_SAYISI
    for arac, rota in enumerate(rotalar):
        for sehir in rota:
            i = SEHIR_INDEKS[sehir]
            sira.append(i)
            atamalar[i] = arac
    return sira, atamalar


# --------------------------------------------------
# 2. YEREL ARAMA
# --------------------------------------------------

def rastgele_hamle(rotalar, rng):
    """Taşıma ya da 2-opt. Uygun hamle bulunamazsa None."""
    for _ in range(30):
        yeni = [r[:] for r in rotalar]
        if rng.random() < 0.5:                              # taşıma
            a1 = rng.randrange(ARAC_SAYISI)
            a2 = rng.randrange(ARAC_SAYISI)
            if a1 != a2 and len(yeni[a1]) <= 1:
                continue
            sehir = yeni[a1].pop(rng.randrange(len(yeni[a1])))
            if a1 != a2 and sum(TALEPLER[s] for s in yeni[a2]) + TALEPLER[sehir] > ARAC_KAPASITESI:
                continue
            yeni[a2].insert(rng.randint(0, len(yeni[a2])), sehir)
        else:                                               # 2-opt
            a = rng.randrange(ARAC_SAYISI)
            if len(yeni[a]) < 2:
                continue
            i, j = sorted(rng.sample(range(len(yeni[a])), 2))
            yeni[a][i:j + 1] = reversed(yeni[a][i:j + 1])
        if yeni != rotalar:
            return yeni
    return None


def yerel_arama(rotalar, mesafe, rng, butce):
    basarisiz = 0
    while basarisiz < YEREL_ARAMA_DENEME and not butce.bitti():
        yeni = rastgele_hamle(rotalar, rng)
        if yeni is None:
            break
        yeni_mesafe = butce.degerlendir(yeni)
        if yeni_mesafe < mesafe:
            rotalar, mesafe, basarisiz = yeni, yeni_mesafe, 0
        else:
            basarisiz += 1
    return rotalar, mesafe


# --------------------------------------------------
# 3. MEMETİK GA (döngü genetik_algoritma.calistir ile aynı)
# --------------------------------------------------

def calistir(rng, butce):

    if butce.kalan() < ga.POPULASYON:
        raise ValueError("Bütçe başlangıç popülasyonu için bile yetmiyor.")

    populasyon = [ga.rastgele_birey_olustur(rng) for _ in range(ga.POPULASYON)]
    uygunluk = [ga.uygunluk_hesapla(b, butce) for b in populasyon]

    en_iyi_i = min(range(ga.POPULASYON), key=lambda i: uygunluk[i])
    en_iyi_birey, en_iyi_mesafe = populasyon[en_iyi_i], uygunluk[en_iyi_i]

    nesil, yerel_arama_sayisi = 0, 0
    while not butce.bitti():

        sirali = sorted(range(ga.POPULASYON), key=lambda i: uygunluk[i])
        yeni_populasyon = [populasyon[i] for i in sirali[:ga.ELIT_SAYISI]]
        yeni_uygunluk = [uygunluk[i] for i in sirali[:ga.ELIT_SAYISI]]

        while len(yeni_populasyon) < ga.POPULASYON and not butce.bitti():

            ebeveyn1 = ga.turnuva_secimi(populasyon, uygunluk, rng)
            ebeveyn2 = ga.turnuva_secimi(populasyon, uygunluk, rng)

            if rng.random() < ga.CAPRAZLAMA_OLASILIGI:
                cocuk = ga.caprazlama(ebeveyn1, ebeveyn2, rng)
            else:
                cocuk = (ebeveyn1[0][:], ebeveyn1[1][:])

            if rng.random() < ga.MUTASYON_OLASILIGI:
                cocuk = ga.mutasyon(cocuk, rng)

            deger = ga.uygunluk_hesapla(cocuk, butce)

            # Memetik adım: yerel arama
            if rng.random() < YEREL_ARAMA_OLASILIGI and not butce.bitti():
                rotalar, deger = yerel_arama(ga.rotalari_olustur(cocuk), deger, rng, butce)
                cocuk = bireye_cevir(rotalar)
                yerel_arama_sayisi += 1

            if not ortak.rotalar_gecerli_mi(ga.rotalari_olustur(cocuk)):
                raise RuntimeError("Geçersiz birey oluşturuldu.")

            yeni_populasyon.append(cocuk)
            yeni_uygunluk.append(deger)

            if deger < en_iyi_mesafe:
                en_iyi_birey, en_iyi_mesafe = cocuk, deger

        if len(yeni_populasyon) < ga.POPULASYON:   # bütçe nesil ortasında bitti
            break

        populasyon, uygunluk = yeni_populasyon, yeni_uygunluk
        nesil += 1

    return (ga.rotalari_olustur(en_iyi_birey), en_iyi_mesafe,
            {"nesil": nesil, "yerel_arama": yerel_arama_sayisi})


if __name__ == "__main__":
    # Hızlı deneme: 1 koşu, 10.000 değerlendirme
    b = ortak.Butce(10000)
    rotalar, mesafe, bilgi = calistir(random.Random(1000), b)
    print(f"{mesafe:.1f} km, {b.kullanilan} değerlendirme, {bilgi}")
    for r in rotalar:
        print(" -> ".join([ortak.KAYNAK] + r + [ortak.KAYNAK]))
