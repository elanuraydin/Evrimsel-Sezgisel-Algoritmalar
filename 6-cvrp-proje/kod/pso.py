"""Parçacık sürü optimizasyonu (PSO) ve PSO + yerel arama.

Problem kesikli olduğu için rastgele anahtar (random key) temsili kullanılır.
Her parçacık 2 x il sayısı uzunluğunda gerçel bir vektördür:
  - İlk yarı: sıra anahtarları, [0, 1]. Küçükten büyüğe sıralanınca illerin
    ziyaret sırası çıkar.
  - İkinci yarı: araç anahtarları, [0, ARAC_SAYISI). Tam sayı kısmı ilin
    tercih ettiği araçtır (ör. 2,7 -> 3. araç, indeks 2).
Çözme (decode): sıra + araç tercihleri -> genetik_algoritma.atama_onar
(kapasite onarımı) -> genetik_algoritma.rotalari_olustur. Yani PSO, GA ile
aynı çözüm temsilini ve aynı onarımı kullanır. Onarım parçacığın konumunu
değiştirmez; yalnızca o konumdan hangi planın okunacağını belirler.

Hareket (ders slaytındaki formül):
  v = w*v + c1*r1*(pbest - x) + c2*r2*(gbest - x),   x = x + v
  r1, r2 her boyut için ayrı ayrı [0, 1) aralığından çekilir.
Hız sınırı: her boyutta aralığın VMAX_ORANI katı (sıra 0,2; araç 0,8).
Sınır dışı: konum sınıra çekilir ve o boyuttaki hız sıfırlanır.
Bütçe: her yeni konumun planı ortak.Butce ile 1 değerlendirme sayılır.

PSO + yerel arama (ablasyon için, slayt 21: "bulunan turu 2-opt ya da
takasla cilalamak"): yerel arama hamleleri memetik_ga.yerel_arama'dan alınır
(taşıma ve 2-opt; olasılık ve deneme sayısı da memetik GA ile aynı).
Hangi turun cilalanacağı YA_KURALI ile seçilir:
  - "her_tur" (varsayılan): her yeni tur YEREL_ARAMA_OLASILIGI ile cilalanır;
    iyileşen tur anahtarlara çevrilip parçacığın konumuna yazılır.
  - "gbest" (ilk deneme): yalnızca sürünün en iyisi iyileştiğinde o tur
    cilalanır. Cilalanan tur sürünün bulabileceğinden çok iyi olduğu için
    sürü onu bir daha geçemiyor ve yerel arama birkaç kez çalışıp duruyor.
Yerel aramadaki her plan da bütçeden düşer.
"""

import random

import ortak
import genetik_algoritma as ga
import memetik_ga as mga

ARAC_SAYISI = ortak.ARAC_SAYISI
N = ga.SEHIR_SAYISI          # il sayısı
BOYUT = 2 * N                # parçacık uzunluğu

# Parametreler. Sürü karakteri parametre ayarıyla seçildi: "inatçı"
# (c1 büyük, c2 küçük; önceki: dengeli, c1 = c2 = 1.494)
SURU = 30
W = 0.729
C1 = 2.5   # parametre ayarıyla seçildi (önceki: 1.494)
C2 = 0.5   # parametre ayarıyla seçildi (önceki: 1.494)
AZALAN_W = False             # True ise w, bütçe boyunca W_BAS'tan W_SON'a iner
W_BAS = 0.9
W_SON = 0.4
VMAX_ORANI = 0.2

# PSO + yerel arama kendi sürü karakteriyle ayrıca ayarlanır (aynı 4 karakter).
# Saf PSO için seçilen karakter yerel aramalı sürümde daha kötü sonuç verdiği için
# her sürüm kendi en iyi ayarıyla karşılaştırılır.
# Seçilen: "taklitçi" (önceki: dengeli, c1 = c2 = 1.494; farkı küçük: 8297.9 / 8304.1 km)
YA_W = 0.729
YA_C1 = 0.5   # parametre ayarıyla seçildi (önceki: 1.494)
YA_C2 = 2.5   # parametre ayarıyla seçildi (önceki: 1.494)
YA_AZALAN_W = False
YA_KURALI = "her_tur"         # "her_tur" ya da "gbest" (yalnızca PSO + yerel arama)

ALT = [0.0] * BOYUT
UST = [1.0] * N + [ARAC_SAYISI - 1e-9] * N
VMAX = [VMAX_ORANI * (UST[d] - ALT[d]) for d in range(BOYUT)]


# --------------------------------------------------
# 1. ANAHTAR <-> PLAN
# --------------------------------------------------

def coz(x):
    """Anahtar vektöründen geçerli plan (rotalar)."""
    sira = sorted(range(N), key=lambda i: x[i])
    tercihler = [min(int(x[N + i]), ARAC_SAYISI - 1) for i in range(N)]
    atamalar = ga.atama_onar(tercihler, None)
    if atamalar is None:
        raise RuntimeError("Geçerli araç ataması oluşturulamadı.")
    return ga.rotalari_olustur((sira, atamalar))


def anahtara_cevir(rotalar):
    """Plandan anahtar vektörü (yerel aramadan sonra gbest'i güncellemek için).
    Sıra anahtarları rotaların arka arkaya dizilişine göre eşit aralıklı,
    araç anahtarı araç numarasının ortası (ör. araç 2 -> 2,5)."""
    x = [0.0] * BOYUT
    sira, atamalar = mga.bireye_cevir(rotalar)
    for k, i in enumerate(sira):
        x[i] = (k + 0.5) / N
    for i in range(N):
        x[N + i] = atamalar[i] + 0.5
    return x


# --------------------------------------------------
# 2. PSO DÖNGÜSÜ
# --------------------------------------------------

def _calistir(rng, butce, yerel_aramali):

    if butce.kalan() < SURU:
        raise ValueError("Bütçe başlangıç sürüsü için bile yetmiyor.")
    if YA_KURALI not in ("her_tur", "gbest"):
        raise ValueError(f"Bilinmeyen YA_KURALI: {YA_KURALI}")

    her_tur = yerel_aramali and YA_KURALI == "her_tur"
    gbest_kurali = yerel_aramali and YA_KURALI == "gbest"
    sayac = {"yerel_arama": 0}

    def cilala(x, deger):
        """Turu yerel aramayla cilalar; iyileşirse yeni anahtarları döndürür."""
        rotalar = coz(x)
        yeni_rota, yeni_deger = mga.yerel_arama(rotalar, deger, rng, butce)
        sayac["yerel_arama"] += 1
        if yeni_deger < deger:
            return anahtara_cevir(yeni_rota), yeni_deger
        return x, deger

    # Başlangıç: rastgele konum, [-Vmax, Vmax] aralığında rastgele hız
    X = [[rng.uniform(ALT[d], UST[d]) for d in range(BOYUT)] for _ in range(SURU)]
    V = [[rng.uniform(-VMAX[d], VMAX[d]) for d in range(BOYUT)] for _ in range(SURU)]
    f = [butce.degerlendir(coz(x)) for x in X]

    pbest = [x[:] for x in X]
    pbest_f = f[:]
    g = min(range(SURU), key=lambda i: f[i])
    gbest, gbest_f = X[g][:], f[g]

    if gbest_kurali and not butce.bitti():
        gbest, gbest_f = cilala(gbest, gbest_f)
        pbest[g], pbest_f[g] = gbest[:], gbest_f

    if yerel_aramali:
        w_sabit, c1, c2, azalan = YA_W, YA_C1, YA_C2, YA_AZALAN_W
    else:
        w_sabit, c1, c2, azalan = W, C1, C2, AZALAN_W

    iterasyon = 0
    while not butce.bitti():

        if azalan:
            w = W_BAS - (W_BAS - W_SON) * butce.kullanilan / butce.limit
        else:
            w = w_sabit

        for i in range(SURU):
            if butce.bitti():
                break

            x, v, p = X[i], V[i], pbest[i]
            for d in range(BOYUT):
                vd = (w * v[d]
                      + c1 * rng.random() * (p[d] - x[d])
                      + c2 * rng.random() * (gbest[d] - x[d]))
                if vd > VMAX[d]:
                    vd = VMAX[d]
                elif vd < -VMAX[d]:
                    vd = -VMAX[d]
                xd = x[d] + vd
                if xd < ALT[d]:
                    xd, vd = ALT[d], 0.0
                elif xd > UST[d]:
                    xd, vd = UST[d], 0.0
                x[d], v[d] = xd, vd

            deger = butce.degerlendir(coz(x))

            # Yerel arama, kural 1: her yeni tur olasılıkla cilalanır
            if her_tur and rng.random() < mga.YEREL_ARAMA_OLASILIGI and not butce.bitti():
                x, deger = cilala(x, deger)
                X[i] = x

            if deger < pbest_f[i]:
                pbest[i], pbest_f[i] = x[:], deger
                if deger < gbest_f:
                    # Yerel arama, kural 2: yalnızca yeni gbest cilalanır
                    if gbest_kurali and not butce.bitti():
                        x2, deger2 = cilala(x, deger)
                        pbest[i], pbest_f[i] = x2[:], deger2
                        x, deger = x2, deger2
                    gbest, gbest_f = x[:], deger

        iterasyon += 1

    gbest_rota = coz(gbest)
    if not ortak.rotalar_gecerli_mi(gbest_rota) or abs(ortak.toplam_mesafe(gbest_rota) - gbest_f) > 1e-6:
        raise RuntimeError("Geçersiz plan bulundu.")

    bilgi = {"iterasyon": iterasyon}
    if yerel_aramali:
        bilgi["yerel_arama"] = sayac["yerel_arama"]
    return gbest_rota, float(gbest_f), bilgi


def calistir(rng, butce):
    """Saf PSO."""
    return _calistir(rng, butce, yerel_aramali=False)


def calistir_ya(rng, butce):
    """PSO + yerel arama (gbest cilalama)."""
    return _calistir(rng, butce, yerel_aramali=True)


if __name__ == "__main__":
    # Hızlı deneme: her sürüm 1 koşu, 10.000 değerlendirme
    # (büyük örnek için: CVRP_ORNEK=buyuk)
    for ad, fonk in [("PSO", calistir), ("PSO + yerel arama", calistir_ya)]:
        b = ortak.Butce(10000)
        rotalar, mesafe, bilgi = fonk(random.Random(1000), b)
        print(f"{ad}: {mesafe:.1f} km, {b.kullanilan} değerlendirme, {bilgi}")
        for r in rotalar:
            print("   " + " -> ".join([ortak.KAYNAK] + r + [ortak.KAYNAK]))
