"""Tepe tırmanma (en dik iniş).

2-opt, takas ve taşıma komşuluklarının hepsine bakar, en iyi iyileştirmeyi seçer.
Yerel optimumda yeni rastgele çözümden yeniden başlar; bütçe bitene kadar sürer.
"""

import random

import ortak

ARAC_SAYISI = ortak.ARAC_SAYISI
ARAC_KAPASITESI = ortak.ARAC_KAPASITESI
TALEPLER = ortak.TALEPLER


# 1. UYGUN BAŞLANGIÇ ÇÖZÜMÜ

def baslangic_cozumu_olustur(rng):
    sehirler = list(TALEPLER)
    rng.shuffle(sehirler)

    # büyük talepler önce yerleştirilir
    sehirler.sort(key=lambda s: TALEPLER[s], reverse=True)

    rotalar = [[] for _ in range(ARAC_SAYISI)]
    yukler = [0] * ARAC_SAYISI

    def yerlestir(konum):
        if konum == len(sehirler):
            return all(len(rota) > 0 for rota in rotalar)

        sehir = sehirler[konum]
        uygun_araclar = [
            k for k in range(ARAC_SAYISI)
            if yukler[k] + TALEPLER[sehir] <= ARAC_KAPASITESI
        ]
        rng.shuffle(uygun_araclar)

        for k in uygun_araclar:
            rotalar[k].append(sehir)
            yukler[k] += TALEPLER[sehir]

            if yerlestir(konum + 1):
                return True

            rotalar[k].pop()
            yukler[k] -= TALEPLER[sehir]

        return False

    if not yerlestir(0):
        raise RuntimeError("Kapasite kısıtlarına uygun başlangıç çözümü oluşturulamadı.")

    for rota in rotalar:
        rng.shuffle(rota)

    if not ortak.rotalar_gecerli_mi(rotalar):
        raise RuntimeError("Oluşturulan başlangıç çözümü geçersiz.")

    return rotalar


# 2. KOMŞULUK TARAMASI

def en_iyi_komsu(rotalar, mevcut_mesafe, butce):
    """Bütün komşulara bakar, en iyi iyileştiren komşuyu döndürür.

    Dönüş: (komşu ya da None, mesafesi, tarama_tamamlandi_mi)
    """
    en_iyi_rotalar = None
    en_iyi_mesafe = mevcut_mesafe

    def dene(aday):
        nonlocal en_iyi_rotalar, en_iyi_mesafe
        aday_mesafe = butce.degerlendir(aday)
        if aday_mesafe < en_iyi_mesafe - 1e-9:
            en_iyi_rotalar = aday
            en_iyi_mesafe = aday_mesafe

    # A) Aynı rota içinde 2-opt: rota parçasını ters çevir.
    for k, rota in enumerate(rotalar):
        for i in range(len(rota) - 1):
            for j in range(i + 1, len(rota)):
                if butce.bitti():
                    return en_iyi_rotalar, en_iyi_mesafe, False
                aday = [r.copy() for r in rotalar]
                aday[k][i:j + 1] = reversed(aday[k][i:j + 1])
                dene(aday)

    # B) Şehirleri aynı veya farklı rotalarda takas et.
    for k1 in range(ARAC_SAYISI):
        for k2 in range(k1, ARAC_SAYISI):
            for i in range(len(rotalar[k1])):
                baslangic_j = i + 1 if k1 == k2 else 0

                for j in range(baslangic_j, len(rotalar[k2])):
                    aday = [r.copy() for r in rotalar]
                    aday[k1][i], aday[k2][j] = aday[k2][j], aday[k1][i]

                    if not ortak.rotalar_gecerli_mi(aday):
                        continue
                    if butce.bitti():
                        return en_iyi_rotalar, en_iyi_mesafe, False
                    dene(aday)

    # C) Bir şehri bir rotadan başka bir rotaya taşı.
    for kaynak in range(ARAC_SAYISI):
        if len(rotalar[kaynak]) <= 1:
            continue

        for i, sehir in enumerate(rotalar[kaynak]):
            for hedef in range(ARAC_SAYISI):
                if hedef == kaynak:
                    continue

                if ortak.rota_yuku(rotalar[hedef]) + TALEPLER[sehir] > ARAC_KAPASITESI:
                    continue

                for konum in range(len(rotalar[hedef]) + 1):
                    aday = [r.copy() for r in rotalar]
                    tasinan = aday[kaynak].pop(i)
                    aday[hedef].insert(konum, tasinan)

                    if not ortak.rotalar_gecerli_mi(aday):
                        continue
                    if butce.bitti():
                        return en_iyi_rotalar, en_iyi_mesafe, False
                    dene(aday)

    return en_iyi_rotalar, en_iyi_mesafe, True


# 3. TEPE TIRMANMA

def calistir(rng, butce, yeniden_baslat=True):
    """Bütçe bitene kadar arar; en iyi çözümü ve mesafesini döndürür.

    yeniden_baslat=False: tek başlangıç, ilk yerel optimumda durur
    (H6 davranışı; zorluk testinde kullanılır).
    """
    en_iyi, en_iyi_mesafe = None, float("inf")
    yerel_optimum_sayisi = 0

    while not butce.bitti():
        mevcut = baslangic_cozumu_olustur(rng)
        mevcut_mesafe = butce.degerlendir(mevcut)

        while True:
            aday, aday_mesafe, tamam = en_iyi_komsu(mevcut, mevcut_mesafe, butce)
            if aday is not None:
                mevcut, mevcut_mesafe = aday, aday_mesafe
            if not tamam:          # bütçe tarama ortasında bitti
                break
            if aday is None:       # daha iyi komşu yok: yerel optimum
                yerel_optimum_sayisi += 1
                break

        if mevcut_mesafe < en_iyi_mesafe:
            en_iyi, en_iyi_mesafe = mevcut, mevcut_mesafe

        if not yeniden_baslat:
            break

    return en_iyi, en_iyi_mesafe, {"yerel_optimum_sayisi": yerel_optimum_sayisi}


if __name__ == "__main__":
    # Hızlı deneme: 1 koşu, 10.000 değerlendirme
    b = ortak.Butce(10000)
    rotalar, mesafe, bilgi = calistir(random.Random(1000), b)
    print(f"{mesafe:.1f} km, {b.kullanilan} değerlendirme, {bilgi}")
    for r in rotalar:
        print(" -> ".join([ortak.KAYNAK] + r + [ortak.KAYNAK]))