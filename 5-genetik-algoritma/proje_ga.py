from pathlib import Path
import random
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# --------------------------------------------------
# 1. AYARLAR
# --------------------------------------------------

KLASOR = Path.cwd()
CSV_DOSYASI = KLASOR / "mesafeler.csv"

KAYNAK = "Antalya"
IZMIR = "İzmir"
YASAK_KENAR = ("Adana", "Eskişehir")

TEKRAR = 200
TOHUM = 42

POPULASYON = 100
NESIL = 100
ELIT_SAYISI = 2
TURNUVA_BOYUTU = 3
CAPRAZLAMA_OLASILIGI = 0.9
MUTASYON_OLASILIGI = 0.2

# Yaklaşık rota mesafesi hesaplama sayısı:
# POPULASYON + NESIL * (POPULASYON - ELIT_SAYISI)
# 100 + 100 * 98 = 9.900
# Bu değer, 100 nesil ve 100 bireylik popülasyon içindir.


# --------------------------------------------------
# 2. MESAFE DOSYASINI OKUMA
# --------------------------------------------------

def mesafeleri_yukle(dosya):
    if not dosya.exists():
        raise FileNotFoundError(
            f"Mesafe dosyası bulunamadı: {dosya}"
        )

    df = pd.read_csv(dosya, encoding="utf-8-sig")
    df.columns = [str(s).strip() for s in df.columns]
    df = df.set_index(df.columns[0])
    df.index = df.index.astype(str).str.strip()
    df.columns = df.columns.astype(str).str.strip()

    if set(df.index) != set(df.columns):
        raise ValueError(
            "Mesafe tablosu kare (şehir x şehir) olmalıdır."
        )

    df = df.loc[df.index, df.index].apply(
        pd.to_numeric, errors="coerce"
    )

    if df.isna().any().any():
        raise ValueError(
            "Mesafe tablosunda boş veya sayısal olmayan değer var."
        )

    sehirler = list(df.index)

    for sehir in (KAYNAK, IZMIR, *YASAK_KENAR):
        if sehir not in sehirler:
            raise ValueError(
                f"CSV dosyasında {sehir} bulunamadı."
            )

    return sehirler, df.to_numpy(dtype=float).tolist()


SEHIRLER, MESAFE = mesafeleri_yukle(CSV_DOSYASI)
INDIS = {s: i for i, s in enumerate(SEHIRLER)}

A = INDIS[KAYNAK]
IZMIR_I = INDIS[IZMIR]
ADANA_I = INDIS[YASAK_KENAR[0]]
ESKISEHIR_I = INDIS[YASAK_KENAR[1]]

DIGER_SEHIRLER = [
    i for i in range(len(SEHIRLER)) if i != A
]


# --------------------------------------------------
# 3. KISITLAR VE MESAFE HESABI
# --------------------------------------------------
# Kromozom: Antalya hariç şehirlerin ziyaret sırası.
# Tam rota: Antalya + kromozom + Antalya


def kenar_yasak_mi(a, b):
    return (
        (a == ADANA_I and b == ESKISEHIR_I)
        or
        (a == ESKISEHIR_I and b == ADANA_I)
    )


def ilk_yasak_konum(kromozom):
    for i in range(len(kromozom) - 1):
        if kenar_yasak_mi(
            kromozom[i], kromozom[i + 1]
        ):
            return i

    return None


def kromozom_gecerli_mi(kromozom):
    # İzmir, Antalya'dan sonraki ilk iki duraktan biri olmalı.
    if kromozom.index(IZMIR_I) > 1:
        return False

    # Adana ile Eskişehir arasında doğrudan geçiş yasak.
    return ilk_yasak_konum(kromozom) is None


def rota_mesafesi(kromozom):
    toplam = MESAFE[A][kromozom[0]]

    for i in range(len(kromozom) - 1):
        toplam += MESAFE[
            kromozom[i]
        ][
            kromozom[i + 1]
        ]

    return toplam + MESAFE[kromozom[-1]][A]


def kromozomu_onar(kromozom):
    """Çaprazlama veya mutasyon sonrası kısıtları düzeltir."""

    k = kromozom[:]

    # İzmir ilk iki durak içinde değilse oraya taşı.
    konum = k.index(IZMIR_I)

    if konum > 1:
        k.pop(konum)
        k.insert(random.randint(0, 1), IZMIR_I)

    # Adana ve Eskişehir yan yana ise bir şehrin yerini değiştir.
    for _ in range(100):
        i = ilk_yasak_konum(k)

        if i is None:
            return k

        adaylar = [
            j for j in range(len(k))
            if j not in (i, i + 1)
            and k[j] != IZMIR_I
        ]

        j = random.choice(adaylar)
        k[i + 1], k[j] = k[j], k[i + 1]

    return rastgele_gecerli_kromozom()


def rastgele_gecerli_kromozom():
    sehirler = [
        s for s in DIGER_SEHIRLER
        if s != IZMIR_I
    ]

    random.shuffle(sehirler)
    sehirler.insert(random.randint(0, 1), IZMIR_I)

    return kromozomu_onar(sehirler)


# --------------------------------------------------
# 4. GENETİK OPERATÖRLER
# --------------------------------------------------

def turnuva_secimi(populasyon, uygunluk):
    adaylar = random.sample(
        range(len(populasyon)),
        TURNUVA_BOYUTU
    )

    en_iyi = min(
        adaylar,
        key=lambda i: uygunluk[i]
    )

    return populasyon[en_iyi]


def sirali_caprazlama(ebeveyn1, ebeveyn2):
    """Order Crossover (OX) yöntemi."""

    n = len(ebeveyn1)
    i, j = sorted(random.sample(range(n), 2))

    cocuk = [None] * n
    cocuk[i:j + 1] = ebeveyn1[i:j + 1]

    parca = set(ebeveyn1[i:j + 1])

    sira = [
        ebeveyn2[(j + 1 + m) % n]
        for m in range(n)
    ]

    sira = [g for g in sira if g not in parca]

    for m, gen in enumerate(sira):
        cocuk[(j + 1 + m) % n] = gen

    return cocuk


def mutasyon(kromozom):
    k = kromozom[:]
    i, j = sorted(random.sample(range(len(k)), 2))

    if random.random() < 0.5:
        # İki şehrin yerini değiştir.
        k[i], k[j] = k[j], k[i]
    else:
        # Aradaki şehirlerin sırasını ters çevir.
        k[i:j + 1] = reversed(k[i:j + 1])

    return k


# --------------------------------------------------
# 5. GENETİK ALGORİTMA
# --------------------------------------------------

def genetik_algoritma():
    populasyon = [
        rastgele_gecerli_kromozom()
        for _ in range(POPULASYON)
    ]

    uygunluk = [
        rota_mesafesi(k)
        for k in populasyon
    ]

    en_iyi_i = min(
        range(POPULASYON),
        key=lambda i: uygunluk[i]
    )

    en_iyi_kromozom = populasyon[en_iyi_i][:]
    en_iyi_mesafe = uygunluk[en_iyi_i]
    baslangic_en_iyi = en_iyi_mesafe

    yakin_sama = [en_iyi_mesafe]
    ortalamalar = [float(np.mean(uygunluk))]

    for _ in range(NESIL):
        sirali = sorted(
            range(POPULASYON),
            key=lambda i: uygunluk[i]
        )

        yeni_pop = [
            populasyon[i][:]
            for i in sirali[:ELIT_SAYISI]
        ]

        yeni_uyg = [
            uygunluk[i]
            for i in sirali[:ELIT_SAYISI]
        ]

        while len(yeni_pop) < POPULASYON:
            e1 = turnuva_secimi(populasyon, uygunluk)
            e2 = turnuva_secimi(populasyon, uygunluk)

            if random.random() < CAPRAZLAMA_OLASILIGI:
                cocuk = sirali_caprazlama(e1, e2)
            else:
                cocuk = e1[:]

            if random.random() < MUTASYON_OLASILIGI:
                cocuk = mutasyon(cocuk)

            cocuk = kromozomu_onar(cocuk)

            yeni_pop.append(cocuk)
            yeni_uyg.append(rota_mesafesi(cocuk))

        populasyon, uygunluk = yeni_pop, yeni_uyg

        nesil_en_iyi = min(
            range(POPULASYON),
            key=lambda i: uygunluk[i]
        )

        if uygunluk[nesil_en_iyi] < en_iyi_mesafe:
            en_iyi_mesafe = uygunluk[nesil_en_iyi]
            en_iyi_kromozom = populasyon[nesil_en_iyi][:]

        yakin_sama.append(en_iyi_mesafe)
        ortalamalar.append(float(np.mean(uygunluk)))

    rota = (
        [KAYNAK]
        + [SEHIRLER[i] for i in en_iyi_kromozom]
        + [KAYNAK]
    )

    return (
        rota,
        en_iyi_mesafe,
        yakin_sama,
        ortalamalar,
        baslangic_en_iyi
    )


# --------------------------------------------------
# 6. GRAFİKLER
# --------------------------------------------------

def grafikleri_olustur(
    en_iyi_yakin_sama,
    tum_yakin_samalar,
    en_iyi_ortalamalar,
    deneme_sonuclari,
    en_iyi_rota,
    baslangic_mesafesi
):
    # Grafik 1: En iyi denemenin yakınsaması
    plt.figure(figsize=(11, 6))

    nesiller = np.arange(len(en_iyi_yakin_sama))

    plt.plot(
        nesiller,
        en_iyi_yakin_sama,
        color="blue",
        linewidth=2,
        label="En iyi mesafe"
    )

    plt.axhline(
        baslangic_mesafesi,
        color="gray",
        linestyle="--",
        linewidth=1.5,
        label=(
            f"İlk popülasyonun en iyisi: "
            f"{baslangic_mesafesi:.1f} km"
        )
    )

    plt.scatter(
        [len(nesiller) - 1],
        [en_iyi_yakin_sama[-1]],
        color="red",
        zorder=3,
        label=f"En iyi sonuç: {en_iyi_yakin_sama[-1]:.1f} km"
    )

    plt.title("Genetik Algoritma: En İyi Çözümün Yakınsaması")
    plt.xlabel("Nesil")
    plt.ylabel("Tur mesafesi (km)")
    plt.grid(True, alpha=0.25)
    plt.legend()
    plt.tight_layout()
    plt.savefig("ga_01_yakinsama.png", dpi=300)
    plt.close()

    # Grafik 2: Ortalama yakınsama ve değişkenlik
    plt.figure(figsize=(11, 6))

    tum = np.array(tum_yakin_samalar)
    ortalama = np.mean(tum, axis=0)
    alt = np.percentile(tum, 25, axis=0)
    ust = np.percentile(tum, 75, axis=0)

    nesiller = np.arange(len(ortalama))

    plt.fill_between(
        nesiller,
        alt,
        ust,
        color="green",
        alpha=0.18,
        label="25.–75. yüzdelik aralığı"
    )

    plt.plot(
        nesiller,
        ortalama,
        color="green",
        linewidth=2,
        label="Ortalama en iyi mesafe"
    )

    plt.title(f"{TEKRAR} Denemede Ortalama Yakınsama")
    plt.xlabel("Nesil")
    plt.ylabel("Mesafe (km)")
    plt.grid(True, alpha=0.25)
    plt.legend()
    plt.tight_layout()
    plt.savefig("ga_02_ortalama_yakinsama.png", dpi=300)
    plt.close()

    # Grafik 3: Popülasyon ortalaması ve en iyi mesafe
    plt.figure(figsize=(11, 6))

    nesiller = np.arange(len(en_iyi_ortalamalar))

    plt.plot(
        nesiller,
        en_iyi_ortalamalar,
        color="orange",
        linewidth=2,
        label="Popülasyonun ortalama mesafesi"
    )

    plt.plot(
        nesiller,
        en_iyi_yakin_sama,
        color="blue",
        linewidth=2,
        label="En iyi mesafe"
    )

    plt.title(
        "Popülasyon Ortalaması ve En İyi Mesafe (En İyi Deneme)"
    )
    plt.xlabel("Nesil")
    plt.ylabel("Mesafe (km)")
    plt.grid(True, alpha=0.25)
    plt.legend()
    plt.tight_layout()
    plt.savefig("ga_03_populasyon_ortalamasi.png", dpi=300)
    plt.close()

    # Grafik 4: Deneme sonuçları
    plt.figure(figsize=(10, 6))

    plt.plot(
        range(1, len(deneme_sonuclari) + 1),
        deneme_sonuclari,
        color="purple",
        marker=".",
        markersize=4,
        linewidth=1
    )

    plt.axhline(
        np.mean(deneme_sonuclari),
        color="black",
        linestyle="--",
        label=f"Ortalama: {np.mean(deneme_sonuclari):.1f} km"
    )

    plt.title(f"{TEKRAR} Denemenin Sonuçları")
    plt.xlabel("Deneme")
    plt.ylabel("En iyi mesafe (km)")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig("ga_04_tekrar_sonuclari.png", dpi=300)
    plt.close()

    # Grafik 5: En iyi rota
    koordinatlar = {
        "Antalya": (30.7, 36.9),
        "Burdur": (30.3, 37.7),
        "Isparta": (30.6, 37.8),
        "Denizli": (29.1, 37.8),
        "Muğla": (28.4, 37.2),
        "Aydın": (27.8, 37.8),
        "İzmir": (27.1, 38.4),
        "Manisa": (27.4, 38.6),
        "Afyonkarahisar": (30.5, 38.8),
        "Konya": (32.5, 37.9),
        "Mersin": (34.6, 36.8),
        "Adana": (35.3, 37.0),
        "Nevşehir": (34.7, 38.6),
        "Ankara": (32.9, 39.9),
        "Eskişehir": (30.5, 39.8)
    }

    plt.figure(figsize=(12, 8))

    x = [koordinatlar[s][0] for s in en_iyi_rota]
    y = [koordinatlar[s][1] for s in en_iyi_rota]

    plt.plot(x, y, marker="o", linewidth=1.8)

    for sehir in en_iyi_rota[:-1]:
        sx, sy = koordinatlar[sehir]

        plt.annotate(
            sehir,
            (sx, sy),
            xytext=(5, 5),
            textcoords="offset points",
            fontsize=8
        )

    for i in range(len(en_iyi_rota) - 1):
        x1, y1 = koordinatlar[en_iyi_rota[i]]
        x2, y2 = koordinatlar[en_iyi_rota[i + 1]]

        plt.annotate(
            "",
            xy=(x2, y2),
            xytext=(x1, y1),
            arrowprops=dict(
                arrowstyle="->",
                linewidth=1.2
            )
        )

    plt.title("Genetik Algoritma ile Bulunan En İyi Rota")
    plt.xlabel("Boylam (yaklaşık)")
    plt.ylabel("Enlem (yaklaşık)")
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig("ga_05_en_iyi_rota.png", dpi=300)
    plt.close()


# --------------------------------------------------
# 7. PROGRAMI ÇALIŞTIRMA
# --------------------------------------------------

def main():
    random.seed(TOHUM)
    np.random.seed(TOHUM)

    print("PROGRAM BASLADI")

    if len(SEHIRLER) != 15:
        print(f"Uyarı: Dosyada {len(SEHIRLER)} şehir bulundu.")

    tum_yakin_samalar = []
    deneme_sonuclari = []

    en_iyi_rota = None
    en_iyi_mesafe = float("inf")
    en_iyi_yakin_sama = []
    en_iyi_ortalamalar = []
    en_iyi_baslangic = None

    for deneme in range(TEKRAR):
        print(f"{deneme + 1}/{TEKRAR} deneme")

        (
            rota,
            sonuc,
            yakin_sama,
            ortalamalar,
            baslangic
        ) = genetik_algoritma()

        deneme_sonuclari.append(sonuc)
        tum_yakin_samalar.append(yakin_sama)

        if sonuc < en_iyi_mesafe:
            en_iyi_mesafe = sonuc
            en_iyi_rota = rota
            en_iyi_yakin_sama = yakin_sama
            en_iyi_ortalamalar = ortalamalar
            en_iyi_baslangic = baslangic

    ortalama_mesafe = float(np.mean(deneme_sonuclari))
    en_kotu_mesafe = float(np.max(deneme_sonuclari))
    standart_sapma = float(np.std(deneme_sonuclari))

    print("\nGENETIK ALGORITMA TAMAMLANDI")
    print(f"Tekrar sayisi: {TEKRAR}")
    print(f"En iyi mesafe: {en_iyi_mesafe:.1f} km")
    print(f"Ortalama mesafe: {ortalama_mesafe:.1f} km")
    print(f"En kotu mesafe: {en_kotu_mesafe:.1f} km")
    print(f"Standart sapma: {standart_sapma:.1f} km")

    print("En iyi rota:")
    print(" -> ".join(en_iyi_rota))

    pd.DataFrame({
        "Deneme": range(1, TEKRAR + 1),
        "En_Iyi_Mesafe_km": deneme_sonuclari
    }).to_csv(
        "ga_tekrar_sonuclari.csv",
        index=False,
        encoding="utf-8-sig"
    )

    with open(
        "ga_en_iyi_rota.txt",
        "w",
        encoding="utf-8"
    ) as dosya:
        dosya.write(
            f"En iyi mesafe: {en_iyi_mesafe:.1f} km\n"
        )
        dosya.write("En iyi rota:\n")
        dosya.write(" -> ".join(en_iyi_rota) + "\n")
        dosya.write(
            f"Ortalama mesafe: {ortalama_mesafe:.1f} km\n"
        )
        dosya.write(
            f"En kötü mesafe: {en_kotu_mesafe:.1f} km\n"
        )
        dosya.write(
            f"Standart sapma: {standart_sapma:.1f} km\n"
        )

    grafikleri_olustur(
        en_iyi_yakin_sama,
        tum_yakin_samalar,
        en_iyi_ortalamalar,
        deneme_sonuclari,
        en_iyi_rota,
        en_iyi_baslangic
    )

    print("Grafikler ve sonuç dosyaları oluşturuldu.")
    print(f"Sonuc klasoru: {KLASOR}")


if __name__ == "__main__":
    main()