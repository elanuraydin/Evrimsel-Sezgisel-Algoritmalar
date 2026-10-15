# -*- coding: utf-8 -*-

import random
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd


# ============================================================
# Ayarlar
# ============================================================

CSV_DOSYASI = "mesafeler.csv"

KAYNAK = "Antalya"
IZMIR = "İzmir"
YASAK_KENAR = {frozenset(("Adana", "Eskişehir"))}

TEKRAR = 200
ITERASYON = 100
TABU_SURESI = 8

random.seed(42)
np.random.seed(42)

# CSV ve PNG dosyaları proje.py ile aynı klasörde olmalı.
PROJE_KLASORU = Path(__file__).resolve().parent
CSV_YOLU = PROJE_KLASORU / CSV_DOSYASI


# ============================================================
# Veriyi oku ve grafiği hazırla
# ============================================================

mesafeler = pd.read_csv(CSV_YOLU, index_col=0)

mesafeler.index = mesafeler.index.astype(str).str.strip()
mesafeler.columns = mesafeler.columns.astype(str).str.strip()

sehirler = list(mesafeler.index)
N = len(sehirler)

if len(set(sehirler)) != N:
    raise ValueError("CSV dosyasında tekrar eden şehir adı var.")

eksik_sutunlar = set(sehirler) - set(mesafeler.columns)
if eksik_sutunlar:
    raise ValueError(f"Eksik sütunlar: {sorted(eksik_sutunlar)}")

if KAYNAK not in sehirler or IZMIR not in sehirler:
    raise ValueError("Antalya veya İzmir CSV dosyasında bulunamadı.")

mesafeler = mesafeler.loc[sehirler, sehirler].astype(float)

for sehir in sehirler:
    mesafeler.loc[sehir, sehir] = 0.0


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


# ============================================================
# Tur kontrolleri ve uzunluğu
# ============================================================

def tsp_uygun_mu(rota):
    if len(rota) != N + 1:
        return False

    if rota[0] != KAYNAK or rota[-1] != KAYNAK:
        return False

    if len(set(rota[:-1])) != N:
        return False

    # Antalya'dan sonra en fazla ikinci şehirde İzmir gelmeli.
    if rota.index(IZMIR) > 2:
        return False

    for a, b in zip(rota, rota[1:]):
        if yasakli_mi(a, b):
            return False
        if b not in graf[a]:
            return False

    return True


def tur_uzunlugu(rota):
    if not tsp_uygun_mu(rota):
        return float("inf")

    return sum(graf[a][b] for a, b in zip(rota, rota[1:]))


def rastgele_tur():
    diger_sehirler = [
        sehir for sehir in sehirler
        if sehir not in {KAYNAK, IZMIR}
    ]

    for _ in range(5000):
        govde = diger_sehirler[:]
        random.shuffle(govde)

        # İzmir ilk veya ikinci durak olur.
        izmir_indeksi = random.choice([0, 1])
        govde.insert(izmir_indeksi, IZMIR)

        rota = [KAYNAK] + govde + [KAYNAK]

        if tsp_uygun_mu(rota):
            return rota

    return None


# ============================================================
# Tabu Arama
# ============================================================

def tabu_arama(tekrar=TEKRAR, iterasyon=ITERASYON, tabu_suresi=TABU_SURESI):
    sonuclar = []

    for _ in range(tekrar):
        mevcut = rastgele_tur()

        if mevcut is None:
            continue

        mevcut_deger = tur_uzunlugu(mevcut)
        en_iyi = mevcut[:]
        en_iyi_deger = mevcut_deger
        tabu_listesi = {}

        for it in range(iterasyon):
            secilen = None
            secilen_deger = float("inf")
            secilen_hamle = None

            # Başlangıç şehri sabit; İzmir'in yeri de değiştirilmez.
            degisebilir = [
                i for i in range(1, N)
                if mevcut[i] != IZMIR
            ]

            for sira, i in enumerate(degisebilir):
                for j in degisebilir[sira + 1:]:
                    if mevcut[j] == IZMIR:
                        continue

                    aday = mevcut[:]
                    aday[i], aday[j] = aday[j], aday[i]

                    aday_deger = tur_uzunlugu(aday)
                    if aday_deger == float("inf"):
                        continue

                    hamle = frozenset((mevcut[i], mevcut[j]))
                    tabu = tabu_listesi.get(hamle, -1) > it

                    # En iyi turu geliştiren tabu hamleye izin ver.
                    if tabu and aday_deger >= en_iyi_deger:
                        continue

                    if aday_deger < secilen_deger:
                        secilen = aday
                        secilen_deger = aday_deger
                        secilen_hamle = hamle

            if secilen is None:
                break

            mevcut = secilen
            mevcut_deger = secilen_deger
            tabu_listesi[secilen_hamle] = it + tabu_suresi

            if mevcut_deger < en_iyi_deger:
                en_iyi = mevcut[:]
                en_iyi_deger = mevcut_deger

        sonuclar.append((en_iyi_deger, en_iyi))

    return sorted(sonuclar, key=lambda sonuc: sonuc[0])


# ============================================================
# Held–Karp: optimum karşılaştırma kontrolü
# ============================================================

def held_karp_kisitli():
    kalan = [sehir for sehir in sehirler if sehir != KAYNAK]
    m = len(kalan)
    izmir_indeksi = kalan.index(IZMIR)
    sonsuz = float("inf")

    def mesafe(a, b):
        return graf[a].get(b, sonsuz)

    # dp[maske][j]: seçilen şehir kümesiyle j'de biten en düşük maliyet.
    dp = [[sonsuz] * m for _ in range(1 << m)]

    for j in range(m):
        dp[1 << j][j] = mesafe(KAYNAK, kalan[j])

    for maske in range(1 << m):
        for j in range(m):
            if not ((maske >> j) & 1):
                continue
            if dp[maske][j] == sonsuz:
                continue

            ziyaret_sayisi = maske.bit_count()

            for k in range(m):
                if (maske >> k) & 1:
                    continue

                yeni_maske = maske | (1 << k)
                yeni_ziyaret_sayisi = ziyaret_sayisi + 1

                # İkinci şehir seçildikten sonra İzmir ziyaret edilmiş olmalı.
                if (
                    yeni_ziyaret_sayisi == 2
                    and not ((yeni_maske >> izmir_indeksi) & 1)
                ):
                    continue

                yeni_deger = dp[maske][j] + mesafe(kalan[j], kalan[k])
                if yeni_deger < dp[yeni_maske][k]:
                    dp[yeni_maske][k] = yeni_deger

    tam_maske = (1 << m) - 1
    en_iyi = sonsuz

    for j in range(m):
        donus = mesafe(kalan[j], KAYNAK)
        if dp[tam_maske][j] != sonsuz and donus != sonsuz:
            en_iyi = min(en_iyi, dp[tam_maske][j] + donus)

    return en_iyi


# ============================================================
# Çalıştır ve sonuçları yazdır
# ============================================================

sonuclar = tabu_arama()

if not sonuclar:
    raise RuntimeError(
        "Geçerli tur bulunamadı. CSV verisini ve şehir bağlantılarını kontrol et."
    )

tabu_en_iyi_mesafe, tabu_en_iyi_rota = sonuclar[0]
mesafeler_listesi = [sonuc[0] for sonuc in sonuclar]
ortalama_tabu = float(np.mean(mesafeler_listesi))
held_karp_sonuc = held_karp_kisitli()

optimuma_ulasma = sum(
    abs(mesafe - held_karp_sonuc) < 1e-6
    for mesafe in mesafeler_listesi
)

print("=" * 65)
print("KISITLI TSP - TABU ARAMA")
print("=" * 65)
print(f"Şehir sayısı: {N}")
print(f"Başlangıç ve bitiş: {KAYNAK}")
print("İzmir en geç ikinci durakta: Evet")
print("Adana-Eskişehir doğrudan geçişi: Yasak")
print(f"Tekrar sayısı: {len(sonuclar)}")
print()
print("Tabu Arama en iyi turu:")
print(" -> ".join(tabu_en_iyi_rota))
print(f"Tabu Arama en iyi mesafe: {tabu_en_iyi_mesafe:.1f} km")
print(f"Tabu Arama ortalama mesafe: {ortalama_tabu:.1f} km")
print(f"Held-Karp optimum kontrolü: {held_karp_sonuc:.1f} km")
print(f"Optimuma ulaşan çalıştırma: {optimuma_ulasma} / {len(sonuclar)}")

if held_karp_sonuc > 0 and np.isfinite(held_karp_sonuc):
    fark_yuzde = (
        (tabu_en_iyi_mesafe - held_karp_sonuc)
        / held_karp_sonuc
        * 100
    )
    print(f"Tabu ile optimum arasındaki fark: {fark_yuzde:.2f}%")


# ============================================================
# Grafik stili
# ============================================================

plt.style.use("seaborn-v0_8-whitegrid")

RENKLER = {
    "petrol": "#167D7F",
    "mor": "#6C5B7B",
    "kiremit": "#C65D3B",
    "altin": "#D5A021",
    "koyu": "#263238",
}

plt.rcParams.update({
    "figure.facecolor": "white",
    "axes.facecolor": "white",
    "axes.edgecolor": "#D0D5D8",
    "axes.labelcolor": RENKLER["koyu"],
    "text.color": RENKLER["koyu"],
    "xtick.color": RENKLER["koyu"],
    "ytick.color": RENKLER["koyu"],
    "grid.color": "#D9DEE2",
    "grid.alpha": 0.65,
    "font.size": 10,
    "axes.titlesize": 14,
    "axes.titleweight": "bold",
    "axes.labelsize": 11,
})


def png_kaydet(fig, dosya_adi):
    """Grafiği proje klasörüne PNG olarak kaydeder; ekranda açmaz."""
    dosya_yolu = PROJE_KLASORU / dosya_adi
    fig.savefig(dosya_yolu, dpi=300, bbox_inches="tight")
    plt.close(fig)



# ============================================================
# Grafik 1: Tekrarlara göre sonuçlar
# ============================================================

fig1, ax1 = plt.subplots(figsize=(11, 5.5))

x = np.arange(1, len(mesafeler_listesi) + 1)

ax1.plot(
    x,
    mesafeler_listesi,
    color=RENKLER["petrol"],
    linewidth=1.6,
    marker="o",
    markersize=3.5,
    alpha=0.85,
    label="Tabu Arama sonucu",
)

ax1.axhline(
    tabu_en_iyi_mesafe,
    color=RENKLER["altin"],
    linewidth=2,
    linestyle="--",
    label=f"En iyi: {tabu_en_iyi_mesafe:.1f} km",
)

ax1.axhline(
    ortalama_tabu,
    color=RENKLER["kiremit"],
    linewidth=2,
    linestyle=":",
    label=f"Ortalama: {ortalama_tabu:.1f} km",
)

ax1.set_title("Tabu Arama Sonuçlarının Sıralı Dağılımı")
ax1.set_xlabel("Sıralanmış sonuç sırası")
ax1.set_ylabel("Tur uzunluğu (km)")
ax1.legend(frameon=True)
ax1.grid(axis="y")
ax1.grid(axis="x", visible=False)

fig1.tight_layout()
png_kaydet(fig1, "01_tabu_tekrar_sonuclari.png")


# ============================================================
# Grafik 2: Tabu ve Held–Karp karşılaştırması
# ============================================================

fig2, ax2 = plt.subplots(figsize=(8, 5.5))

etiketler = ["Tabu Arama\n(en iyi)", "Held–Karp\n(optimum)"]
degerler = [tabu_en_iyi_mesafe, held_karp_sonuc]
grafik_renkleri = [RENKLER["petrol"], RENKLER["kiremit"]]

cubuklar = ax2.bar(
    etiketler,
    degerler,
    color=grafik_renkleri,
    width=0.58,
    edgecolor="white",
    linewidth=1.2,
)

ax2.bar_label(
    cubuklar,
    labels=[f"{deger:.0f} km" for deger in degerler],
    padding=7,
    fontsize=11,
    fontweight="bold",
    color=RENKLER["koyu"],
)

ax2.set_ylim(0, max(degerler) * 1.10)
ax2.set_title("Tabu Arama ve Kesin Optimum Karşılaştırması")
ax2.set_ylabel("Tur uzunluğu (km)")
ax2.grid(axis="y")
ax2.grid(axis="x", visible=False)

fig2.tight_layout()
png_kaydet(fig2, "02_tabu_held_karp_karsilastirma.png")



# ============================================================
# Grafik 3: Sonuç dağılımı
# ============================================================

fig3, ax3 = plt.subplots(figsize=(8.5, 5.5))

if np.isfinite(held_karp_sonuc):
    farklar = np.array(mesafeler_listesi) - held_karp_sonuc

    ax3.hist(
        farklar,
        bins=min(18, max(6, len(farklar) // 10)),
        color=RENKLER["mor"],
        edgecolor="white",
        linewidth=0.8,
        alpha=0.88,
    )

    ax3.axvline(
        0,
        color=RENKLER["kiremit"],
        linestyle="--",
        linewidth=2,
        label="Held–Karp optimumu",
    )

    ax3.set_xlabel("Optimumdan fark (km)")
else:
    ax3.hist(
        mesafeler_listesi,
        bins=min(18, max(6, len(mesafeler_listesi) // 10)),
        color=RENKLER["mor"],
        edgecolor="white",
        linewidth=0.8,
        alpha=0.88,
    )

    ax3.set_xlabel("Tur uzunluğu (km)")

ax3.set_title("Tabu Arama Sonuçlarının Dağılımı")
ax3.set_ylabel("Çalıştırma sayısı")

ax3.text(
    0.98,
    0.95,
    (
        f"Optimuma ulaşan: {optimuma_ulasma}/{len(sonuclar)}"
        f"\nBaşarı oranı: %{optimuma_ulasma / len(sonuclar) * 100:.1f}"
    ),
    transform=ax3.transAxes,
    ha="right",
    va="top",
    bbox=dict(boxstyle="round,pad=0.4", facecolor="white", alpha=0.9),
)

ax3.legend(frameon=True)
ax3.grid(axis="y")
ax3.grid(axis="x", visible=False)

fig3.tight_layout()
png_kaydet(fig3, "03_tabu_sonuc_dagilimi.png")




# ============================================================
# Grafik 4: En iyi rotanın şematik gösterimi
# ============================================================

fig4, ax4 = plt.subplots(figsize=(12, 10))

# Şehirler bulunan en iyi turun sırasına göre yerleştirilir.
rota_sehirleri = tabu_en_iyi_rota[:-1]
adet = len(rota_sehirleri)

acilar = np.linspace(
    np.pi / 2,
    np.pi / 2 - 2 * np.pi * (adet - 1) / adet,
    adet,
)

konumlar = {
    sehir: np.array([np.cos(aci), np.sin(aci)])
    for sehir, aci in zip(rota_sehirleri, acilar)
}

# Tur bağlantıları ve yön okları
for i in range(adet):
    sehir1 = rota_sehirleri[i]
    sehir2 = rota_sehirleri[(i + 1) % adet]

    p1 = konumlar[sehir1]
    p2 = konumlar[sehir2]

    yon = p2 - p1
    uzunluk = np.linalg.norm(yon)

    if uzunluk == 0:
        continue

    birim_yon = yon / uzunluk

    ax4.annotate(
        "",
        xy=p2 - birim_yon * 0.12,
        xytext=p1 + birim_yon * 0.12,
        arrowprops=dict(
            arrowstyle="-|>",
            color=RENKLER["petrol"],
            linewidth=1.8,
            mutation_scale=12,
        ),
    )

# Şehir düğümleri
for sehir in rota_sehirleri:
    x_nokta, y_nokta = konumlar[sehir]

    if sehir == KAYNAK:
        renk = RENKLER["petrol"]
        boyut = 300
    elif sehir == IZMIR:
        renk = RENKLER["altin"]
        boyut = 230
    else:
        renk = RENKLER["mor"]
        boyut = 170

    ax4.scatter(
        x_nokta,
        y_nokta,
        s=boyut,
        color=renk,
        edgecolors="white",
        linewidths=1.5,
        zorder=3,
    )

# Şehir isimleri ve ziyaret sıraları
for sira, sehir in enumerate(rota_sehirleri):
    x_nokta, y_nokta = konumlar[sehir]

    if sehir == KAYNAK:
        etiket = "Antalya\nBaşlangıç / Bitiş"
    else:
        etiket = f"{sira}. {sehir}"

    ax4.text(
        1.22 * x_nokta,
        1.22 * y_nokta,
        etiket,
        fontsize=9,
        ha="center",
        va="center",
    )

ax4.set_title(
    "Tabu Arama ile Bulunan En İyi Rota\n"
    f"Toplam mesafe: {tabu_en_iyi_mesafe:.1f} km"
)

ax4.text(
    0.5,
    0.02,
    "İzmir en geç ikinci durak | Adana–Eskişehir geçişi yasak",
    transform=ax4.transAxes,
    ha="center",
    fontsize=9,
)

ax4.set_xlim(-1.65, 1.65)
ax4.set_ylim(-1.55, 1.55)
ax4.set_aspect("equal")
ax4.axis("off")

fig4.tight_layout()
png_kaydet(fig4, "04_tabu_en_iyi_rota_agi.png")

print("Grafikler PNG olarak kaydedildi; otomatik açılmadı.")
print("Kaydedilen dosyalar:")
print(PROJE_KLASORU / "01_tabu_tekrar_sonuclari.png")
print(PROJE_KLASORU / "02_tabu_held_karp_karsilastirma.png")
print(PROJE_KLASORU / "03_tabu_sonuc_dagilimi.png")
print(PROJE_KLASORU / "04_tabu_en_iyi_rota_agi.png")
