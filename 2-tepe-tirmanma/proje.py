# -*- coding: utf-8 -*-

import heapq
import random
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd

# 1. Veri ve temel tanımlar

CSV_DOSYASI = "mesafeler.csv"
KAYNAK = "Antalya"
IZMIR = "İzmir"
YASAK_KENAR = {frozenset(("Adana", "Eskişehir"))}

random.seed(42)

mesafeler = pd.read_csv(CSV_DOSYASI, index_col=0)
mesafeler.index = mesafeler.index.astype(str).str.strip()
mesafeler.columns = mesafeler.columns.astype(str).str.strip()

sehirler = list(mesafeler.index)
N = len(sehirler)

if KAYNAK not in sehirler or IZMIR not in sehirler:
    raise ValueError("Antalya veya İzmir mesafe matrisinde bulunamadı.")

if len(set(sehirler)) != N:
    raise ValueError("Mesafe matrisinde tekrar eden şehir adı var.")

eksik_sutunlar = set(sehirler) - set(mesafeler.columns)
if eksik_sutunlar:
    raise ValueError(f"Eksik sütunlar: {sorted(eksik_sutunlar)}")

mesafeler = mesafeler.loc[sehirler, sehirler].astype(float)

for sehir in sehirler:
    if mesafeler.loc[sehir, sehir] != 0:
        mesafeler.loc[sehir, sehir] = 0.0

OUTPUT = Path(".")


# 2. Yasak bağlantıyı içeren grafiğin oluşturulması

def yasakli_mi(a, b):
    return frozenset((a, b)) in YASAK_KENAR


graf = {sehir: {} for sehir in sehirler}

for i, a in enumerate(sehirler):
    for b in sehirler[i + 1:]:
        if yasakli_mi(a, b):
            continue

        uzaklik_ab = float(mesafeler.loc[a, b])
        uzaklik_ba = float(mesafeler.loc[b, a])

        if uzaklik_ab <= 0 and uzaklik_ba <= 0:
            continue

        if uzaklik_ab > 0 and uzaklik_ba > 0:
            uzaklik = (uzaklik_ab + uzaklik_ba) / 2
        else:
            uzaklik = max(uzaklik_ab, uzaklik_ba)

        graf[a][b] = uzaklik
        graf[b][a] = uzaklik


if any(not graf[sehir] for sehir in sehirler):
    raise ValueError("Grafikte bağlantısız şehir bulundu.")

# 3. Dijkstra

def dijkstra(graf, kaynak):
    uzaklik = {sehir: float("inf") for sehir in graf}
    onceki = {sehir: None for sehir in graf}
    uzaklik[kaynak] = 0.0
    kuyruk = [(0.0, kaynak)]

    while kuyruk:
        mevcut_mesafe, mevcut = heapq.heappop(kuyruk)

        if mevcut_mesafe > uzaklik[mevcut]:
            continue

        for komsu, agirlik in graf[mevcut].items():
            yeni_mesafe = mevcut_mesafe + agirlik

            if yeni_mesafe < uzaklik[komsu]:
                uzaklik[komsu] = yeni_mesafe
                onceki[komsu] = mevcut
                heapq.heappush(kuyruk, (yeni_mesafe, komsu))

    return uzaklik, onceki

# 4. Bellman-Ford

def bellman_ford(graf, kaynak):
    uzaklik = {sehir: float("inf") for sehir in graf}
    onceki = {sehir: None for sehir in graf}
    uzaklik[kaynak] = 0.0

    kenarlar = [
        (a, b, agirlik)
        for a in graf
        for b, agirlik in graf[a].items()
    ]

    for _ in range(len(graf) - 1):
        degisim = False

        for a, b, agirlik in kenarlar:
            if uzaklik[a] == float("inf"):
                continue

            yeni_mesafe = uzaklik[a] + agirlik

            if yeni_mesafe < uzaklik[b]:
                uzaklik[b] = yeni_mesafe
                onceki[b] = a
                degisim = True

        if not degisim:
            break

    return uzaklik, onceki

# 5. Yol oluşturma ve uzunluğu

def yolu_olustur(onceki, kaynak, hedef):
    yol = []
    mevcut = hedef
    gorulen = set()

    while mevcut is not None and mevcut not in gorulen:
        yol.append(mevcut)
        gorulen.add(mevcut)

        if mevcut == kaynak:
            yol.reverse()
            return yol

        mevcut = onceki[mevcut]

    return []


def yol_uzunlugu(yol, graf):
    if not yol:
        return float("inf")

    toplam = 0.0

    for a, b in zip(yol, yol[1:]):
        if b not in graf[a]:
            return float("inf")
        toplam += graf[a][b]

    return toplam

# 6. Prim

def prim(graf, kaynak):
    ziyaret = set()
    agac = []
    toplam = 0.0
    kuyruk = [(0.0, kaynak, None)]

    while kuyruk:
        agirlik, mevcut, ata = heapq.heappop(kuyruk)

        if mevcut in ziyaret:
            continue

        ziyaret.add(mevcut)

        if ata is not None:
            agac.append((ata, mevcut, agirlik))
            toplam += agirlik

        for komsu, deger in graf[mevcut].items():
            if komsu not in ziyaret:
                heapq.heappush(kuyruk, (deger, komsu, mevcut))

    if len(ziyaret) != len(graf):
        return None, float("inf")

    return agac, toplam

# 7. Kruskal

def kruskal(graf):
    kenarlar = []
    siralama = {sehir: i for i, sehir in enumerate(sehirler)}

    for a in graf:
        for b, agirlik in graf[a].items():
            if siralama[a] < siralama[b]:
                kenarlar.append((agirlik, a, b))

    kenarlar.sort(key=lambda x: (x[0], x[1], x[2]))
    ata = {sehir: sehir for sehir in graf}

    def kok(x):
        while ata[x] != x:
            ata[x] = ata[ata[x]]
            x = ata[x]
        return x

    def birlestir(a, b):
        ka, kb = kok(a), kok(b)
        if ka == kb:
            return False
        ata[kb] = ka
        return True

    agac = []
    toplam = 0.0

    for agirlik, a, b in kenarlar:
        if birlestir(a, b):
            agac.append((a, b, agirlik))
            toplam += agirlik

            if len(agac) == len(graf) - 1:
                break

    if len(agac) != len(graf) - 1:
        return None, float("inf")

    return agac, toplam

# 8. Hill Climbing: tek hedefe en kısa yol

def rastgele_yol(graf, kaynak, hedef):
    yol = [kaynak]
    kullanilan = {kaynak}
    mevcut = kaynak

    while mevcut != hedef:
        adaylar = [
            sehir for sehir in graf[mevcut]
            if sehir not in kullanilan and sehir != hedef
        ]

        if hedef in graf[mevcut]:
            adaylar.append(hedef)

        if not adaylar:
            return None

        sonraki = random.choice(adaylar)
        yol.append(sonraki)
        kullanilan.add(sonraki)
        mevcut = sonraki

    return yol


def yol_komsusu(yol, graf):
    if len(yol) <= 3:
        return yol[:]

    degisebilir = list(range(1, len(yol) - 1))
    i, j = random.sample(degisebilir, 2)
    yeni = yol[:]
    yeni[i], yeni[j] = yeni[j], yeni[i]

    if all(yeni[k + 1] in graf[yeni[k]] for k in range(len(yeni) - 1)):
        return yeni

    return yol[:]


def tepe_tirmanma_yol(graf, kaynak, hedef, tekrar=200):
    sonuclar = []

    for _ in range(tekrar):
        mevcut = None

        for _ in range(100):
            aday = rastgele_yol(graf, kaynak, hedef)
            if aday is not None:
                mevcut = aday
                break

        if mevcut is None:
            continue

        mevcut_deger = yol_uzunlugu(mevcut, graf)
        adim = 0

        for _ in range(200):
            komsu = yol_komsusu(mevcut, graf)
            komsu_deger = yol_uzunlugu(komsu, graf)

            if komsu_deger < mevcut_deger:
                mevcut = komsu
                mevcut_deger = komsu_deger
                adim += 1
            else:
                break

        sonuclar.append((mevcut_deger, mevcut, adim))

    return sorted(sonuclar, key=lambda x: x[0])

# 9. Hill Climbing: MST

def rastgele_agac(graf):
    baslangic = random.choice(list(graf))
    ziyaret = {baslangic}
    agac = []

    while len(ziyaret) < len(graf):
        adaylar = [
            (a, b, agirlik)
            for a in sorted(ziyaret)
            for b, agirlik in graf[a].items()
            if b not in ziyaret
        ]

        if not adaylar:
            return None

        kenar = random.choice(adaylar)
        agac.append(kenar)
        ziyaret.add(kenar[1])

    return agac


def agac_uzunlugu(agac):
    return sum(agirlik for _, _, agirlik in agac)


def agac_komsusu(agac, graf):
    if len(agac) < 2:
        return agac[:]

    mevcut = agac[:]
    mevcut.pop(random.randrange(len(mevcut)))

    parent = {sehir: sehir for sehir in graf}

    def kok(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    for a, b, _ in mevcut:
        ka, kb = kok(a), kok(b)
        if ka != kb:
            parent[kb] = ka

    adaylar = []
    siralama = {sehir: i for i, sehir in enumerate(sehirler)}

    for a in graf:
        for b, agirlik in graf[a].items():
            if siralama[a] >= siralama[b]:
                continue
            if kok(a) != kok(b):
                adaylar.append((a, b, agirlik))

    if not adaylar:
        return agac[:]

    return mevcut + [random.choice(adaylar)]


def tepe_tirmanma_mst(graf, tekrar=200):
    sonuclar = []

    for _ in range(tekrar):
        mevcut = rastgele_agac(graf)

        if mevcut is None:
            continue

        mevcut_deger = agac_uzunlugu(mevcut)
        adim = 0

        for _ in range(200):
            komsu = agac_komsusu(mevcut, graf)
            komsu_deger = agac_uzunlugu(komsu)

            if komsu_deger < mevcut_deger:
                mevcut = komsu
                mevcut_deger = komsu_deger
                adim += 1
            else:
                break

        sonuclar.append((mevcut_deger, mevcut, adim))

    return sorted(sonuclar, key=lambda x: x[0])

# 10. Kısıtlı TSP kontrolleri

def tsp_uygun_mu(rota):
    if len(rota) != N + 1:
        return False

    if rota[0] != KAYNAK or rota[-1] != KAYNAK:
        return False

    if len(set(rota[:-1])) != N:
        return False

    if IZMIR not in rota or rota.index(IZMIR) > 2:
        return False

    for a, b in zip(rota, rota[1:]):
        if yasakli_mi(a, b):
            return False
        if b not in graf[a]:
            return False

    return True


def tur_uzunlugu(rota, graf):
    if not tsp_uygun_mu(rota):
        return float("inf")

    return sum(graf[a][b] for a, b in zip(rota, rota[1:]))


def rastgele_tur(graf):
    digerleri = [
        sehir for sehir in sehirler
        if sehir not in {KAYNAK, IZMIR}
    ]

    for _ in range(1000):
        karisik = digerleri[:]
        random.shuffle(karisik)
        izmir_yeri = random.choice([0, 1])

        govde = karisik[:]
        govde.insert(izmir_yeri, IZMIR)
        rota = [KAYNAK] + govde + [KAYNAK]

        if tsp_uygun_mu(rota):
            return rota

    return None


def tur_komsusu(rota, graf):
    izmir_indeksi = rota.index(IZMIR)
    degisebilir = [
        i for i in range(1, len(rota) - 1)
        if i != izmir_indeksi
    ]

    if len(degisebilir) < 2:
        return rota[:]

    i, j = random.sample(degisebilir, 2)
    yeni = rota[:]
    yeni[i], yeni[j] = yeni[j], yeni[i]

    return yeni if tsp_uygun_mu(yeni) else rota[:]


def tepe_tirmanma_tsp(graf, tekrar=200):
    sonuclar = []

    for _ in range(tekrar):
        mevcut = rastgele_tur(graf)

        if mevcut is None:
            continue

        mevcut_deger = tur_uzunlugu(mevcut, graf)
        adim = 0

        for _ in range(500):
            komsu = tur_komsusu(mevcut, graf)
            komsu_deger = tur_uzunlugu(komsu, graf)

            if komsu_deger < mevcut_deger:
                mevcut = komsu
                mevcut_deger = komsu_deger
                adim += 1
            else:
                break

        sonuclar.append((mevcut_deger, mevcut, adim))

    return sorted(sonuclar, key=lambda x: x[0])

# 11. Ana hesaplamalar

dijkstra_uzaklik, dijkstra_onceki = dijkstra(graf, KAYNAK)
bellman_uzaklik, bellman_onceki = bellman_ford(graf, KAYNAK)

ayni = all(
    abs(dijkstra_uzaklik[sehir] - bellman_uzaklik[sehir]) < 1e-6
    for sehir in sehirler
)

prim_agac, prim_toplam = prim(graf, KAYNAK)
kruskal_agac, kruskal_toplam = kruskal(graf)

hc_mst_sonuclari = tepe_tirmanma_mst(graf, 200)
hc_mst = hc_mst_sonuclari[0] if hc_mst_sonuclari else None

tsp_sonuclari = tepe_tirmanma_tsp(graf, 200)

print("\n" + "=" * 70)
print("GRAF ALGORİTMALARI VE KISITLI TSP")
print("=" * 70)
print(f"Şehir sayısı: {N}")
print(f"Kenar sayısı: {sum(len(graf[s]) for s in graf) // 2}")
print(f"Kaynak şehir: {KAYNAK}")
print(f"Yasak kenar: Adana - Eskişehir")
print("=" * 70)

print("\n----- DIJKSTRA -----")
for sehir in sehirler:
    yol = yolu_olustur(dijkstra_onceki, KAYNAK, sehir)
    print(f"{sehir:<18} {dijkstra_uzaklik[sehir]:.0f} km | {' -> '.join(yol)}")

print("\n----- BELLMAN-FORD -----")
for sehir in sehirler:
    yol = yolu_olustur(bellman_onceki, KAYNAK, sehir)
    print(f"{sehir:<18} {bellman_uzaklik[sehir]:.0f} km | {' -> '.join(yol)}")

print(f"\nDijkstra ve Bellman-Ford aynı mı?: {ayni}")

print("\n----- PRIM -----")
for a, b, agirlik in prim_agac or []:
    print(f"{a} - {b}: {agirlik:.0f} km")
print(f"Prim toplam: {prim_toplam:.0f} km")

print("\n----- KRUSKAL -----")
for a, b, agirlik in kruskal_agac or []:
    print(f"{a} - {b}: {agirlik:.0f} km")
print(f"Kruskal toplam: {kruskal_toplam:.0f} km")
print(f"Prim ve Kruskal aynı mı?: {abs(prim_toplam - kruskal_toplam) < 1e-6}")

print("\n----- TEPE TIRMANMA: EN KISA YOL -----")
hc_yol_sonuclari = []

for hedef in sehirler:
    if hedef == KAYNAK:
        continue

    sonuclar = tepe_tirmanma_yol(graf, KAYNAK, hedef, 200)

    if not sonuclar:
        print(f"{hedef:<18} sonuç üretilemedi")
        continue

    en_iyi = sonuclar[0]
    hc_yol_sonuclari.append((hedef, en_iyi[0], dijkstra_uzaklik[hedef]))
    print(
        f"{hedef:<18} Hill Climbing: {en_iyi[0]:.0f} km | "
        f"Dijkstra: {dijkstra_uzaklik[hedef]:.0f} km"
    )

print("\n----- TEPE TIRMANMA: MST -----")
if hc_mst is not None:
    print(f"Hill Climbing: {hc_mst[0]:.0f} km")
    print(f"Prim: {prim_toplam:.0f} km")
    print(f"Kruskal: {kruskal_toplam:.0f} km")
    print(f"Prim/Kruskal ile aynı mı?: {abs(hc_mst[0] - prim_toplam) < 1e-6}")
else:
    print("Hill Climbing MST sonucu üretilemedi.")

print("\n----- TEPE TIRMANMA: KISITLI TSP -----")
if tsp_sonuclari:
    en_iyi_tsp = tsp_sonuclari[0]
    tsp_mesafeleri = [sonuc[0] for sonuc in tsp_sonuclari]
    tsp_rota = en_iyi_tsp[1]

    print("En iyi tur:")
    print(" -> ".join(tsp_rota))
    print(f"En iyi sonuç: {en_iyi_tsp[0]:.0f} km")
    print(f"En kötü sonuç: {max(tsp_mesafeleri):.0f} km")
    print(f"Ortalama sonuç: {np.mean(tsp_mesafeleri):.1f} km")
    print(f"İzmir en geç ikinci durak mı?: {tsp_rota.index(IZMIR) <= 2}")
    print(
        "Adana-Eskişehir yasağı sağlandı: ",
        all(not yasakli_mi(a, b) for a, b in zip(tsp_rota, tsp_rota[1:]))
    )
else:
    tsp_rota = None
    tsp_mesafeleri = []
    print("Geçerli TSP turu üretilemedi.")

# 12. Grafikler

x = np.arange(N)
genislik = 0.35

plt.figure(figsize=(14, 7))
plt.bar(
    x - genislik / 2,
    [dijkstra_uzaklik[s] for s in sehirler],
    genislik,
    label="Dijkstra"
)
plt.bar(
    x + genislik / 2,
    [bellman_uzaklik[s] for s in sehirler],
    genislik,
    label="Bellman-Ford"
)
plt.xticks(x, sehirler, rotation=60, ha="right")
plt.ylabel("Mesafe (km)")
plt.title("Dijkstra ve Bellman-Ford Karşılaştırması")
plt.legend()
plt.tight_layout()
plt.savefig(OUTPUT / "01_dijkstra_bellman_ford.png", dpi=300)
plt.close()

plt.figure(figsize=(8, 6))
plt.bar(["Prim", "Kruskal"], [prim_toplam, kruskal_toplam])
plt.ylabel("Toplam mesafe (km)")
plt.title("Prim ve Kruskal Karşılaştırması")
plt.tight_layout()
plt.savefig(OUTPUT / "02_prim_kruskal.png", dpi=300)
plt.close()

if hc_yol_sonuclari:
    hc_sehirler = [kayit[0] for kayit in hc_yol_sonuclari]
    x_hc = np.arange(len(hc_sehirler))

    plt.figure(figsize=(14, 7))
    plt.bar(
        x_hc - genislik / 2,
        [kayit[2] for kayit in hc_yol_sonuclari],
        genislik,
        label="Dijkstra"
    )
    plt.bar(
        x_hc + genislik / 2,
        [kayit[1] for kayit in hc_yol_sonuclari],
        genislik,
        label="Hill Climbing"
    )
    plt.xticks(x_hc, hc_sehirler, rotation=60, ha="right")
    plt.ylabel("Mesafe (km)")
    plt.title("Dijkstra ve Hill Climbing Karşılaştırması")
    plt.legend()
    plt.tight_layout()
    plt.savefig(OUTPUT / "03_dijkstra_hill_climbing.png", dpi=300)
    plt.close()

if hc_mst is not None:
    plt.figure(figsize=(8, 6))
    plt.bar(
        ["Prim", "Kruskal", "Hill Climbing"],
        [prim_toplam, kruskal_toplam, hc_mst[0]]
    )
    plt.ylabel("Toplam mesafe (km)")
    plt.title("Minimum Kapsayan Ağaç Karşılaştırması")
    plt.tight_layout()
    plt.savefig(OUTPUT / "04_mst_karsilastirma.png", dpi=300)
    plt.close()

if tsp_sonuclari:
    plt.figure(figsize=(12, 6))
    plt.plot(
        range(1, len(tsp_mesafeleri) + 1),
        tsp_mesafeleri,
        marker="o",
        markersize=3
    )
    plt.xlabel("Çalışma numarası")
    plt.ylabel("Tur uzunluğu (km)")
    plt.title("Hill Climbing 200 Farklı Başlangıç Sonucu")
    plt.tight_layout()
    plt.savefig(OUTPUT / "05_hill_climbing_tur_sonuclari.png", dpi=300)
    plt.close()

print("\nGrafikler kaydedildi.")
