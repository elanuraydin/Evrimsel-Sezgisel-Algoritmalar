"""Bütün yöntemleri aynı tohumlar ve aynı değerlendirme bütçeleriyle çalıştırır.

Kullanım (kod/ klasörünün bir üstünden):
    py kod/deney.py                                   küçük örnek, bütün yöntemler, bütçeler 1000/3000/10000
    py kod/deney.py --ornek buyuk --butceler 100000   büyük örnek (40 il)
    py kod/deney.py --yontemler kk_as kk_mmas         yalnız seçilen yöntemler
    py kod/deney.py --ayar                            ayar tohumları (0-9); parametre denemeleri için
    py kod/deney.py --is 1                            paralel çalıştırmayı kapat (tek işlemci)
    py kod/deney.py --ornek buyuk --butceler 100000 --kapasite 160 --yontemler kk_mmas
                                                      kapasite duyarlılığı (sonuclar/buyuk_kapasite160)

Yöntem kısaltmaları: hc, tabu, tavlama, ga, mga, kk_as, kk_mmas, pso, pso_ya,
de, de_ya, ybs, abc

Çıktı: sonuclar/<örnek>/ham_sonuclar.csv (ayar modunda ham_sonuclar_ayar.csv)
       sonuclar/buyuk/yakinsama.csv   (yalnız büyük örnekte; her koşuda en iyinin her iyileştiği an:
       kaçıncı değerlendirme, o andaki en iyi mesafe; grafikler.py kullanır)
Her satır bir koşu: yöntem, bütçe, tohum, bulunan mesafe, kullanılan değerlendirme,
en iyinin bulunduğu değerlendirme, süre.
Dosya zaten varsa yalnız bu çalıştırmadaki (yöntem, bütçe) satırları yenilenir;
diğer yöntemlerin satırları korunur. YONTEMLER listesinde artık olmayan bir
yöntemin eski satırları (ör. çıkarılan ABC) dosyadan silinir.

Paralel çalıştırma: koşular bağımsızdır ve her koşunun tohumu sabittir; bu yüzden
kaç işlemci kullanılırsa kullanılsın sonuçlar (süre sütunu dışında) aynıdır.
Süre sütunu paralel çalışmada ölçülür; koşular birbirini yavaşlatabilir.
"""

import argparse
import csv
import os
import random
import time
from multiprocessing import Pool

import ornek_secimi  # noqa: F401  (--ornek kucuk/buyuk; ortak'tan önce)
import ortak
import tepe_tirmanma
import tabu_arama
import tavlama_benzetimi
import genetik_algoritma
import memetik_ga
import karinca_kolonisi
import pso
import diferansiyel_gelisim
import yapay_bagisiklik
import yapay_ari

# kısaltma -> (rapordaki ad, fonksiyon); sıra tablolardaki sırayı belirler
YONTEMLER = {
    "hc": ("Tepe Tırmanma", tepe_tirmanma.calistir),
    "tabu": ("Tabu Arama", tabu_arama.calistir),
    "tavlama": ("Tavlama Benzetimi", tavlama_benzetimi.calistir),
    "ga": ("Genetik Algoritma", genetik_algoritma.calistir),
    "mga": ("Memetik GA", memetik_ga.calistir),
    "kk_as": ("Karınca Kolonisi (AS)", karinca_kolonisi.calistir_as),
    "kk_mmas": ("Karınca Kolonisi (MMAS)", karinca_kolonisi.calistir_mmas),
    "pso": ("PSO", pso.calistir),
    "pso_ya": ("PSO + Yerel Arama", pso.calistir_ya),
    "de": ("Diferansiyel Gelişim", diferansiyel_gelisim.calistir),
    "de_ya": ("DE + Yerel Arama", diferansiyel_gelisim.calistir_ya),
    "ybs": ("Yapay Bağışıklık", yapay_bagisiklik.calistir),
    "abc": ("Yapay Arı Kolonisi", yapay_ari.calistir),
}

ALANLAR = ["Yontem", "Butce", "Tohum", "Mesafe_km", "Kullanilan_Degerlendirme",
           "En_Iyinin_Bulundugu_Degerlendirme", "Sure_saniye"]


def tek_kosu(gorev):
    """Bir koşu: (kısaltma, bütçe, tohum) -> CSV satırı. Paralel işçilerde çalışır."""
    kisa, butce_limiti, tohum = gorev
    ad, fonksiyon = YONTEMLER[kisa]

    butce = ortak.Butce(butce_limiti)
    t0 = time.perf_counter()
    rotalar, mesafe, _ = fonksiyon(random.Random(tohum), butce)
    sure = time.perf_counter() - t0

    # Bağımsız kontrol: çözüm geçerli mi, mesafe doğru mu, bütçe aşıldı mı?
    if not ortak.rotalar_gecerli_mi(rotalar):
        raise RuntimeError(f"{ad}, tohum {tohum}: geçersiz çözüm")
    if abs(ortak.toplam_mesafe(rotalar) - mesafe) > 1e-6:
        raise RuntimeError(f"{ad}, tohum {tohum}: mesafe tutarsız")
    if butce.kullanilan > butce_limiti:
        raise RuntimeError(f"{ad}, tohum {tohum}: bütçe aşıldı")

    bulundugu = butce.gecmis[-1][0] if butce.gecmis else 0
    satir = [ad, butce_limiti, tohum, mesafe, butce.kullanilan, bulundugu, round(sure, 4)]
    gelisim = [[ad, butce_limiti, tohum, n, d] for n, d in butce.gecmis]
    return satir, gelisim


YAKINSAMA_ALANLARI = ["Yontem", "Butce", "Tohum", "Degerlendirme", "En_Iyi_km"]


def eski_satirlari_oku(dosya):
    if not dosya.exists():
        return []
    with open(dosya, encoding="utf-8-sig") as f:
        okuyucu = csv.reader(f)
        next(okuyucu)
        return [r for r in okuyucu if r]


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--ornek", choices=["kucuk", "buyuk"], default="kucuk",
                   help="kucuk: 14 il (varsayılan), buyuk: 40 il")
    p.add_argument("--ayar", action="store_true", help="ayar tohumlarıyla çalıştır")
    p.add_argument("--kapasite", type=int,
                   help="araç kapasitesi (yalnız kapasite duyarlılığı; sonuçlar ayrı klasöre yazılır)")
    p.add_argument("--butceler", type=int, nargs="+", default=ortak.BUTCELER)
    p.add_argument("--yontemler", nargs="+", choices=list(YONTEMLER), default=list(YONTEMLER))
    p.add_argument("--is", dest="is_sayisi", type=int, default=os.cpu_count() or 1,
                   help="aynı anda çalışacak koşu sayısı (varsayılan: işlemci sayısı)")
    a = p.parse_args()

    tohumlar = ortak.AYAR_TOHUMLARI if a.ayar else ortak.TEST_TOHUMLARI
    dosya = ortak.SONUC_KLASORU / ("ham_sonuclar_ayar.csv" if a.ayar else "ham_sonuclar.csv")
    ortak.SONUC_KLASORU.mkdir(parents=True, exist_ok=True)

    print(f"Örnek: {ortak.ORNEK} | {len(ortak.TALEPLER)} il, {ortak.ARAC_SAYISI} araç, "
          f"kapasite {ortak.ARAC_KAPASITESI}")
    print(f"Yöntemler: {', '.join(YONTEMLER[k][0] for k in a.yontemler)}")
    print(f"Bütçeler: {a.butceler} | tohumlar: {tohumlar[0]}-{tohumlar[-1]} ({len(tohumlar)} koşu) "
          f"| aynı anda {a.is_sayisi} koşu", flush=True)

    gorevler = [(k, b, t) for k in a.yontemler for b in a.butceler for t in tohumlar]
    t0 = time.perf_counter()
    yeni, yeni_gelisim = [], []
    if a.is_sayisi > 1:
        with Pool(a.is_sayisi) as havuz:
            for n, (satir, gelisim) in enumerate(havuz.imap(tek_kosu, gorevler), start=1):
                yeni.append(satir)
                yeni_gelisim.extend(gelisim)
                if n % len(tohumlar) == 0:
                    print(f"{n}/{len(gorevler)} koşu tamamlandı ({satir[0]}, bütçe {satir[1]}) "
                          f"- {time.perf_counter() - t0:.0f} sn", flush=True)
    else:
        for n, g in enumerate(gorevler, start=1):
            satir, gelisim = tek_kosu(g)
            yeni.append(satir)
            yeni_gelisim.extend(gelisim)
            if n % len(tohumlar) == 0:
                print(f"{n}/{len(gorevler)} koşu tamamlandı ({yeni[-1][0]}, bütçe {yeni[-1][1]}) "
                      f"- {time.perf_counter() - t0:.0f} sn", flush=True)

    # Eski dosyadaki, bu çalıştırmada yenilenmeyen satırları koru
    yenilenen = {(YONTEMLER[k][0], str(b)) for k in a.yontemler for b in a.butceler}
    gecerli_adlar = {ad for ad, _ in YONTEMLER.values()}
    eski = eski_satirlari_oku(dosya)
    korunan = [r for r in eski if (r[0], r[1]) not in yenilenen and r[0] in gecerli_adlar]
    if korunan:
        print(f"Dosyadaki diğer {len(korunan)} satır korundu.")

    sira = {ad: i for i, (ad, _) in enumerate(YONTEMLER.values())}
    tum = korunan + [[str(x) for x in r] for r in yeni]
    tum.sort(key=lambda r: (sira.get(r[0], 99), int(r[1]), int(r[2])))

    with open(dosya, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(ALANLAR)
        w.writerows(tum)
    print(f"Yazıldı: {dosya} ({len(tum)} satır)")

    if not a.ayar and ortak.ORNEK == "buyuk":   # yalnız grafik çizilen örnek için
        ydosya = ortak.SONUC_KLASORU / "yakinsama.csv"
        ykorunan = [r for r in eski_satirlari_oku(ydosya)
                    if (r[0], r[1]) not in yenilenen and r[0] in gecerli_adlar]
        ytum = ykorunan + [[str(x) for x in r] for r in yeni_gelisim]
        ytum.sort(key=lambda r: (sira.get(r[0], 99), int(r[1]), int(r[2]), int(r[3])))
        with open(ydosya, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(YAKINSAMA_ALANLARI)
            w.writerows(ytum)
        print(f"Yazıldı: {ydosya}")


if __name__ == "__main__":
    main()
