"""Karınca Kolonisi Algoritması: Ant System (AS) ve MAX-MIN Ant System (MMAS).

Karınca planı araç araç kurar; sonraki ili tau^alfa * eta^beta (eta = 1 / mesafe)
olasılığıyla seçer, son araç dışında depoya dönmeyi de seçebilir. Her karıncanın
kurduğu plan = 1 değerlendirme. Yerel arama yoktur.
"""

import random
from bisect import bisect_right
from itertools import accumulate

import numpy as np

import ortak

KARINCA_SAYISI = 30
ALFA = 1.0
BETA = 2.0
RHO_AS = 0.5
RHO_MMAS = 0.1   # parametre ayarıyla seçildi (önceki: 0.02)
MAKS_YENIDEN_KURMA = 100

_N = len(ortak.SEHIRLER)
_DEPO = ortak.SEHIR_NO[ortak.KAYNAK]
_MUSTERI = [ortak.SEHIR_NO[s] for s in ortak.TALEPLER]
_TALEP = np.zeros(_N)
for _s, _t in ortak.TALEPLER.items():
    _TALEP[ortak.SEHIR_NO[_s]] = _t

_MUSTERI_SIRALI = sorted(_MUSTERI)
_TALEP_LISTE = _TALEP.tolist()

with np.errstate(divide="ignore"):
    _ETA_BETA = np.where(ortak.MESAFE > 0, 1.0 / ortak.MESAFE, 0.0) ** BETA


# 1. ÇÖZÜM KURMA

def _rulet(agirliklar, adaylar, rng):
    """Rulet seçimi: birikimli toplamda 'toplam > r' olan ilk aday."""
    birikimli = list(accumulate(agirliklar))
    toplam = birikimli[-1]
    if toplam <= 0:
        return adaylar[rng.randrange(len(adaylar))]
    r = rng.random() * toplam
    return adaylar[min(bisect_right(birikimli, r), len(adaylar) - 1)]


def _en_ucuz_ekleme(rotalar, yukler, sehir):
    M = ortak.MESAFE
    en_iyi = None
    for k, rota in enumerate(rotalar):
        if yukler[k] + _TALEP[sehir] > ortak.ARAC_KAPASITESI:
            continue
        duraklar = [_DEPO] + rota + [_DEPO]
        for p in range(len(duraklar) - 1):
            a, b = duraklar[p], duraklar[p + 1]
            artis = M[a, sehir] + M[sehir, b] - M[a, b]
            if en_iyi is None or artis < en_iyi[0]:
                en_iyi = (artis, k, p)
    if en_iyi is None:
        return False
    _, k, p = en_iyi
    rotalar[k].insert(p, sehir)
    yukler[k] += _TALEP[sehir]
    return True


def karinca_cozumu(cazibe, rng):
    """Bir karıncanın planı: şehir numaralarından rota listesi (geçerli) ya da None.

    cazibe[i][j] = tau[i][j]^alfa * eta[i][j]^beta (iterasyon başında bir kez hesaplanır).
    """
    K = ortak.ARAC_SAYISI
    Q = ortak.ARAC_KAPASITESI
    talep = _TALEP_LISTE
    ziyaret_edilmedi = list(_MUSTERI_SIRALI)
    rotalar, yukler = [], []

    for k in range(K):
        rota, yuk, i = [], 0.0, _DEPO
        sonraki_arac = K - k - 1
        while len(ziyaret_edilmedi) > sonraki_arac:   # sonraki her kamyona en az bir il bırak
            adaylar = [j for j in ziyaret_edilmedi if talep[j] + yuk <= Q]
            if not adaylar:
                break
            # son kamyon değilse depoya dönmek de bir seçenek
            if rota and sonraki_arac > 0:
                adaylar.append(_DEPO)
            satir = cazibe[i]
            j = _rulet([satir[a] for a in adaylar], adaylar, rng)
            if j == _DEPO:
                break
            rota.append(j)
            yuk += talep[j]
            ziyaret_edilmedi.remove(j)
            i = j
        rotalar.append(rota)
        yukler.append(yuk)

    if any(len(r) == 0 for r in rotalar):
        return None
    for s in list(ziyaret_edilmedi):              # yerleşemeyen iller: en ucuz ekleme
        if not _en_ucuz_ekleme(rotalar, yukler, s):
            return None
    return rotalar


def _isimli(rotalar):
    return [[ortak.SEHIRLER[s] for s in rota] for rota in rotalar]


def _kenarlar(rotalar):
    for rota in rotalar:
        duraklar = [_DEPO] + rota + [_DEPO]
        for a, b in zip(duraklar[:-1], duraklar[1:]):
            yield a, b


def _en_yakin_komsu_uzunlugu():
    """Başlangıç feromeni için bir ölçek (bütçeden düşmez; yalnız tau0 için)."""
    M = ortak.MESAFE
    kalan = set(_MUSTERI)
    toplam = 0.0
    while kalan:
        i, yuk = _DEPO, 0.0
        while True:
            aday = [j for j in kalan if yuk + _TALEP[j] <= ortak.ARAC_KAPASITESI]
            if not aday:
                break
            j = min(aday, key=lambda j: M[i, j])
            toplam += M[i, j]
            yuk += _TALEP[j]
            kalan.remove(j)
            i = j
        toplam += M[i, _DEPO]
    return toplam


# 2. ACO

def calistir(rng, butce, surum="MMAS", rho=None, karinca_sayisi=KARINCA_SAYISI):
    """surum: "AS" ya da "MMAS". Bütçe bitene kadar iterasyon yapar."""
    if surum not in ("AS", "MMAS"):
        raise ValueError("surum 'AS' ya da 'MMAS' olmalı")
    if rho is None:
        rho = RHO_AS if surum == "AS" else RHO_MMAS

    L_nn = _en_yakin_komsu_uzunlugu()
    n = len(_MUSTERI)
    if surum == "AS":
        tau = np.full((_N, _N), karinca_sayisi / L_nn)
        tau_min = tau_max = None
    else:
        tau_max = 1.0 / (rho * L_nn)
        tau_min = tau_max / (2.0 * n)
        tau = np.full((_N, _N), tau_max)

    en_iyi, en_iyi_deger = None, float("inf")
    iterasyon = basarisiz = 0

    while not butce.bitti():
        cazibe = ((tau ** ALFA) * _ETA_BETA).tolist()
        iterasyon_cozumleri = []

        for _ in range(karinca_sayisi):
            if butce.bitti():
                break
            for _deneme in range(MAKS_YENIDEN_KURMA):
                rotalar = karinca_cozumu(cazibe, rng)
                if rotalar is not None:
                    break
                basarisiz += 1
            else:
                raise RuntimeError("Karınca uygun çözüm kuramadı.")
            deger = butce.degerlendir(_isimli(rotalar))
            iterasyon_cozumleri.append((deger, rotalar))
            if deger < en_iyi_deger:
                en_iyi, en_iyi_deger = rotalar, deger

        if not iterasyon_cozumleri:
            break

        # Unut: buharlaşma
        tau *= (1.0 - rho)

        # İşaretle: iz bırakma
        if surum == "AS":
            for deger, rotalar in iterasyon_cozumleri:
                for a, b in _kenarlar(rotalar):
                    tau[a, b] += 1.0 / deger
                    tau[b, a] += 1.0 / deger
        else:
            deger, rotalar = min(iterasyon_cozumleri, key=lambda x: x[0])
            for a, b in _kenarlar(rotalar):
                tau[a, b] += 1.0 / deger
                tau[b, a] += 1.0 / deger
            tau_max = 1.0 / (rho * en_iyi_deger)
            tau_min = tau_max / (2.0 * n)
            np.clip(tau, tau_min, tau_max, out=tau)

        iterasyon += 1

    return _isimli(en_iyi), en_iyi_deger, {"iterasyon": iterasyon, "yeniden_kurma": basarisiz}


def calistir_as(rng, butce):
    return calistir(rng, butce, surum="AS")


def calistir_mmas(rng, butce):
    return calistir(rng, butce, surum="MMAS")


if __name__ == "__main__":
    # Hızlı deneme: her sürüm 1 koşu, 10.000 değerlendirme
    for surum in ("AS", "MMAS"):
        b = ortak.Butce(10000)
        rotalar, mesafe, bilgi = calistir(random.Random(1000), b, surum=surum)
        print(f"{surum}: {mesafe:.1f} km, {b.kullanilan} değerlendirme, {bilgi}")
    for r in rotalar:
        print(" -> ".join([ortak.KAYNAK] + r + [ortak.KAYNAK]))
