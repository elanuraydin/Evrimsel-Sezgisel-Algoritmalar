"""Rapor grafikleri (yalnız büyük örnek, 40 il).

Algoritmaları yeniden çalıştırmaz; deney.py'nin yazdığı dosyalardan çizer:
    sonuclar/buyuk/ham_sonuclar.csv   her koşunun sonucu
    sonuclar/buyuk/yakinsama.csv      her koşuda en iyinin her iyileştiği an

Kullanım:
    py kod/grafikler.py

Çıktı: sonuclar/buyuk/grafikler/
    kutu.png                  bütün yöntemlerin 30 koşusu yan yana
    yakinsama_hepsi.png       bütün yöntemlerin ortalama yakınsaması tek grafikte
    yakinsama_<yöntem>.png    her yöntem ayrı: 30 koşunun ortalaması ve %25-%75 aralığı

Kesikli yatay çizgi: en iyi bilinen çözüm (kesin optimum değildir).
Renk paletinde 8 renk var, yöntem sayısı 13. Bu yüzden aynı yöntemin iki
sürümü aynı rengi taşır ve desenle ayrılır (kutu grafiğinde taralı kutu,
yakınsama grafiğinde kesik-noktalı çizgi): GA / memetik GA, MMAS / AS,
PSO / PSO + yerel arama, DE / DE + yerel arama. Yapay bağışıklık için
paletin dışında nötr bir gri kullanılır. Kutu grafiğinde yöntem adları
eksende yazılı olduğu için kimlik renge bağlı değildir.
Listede artık olmayan bir yöntemin eski yakınsama grafiği (ör. çıkarılan
ABC'nin yakinsama_abc.png dosyası) klasörden silinir.
Küçük örnek (14 il) için grafik çizilmez; onun sonuçları tabloda verilir.
"""

import os

os.environ["CVRP_ORNEK"] = "buyuk"   # ortak.py'den ÖNCE: her zaman büyük örnek

import matplotlib  # noqa: E402

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

import ortak  # noqa: E402

# Her yöntemin sabit rengi (renk körlüğü denetiminden geçti) ve dosya adı.
# Yeni bir yöntem eklenince buraya bir satır eklenir. DESENLI: aynı rengi
# paylaşan sürüm, desenle ayrılır.
YONTEMLER = {
    "Tepe Tırmanma": ("#2a78d6", "tepe_tirmanma"),
    "Tabu Arama": ("#eb6834", "tabu"),
    "Tavlama Benzetimi": ("#1baf7a", "tavlama"),
    "Genetik Algoritma": ("#eda100", "ga"),
    "Memetik GA": ("#eda100", "mga"),
    "Karınca Kolonisi (AS)": ("#008300", "kk_as"),
    "Karınca Kolonisi (MMAS)": ("#008300", "kk_mmas"),
    "PSO": ("#6250d6", "pso"),
    "PSO + Yerel Arama": ("#6250d6", "pso_ya"),
    "Diferansiyel Gelişim": ("#e34948", "de"),
    "DE + Yerel Arama": ("#e34948", "de_ya"),
    "Yapay Bağışıklık": ("#8f8d86", "ybs"),
    "Yapay Arı Kolonisi": ("#e87ba4", "abc"),
}
# Aynı yöntemin iki sürümü aynı rengi paylaşır, ikincisi desenle ayrılır
# (taralı kutu, kesik-noktalı çizgi): GA / memetik GA, MMAS / AS,
# PSO / PSO + yerel arama, DE / DE + yerel arama.
DESENLI = {"Memetik GA", "Karınca Kolonisi (AS)", "PSO + Yerel Arama", "DE + Yerel Arama"}

YUZEY, METIN, IKINCIL, IZGARA = "#fcfcfb", "#0b0b0b", "#52514e", "#e6e5e0"
DPI = 120      # rapor ve ekran için yeterli; dosyalar küçük kalır
NOKTA = 200    # yakınsama eğrisinde değerlendirme ekseni boyunca nokta sayısı

plt.rcParams.update({
    "figure.facecolor": YUZEY, "axes.facecolor": YUZEY, "savefig.facecolor": YUZEY,
    "axes.edgecolor": IZGARA, "axes.labelcolor": IKINCIL, "text.color": METIN,
    "xtick.color": IKINCIL, "ytick.color": IKINCIL, "axes.grid": True,
    "grid.color": IZGARA, "grid.linewidth": 0.8, "axes.spines.top": False,
    "axes.spines.right": False, "font.size": 10, "axes.titlesize": 12,
})

KLASOR = ortak.SONUC_KLASORU / "grafikler"


def sayi(x):
    """7368 -> '7.368'"""
    return f"{x:,.0f}".replace(",", ".")


def en_iyi_bilinen(df):
    """Zorluk testinin uzun koşuları ile deneydeki en iyi sonucun küçüğü."""
    deger = float(df["Mesafe_km"].min())
    dosya = ortak.SONUC_KLASORU / "en_iyi_bilinen.csv"
    if dosya.exists():
        deger = min(deger, float(pd.read_csv(dosya)["En_Iyi_Bilinen_km"].iloc[0]))
    return deger


def baslik_ve_cizgi(ax, baslik, ref):
    ax.set_title(f"{baslik}\n", loc="left")
    ax.text(0, 1.02, f"Kesikli çizgi: en iyi bilinen çözüm ({sayi(ref)} km)",
            transform=ax.transAxes, ha="left", va="bottom", color=IKINCIL, fontsize=9)
    ax.axhline(ref, color=IKINCIL, linestyle="--", linewidth=1)


def kutu_grafigi(df, ref):
    yontemler = [y for y in YONTEMLER if y in set(df["Yontem"])]
    veri = [df.loc[df["Yontem"] == y, "Mesafe_km"].to_numpy() for y in yontemler]

    fig, ax = plt.subplots(figsize=(17, 5.8))
    kutular = ax.boxplot(veri, patch_artist=True, widths=0.55,
                         medianprops={"color": METIN, "linewidth": 2},
                         whiskerprops={"color": IKINCIL}, capprops={"color": IKINCIL},
                         flierprops={"marker": "o", "markersize": 4, "markerfacecolor": IKINCIL,
                                     "markeredgecolor": "none", "alpha": 0.6})
    for kutu, y in zip(kutular["boxes"], yontemler):
        kutu.set_facecolor(YONTEMLER[y][0]); kutu.set_alpha(0.85)
        kutu.set_edgecolor(YUZEY); kutu.set_linewidth(2)
        if y in DESENLI:
            kutu.set_hatch("///")

    rng = np.random.default_rng(0)   # yalnız noktaları yatayda biraz dağıtmak için
    for i, x in enumerate(veri, start=1):
        ax.scatter(i + rng.uniform(-0.12, 0.12, len(x)), x, s=10, color=METIN,
                   alpha=0.35, zorder=3, linewidths=0)

    ax.set_xticks(range(1, len(yontemler) + 1))
    # uzun adlar iki satıra bölünür (ör. "Tavlama\nBenzetimi"), etiketler üst üste binmesin
    ax.set_xticklabels([y.replace(" (", "\n(") if " (" in y else "\n".join(y.rsplit(" ", 1))
                        for y in yontemler])
    ax.set_ylabel("Toplam mesafe (km)")
    butce = int(df["Butce"].iloc[0])
    baslik_ve_cizgi(ax, f"{len(ortak.TALEPLER)} il, {sayi(butce)} değerlendirme: "
                        f"30 koşunun dağılımı", ref)
    fig.tight_layout()
    fig.savefig(KLASOR / "kutu.png", dpi=DPI)
    plt.close(fig)


def egriler(yk, yontem, butce):
    """Her koşu için ortak ızgarada 'o ana kadarki en iyi mesafe' değerleri."""
    izgara = np.unique(np.linspace(1, butce, NOKTA).round().astype(int))
    satirlar = []
    for _, g in yk[yk["Yontem"] == yontem].groupby("Tohum"):
        n, v = g["Degerlendirme"].to_numpy(), g["En_Iyi_km"].to_numpy()
        idx = np.searchsorted(n, izgara, side="right") - 1
        satirlar.append(np.where(idx >= 0, v[np.clip(idx, 0, None)], np.nan))
    return izgara, np.array(satirlar)


def yakinsama_grafikleri(yk, ref):
    butce = int(yk["Butce"].max())
    yk = yk[yk["Butce"] == butce]
    yontemler = [y for y in YONTEMLER if y in set(yk["Yontem"])]
    ortalamalar = {}

    for y in yontemler:
        renk, ad = YONTEMLER[y]
        x, E = egriler(yk, y, butce)
        ort = np.nanmean(E, axis=0)
        alt, ust = np.nanpercentile(E, 25, axis=0), np.nanpercentile(E, 75, axis=0)
        ortalamalar[y] = (x, ort)

        fig, ax = plt.subplots(figsize=(8, 4.5))
        ax.fill_between(x, alt, ust, color=renk, alpha=0.18, linewidth=0, label="%25–%75 aralığı")
        ax.plot(x, ort, color=renk, linewidth=2, label="30 koşunun ortalaması",
                linestyle="-." if y in DESENLI else "-")
        baslik_ve_cizgi(ax, f"{y}: yakınsama ({len(ortak.TALEPLER)} il, "
                            f"{sayi(butce)} değerlendirme)", ref)
        ust_sinir = np.nanpercentile(E[:, len(x) // 20], 90)   # ilk %5'teki çok yüksek değerleri kırp
        ax.set_ylim(min(ref, np.nanmin(alt)) * 0.995, max(ust_sinir, ref * 1.02))
        ax.set_xlabel("Değerlendirme sayısı")
        ax.set_ylabel("O ana kadarki en iyi mesafe (km)")
        ax.legend(frameon=False, loc="upper right")
        fig.tight_layout()
        fig.savefig(KLASOR / f"yakinsama_{ad}.png", dpi=DPI)
        plt.close(fig)

    fig, ax = plt.subplots(figsize=(12, 6.2))
    for y in yontemler:
        x, ort = ortalamalar[y]
        ax.plot(x, ort, color=YONTEMLER[y][0], linewidth=2, label=y,
                linestyle="-." if y in DESENLI else "-")
    baslik_ve_cizgi(ax, f"Ortalama yakınsama, bütün yöntemler ({len(ortak.TALEPLER)} il, "
                        f"{sayi(butce)} değerlendirme)", ref)
    hepsi = np.concatenate([o for _, o in ortalamalar.values()])
    ax.set_ylim(ref * 0.99, np.nanpercentile(hepsi, 85))
    ax.set_xlabel("Değerlendirme sayısı")
    ax.set_ylabel("Ortalama en iyi mesafe (km)")
    ax.legend(frameon=False, loc="upper right", ncol=2, fontsize=9)
    fig.tight_layout()
    fig.savefig(KLASOR / "yakinsama_hepsi.png", dpi=DPI)
    plt.close(fig)


def main():
    KLASOR.mkdir(parents=True, exist_ok=True)
    df = pd.read_csv(ortak.SONUC_KLASORU / "ham_sonuclar.csv")
    ref = en_iyi_bilinen(df)

    # Listede olmayan yöntemlerin eski yakınsama grafiklerini sil
    gecerli = {f"yakinsama_{ad}.png" for _, ad in YONTEMLER.values()} | {"yakinsama_hepsi.png"}
    for eski in KLASOR.glob("yakinsama_*.png"):
        if eski.name not in gecerli:
            eski.unlink()

    kutu_grafigi(df, ref)

    ydosya = ortak.SONUC_KLASORU / "yakinsama.csv"
    if ydosya.exists():
        yakinsama_grafikleri(pd.read_csv(ydosya), ref)
    else:
        print("Uyarı: yakinsama.csv yok. Önce şunu çalıştırın: "
              "py kod/deney.py --ornek buyuk --butceler 100000")

    print(f"{len(list(KLASOR.glob('*.png')))} grafik -> {KLASOR}")


if __name__ == "__main__":
    main()
