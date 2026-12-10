"""Tabu arama.

Takas ve taşıma komşuluğu, tabu süresi 8, adım başına 60 komşu, aspirasyon kuralı.
İncelenen her komşu = 1 değerlendirme. Komşu kalmazsa yeniden başlar.
"""

import random

import ortak

KAYNAK = ortak.KAYNAK
ARAC_SAYISI = ortak.ARAC_SAYISI
ARAC_KAPASITESI = ortak.ARAC_KAPASITESI

TABU_SURESI = 8
KOMSU_SAYISI = 60   # parametre ayarıyla seçildi (önceki: 30)

GEREKLI_SEHIRLER = ortak.SEHIRLER
SEHIR_NO = ortak.SEHIR_NO
TALEP = {SEHIR_NO[sehir]: talep for sehir, talep in ortak.TALEPLER.items()}


# 1. YARDIMCILAR (çözüm şehir numaralarıyla tutulur)

def isimli(rota_listesi):
    return [[GEREKLI_SEHIRLER[s] for s in rota] for rota in rota_listesi]


def cozum_gecerli_mi(rota_listesi):
    return ortak.rotalar_gecerli_mi(isimli(rota_listesi))


# 2. RASTGELE UYGUN BAŞLANGIÇ ÇÖZÜMÜ

def baslangic_cozumu_olustur(rng):

    sehirler = list(TALEP.keys())
    rng.shuffle(sehirler)
    sehirler.sort(key=lambda sehir: TALEP[sehir], reverse=True)

    rotalar = [[] for _ in range(ARAC_SAYISI)]
    yukler = [0] * ARAC_SAYISI

    def yerlestir(indeks):
        if indeks == len(sehirler):
            return True

        sehir = sehirler[indeks]
        talep = TALEP[sehir]

        araclar = list(range(ARAC_SAYISI))
        rng.shuffle(araclar)

        for arac in araclar:
            if yukler[arac] + talep > ARAC_KAPASITESI:
                continue

            rotalar[arac].append(sehir)
            yukler[arac] += talep

            if yerlestir(indeks + 1):
                return True

            rotalar[arac].pop()
            yukler[arac] -= talep

        return False

    if not yerlestir(0):
        raise RuntimeError("Uygun başlangıç çözümü oluşturulamadı.")

    for rota in rotalar:
        rng.shuffle(rota)

    return rotalar


# 3. KOMŞU ÜRETİMİ: SWAP + RELOCATE

def komsulari_olustur(mevcut, rng):

    komsular = []
    gorulenler = set()

    deneme_sayisi = 0
    maksimum_deneme = KOMSU_SAYISI * 40

    while len(komsular) < KOMSU_SAYISI and deneme_sayisi < maksimum_deneme:

        deneme_sayisi += 1
        aday = [rota[:] for rota in mevcut]

        arac1 = rng.randrange(ARAC_SAYISI)
        arac2 = rng.randrange(ARAC_SAYISI)
        hareket = rng.choice(["swap", "relocate"])

        if hareket == "swap":

            if not aday[arac1] or not aday[arac2]:
                continue

            i = rng.randrange(len(aday[arac1]))
            j = rng.randrange(len(aday[arac2]))

            sehir1 = aday[arac1][i]
            sehir2 = aday[arac2][j]

            if sehir1 == sehir2:
                continue

            aday[arac1][i], aday[arac2][j] = sehir2, sehir1

            if not cozum_gecerli_mi(aday):
                continue

            hamle = ("swap", min(sehir1, sehir2), max(sehir1, sehir2))

        else:

            if arac1 == arac2:
                continue

            if len(aday[arac1]) <= 1 or not aday[arac1]:
                continue

            i = rng.randrange(len(aday[arac1]))
            sehir = aday[arac1][i]

            if sum(TALEP[s] for s in aday[arac2]) + TALEP[sehir] > ARAC_KAPASITESI:
                continue

            aday[arac1].pop(i)
            j = rng.randrange(len(aday[arac2]) + 1)
            aday[arac2].insert(j, sehir)

            if not cozum_gecerli_mi(aday):
                continue

            hamle = ("relocate", sehir, arac1, arac2)

        anahtar = tuple(tuple(rota) for rota in aday)
        if anahtar in gorulenler:
            continue

        gorulenler.add(anahtar)
        komsular.append((aday, hamle))

    return komsular


# 4. TABU ARAMA

def tek_arama(rng, butce, maks_iterasyon=None):
    """Bir başlangıç çözümünden tabu arama. Durma: bütçe biter,
    maks_iterasyon dolar ya da seçilebilir komşu kalmaz."""

    mevcut = baslangic_cozumu_olustur(rng)
    mevcut_deger = butce.degerlendir(isimli(mevcut))

    en_iyi = [rota[:] for rota in mevcut]
    en_iyi_deger = mevcut_deger
    tabu_listesi = {}

    it = 0
    while not butce.bitti() and (maks_iterasyon is None or it < maks_iterasyon):

        komsular = komsulari_olustur(mevcut, rng)
        if not komsular:
            break

        secilen, secilen_deger, secilen_hamle = None, float("inf"), None

        for aday, hamle in komsular:
            if butce.bitti():
                break

            aday_deger = butce.degerlendir(isimli(aday))
            tabu = tabu_listesi.get(hamle, -1) > it

            if tabu and aday_deger >= en_iyi_deger:
                continue

            if aday_deger < secilen_deger:
                secilen, secilen_deger, secilen_hamle = aday, aday_deger, hamle

        if secilen is None:
            break

        mevcut, mevcut_deger = secilen, secilen_deger
        tabu_listesi[secilen_hamle] = it + TABU_SURESI

        if secilen_hamle[0] == "relocate":
            _, sehir, kaynak_arac, hedef_arac = secilen_hamle
            tabu_listesi[("relocate", sehir, hedef_arac, kaynak_arac)] = it + TABU_SURESI

        if mevcut_deger < en_iyi_deger:
            en_iyi = [rota[:] for rota in mevcut]
            en_iyi_deger = mevcut_deger

        it += 1

    return en_iyi, en_iyi_deger


def calistir(rng, butce, maks_iterasyon=None):
    """Bütçe bitene kadar arar. maks_iterasyon verilirse tek arama yapılır
    (H6 davranışı; uyum testinde kullanılır)."""

    en_iyi, en_iyi_deger, yeniden_baslatma = None, float("inf"), 0

    while not butce.bitti():
        cozum, deger = tek_arama(rng, butce, maks_iterasyon)
        if deger < en_iyi_deger:
            en_iyi, en_iyi_deger = cozum, deger
        if maks_iterasyon is not None:
            break
        if not butce.bitti():
            yeniden_baslatma += 1

    return isimli(en_iyi), en_iyi_deger, {"yeniden_baslatma": yeniden_baslatma}


if __name__ == "__main__":
    # Hızlı deneme: 1 koşu, 10.000 değerlendirme
    b = ortak.Butce(10000)
    rotalar, mesafe, bilgi = calistir(random.Random(1000), b)
    print(f"{mesafe:.1f} km, {b.kullanilan} değerlendirme, {bilgi}")
    for r in rotalar:
        print(" -> ".join([ortak.KAYNAK] + r + [ortak.KAYNAK]))
