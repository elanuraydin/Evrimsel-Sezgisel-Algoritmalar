# -*- coding: utf-8 -*-
"""
Gezgin Satıcı Problemi (TSP)
Simpleks Algoritması & 0-1 Tamsayılı Doğrusal Programlama (PuLP)

Özel şartlar:
1. İzmir en geç ikinci durakta ziyaret edilir.
2. Adana ile Eskişehir arasında doğrudan geçiş yasaktır.
"""

import pandas as pd
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import pulp

# 1. Veri seti ve mesafe matrisi

sehirler = [
    "Antalya", "Burdur", "Isparta", "Denizli", "Muğla",
    "Aydın", "İzmir", "Manisa", "Afyonkarahisar", "Konya",
    "Mersin", "Adana", "Nevşehir", "Ankara", "Eskişehir"
]

baslangic_sehri = "Antalya"
sehir_sayisi = len(sehirler)

koordinatlar = {
    "Antalya": (36.8969, 30.7133),
    "Burdur": (37.7203, 30.2908),
    "Isparta": (37.7648, 30.5566),
    "Denizli": (37.7765, 29.0864),
    "Muğla": (37.2141, 28.3635),
    "Aydın": (37.8560, 27.8416),
    "İzmir": (38.4192, 27.1287),
    "Manisa": (38.6191, 27.4289),
    "Afyonkarahisar": (38.7507, 30.5566),
    "Konya": (37.8746, 32.4932),
    "Mersin": (36.8121, 34.6415),
    "Adana": (37.0000, 35.3213),
    "Nevşehir": (38.6939, 34.6857),
    "Ankara": (39.9334, 32.8597),
    "Eskişehir": (39.7767, 30.5206),
}

mesafe_tablosu = pd.read_csv("mesafeler.csv", index_col=0)
mesafe_tablosu.index = mesafe_tablosu.index.astype(str).str.strip()
mesafe_tablosu.columns = mesafe_tablosu.columns.astype(str).str.strip()

eksik_satirlar = set(sehirler) - set(mesafe_tablosu.index)
eksik_sutunlar = set(sehirler) - set(mesafe_tablosu.columns)

if eksik_satirlar or eksik_sutunlar:
    raise ValueError(
        "mesafeler.csv içindeki şehir adları kodla uyuşmuyor.\n"
        f"Eksik satırlar: {sorted(eksik_satirlar)}\n"
        f"Eksik sütunlar: {sorted(eksik_sutunlar)}"
    )

mesafeler = mesafe_tablosu.loc[sehirler, sehirler].astype(float)

print("=" * 65)
print("GEZGİN SATICI PROBLEMİ (TSP) & YÖNEYLEM ARAŞTIRMASI")
print("=" * 65)
print("15x15 Karayolları Genel Müdürlüğü mesafe matrisi yüklendi.")
print(f"Başlangıç ve bitiş şehri: {baslangic_sehri}")
print(f"Toplam şehir sayısı: {sehir_sayisi}")
print("=" * 65)


# 2. Simpleks algoritması

class TableauSimplex:
    def __init__(self, c, A, b):
        self.c = np.array(c, dtype=float)
        self.A = np.array(A, dtype=float)
        self.b = np.array(b, dtype=float)
        self.m, self.n = self.A.shape

    def solve(self, max_iter=20):
        m, n = self.m, self.n
        tableau = np.zeros((m + 1, n + m + 1))
        tableau[:m, :n] = self.A
        tableau[:m, n:n + m] = np.eye(m)
        tableau[:m, -1] = self.b
        tableau[-1, :n] = -self.c

        print("\n" + "-" * 65)
        print("SİMPLEKS ALGORİTMASI")
        print("-" * 65)

        for iteration in range(1, max_iter + 1):
            pivot_col = np.argmin(tableau[-1, :-1])

            if tableau[-1, pivot_col] >= -1e-6:
                break

            oranlar = [
                tableau[i, -1] / tableau[i, pivot_col]
                if tableau[i, pivot_col] > 1e-6 else np.inf
                for i in range(m)
            ]

            pivot_row = np.argmin(oranlar)

            if oranlar[pivot_row] == np.inf:
                raise ValueError("Simpleks: Sınırsız çözüm.")

            pivot = tableau[pivot_row, pivot_col]

            print(
                f"İterasyon {iteration}: "
                f"Giren X_{pivot_col + 1}, "
                f"Çıkan S_{pivot_row + 1}, "
                f"Pivot = {pivot:.2f}"
            )

            tableau[pivot_row, :] /= pivot

            for i in range(m + 1):
                if i != pivot_row:
                    tableau[i, :] -= tableau[i, pivot_col] * tableau[pivot_row, :]

        optimal_z = tableau[-1, -1]
        print(f"Simpleks optimal amaç değeri: {optimal_z:.2f}")
        print("-" * 65)

        return optimal_z, tableau


# TSP verilerinden oluşturulan LP

mesafe_degerleri = [
    mesafeler.loc["Antalya", "Denizli"],
    mesafeler.loc["Antalya", "Burdur"],
    mesafeler.loc["Antalya", "Isparta"]
]

en_buyuk_mesafe = max(mesafe_degerleri)
c_demo = [en_buyuk_mesafe - x for x in mesafe_degerleri]

A_demo = [[1, 1, 1], [1, 0, 0], [0, 1, 0], [0, 0, 1]]
b_demo = [1, 1, 1, 1]

simplex_solver = TableauSimplex(c_demo, A_demo, b_demo)
z_lp, final_tab = simplex_solver.solve()


# 3. 15 şehirli TSP modeli

tsp_modeli = pulp.LpProblem("TSP_MTZ", pulp.LpMinimize)

gecis = {}
for kaynak_sehir in sehirler:
    for hedef_sehir in sehirler:
        if kaynak_sehir != hedef_sehir:
            kaynak_no = sehirler.index(kaynak_sehir)
            hedef_no = sehirler.index(hedef_sehir)
            gecis[kaynak_sehir, hedef_sehir] = pulp.LpVariable(
                f"gecis_{kaynak_no}_{hedef_no}",
                cat=pulp.LpBinary
            )

ziyaret_sirasi = {}
for sehir in sehirler:
    if sehir != baslangic_sehri:
        sehir_no = sehirler.index(sehir)
        ziyaret_sirasi[sehir] = pulp.LpVariable(
            f"sira_{sehir_no}",
            lowBound=1,
            upBound=sehir_sayisi - 1,
            cat=pulp.LpInteger
        )

# Amaç fonksiyonu
tsp_modeli += pulp.lpSum(
    mesafeler.loc[kaynak_sehir, hedef_sehir] * gecis[kaynak_sehir, hedef_sehir]
    for kaynak_sehir in sehirler
    for hedef_sehir in sehirler
    if kaynak_sehir != hedef_sehir
), "Toplam_Mesafe"

# Her şehirden bir çıkış
for kaynak_sehir in sehirler:
    tsp_modeli += (
        pulp.lpSum(
            gecis[kaynak_sehir, hedef_sehir]
            for hedef_sehir in sehirler
            if hedef_sehir != kaynak_sehir
        ) == 1,
        f"Cikis_{sehirler.index(kaynak_sehir)}"
    )

# Her şehre bir giriş
for hedef_sehir in sehirler:
    tsp_modeli += (
        pulp.lpSum(
            gecis[kaynak_sehir, hedef_sehir]
            for kaynak_sehir in sehirler
            if kaynak_sehir != hedef_sehir
        ) == 1,
        f"Giris_{sehirler.index(hedef_sehir)}"
    )

# Alt tur engelleme
for birinci_sehir in sehirler:
    for ikinci_sehir in sehirler:
        if (
            birinci_sehir != ikinci_sehir
            and birinci_sehir != baslangic_sehri
            and ikinci_sehir != baslangic_sehri
        ):
            tsp_modeli += (
                ziyaret_sirasi[birinci_sehir]
                - ziyaret_sirasi[ikinci_sehir]
                + sehir_sayisi * gecis[birinci_sehir, ikinci_sehir]
                <= sehir_sayisi - 1,
                f"MTZ_{sehirler.index(birinci_sehir)}_{sehirler.index(ikinci_sehir)}"
            )

# İzmir en geç ikinci durakta
tsp_modeli += (
    ziyaret_sirasi["İzmir"] <= 2,
    "Izmir_En_Gec_Ikinci_Durak"
)

# Adana - Eskişehir geçiş yasağı
tsp_modeli += (
    gecis["Adana", "Eskişehir"] == 0,
    "Yasak_Adana_Eskisehir"
)
tsp_modeli += (
    gecis["Eskişehir", "Adana"] == 0,
    "Yasak_Eskisehir_Adana"
)


# 4. Modelin çözümü ve rota oluşturma

print("15 Şehirli TSP Modeli Doğrusal Programlama ile Çözülüyor...")

tsp_modeli.solve(pulp.PULP_CBC_CMD(msg=False))

if tsp_modeli.status != 1:
    tsp_modeli.solve()

if tsp_modeli.status != 1:
    raise RuntimeError(f"Optimal çözüm bulunamadı. Durum: {pulp.LpStatus.get(tsp_modeli.status, 'Bilinmiyor')}")

rota = [baslangic_sehri]
mevcut_sehir = baslangic_sehri

while len(rota) < sehir_sayisi:
    sonraki_sehir = None
    for aday_sehir in sehirler:
        if aday_sehir != mevcut_sehir:
            if pulp.value(gecis[mevcut_sehir, aday_sehir]) > 0.5:
                sonraki_sehir = aday_sehir
                break
    if sonraki_sehir is None:
        raise RuntimeError("Rota oluşturulurken sonraki şehir bulunamadı.")
    rota.append(sonraki_sehir)
    mevcut_sehir = sonraki_sehir

rota.append(baslangic_sehri)

adim_mesafeleri = []
kumulatif_mesafeler = []
toplam_mesafe = 0

for adim_no in range(len(rota) - 1):
    cikis_sehri = rota[adim_no]
    varis_sehri = rota[adim_no + 1]
    adim_mesafesi = mesafeler.loc[cikis_sehri, varis_sehri]
    toplam_mesafe += adim_mesafesi
    adim_mesafeleri.append(adim_mesafesi)
    kumulatif_mesafeler.append(toplam_mesafe)

izmir_sirasi = rota.index("İzmir")

print()
print("=" * 65)
print("TSP OPTİMAL ÇÖZÜM SONUÇLARI")
print("=" * 65)
print(f"Toplam Mesafe: {toplam_mesafe:.0f} km")
print(f"İzmir Ziyaret Sırası: {izmir_sirasi}. durak")
print("-" * 65)

for adim_no in range(len(rota) - 1):
    cikis_sehri = rota[adim_no]
    varis_sehri = rota[adim_no + 1]
    adim_mesafesi = adim_mesafeleri[adim_no]
    kumulatif_mesafe = kumulatif_mesafeler[adim_no]
    print(
        f"{adim_no + 1:<2}. {cikis_sehri:<15} -> {varis_sehri:<15} "
        f"({adim_mesafesi:>3.0f} km, Kümülatif: {kumulatif_mesafe:>4.0f} km)"
    )

print("-" * 65)
print("Optimal Rota Güzergâhı:")
print(" -> ".join(rota))
print("=" * 65)


# 5. Grafikler

# 1. Mesafe matrisi
sekil, eksen = plt.subplots(figsize=(11, 9))
mesafe_matrisi = mesafeler.values.astype(float)
goruntu = eksen.imshow(mesafe_matrisi, cmap="Blues", aspect="equal")

eksen.set_xticks(np.arange(sehir_sayisi))
eksen.set_yticks(np.arange(sehir_sayisi))
eksen.set_xticklabels(sehirler, rotation=45, ha="right", fontsize=8)
eksen.set_yticklabels(sehirler, fontsize=8)

en_buyuk_mesafe = mesafe_matrisi.max()
for satir_no in range(sehir_sayisi):
    for sutun_no in range(sehir_sayisi):
        mesafe_degeri = int(mesafe_matrisi[satir_no, sutun_no])
        oran = (mesafe_degeri / en_buyuk_mesafe if en_buyuk_mesafe > 0 else 0)
        yazi_rengi = "white" if oran > 0.55 else "black"
        eksen.text(
            sutun_no, satir_no, str(mesafe_degeri),
            ha="center", va="center", fontsize=6.2,
            color=yazi_rengi, fontweight="bold"
        )

renk_cubugu = plt.colorbar(goruntu, ax=eksen, shrink=0.80)
renk_cubugu.set_label("Mesafe (km)", fontsize=10, fontweight="bold")
eksen.set_title("Şehirler Arası Mesafe Matrisi", fontsize=14, fontweight="bold", pad=15)
plt.tight_layout()
plt.savefig("mesafe_matrisi.png", dpi=160, bbox_inches="tight")
plt.close()

# 2. Mesafe dağılımı
tum_mesafeler = []
for satir_no in range(sehir_sayisi):
    for sutun_no in range(satir_no + 1, sehir_sayisi):
        tum_mesafeler.append(mesafe_matrisi[satir_no, sutun_no])

sekil, eksen = plt.subplots(figsize=(10, 6))
eksen.hist(tum_mesafeler, bins=10, color="steelblue", edgecolor="white", linewidth=1.0)
eksen.set_title("Şehirler Arası Mesafe Dağılımı", fontsize=14, fontweight="bold", pad=15)
eksen.set_xlabel("Mesafe Aralığı (km)", fontsize=11, fontweight="bold")
eksen.set_ylabel("Bağlantı Sayısı", fontsize=11, fontweight="bold")
eksen.grid(axis="y", color="lightgray", linestyle="--", alpha=0.7)
plt.tight_layout()
plt.savefig("mesafe_dagilimi.png", dpi=160, bbox_inches="tight")
plt.close()

# 3. Rota adım mesafeleri
sekil, eksen = plt.subplots(figsize=(12, 6))
adim_numaralari = np.arange(1, len(adim_mesafeleri) + 1)
cubuklar = eksen.bar(adim_numaralari, adim_mesafeleri, color="darkorange", edgecolor="white", linewidth=0.8)

for cubuk, mesafe in zip(cubuklar, adim_mesafeleri):
    eksen.text(
        cubuk.get_x() + cubuk.get_width() / 2, cubuk.get_height() + 6,
        f"{mesafe:.0f}", ha="center", va="bottom", fontsize=8, fontweight="bold"
    )

eksen.set_title("Rota Adımlarına Göre Mesafeler", fontsize=14, fontweight="bold", pad=15)
eksen.set_xlabel("Rota Adımı", fontsize=11, fontweight="bold")
eksen.set_ylabel("Mesafe (km)", fontsize=11, fontweight="bold")
eksen.set_xticks(adim_numaralari)
eksen.grid(axis="y", color="lightgray", linestyle="--", alpha=0.7)
plt.tight_layout()
plt.savefig("rota_adim_mesafeleri.png", dpi=160, bbox_inches="tight")
plt.close()

# 4. Kümülatif mesafe
sekil, eksen = plt.subplots(figsize=(12, 6))
eksen.plot(adim_numaralari, kumulatif_mesafeler, color="red", linewidth=2.5, marker="o", markersize=7)
eksen.fill_between(adim_numaralari, kumulatif_mesafeler, color="lightcoral", alpha=0.35)

for adim_no, toplam in zip(adim_numaralari, kumulatif_mesafeler):
    eksen.annotate(
        f"{toplam:.0f}", xy=(adim_no, toplam), xytext=(0, 10),
        textcoords="offset points", ha="center", fontsize=8,
        fontweight="bold", color="darkred"
    )

eksen.set_title("Rota Boyunca Kümülatif Mesafe", fontsize=14, fontweight="bold", pad=15)
eksen.set_xlabel("Rota Adımı", fontsize=11, fontweight="bold")
eksen.set_ylabel("Toplam Mesafe (km)", fontsize=11, fontweight="bold")
eksen.set_xticks(adim_numaralari)
eksen.grid(True, color="lightgray", linestyle="--", alpha=0.7)
plt.tight_layout()
plt.savefig("kumulatif_mesafe.png", dpi=160, bbox_inches="tight")
plt.close()

# 5. Coğrafi rota haritası
sekil, eksen = plt.subplots(figsize=(12, 9))
eksen.set_facecolor("white")
eksen.set_xlim(26.5, 36.5)
eksen.set_ylim(36.0, 40.5)
eksen.set_aspect("equal")
eksen.set_xticks(np.arange(27, 37, 1))
eksen.set_yticks(np.arange(36, 41, 0.5))
eksen.grid(True, color="lightgray", linewidth=0.6, linestyle="--")
eksen.set_xlabel("Boylam (°E)")
eksen.set_ylabel("Enlem (°N)")

for adim_no in range(len(rota) - 1):
    cikis_sehri = rota[adim_no]
    varis_sehri = rota[adim_no + 1]
    cikis_enlem, cikis_boylam = koordinatlar[cikis_sehri]
    varis_enlem, varis_boylam = koordinatlar[varis_sehri]

    eksen.plot([cikis_boylam, varis_boylam], [cikis_enlem, varis_enlem], color="blue", linewidth=2.2, zorder=1)
    fark_x = varis_boylam - cikis_boylam
    fark_y = varis_enlem - cikis_enlem
    eksen.annotate(
        "", xy=(cikis_boylam + fark_x * 0.62, cikis_enlem + fark_y * 0.62),
        xytext=(cikis_boylam + fark_x * 0.38, cikis_enlem + fark_y * 0.38),
        arrowprops=dict(arrowstyle="->", color="blue", lw=2), zorder=2
    )

for ziyaret_no, sehir in enumerate(rota[:-1]):
    enlem, boylam = koordinatlar[sehir]
    if sehir == baslangic_sehri:
        nokta_rengi = "green"
        nokta_boyutu = 190
        etiket = f"0. {sehir}\nBaşlangıç / Bitiş"
    elif sehir == "İzmir":
        nokta_rengi = "red"
        nokta_boyutu = 155
        etiket = f"{ziyaret_no}. {sehir}"
    else:
        nokta_rengi = "blue"
        nokta_boyutu = 115
        etiket = f"{ziyaret_no}. {sehir}"

    eksen.scatter(boylam, enlem, color=nokta_rengi, s=nokta_boyutu, edgecolors="white", linewidths=1.7, zorder=4)
    eksen.annotate(
        etiket, xy=(boylam, enlem), xytext=(7, 8),
        textcoords="offset points", fontsize=8, fontweight="bold",
        bbox=dict(boxstyle="round,pad=0.22", facecolor="white", edgecolor="gray", alpha=0.92),
        zorder=5
    )

lejant_ogeleri = [
    Line2D([0], [0], marker="o", color="w", label="Başlangıç / Bitiş: Antalya", markerfacecolor="green", markeredgecolor="white", markersize=10),
    Line2D([0], [0], marker="o", color="w", label="Özel şart şehri: İzmir", markerfacecolor="red", markeredgecolor="white", markersize=10),
    Line2D([0], [0], marker="o", color="w", label="Diğer şehirler", markerfacecolor="blue", markeredgecolor="white", markersize=9)
]
eksen.legend(handles=lejant_ogeleri, loc="upper left", fontsize=9, framealpha=0.95)
eksen.set_title(f"Optimal TSP Rotası ({toplam_mesafe:.0f} km)", fontsize=14, fontweight="bold", pad=15)

plt.tight_layout()
plt.savefig("optimal_rota_haritasi.png", dpi=170, bbox_inches="tight")

print()
print("Görseller klasöre kaydedildi:")
print("- mesafe_matrisi.png")
print("- mesafe_dagilimi.png")
print("- rota_adim_mesafeleri.png")
print("- kumulatif_mesafe.png")
print("- optimal_rota_haritasi.png")

print("\nHarita penceresi ekrana getiriliyor...")
plt.show()