"""Parametre ayarı: her yöntem için birkaç ayar, ayar tohumlarıyla (0-9) denenir.

Kullanım (kod/ klasörünün bir üstünden):
    py kod/parametre_ayari.py                     bütün yöntemler
    py kod/parametre_ayari.py --yontemler pso     yalnız seçilen yöntemler
                                                  (diğerlerinin eski satırları dosyada korunur)
Kısaltmalar: tabu, tavlama, ga, mga, kk_as, kk_mmas, pso, pso_ya, de, de_ya, ybs, abc

Düzen:
  - Yalnız büyük örnek (40 il), bütçe 100.000 değerlendirme.
  - Ayar tohumları 0-9 (ortak.AYAR_TOHUMLARI). Test tohumları (1000-1029)
    burada hiç kullanılmaz; rapordaki sonuçlar seçilen ayarlarla deney.py'den gelir.
  - Her yöntem için 4 ayar; ilki ayar öncesinde kullanılan ayardır.
    (Seçilen ayarlar daha sonra yöntem dosyalarına yazıldı; bu betik
    yeniden çalıştırılırsa aynı sonuçları verir.)
  - Seçim kuralı: 10 koşunun ortalama mesafesi en küçük olan ayar.
  - Memetik GA, GA'nın üzerine yerel arama eklenmiş halidir; bu yüzden önce GA
    ayarlanır, memetik GA'nın ayarları GA için seçilen popülasyon ve mutasyon
    olasılığıyla denenir.
  - PSO'nun 4 ayarı ders slaytındaki sürü karakterleridir (w, c1, c2):
    dengeli (daraltma katsayılı), azalan atalet, inatçı (c1 büyük),
    taklitçi (c2 büyük). PSO + yerel arama aynı 4 karakterle ayrıca ayarlanır
    (saf PSO'nun karakteri yerel aramalı sürümde daha kötü sonuç verdi); iki
    sürüm de kendi en iyi ayarıyla karşılaştırılır.
  - DE'nin 4 ayarı ders slaytındaki deneyin (Hafta 7, slayt 11) ayarlarıdır:
    F 0,5 / CR 0,9 (standart), F 0,5 / CR 0,1, F 0,9 / CR 0,9, F 0,2 / CR 0,9.
    Böylece CR için iki değer (0,9 ve 0,1) denenmiş olur. DE + yerel arama
    aynı 4 ayarla ayrıca ayarlanır.
  - Yapay bağışıklığın (CLONALG) 4 ayarı: beta 1 / rho 3 (slayttaki örnek),
    beta 0,5 / rho 3 (slayttaki deney), beta 1 / rho 1, beta 1 / rho 5.
  - ABC'nin 4 ayarı: kaynak sayısı 20, 10 ve 40 (orijinal seçim) ve 20 kaynak
    sıralamaya dayalı seçim. Limitin etkisi abc_limit_deneyi.py ile ayrıca
    incelenir.
  - Tepe tırmanmanın ayarlanacak parametresi yoktur, burada yer almaz.

Çıktı: sonuclar/buyuk/ayar_sonuclari.csv (her ayar için ortalama, std, en iyi, en kötü)
"""

import argparse
import csv
import os
import random
import statistics
import time
from multiprocessing import Pool

os.environ["CVRP_ORNEK"] = "buyuk"

import numpy as np

import ortak
import tabu_arama
import tavlama_benzetimi
import genetik_algoritma
import memetik_ga
import karinca_kolonisi
import pso
import diferansiyel_gelisim as de
import yapay_bagisiklik as ybs
import yapay_ari

BUTCE = 100_000

# Varsayılanlar: her koşudan önce bunlara dönülür (işçiler aynı modülü paylaşır)
VARSAYILAN = {
    (tabu_arama, "TABU_SURESI"): tabu_arama.TABU_SURESI,
    (tabu_arama, "KOMSU_SAYISI"): tabu_arama.KOMSU_SAYISI,
    (tavlama_benzetimi, "BASLANGIC_SICAKLIGI"): tavlama_benzetimi.BASLANGIC_SICAKLIGI,
    (genetik_algoritma, "POPULASYON"): genetik_algoritma.POPULASYON,
    (genetik_algoritma, "MUTASYON_OLASILIGI"): genetik_algoritma.MUTASYON_OLASILIGI,
    (memetik_ga, "YEREL_ARAMA_OLASILIGI"): memetik_ga.YEREL_ARAMA_OLASILIGI,
    (memetik_ga, "YEREL_ARAMA_DENEME"): memetik_ga.YEREL_ARAMA_DENEME,
    (karinca_kolonisi, "BETA"): karinca_kolonisi.BETA,
    (karinca_kolonisi, "RHO_AS"): karinca_kolonisi.RHO_AS,
    (karinca_kolonisi, "RHO_MMAS"): karinca_kolonisi.RHO_MMAS,
    (pso, "W"): pso.W,
    (pso, "C1"): pso.C1,
    (pso, "C2"): pso.C2,
    (pso, "AZALAN_W"): pso.AZALAN_W,
    (pso, "YA_W"): pso.YA_W,
    (pso, "YA_C1"): pso.YA_C1,
    (pso, "YA_C2"): pso.YA_C2,
    (pso, "YA_AZALAN_W"): pso.YA_AZALAN_W,
    (de, "F"): de.F,
    (de, "CR"): de.CR,
    (de, "YA_F"): de.YA_F,
    (de, "YA_CR"): de.YA_CR,
    (ybs, "BETA"): ybs.BETA,
    (ybs, "RHO"): ybs.RHO,
    (yapay_ari, "KAYNAK_SAYISI"): yapay_ari.KAYNAK_SAYISI,
    (yapay_ari, "SECIM"): yapay_ari.SECIM,
}


def kk_as(rng, butce):
    return karinca_kolonisi.calistir(rng, butce, surum="AS", rho=karinca_kolonisi.RHO_AS)


def kk_mmas(rng, butce):
    return karinca_kolonisi.calistir(rng, butce, surum="MMAS", rho=karinca_kolonisi.RHO_MMAS)


# yöntem -> (fonksiyon, [(ayar adı, {(modül, parametre): değer}), ...]); ilk ayar = ayar öncesi
AYARLAR = {
    "Tabu Arama": (tabu_arama.calistir, [
        ("tabu süresi 8, komşu 30", {(tabu_arama, "TABU_SURESI"): 8, (tabu_arama, "KOMSU_SAYISI"): 30}),
        ("tabu süresi 15, komşu 30", {(tabu_arama, "TABU_SURESI"): 15, (tabu_arama, "KOMSU_SAYISI"): 30}),
        ("tabu süresi 8, komşu 60", {(tabu_arama, "TABU_SURESI"): 8, (tabu_arama, "KOMSU_SAYISI"): 60}),
        ("tabu süresi 5, komşu 15", {(tabu_arama, "TABU_SURESI"): 5, (tabu_arama, "KOMSU_SAYISI"): 15}),
    ]),
    "Tavlama Benzetimi": (tavlama_benzetimi.calistir, [
        (f"T0 {t}", {(tavlama_benzetimi, "BASLANGIC_SICAKLIGI"): float(t)}) for t in (1000, 100, 300, 3000)
    ]),
    "Genetik Algoritma": (genetik_algoritma.calistir, [
        (f"popülasyon {p}, mutasyon {m}", {(genetik_algoritma, "POPULASYON"): p,
                                           (genetik_algoritma, "MUTASYON_OLASILIGI"): m})
        for p, m in ((100, 0.2), (50, 0.2), (100, 0.5), (50, 0.5))
    ]),
    "Memetik GA": (memetik_ga.calistir, [
        (f"yerel arama olasılığı {o}, deneme {d}", {(memetik_ga, "YEREL_ARAMA_OLASILIGI"): o,
                                                    (memetik_ga, "YEREL_ARAMA_DENEME"): d})
        for o, d in ((0.1, 20), (0.05, 20), (0.03, 20), (0.05, 50))
    ]),
    "Karınca Kolonisi (AS)": (kk_as, [
        (f"rho {r}, beta {b}", {(karinca_kolonisi, "RHO_AS"): r, (karinca_kolonisi, "BETA"): b})
        for r, b in ((0.5, 2.0), (0.1, 2.0), (0.5, 5.0), (0.1, 5.0))
    ]),
    "Karınca Kolonisi (MMAS)": (kk_mmas, [
        (f"rho {r}, beta {b}", {(karinca_kolonisi, "RHO_MMAS"): r, (karinca_kolonisi, "BETA"): b})
        for r, b in ((0.02, 2.0), (0.1, 2.0), (0.02, 5.0), (0.1, 5.0))
    ]),
    "PSO": (pso.calistir, [
        ("dengeli: w 0.729, c1 = c2 = 1.494",
         {(pso, "W"): 0.729, (pso, "C1"): 1.494, (pso, "C2"): 1.494, (pso, "AZALAN_W"): False}),
        ("azalan w: 0.9 -> 0.4, c1 = c2 = 2",
         {(pso, "C1"): 2.0, (pso, "C2"): 2.0, (pso, "AZALAN_W"): True}),
        ("inatçı: w 0.729, c1 2.5, c2 0.5",
         {(pso, "W"): 0.729, (pso, "C1"): 2.5, (pso, "C2"): 0.5, (pso, "AZALAN_W"): False}),
        ("taklitçi: w 0.729, c1 0.5, c2 2.5",
         {(pso, "W"): 0.729, (pso, "C1"): 0.5, (pso, "C2"): 2.5, (pso, "AZALAN_W"): False}),
    ]),
    "PSO + Yerel Arama": (pso.calistir_ya, [
        ("dengeli: w 0.729, c1 = c2 = 1.494",
         {(pso, "YA_W"): 0.729, (pso, "YA_C1"): 1.494, (pso, "YA_C2"): 1.494, (pso, "YA_AZALAN_W"): False}),
        ("azalan w: 0.9 -> 0.4, c1 = c2 = 2",
         {(pso, "YA_C1"): 2.0, (pso, "YA_C2"): 2.0, (pso, "YA_AZALAN_W"): True}),
        ("inatçı: w 0.729, c1 2.5, c2 0.5",
         {(pso, "YA_W"): 0.729, (pso, "YA_C1"): 2.5, (pso, "YA_C2"): 0.5, (pso, "YA_AZALAN_W"): False}),
        ("taklitçi: w 0.729, c1 0.5, c2 2.5",
         {(pso, "YA_W"): 0.729, (pso, "YA_C1"): 0.5, (pso, "YA_C2"): 2.5, (pso, "YA_AZALAN_W"): False}),
    ]),
    "Diferansiyel Gelişim": (de.calistir, [
        (f"F {f_}, CR {cr}", {(de, "F"): f_, (de, "CR"): cr})
        for f_, cr in ((0.5, 0.9), (0.5, 0.1), (0.9, 0.9), (0.2, 0.9))
    ]),
    "DE + Yerel Arama": (de.calistir_ya, [
        (f"F {f_}, CR {cr}", {(de, "YA_F"): f_, (de, "YA_CR"): cr})
        for f_, cr in ((0.5, 0.9), (0.5, 0.1), (0.9, 0.9), (0.2, 0.9))
    ]),
    "Yapay Bağışıklık": (ybs.calistir, [
        (f"beta {b}, rho {r}", {(ybs, "BETA"): b, (ybs, "RHO"): r})
        for b, r in ((1.0, 3.0), (0.5, 3.0), (1.0, 1.0), (1.0, 5.0))
    ]),
    "Yapay Arı Kolonisi": (yapay_ari.calistir, [
        (f"kaynak {k}, seçim {s}", {(yapay_ari, "KAYNAK_SAYISI"): k, (yapay_ari, "SECIM"): s})
        for k, s in ((20, "orijinal"), (10, "orijinal"), (40, "orijinal"), (20, "sira"))
    ]),
}

KISALTMALAR = {"tabu": "Tabu Arama", "tavlama": "Tavlama Benzetimi", "ga": "Genetik Algoritma",
               "mga": "Memetik GA", "kk_as": "Karınca Kolonisi (AS)",
               "kk_mmas": "Karınca Kolonisi (MMAS)", "pso": "PSO", "pso_ya": "PSO + Yerel Arama",
               "de": "Diferansiyel Gelişim", "de_ya": "DE + Yerel Arama", "ybs": "Yapay Bağışıklık",
               "abc": "Yapay Arı Kolonisi"}


def ayarla(degerler):
    for (modul, ad), deger in {**VARSAYILAN, **degerler}.items():
        setattr(modul, ad, deger)
    with np.errstate(divide="ignore"):   # beta değişince sezgisel bilgi yeniden hesaplanır
        karinca_kolonisi._ETA_BETA = np.where(
            ortak.MESAFE > 0, 1.0 / ortak.MESAFE, 0.0) ** karinca_kolonisi.BETA


def tek_kosu(gorev):
    yontem, ayar_no, ga_ayar_no, tohum = gorev
    fonksiyon, ayarlar = AYARLAR[yontem]
    ek = AYARLAR["Genetik Algoritma"][1][ga_ayar_no][1] if ga_ayar_no is not None else {}
    ayarla({**ek, **ayarlar[ayar_no][1]})
    butce = ortak.Butce(BUTCE)
    rotalar, mesafe, _ = fonksiyon(random.Random(tohum), butce)
    if not ortak.rotalar_gecerli_mi(rotalar) or butce.kullanilan > BUTCE:
        raise RuntimeError(f"{yontem}, {ayarlar[ayar_no][0]}, tohum {tohum}: geçersiz")
    return yontem, ayar_no, mesafe


def calistir_grup(havuz, yontemler, ga_ayar_no=None):
    gorevler = [(y, i, ga_ayar_no, t) for y in yontemler for i in range(len(AYARLAR[y][1]))
                for t in ortak.AYAR_TOHUMLARI]
    sonuc = {}
    for y, i, m in havuz.imap_unordered(tek_kosu, gorevler):
        sonuc.setdefault((y, i), []).append(m)
    return sonuc


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--yontemler", nargs="+", choices=list(KISALTMALAR), default=list(KISALTMALAR))
    a = p.parse_args()
    secilenler = [KISALTMALAR[k] for k in a.yontemler]
    if "Memetik GA" in secilenler and "Genetik Algoritma" not in secilenler:
        secilenler.append("Genetik Algoritma")   # memetik GA, GA için seçilen ayarla denenir
    secilenler = [y for y in AYARLAR if y in secilenler]   # tablo sırası

    tohumlar = ortak.AYAR_TOHUMLARI
    print(f"Parametre ayarı: 40 il, bütçe {BUTCE}, ayar tohumları {tohumlar[0]}-{tohumlar[-1]}")
    print(f"Yöntemler: {', '.join(secilenler)}", flush=True)
    t0 = time.perf_counter()

    with Pool(os.cpu_count() or 1) as havuz:
        sonuc = calistir_grup(havuz, [y for y in secilenler if y != "Memetik GA"])
        print(f"  ilk grup bitti - {time.perf_counter() - t0:.0f} sn", flush=True)

        if "Memetik GA" in secilenler:
            # Memetik GA, GA için seçilen ayarla
            ga_ort = [statistics.mean(sonuc[("Genetik Algoritma", i)])
                      for i in range(len(AYARLAR["Genetik Algoritma"][1]))]
            ga_secilen = ga_ort.index(min(ga_ort))
            print(f"  memetik GA, GA ayarı '{AYARLAR['Genetik Algoritma'][1][ga_secilen][0]}' ile deneniyor",
                  flush=True)
            sonuc.update(calistir_grup(havuz, ["Memetik GA"], ga_secilen))
            print(f"  memetik GA bitti - {time.perf_counter() - t0:.0f} sn", flush=True)

    satirlar = []
    for yontem in secilenler:
        ayarlar = AYARLAR[yontem][1]
        ortalamalar = [statistics.mean(sonuc[(yontem, i)]) for i in range(len(ayarlar))]
        secilen = ortalamalar.index(min(ortalamalar))
        print(f"\n{yontem}")
        for i, (ad, _) in enumerate(ayarlar):
            d = sonuc[(yontem, i)]
            isaret = "  <- seçilen" if i == secilen else ""
            mevcut = " (ayar öncesi)" if i == 0 else ""
            print(f"  {ad + mevcut:45s} ort {statistics.mean(d):7.1f}  std {statistics.stdev(d):6.1f}"
                  f"  en iyi {min(d):5.0f}  en kötü {max(d):5.0f}{isaret}")
            satirlar.append([yontem, ad, "evet" if i == 0 else "hayır", round(statistics.mean(d), 1),
                             round(statistics.stdev(d), 1), min(d), max(d),
                             "evet" if i == secilen else "hayır"])

    dosya = ortak.SONUC_KLASORU / "ayar_sonuclari.csv"
    ortak.SONUC_KLASORU.mkdir(parents=True, exist_ok=True)

    # Bu çalıştırmada denenmeyen yöntemlerin eski satırlarını koru; listede
    # artık olmayan yöntemlerin (ör. çıkarılan ABC) satırlarını sil.
    if dosya.exists():
        with open(dosya, encoding="utf-8-sig") as f:
            eski = [r for r in list(csv.reader(f))[1:] if r]
        korunan = [r for r in eski if r[0] in AYARLAR and r[0] not in secilenler]
        sira = {y: i for i, y in enumerate(AYARLAR)}
        satirlar = sorted(korunan + satirlar, key=lambda r: sira[r[0]])

    with open(dosya, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["Yontem", "Ayar", "Ayar_Oncesi", "Ortalama_km", "Std", "En_Iyi_km", "En_Kotu_km", "Secilen"])
        w.writerows(satirlar)
    print(f"\nYazıldı: {dosya}  (toplam {time.perf_counter() - t0:.0f} sn)")


if __name__ == "__main__":
    main()
