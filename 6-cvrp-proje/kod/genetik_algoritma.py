"""Genetik algoritma.

Kromozom: ziyaret sırası + her ilin araç numarası. Turnuva seçimi, sıralı
çaprazlama (OX), takas / ters çevirme mutasyonu, elitizm. Bütçe bitene kadar sürer.
"""

import random

import ortak

KAYNAK = ortak.KAYNAK
TALEPLER = ortak.TALEPLER
ARAC_SAYISI = ortak.ARAC_SAYISI
ARAC_KAPASITESI = ortak.ARAC_KAPASITESI

POPULASYON = 50   # parametre ayarıyla seçildi (önceki: 100)
ELIT_SAYISI = 2
TURNUVA_BOYUTU = 3
CAPRAZLAMA_OLASILIGI = 0.9
MUTASYON_OLASILIGI = 0.5   # parametre ayarıyla seçildi (önceki: 0.2)

TESLIMAT_SEHIRLERI = [s for s in ortak.SEHIRLER if s != KAYNAK]
SEHIR_SAYISI = len(TESLIMAT_SEHIRLERI)
TALEP_LISTESI = [TALEPLER[s] for s in TESLIMAT_SEHIRLERI]


# 1. KROMOZOM VE KAPASİTE ONARIMI
# Kromozom: (ziyaret sırası, her şehrin araç numarası)

def atama_onar(tercihler, rng):
    """Araç kapasitelerini ve boş araç kısıtını korur."""

    yukler = [0] * ARAC_SAYISI
    atamalar = [-1] * SEHIR_SAYISI
    siralama = sorted(range(SEHIR_SAYISI), key=lambda i: TALEP_LISTESI[i], reverse=True)

    def yerlestir(k):
        if k == SEHIR_SAYISI:
            return all(yuk > 0 for yuk in yukler)

        if SEHIR_SAYISI - k < sum(yuk == 0 for yuk in yukler):
            return False

        sehir = siralama[k]
        talep = TALEP_LISTESI[sehir]
        tercih = tercihler[sehir]
        araclar = [tercih] + [a for a in range(ARAC_SAYISI) if a != tercih]

        for arac in araclar:
            if yukler[arac] + talep > ARAC_KAPASITESI:
                continue

            yukler[arac] += talep
            atamalar[sehir] = arac

            if yerlestir(k + 1):
                return True

            yukler[arac] -= talep
            atamalar[sehir] = -1

        return False

    return atamalar if yerlestir(0) else None


def rastgele_birey_olustur(rng):
    sira = list(range(SEHIR_SAYISI))
    rng.shuffle(sira)
    tercihler = [rng.randrange(ARAC_SAYISI) for _ in range(SEHIR_SAYISI)]
    atamalar = atama_onar(tercihler, rng)
    if atamalar is None:
        raise RuntimeError("Geçerli araç ataması oluşturulamadı.")
    return sira, atamalar


def rotalari_olustur(birey):
    sira, atamalar = birey
    rotalar = [[] for _ in range(ARAC_SAYISI)]
    for sehir in sira:
        rotalar[atamalar[sehir]].append(TESLIMAT_SEHIRLERI[sehir])
    return rotalar


def uygunluk_hesapla(birey, butce):
    return butce.degerlendir(rotalari_olustur(birey))


# 2. GENETİK OPERATÖRLER

def turnuva_secimi(populasyon, uygunluk, rng):
    adaylar = rng.sample(range(len(populasyon)), TURNUVA_BOYUTU)
    return populasyon[min(adaylar, key=lambda i: uygunluk[i])]


def sirali_caprazlama(ebeveyn1, ebeveyn2, rng):
    """Order Crossover (OX)."""
    n = len(ebeveyn1)
    i, j = sorted(rng.sample(range(n), 2))

    cocuk = [None] * n
    cocuk[i:j + 1] = ebeveyn1[i:j + 1]
    parca = set(ebeveyn1[i:j + 1])

    sira = [ebeveyn2[(j + 1 + m) % n] for m in range(n)]
    sira = [gen for gen in sira if gen not in parca]

    for m, gen in enumerate(sira):
        cocuk[(j + 1 + m) % n] = gen

    return cocuk


def caprazlama(ebeveyn1, ebeveyn2, rng):
    sira1, atama1 = ebeveyn1
    sira2, atama2 = ebeveyn2

    yeni_sira = sirali_caprazlama(sira1, sira2, rng)
    tercihler = [atama1[s] if rng.random() < 0.5 else atama2[s] for s in range(SEHIR_SAYISI)]

    yeni_atama = atama_onar(tercihler, rng)
    if yeni_atama is None:
        yeni_atama = rastgele_birey_olustur(rng)[1]

    return yeni_sira, yeni_atama


def mutasyon(birey, rng, ters_cevirme_duzeltmesi=True):
    sira, atamalar = birey
    yeni_sira = sira[:]
    tercihler = atamalar[:]

    # Şehir sırası mutasyonu
    if ters_cevirme_duzeltmesi:
        i, j = sorted(rng.sample(range(SEHIR_SAYISI), 2))   # i < j olması için sıralanır
    else:
        i, j = rng.sample(range(SEHIR_SAYISI), 2)           # eski H6 davranışı

    if rng.random() < 0.5:
        yeni_sira[i], yeni_sira[j] = yeni_sira[j], yeni_sira[i]
    else:
        yeni_sira[i:j + 1] = reversed(yeni_sira[i:j + 1])

    # Araç ataması mutasyonu
    sehir = rng.randrange(SEHIR_SAYISI)
    tercihler[sehir] = rng.choice([a for a in range(ARAC_SAYISI) if a != tercihler[sehir]])

    yeni_atama = atama_onar(tercihler, rng)
    if yeni_atama is None:
        yeni_atama = atamalar

    return yeni_sira, yeni_atama


# 3. GENETİK ALGORİTMA

def calistir(rng, butce, maks_nesil=None, ters_cevirme_duzeltmesi=True):
    """Bütçe bitene kadar (ya da maks_nesil dolana kadar) evrim."""

    if butce.kalan() < POPULASYON:
        raise ValueError("Bütçe başlangıç popülasyonu için bile yetmiyor.")

    populasyon = [rastgele_birey_olustur(rng) for _ in range(POPULASYON)]
    uygunluk = [uygunluk_hesapla(b, butce) for b in populasyon]

    en_iyi_i = min(range(POPULASYON), key=lambda i: uygunluk[i])
    en_iyi_birey, en_iyi_mesafe = populasyon[en_iyi_i], uygunluk[en_iyi_i]

    nesil = 0
    while not butce.bitti() and (maks_nesil is None or nesil < maks_nesil):

        sirali = sorted(range(POPULASYON), key=lambda i: uygunluk[i])
        yeni_populasyon = [populasyon[i] for i in sirali[:ELIT_SAYISI]]
        yeni_uygunluk = [uygunluk[i] for i in sirali[:ELIT_SAYISI]]

        while len(yeni_populasyon) < POPULASYON and not butce.bitti():

            ebeveyn1 = turnuva_secimi(populasyon, uygunluk, rng)
            ebeveyn2 = turnuva_secimi(populasyon, uygunluk, rng)

            if rng.random() < CAPRAZLAMA_OLASILIGI:
                cocuk = caprazlama(ebeveyn1, ebeveyn2, rng)
            else:
                cocuk = (ebeveyn1[0][:], ebeveyn1[1][:])

            if rng.random() < MUTASYON_OLASILIGI:
                cocuk = mutasyon(cocuk, rng, ters_cevirme_duzeltmesi)

            if not ortak.rotalar_gecerli_mi(rotalari_olustur(cocuk)):
                raise RuntimeError("Geçersiz birey oluşturuldu.")

            deger = uygunluk_hesapla(cocuk, butce)
            yeni_populasyon.append(cocuk)
            yeni_uygunluk.append(deger)

            if deger < en_iyi_mesafe:
                en_iyi_birey, en_iyi_mesafe = cocuk, deger

        if len(yeni_populasyon) < POPULASYON:   # bütçe nesil ortasında bitti
            break

        populasyon, uygunluk = yeni_populasyon, yeni_uygunluk
        nesil += 1

    return rotalari_olustur(en_iyi_birey), en_iyi_mesafe, {"nesil": nesil}


if __name__ == "__main__":
    # Hızlı deneme: 1 koşu, 10.000 değerlendirme
    b = ortak.Butce(10000)
    rotalar, mesafe, bilgi = calistir(random.Random(1000), b)
    print(f"{mesafe:.1f} km, {b.kullanilan} değerlendirme, {bilgi}")
    for r in rotalar:
        print(" -> ".join([ortak.KAYNAK] + r + [ortak.KAYNAK]))
