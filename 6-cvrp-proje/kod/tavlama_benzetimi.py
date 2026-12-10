"""Tavlama benzetimi.

Takas, taşıma ve 2-opt komşuluğu. Sıcaklık, kullanılan bütçe oranına göre
100'den 0,1'e üstel olarak düşer: T = T0 * (Tmin / T0) ** (kullanilan / butce).
"""

import math
import random

import ortak

KAYNAK = ortak.KAYNAK
ARAC_SAYISI = ortak.ARAC_SAYISI
ARAC_KAPASITESI = ortak.ARAC_KAPASITESI
TALEPLER = ortak.TALEPLER

BASLANGIC_SICAKLIGI = 100.0   # parametre ayarıyla seçildi (önceki: 1000)
MINIMUM_SICAKLIK = 0.1
KOMSU_DENEME_SAYISI = 30

# Yalnızca h6_uyum=True ile kullanılır
H6_SOGUMA_ORANI = 0.995
H6_SICAKLIK_BASINA_ADIM = 20


# 1. YARDIMCILAR (rotalar depo ile başlar ve biter)

def cozum_gecerli_mi(rotalar):
    if len(rotalar) != ARAC_SAYISI:
        return False
    return ortak.rotalar_gecerli_mi([rota[1:-1] for rota in rotalar])


def degerlendir(rotalar, butce):
    return butce.degerlendir([rota[1:-1] for rota in rotalar])


# 2. BAŞLANGIÇ ÇÖZÜMÜ

BASLANGIC_ADIM_SINIRI = 100_000


class _AdimSiniriAsildi(Exception):
    pass


def baslangic_cozumu_olustur(rng):
    """Rastgele sırayla geri izlemeli yerleştirme. Adım sınırı aşılırsa
    iller talebe göre büyükten küçüğe dizilip yeniden denenir."""
    sehirler = list(TALEPLER)
    rng.shuffle(sehirler)
    try:
        return _yerlestir(sehirler, rng, BASLANGIC_ADIM_SINIRI)
    except _AdimSiniriAsildi:
        sehirler.sort(key=lambda s: TALEPLER[s], reverse=True)
        return _yerlestir(sehirler, rng, None)


def _yerlestir_kontrol(sayac, sinir):
    sayac[0] += 1
    if sinir is not None and sayac[0] > sinir:
        raise _AdimSiniriAsildi


def _yerlestir(sehirler, rng, sinir):

    rotalar = [[KAYNAK, KAYNAK] for _ in range(ARAC_SAYISI)]
    yukler = [0] * ARAC_SAYISI
    sayac = [0]

    def yerlestir(sira):
        _yerlestir_kontrol(sayac, sinir)
        if sira == len(sehirler):
            return all(len(r) > 2 for r in rotalar)

        sehir = sehirler[sira]
        talep = TALEPLER[sehir]

        araclar = list(range(ARAC_SAYISI))
        rng.shuffle(araclar)

        for arac in araclar:
            if yukler[arac] + talep > ARAC_KAPASITESI:
                continue

            rotalar[arac].insert(-1, sehir)
            yukler[arac] += talep

            if yerlestir(sira + 1):
                return True

            yukler[arac] -= talep
            rotalar[arac].pop(-2)

        return False

    if not yerlestir(0):
        raise RuntimeError("Başlangıç çözümü oluşturulamadı.")

    return rotalar


# 3. KOMŞU ÇÖZÜM

def komsu_cozum_olustur(mevcut, rng):

    for _ in range(KOMSU_DENEME_SAYISI):

        yeni = [rota.copy() for rota in mevcut]
        hareket = rng.choice(["swap", "relocate", "2opt"])

        if hareket == "swap":

            arac1, arac2 = rng.sample(range(ARAC_SAYISI), 2)

            i = rng.randint(1, len(yeni[arac1]) - 2)
            j = rng.randint(1, len(yeni[arac2]) - 2)

            sehir1 = yeni[arac1][i]
            sehir2 = yeni[arac2][j]

            yuk1 = sum(TALEPLER[s] for s in yeni[arac1][1:-1])
            yuk2 = sum(TALEPLER[s] for s in yeni[arac2][1:-1])

            if (yuk1 - TALEPLER[sehir1] + TALEPLER[sehir2] > ARAC_KAPASITESI
                    or yuk2 - TALEPLER[sehir2] + TALEPLER[sehir1] > ARAC_KAPASITESI):
                continue

            yeni[arac1][i] = sehir2
            yeni[arac2][j] = sehir1

        elif hareket == "relocate":

            arac1, arac2 = rng.sample(range(ARAC_SAYISI), 2)

            if len(yeni[arac1]) <= 3:
                continue

            i = rng.randint(1, len(yeni[arac1]) - 2)
            sehir = yeni[arac1][i]

            if sum(TALEPLER[s] for s in yeni[arac2][1:-1]) + TALEPLER[sehir] > ARAC_KAPASITESI:
                continue

            yeni[arac1].pop(i)
            j = rng.randint(1, len(yeni[arac2]) - 1)
            yeni[arac2].insert(j, sehir)

        else:

            arac = rng.randrange(ARAC_SAYISI)

            if len(yeni[arac]) <= 3:
                continue

            i, j = sorted(rng.sample(range(1, len(yeni[arac]) - 1), 2))
            yeni[arac][i:j + 1] = reversed(yeni[arac][i:j + 1])

        if cozum_gecerli_mi(yeni):
            return yeni

    return None


# 4. TAVLAMA BENZETİMİ

def bir_adim(mevcut, mevcut_mesafe, sicaklik, rng, butce):
    """Bir komşu dener. Dönüş: (mevcut, mevcut_mesafe, bos_komsu_mu)"""

    yeni = komsu_cozum_olustur(mevcut, rng)
    if yeni is None:
        return mevcut, mevcut_mesafe, True

    yeni_mesafe = degerlendir(yeni, butce)
    fark = yeni_mesafe - mevcut_mesafe

    if fark <= 0:
        kabul = True
    else:
        kabul = rng.random() < math.exp(-fark / sicaklik)

    if kabul:
        return yeni, yeni_mesafe, False
    return mevcut, mevcut_mesafe, False


def calistir(rng, butce, h6_uyum=False):
    """Bütçe bitene kadar arar.

    h6_uyum=True: H6'nın adım tabanlı soğuma planı (uyum testi için).
    """
    mevcut = baslangic_cozumu_olustur(rng)
    mevcut_mesafe = degerlendir(mevcut, butce)
    en_iyi, en_iyi_mesafe = mevcut, mevcut_mesafe
    bos_komsu = 0

    def guncelle():
        nonlocal en_iyi, en_iyi_mesafe
        if mevcut_mesafe < en_iyi_mesafe:
            en_iyi, en_iyi_mesafe = mevcut, mevcut_mesafe

    if h6_uyum:
        sicaklik = 1000.0   # H6'daki başlangıç sıcaklığı
        while sicaklik > MINIMUM_SICAKLIK and not butce.bitti():
            for _ in range(H6_SICAKLIK_BASINA_ADIM):
                if butce.bitti():
                    break
                mevcut, mevcut_mesafe, bos = bir_adim(mevcut, mevcut_mesafe, sicaklik, rng, butce)
                bos_komsu += bos
                guncelle()
            sicaklik *= H6_SOGUMA_ORANI
    else:
        oran = MINIMUM_SICAKLIK / BASLANGIC_SICAKLIGI
        ardisik_bos = 0
        while not butce.bitti():
            sicaklik = BASLANGIC_SICAKLIGI * oran ** (butce.kullanilan / butce.limit)
            mevcut, mevcut_mesafe, bos = bir_adim(mevcut, mevcut_mesafe, sicaklik, rng, butce)
            bos_komsu += bos
            ardisik_bos = ardisik_bos + 1 if bos else 0
            if ardisik_bos > 10000:
                raise RuntimeError("Uzun süre geçerli komşu üretilemedi.")
            guncelle()

    rotalar = [rota[1:-1] for rota in en_iyi]
    return rotalar, en_iyi_mesafe, {"bos_komsu": bos_komsu}


if __name__ == "__main__":
    # Hızlı deneme: 1 koşu, 10.000 değerlendirme
    b = ortak.Butce(10000)
    rotalar, mesafe, bilgi = calistir(random.Random(1000), b)
    print(f"{mesafe:.1f} km, {b.kullanilan} değerlendirme, {bilgi}")
    for r in rotalar:
        print(" -> ".join([ortak.KAYNAK] + r + [ortak.KAYNAK]))
