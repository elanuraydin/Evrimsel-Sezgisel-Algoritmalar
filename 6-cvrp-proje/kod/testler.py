"""Özet tablo ve istatistik testleri (ham_sonuclar.csv'den).

Her bütçe ayrı değerlendirilir:
  1) Özet: ortalama, medyan, en iyi, en kötü, std (ddof=1),
     referansa ortalama uzaklık (%), referansa ulaşan koşu sayısı.
     Referans: küçük örnekte kesin optimum, büyük örnekte en iyi bilinen çözüm.
  2) Kruskal-Wallis: yöntemler arasında genel fark var mı?
  3) Mann-Whitney U (iki yönlü), bütün yöntem çiftleri; p değerlerine
     o bütçedeki çiftler içinde Holm düzeltmesi.
  4) Vargha-Delaney A12: A yönteminin rastgele bir koşusunun B'ninkinden
     daha KISA rota bulma olasılığı (eşitlik yarım sayılır). 0,5 = fark yok.
Anlamlılık düzeyi: 0,05.
Kullanım: py testler.py [--ornek buyuk]
Çıktılar: sonuclar/<örnek>/ozet_tablo.csv, sonuclar/<örnek>/ikili_testler.csv
"""

import csv
import itertools

import numpy as np
import pandas as pd
from scipy.stats import kruskal, mannwhitneyu

import ornek_secimi  # noqa: F401  (--ornek kucuk/buyuk; ortak'tan önce)
import ortak

ALFA = 0.05


def holm(p_degerleri):
    """Holm düzeltmeli p değerleri (giriş sırasıyla)."""
    m = len(p_degerleri)
    sira = np.argsort(p_degerleri)
    duzeltilmis = np.empty(m)
    onceki = 0.0
    for k, i in enumerate(sira):
        deger = min(1.0, (m - k) * p_degerleri[i])
        onceki = max(onceki, deger)          # monotonluk
        duzeltilmis[i] = onceki
    return duzeltilmis


def a12(x, y):
    """P(X < Y) + 0,5 P(X = Y): küçük değer daha iyi."""
    x, y = np.asarray(x), np.asarray(y)
    kucuk = (x[:, None] < y[None, :]).sum()
    esit = (x[:, None] == y[None, :]).sum()
    return (kucuk + 0.5 * esit) / (len(x) * len(y))


def referansi_oku(df):
    """Küçük örnek: kesin optimum. Büyük örnek: en iyi bilinen çözüm (EIB) =
    zorluk testinin uzun koşuları ile bu deneyde bulunan en iyi değerin küçüğü."""
    dosya = ortak.SONUC_KLASORU / "kesin_optimum.csv"
    if dosya.exists():
        deger = float(pd.read_csv(dosya)["Kesin_Optimum_km"].iloc[0])
        print(f"Referans: kesin optimum {deger:.0f} km")
        return deger, "optimum"

    dosya = ortak.SONUC_KLASORU / "en_iyi_bilinen.csv"
    deneyde = float(df["Mesafe_km"].min())
    if dosya.exists():
        onceki = float(pd.read_csv(dosya)["En_Iyi_Bilinen_km"].iloc[0])
        deger = min(onceki, deneyde)
        kaynak = "zorluk testi uzun koşuları" if onceki <= deneyde else "bu deneyin koşuları"
    else:
        deger, kaynak = deneyde, "bu deneyin koşuları"
    print(f"Referans: en iyi bilinen çözüm (EIB) {deger:.0f} km ({kaynak}); kesin optimum değildir.")
    return deger, "EIB"


def main():
    df = pd.read_csv(ortak.SONUC_KLASORU / "ham_sonuclar.csv")
    opt, ref_adi = referansi_oku(df)
    yontemler = list(dict.fromkeys(df["Yontem"]))

    ozet, ikili = [], []

    for butce in sorted(df["Butce"].unique()):
        d = df[df["Butce"] == butce]
        gruplar = {y: d.loc[d["Yontem"] == y, "Mesafe_km"].to_numpy() for y in yontemler}

        print(f"\n=== Bütçe: {butce} değerlendirme ===")
        for y, x in gruplar.items():
            satir = {
                "Butce": butce, "Yontem": y, "Kosu": len(x),
                "Ortalama_km": x.mean(), "Medyan_km": np.median(x),
                "En_Iyi_km": x.min(), "En_Kotu_km": x.max(), "Std_km": x.std(ddof=1),
                "Referans": ref_adi, "Referans_km": opt,
                "Referansa_Uzaklik_Ort_%": (x.mean() - opt) / opt * 100,
                "Referansa_Ulasan": int((np.abs(x - opt) < 1e-6).sum()),
            }
            ozet.append(satir)
            ulasan = f"{satir['Referansa_Ulasan']}/{len(x)}"
            print(f"  {y:<24} ort {x.mean():8.1f}  std {x.std(ddof=1):6.1f}  "
                  f"en iyi {x.min():6.0f}  en kötü {x.max():6.0f}  {ref_adi} {ulasan}")

        tum = np.concatenate(list(gruplar.values()))
        if np.all(tum == tum[0]):
            print("  Kruskal-Wallis: bütün koşular aynı değeri buldu, test uygulanamaz (fark yok).")
            kw_p = None
        else:
            kw_h, kw_p = kruskal(*gruplar.values())
            print(f"  Kruskal-Wallis: H = {kw_h:.2f}, p = {kw_p:.3g}")

        ciftler = list(itertools.combinations(yontemler, 2))
        p_ham = []
        for a, b in ciftler:
            xa, xb = gruplar[a], gruplar[b]
            if np.all(np.concatenate([xa, xb]) == xa[0]):
                p_ham.append(1.0)            # iki yöntem de hep aynı değer: fark yok
            else:
                p_ham.append(mannwhitneyu(xa, xb, alternative="two-sided").pvalue)
        p_holm = holm(np.array(p_ham))

        for (a, b), p, ph in zip(ciftler, p_ham, p_holm):
            e = a12(gruplar[a], gruplar[b])
            ikili.append({"Butce": butce, "Yontem_A": a, "Yontem_B": b,
                          "p_ham": p, "p_Holm": ph, "Anlamli_Holm": ph < ALFA,
                          "A12": e, "KW_p": kw_p})
            isaret = "anlamlı" if ph < ALFA else "fark bulunmadı"
            print(f"    {a} - {b}: p = {p:.3g}, Holm p = {ph:.3g} ({isaret}), A12 = {e:.2f}")

    pd.DataFrame(ozet).to_csv(ortak.SONUC_KLASORU / "ozet_tablo.csv", index=False, encoding="utf-8-sig")
    pd.DataFrame(ikili).to_csv(ortak.SONUC_KLASORU / "ikili_testler.csv", index=False, encoding="utf-8-sig")
    print(f"\nYazıldı: {ortak.SONUC_KLASORU / 'ozet_tablo.csv'}, {ortak.SONUC_KLASORU / 'ikili_testler.csv'}")


if __name__ == "__main__":
    main()