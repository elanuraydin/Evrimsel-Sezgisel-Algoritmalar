"""Zorluk testi: problem, yöntemleri ayırt edecek kadar zor mu?

ÖN KAYIT (kriterler sonuçlar görülmeden önce, 15.11.2026'da yazıldı):
  "En iyi bilinen" çözüm (EIB): tavlama ve tabu aramanın 200.000 değerlendirmelik
  uzun koşularından (ayar tohumları 0-4) bulunan en iyi değer.
  K1. Tek başlangıçlı tepe tırmanma (yeniden başlatmasız, bütçe sınırı yok),
      10 ayar tohumunun en az yarısında EIB'den %3'ten fazla uzakta takılmalı.
  K2. En yakın komşu sezgiseli EIB'den en az %10 uzakta olmalı
      (ya da araç sayısı sınırıyla uygun çözüm üretememeli).
  K3. 10.000 değerlendirmede (ayar tohumları 0-9) en iyi ve en kötü yöntemin
      ortalamaları arasında en az %5 fark olmalı.
  Üçü de sağlanırsa problem "yeterince zor" sayılır. Sağlanmazsa önce kapasite
  sıkılaştırılır (180 -> 160), sonra AETR sürüş kuralı düşünülür.
Rapordaki test tohumları (1000-1029) bu testte KULLANILMAZ.

Kullanım: py zorluk_testi.py --ornek buyuk   (küçük örnek için --ornek kucuk)
"""

import random
import time

import ornek_secimi  # noqa: F401  (--ornek kucuk/buyuk; ortak'tan önce)
import ortak
import tepe_tirmanma
import tabu_arama
import tavlama_benzetimi
import genetik_algoritma

UZUN_BUTCE = 200_000
UZUN_TOHUMLAR = [0, 1, 2, 3, 4]
KISA_BUTCE = 10_000


def en_yakin_komsu():
    """Her araç depodan çıkar, kapasiteye sığan en yakın ziyaret edilmemiş ile gider.
    Sığan il kalmayınca depoya döner, sonraki araç başlar."""
    kalan = set(ortak.TALEPLER)
    rotalar = []
    while kalan:
        rota, yuk, konum = [], 0, ortak.KAYNAK
        while True:
            adaylar = [s for s in kalan if yuk + ortak.TALEPLER[s] <= ortak.ARAC_KAPASITESI]
            if not adaylar:
                break
            s = min(adaylar, key=lambda s: ortak.MESAFE[ortak.SEHIR_NO[konum], ortak.SEHIR_NO[s]])
            rota.append(s); yuk += ortak.TALEPLER[s]; kalan.remove(s); konum = s
        rotalar.append(rota)
    return rotalar


def yuzde(x, ref):
    return (x - ref) / ref * 100


def main():
    print(f"Örnek: {ortak.ORNEK} | {len(ortak.TALEPLER)} il, {ortak.ARAC_SAYISI} araç, "
          f"kapasite {ortak.ARAC_KAPASITESI}, doluluk %{ortak.DOLULUK * 100:.1f}\n")

    # En iyi bilinen çözüm
    t0 = time.perf_counter()
    uzun = []
    for ad, f in (("Tavlama", tavlama_benzetimi.calistir), ("Tabu", tabu_arama.calistir)):
        for t in UZUN_TOHUMLAR:
            _, m, _ = f(random.Random(t), ortak.Butce(UZUN_BUTCE))
            uzun.append((m, ad, t))
    eib, eib_ad, eib_t = min(uzun)
    print(f"En iyi bilinen (EIB): {eib:.0f} km  ({eib_ad}, tohum {eib_t}, {UZUN_BUTCE:,} değ.; "
          f"{time.perf_counter() - t0:.0f} sn)")
    ortak.SONUC_KLASORU.mkdir(parents=True, exist_ok=True)
    with open(ortak.SONUC_KLASORU / "en_iyi_bilinen.csv", "w", encoding="utf-8-sig") as f:
        f.write("En_Iyi_Bilinen_km,Yontem,Tohum,Butce\n")
        f.write(f"{eib},{eib_ad},{eib_t},{UZUN_BUTCE}\n")
    print("  Uzun koşular:", ", ".join(f"{a} t{t}: {m:.0f}" for m, a, t in sorted(uzun, key=lambda x: (x[1], x[2]))))

    # K1: tek başlangıçlı tepe tırmanma
    hc, hc_deg = [], []
    for t in ortak.AYAR_TOHUMLARI:
        b = ortak.Butce(float("inf"))
        _, m, _ = tepe_tirmanma.calistir(random.Random(t), b, yeniden_baslat=False)
        hc.append(m); hc_deg.append(b.kullanilan)
    takilan = sum(yuzde(m, eib) > 3 for m in hc)
    k1 = takilan >= len(hc) / 2
    print(f"\nK1 tek başlangıçlı tepe tırmanma: {takilan}/{len(hc)} koşu EIB'den %3+ uzakta "
          f"(ortalama uzaklık %{sum(yuzde(m, eib) for m in hc) / len(hc):.1f}; "
          f"bir iniş ortalama {sum(hc_deg) / len(hc_deg):,.0f} değerlendirme) -> {'SAĞLANDI' if k1 else 'sağlanmadı'}")

    # K2: en yakın komşu
    nn = en_yakin_komsu()
    if len(nn) > ortak.ARAC_SAYISI:
        k2 = True
        print(f"K2 en yakın komşu: {len(nn)} araç gerekti (sınır {ortak.ARAC_SAYISI}); "
              f"uygun çözüm üretemedi -> SAĞLANDI")
    else:
        nn = nn + [[] for _ in range(ortak.ARAC_SAYISI - len(nn))]
        m = ortak.toplam_mesafe(nn)
        k2 = yuzde(m, eib) >= 10
        print(f"K2 en yakın komşu: {m:.0f} km, EIB'den %{yuzde(m, eib):.1f} uzakta "
              f"-> {'SAĞLANDI' if k2 else 'sağlanmadı'}")

    # K3: yöntemler ayrışıyor mu?
    yontemler = {"Tepe Tırmanma": tepe_tirmanma.calistir, "Tabu Arama": tabu_arama.calistir,
                 "Tavlama Benzetimi": tavlama_benzetimi.calistir, "Genetik Algoritma": genetik_algoritma.calistir}
    ort = {}
    for ad, f in yontemler.items():
        s = [f(random.Random(t), ortak.Butce(KISA_BUTCE))[1] for t in ortak.AYAR_TOHUMLARI]
        ort[ad] = sum(s) / len(s)
    en_iyi, en_kotu = min(ort.values()), max(ort.values())
    k3 = yuzde(en_kotu, en_iyi) >= 5
    print(f"K3 {KISA_BUTCE:,} değerlendirmede ortalamalar (ayar tohumları):")
    for ad, v in sorted(ort.items(), key=lambda kv: kv[1]):
        print(f"     {ad:<18} {v:8.1f} km  (EIB'den %{yuzde(v, eib):.1f})")
    print(f"   en iyi ile en kötü arasında %{yuzde(en_kotu, en_iyi):.1f} fark -> {'SAĞLANDI' if k3 else 'sağlanmadı'}")

    print("\nSONUÇ:", "problem yeterince zor (K1, K2, K3 sağlandı)." if (k1 and k2 and k3)
          else "en az bir kriter sağlanmadı; ön kayda göre kapasite sıkılaştırılacak.")


if __name__ == "__main__":
    main()
