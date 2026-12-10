"""ABC'de limit parametresinin etkisi (ders slaytı Hafta 8, slayt 15'in
kendi problemimizdeki karşılığı).

Kullanım (kod/ klasörünün bir üstünden):
    py kod/abc_limit_deneyi.py

Dört ayar, slayttaki gibi:
  - limit 20         : az; biraz sonuç vermeyen kaynak hemen bırakılır
  - limit SN x il    : literatürün önerisi (20 x 40 = 800), ana deneydeki ayar
  - limit 1000       : çok (slayttaki deneyde de 1000); kaşif arı nadiren çıkar
  - kaşif yok        : hiçbir kaynak bırakılmaz
Diğer her şey ana deneyle aynıdır: büyük örnek (40 il), 100.000
değerlendirme, test tohumları 1000-1029, 20 kaynak, orijinal seçim.
Her ayar önerilen ayarla Mann-Whitney U ile karşılaştırılır (Holm düzeltmeli).
Bu bir duyarlılık analizidir; ana deneydeki ABC ayarını değiştirmez.

Çıktı: sonuclar/buyuk/abc_limit.csv (her koşu bir satır)
"""

import csv
import os
import random
import statistics
from multiprocessing import Pool

os.environ["CVRP_ORNEK"] = "buyuk"

from scipy.stats import mannwhitneyu  # noqa: E402

import ortak  # noqa: E402
import yapay_ari  # noqa: E402

BUTCE = 100_000
ONERILEN = yapay_ari.KAYNAK_SAYISI * len(yapay_ari.ILLER)
AYARLAR = [
    ("limit 20 (az)", 20),
    (f"limit {ONERILEN} (SN x il, önerilen)", ONERILEN),
    ("limit 1000 (çok)", 1000),
    ("kaşif yok", float("inf")),
]


def tek_kosu(gorev):
    ad, limit, tohum = gorev
    yapay_ari.LIMIT = limit
    butce = ortak.Butce(BUTCE)
    rotalar, mesafe, bilgi = yapay_ari.calistir(random.Random(tohum), butce)
    if not ortak.rotalar_gecerli_mi(rotalar) or butce.kullanilan > BUTCE:
        raise RuntimeError(f"{ad}, tohum {tohum}: geçersiz")
    return [ad, tohum, mesafe, bilgi["terk_edilen_kaynak"]]


def holm(p_listesi):
    m = len(p_listesi)
    sira = sorted(range(m), key=lambda i: p_listesi[i])
    duz, onceki = [0.0] * m, 0.0
    for k, i in enumerate(sira):
        onceki = max(onceki, min(1.0, (m - k) * p_listesi[i]))
        duz[i] = onceki
    return duz


def main():
    tohumlar = ortak.TEST_TOHUMLARI
    gorevler = [(ad, lim, t) for ad, lim in AYARLAR for t in tohumlar]
    with Pool(os.cpu_count() or 1) as havuz:
        satirlar = havuz.map(tek_kosu, gorevler)

    print(f"ABC limit deneyi: 40 il, bütçe {BUTCE}, tohumlar {tohumlar[0]}-{tohumlar[-1]}\n")
    sonuc = {}
    for ad, _ in AYARLAR:
        s = [r for r in satirlar if r[0] == ad]
        m = [r[2] for r in s]
        sonuc[ad] = m
        print(f"  {ad:34s} ort {statistics.mean(m):7.1f}  std {statistics.stdev(m):6.1f}"
              f"  en iyi {min(m):5.0f}  en kötü {max(m):5.0f}"
              f"  terk edilen kaynak ort {statistics.mean(r[3] for r in s):7.1f}")

    onerilen_ad = AYARLAR[1][0]
    digerleri = [ad for ad, _ in AYARLAR if ad != onerilen_ad]
    p = [mannwhitneyu(sonuc[ad], sonuc[onerilen_ad], alternative="two-sided").pvalue for ad in digerleri]
    print()
    for ad, pi, ph in zip(digerleri, p, holm(p)):
        print(f"  {ad} - önerilen: p = {pi:.3g}, Holm p = {ph:.3g}"
              f" ({'anlamlı' if ph < 0.05 else 'fark bulunmadı'})")

    dosya = ortak.SONUC_KLASORU / "abc_limit.csv"
    with open(dosya, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["Ayar", "Tohum", "Mesafe_km", "Terk_Edilen_Kaynak"])
        w.writerows(satirlar)
    print(f"\nYazıldı: {dosya}")


if __name__ == "__main__":
    main()
