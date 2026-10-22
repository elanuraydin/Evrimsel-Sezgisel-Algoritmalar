
from pathlib import Path
import random
import math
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
YASAK_KENAR = frozenset(("Adana", "Eskişehir"))

TEKRAR = 200
TOHUM = 42

BASLANGIC_SICAKLIGI = 1000.0
SOGUMA_ORANI = 0.995
MINIMUM_SICAKLIK = 0.1
SICAKLIK_BASINA_ADIM = 20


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

    ilk_sutun = df.columns[0]

    if ilk_sutun.lower() in (
        "şehir", "sehir", "city", "from", "kaynak"
    ):
        df = df.set_index(ilk_sutun)

    df.index = df.index.astype(str).str.strip()
    df.columns = df.columns.astype(str).str.strip()

    if set(df.index) == set(df.columns):
        df = df.loc[df.index, df.index]
        df = df.apply(pd.to_numeric, errors="coerce")

        if df.isna().any().any():
            raise ValueError(
                "Mesafe tablosunda boş veya sayısal olmayan değer var."
            )

        sehirler = list(df.index)
        mesafe = df.to_numpy(dtype=float)

        if KAYNAK not in sehirler or IZMIR not in sehirler:
            raise ValueError(
                "CSV dosyasında Antalya ve İzmir bulunmalıdır."
            )

        return sehirler, mesafe

    # Alternatif CSV biçimi: kaynak, hedef, mesafe
    df = pd.read_csv(dosya, encoding="utf-8-sig")
    df.columns = [str(s).strip().lower() for s in df.columns]

    kaynak_sutunu = next(
        (c for c in df.columns
         if c in ("kaynak", "from", "başlangıç", "baslangic")),
        None
    )
    hedef_sutunu = next(
        (c for c in df.columns
         if c in ("hedef", "to", "varış", "varis")),
        None
    )
    mesafe_sutunu = next(
        (c for c in df.columns
         if c in ("mesafe", "distance", "km", "uzaklık", "uzaklik")),
        None
    )

    if not all((kaynak_sutunu, hedef_sutunu, mesafe_sutunu)):
        raise ValueError(
            "CSV biçimi tanınamadı. Mesafe matrisi veya "
            "kaynak-hedef-mesafe sütunları kullanılmalıdır."
        )

    sehirler = sorted(
        set(df[kaynak_sutunu].astype(str).str.strip())
        | set(df[hedef_sutunu].astype(str).str.strip())
    )

    if KAYNAK not in sehirler or IZMIR not in sehirler:
        raise ValueError(
            "CSV dosyasında Antalya ve İzmir bulunmalıdır."
        )

    indis = {s: i for i, s in enumerate(sehirler)}
    mesafe = np.full((len(sehirler), len(sehirler)), np.inf)
    np.fill_diagonal(mesafe, 0.0)

    for _, satir in df.iterrows():
        a = str(satir[kaynak_sutunu]).strip()
        b = str(satir[hedef_sutunu]).strip()
        d = float(satir[mesafe_sutunu])

        mesafe[indis[a], indis[b]] = d
        mesafe[indis[b], indis[a]] = d

    return sehirler, mesafe


# --------------------------------------------------
# 3. KISITLAR VE MESAFE HESABI
# --------------------------------------------------

def kenar_yasak_mi(a, b):
    return frozenset((a, b)) == YASAK_KENAR


def rota_gecerli_mi(rota):
    if rota[0] != KAYNAK or rota[-1] != KAYNAK:
        return False

    # İzmir Antalya'dan sonraki ilk iki şehirden biri olmalı.
    if rota.index(IZMIR) > 2:
        return False

    # Adana ile Eskişehir arasında doğrudan geçiş yasak.
    for i in range(len(rota) - 1):
        if kenar_yasak_mi(rota[i], rota[i + 1]):
            return False

    return True


def rota_mesafesi(rota, sehir_indisleri, mesafe):
    toplam = 0.0

    for i in range(len(rota) - 1):
        a = sehir_indisleri[rota[i]]
        b = sehir_indisleri[rota[i + 1]]

        if kenar_yasak_mi(rota[i], rota[i + 1]):
            return float("inf")

        d = mesafe[a, b]

        if not np.isfinite(d):
            return float("inf")

        toplam += d

    return toplam


def baslangic_rotasi_olustur(sehirler):
    diger_sehirler = [
        s for s in sehirler if s != KAYNAK
    ]

    diger_sehirler.remove(IZMIR)

    for _ in range(100000):
        random.shuffle(diger_sehirler)
        rota_ici = diger_sehirler.copy()

        konum = random.randint(0, 1)
        rota_ici.insert(konum, IZMIR)

        rota = [KAYNAK] + rota_ici + [KAYNAK]

        if rota_gecerli_mi(rota):
            return rota

    raise RuntimeError(
        "Kısıtları sağlayan başlangıç rotası oluşturulamadı."
    )


# --------------------------------------------------
# 4. KOMŞU ROTA OLUŞTURMA
# --------------------------------------------------

def komsu_rota_olustur(rota):
    yeni_rota = rota.copy()

    uygun_indisler = [
        i for i in range(1, len(yeni_rota) - 1)
        if yeni_rota[i] != IZMIR
    ]

    for _ in range(100):
        i, j = random.sample(uygun_indisler, 2)

        yeni_rota[i], yeni_rota[j] = (
            yeni_rota[j], yeni_rota[i]
        )

        if rota_gecerli_mi(yeni_rota):
            return yeni_rota

        yeni_rota[i], yeni_rota[j] = (
            yeni_rota[j], yeni_rota[i]
        )

    return rota.copy()


# --------------------------------------------------
# 5. TAVLAMA BENZETİMİ
# --------------------------------------------------

def tavlama_benzetimi(sehirler, sehir_indisleri, mesafe):
    mevcut_rota = baslangic_rotasi_olustur(sehirler)
    mevcut_mesafe = rota_mesafesi(
        mevcut_rota, sehir_indisleri, mesafe
    )

    baslangic_mesafesi = mevcut_mesafe
    en_iyi_rota = mevcut_rota.copy()
    en_iyi_mesafe = mevcut_mesafe

    sicaklik = BASLANGIC_SICAKLIGI
    yakin_sama = []
    sicakliklar = []

    while sicaklik > MINIMUM_SICAKLIK:
        for _ in range(SICAKLIK_BASINA_ADIM):
            yeni_rota = komsu_rota_olustur(mevcut_rota)
            yeni_mesafe = rota_mesafesi(
                yeni_rota, sehir_indisleri, mesafe
            )

            fark = yeni_mesafe - mevcut_mesafe

            if fark < 0:
                kabul = True
            elif math.isfinite(fark):
                kabul = (
                    random.random()
                    < math.exp(-fark / sicaklik)
                )
            else:
                kabul = False

            if kabul:
                mevcut_rota = yeni_rota
                mevcut_mesafe = yeni_mesafe

            if mevcut_mesafe < en_iyi_mesafe:
                en_iyi_rota = mevcut_rota.copy()
                en_iyi_mesafe = mevcut_mesafe

            yakin_sama.append(en_iyi_mesafe)
            sicakliklar.append(sicaklik)

        sicaklik *= SOGUMA_ORANI

    return (
        en_iyi_rota,
        en_iyi_mesafe,
        yakin_sama,
        sicakliklar,
        baslangic_mesafesi
    )


# --------------------------------------------------
# 6. GRAFİKLER
# --------------------------------------------------

def grafikleri_olustur(
    en_iyi_yakin_sama,
    tum_yakin_samalar,
    sicakliklar,
    deneme_sonuclari,
    en_iyi_rota,
    baslangic_mesafesi
):
    # Grafik 1: En iyi yakınsama
    plt.figure(figsize=(11, 6))

    adimlar = np.arange(len(en_iyi_yakin_sama))

    plt.plot(
        adimlar,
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
        label=f"Başlangıç mesafesi: {baslangic_mesafesi:.1f} km"
    )

    plt.scatter(
        [0],
        [en_iyi_yakin_sama[0]],
        color="blue",
        zorder=3
    )

    plt.scatter(
        [len(adimlar) - 1],
        [en_iyi_yakin_sama[-1]],
        color="red",
        zorder=3,
        label=f"En iyi sonuç: {en_iyi_yakin_sama[-1]:.1f} km"
    )

    plt.title("Tavlama Benzetimi: En İyi Çözümün Yakınsaması")
    plt.xlabel("İterasyon")
    plt.ylabel("Tur mesafesi (km)")
    plt.grid(True, alpha=0.25)
    plt.legend()
    plt.tight_layout()
    plt.savefig("01_yakin_sama.png", dpi=300)
    plt.close()

    # Grafik 2: Ortalama yakınsama ve değişkenlik
    plt.figure(figsize=(11, 6))

    tum_degerler = np.array(tum_yakin_samalar)
    ortalama = np.mean(tum_degerler, axis=0)
    alt_sinir = np.percentile(tum_degerler, 25, axis=0)
    ust_sinir = np.percentile(tum_degerler, 75, axis=0)

    adimlar = np.arange(len(ortalama))

    plt.fill_between(
        adimlar,
        alt_sinir,
        ust_sinir,
        color="green",
        alpha=0.18,
        label="25.–75. yüzdelik aralığı"
    )

    plt.plot(
        adimlar,
        ortalama,
        color="green",
        linewidth=2,
        label="Ortalama en iyi mesafe"
    )

    plt.title("200 Denemede Ortalama Yakınsama")
    plt.xlabel("İterasyon")
    plt.ylabel("Mesafe (km)")
    plt.grid(True, alpha=0.25)
    plt.legend()
    plt.tight_layout()
    plt.savefig("02_ortalama_yakin_sama.png", dpi=300)
    plt.close()

    # Grafik 3: Sıcaklık değişimi
    plt.figure(figsize=(11, 6))

    adimlar = np.arange(len(sicakliklar))

    plt.plot(
        adimlar,
        sicakliklar,
        color="orange",
        linewidth=2,
        label="Sıcaklık"
    )

    plt.scatter(
        [0, len(sicakliklar) - 1],
        [sicakliklar[0], sicakliklar[-1]],
        color="red",
        zorder=3
    )

    plt.annotate(
        f"Başlangıç: {sicakliklar[0]:.1f}",
        xy=(0, sicakliklar[0]),
        xytext=(20, -20),
        textcoords="offset points",
        arrowprops=dict(arrowstyle="->")
    )

    plt.annotate(
        f"Son: {sicakliklar[-1]:.3f}",
        xy=(len(sicakliklar) - 1, sicakliklar[-1]),
        xytext=(-90, 20),
        textcoords="offset points",
        arrowprops=dict(arrowstyle="->")
    )

    plt.title("Tavlama Benzetiminde Sıcaklığın Azalması")
    plt.xlabel("İterasyon")
    plt.ylabel("Sıcaklık")
    plt.grid(True, alpha=0.25)
    plt.legend()
    plt.tight_layout()
    plt.savefig("03_sicaklik_degisim.png", dpi=300)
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

    plt.title("200 Denemenin Sonuçları")
    plt.xlabel("Deneme")
    plt.ylabel("En iyi mesafe (km)")
    plt.legend()
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig("04_tekrar_sonuclari.png", dpi=300)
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
            arrowprops=dict(arrowstyle="->", linewidth=1.2)
        )

    plt.title("Tavlama Benzetimi ile Bulunan En İyi Rota")
    plt.xlabel("Boylam (yaklaşık)")
    plt.ylabel("Enlem (yaklaşık)")
    plt.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig("05_en_iyi_rota.png", dpi=300)
    plt.close()


# --------------------------------------------------
# 7. PROGRAMI ÇALIŞTIRMA
# --------------------------------------------------

def main():
    random.seed(TOHUM)
    np.random.seed(TOHUM)

    print("PROGRAM BASLADI")

    sehirler, mesafe = mesafeleri_yukle(CSV_DOSYASI)

    sehir_indisleri = {
        sehir: i for i, sehir in enumerate(sehirler)
    }

    if len(sehirler) != 15:
        print(f"Uyarı: Dosyada {len(sehirler)} şehir bulundu.")

    for sehir in ("Adana", "Eskişehir"):
        if sehir not in sehir_indisleri:
            raise ValueError(f"CSV dosyasında {sehir} bulunamadı.")

    tum_yakin_samalar = []
    deneme_sonuclari = []

    en_iyi_rota = None
    en_iyi_mesafe = float("inf")
    en_iyi_yakin_sama = []
    en_iyi_sicakliklar = []
    en_iyi_baslangic_mesafesi = None

    for deneme in range(TEKRAR):
        print(f"{deneme + 1}/{TEKRAR} deneme")

        (
            rota,
            sonuc,
            yakin_sama,
            sicaklik_listesi,
            baslangic_mesafesi
        ) = tavlama_benzetimi(
            sehirler,
            sehir_indisleri,
            mesafe
        )

        deneme_sonuclari.append(sonuc)
        tum_yakin_samalar.append(yakin_sama)

        if sonuc < en_iyi_mesafe:
            en_iyi_mesafe = sonuc
            en_iyi_rota = rota.copy()
            en_iyi_yakin_sama = yakin_sama.copy()
            en_iyi_sicakliklar = sicaklik_listesi.copy()
            en_iyi_baslangic_mesafesi = baslangic_mesafesi

    ortalama_mesafe = float(np.mean(deneme_sonuclari))
    en_kotu_mesafe = float(np.max(deneme_sonuclari))
    standart_sapma = float(np.std(deneme_sonuclari))

    print("\nTAVLAMA BENZETIMI TAMAMLANDI")
    print(f"Tekrar sayisi: {TEKRAR}")
    print(f"En iyi mesafe: {en_iyi_mesafe:.1f} km")
    print(f"Ortalama mesafe: {ortalama_mesafe:.1f} km")
    print(f"En kotu mesafe: {en_kotu_mesafe:.1f} km")
    print(f"Standart sapma: {standart_sapma:.1f} km")
    print("En iyi rota:")
    print(" -> ".join(en_iyi_rota))

    sonuc_df = pd.DataFrame({
        "Deneme": range(1, TEKRAR + 1),
        "En_Iyi_Mesafe_km": deneme_sonuclari
    })

    sonuc_df.to_csv(
        "tekrar_sonuclari.csv",
        index=False,
        encoding="utf-8-sig"
    )

    with open("en_iyi_rota.txt", "w", encoding="utf-8") as dosya:
        dosya.write(f"En iyi mesafe: {en_iyi_mesafe:.1f} km\n")
        dosya.write("En iyi rota:\n")
        dosya.write(" -> ".join(en_iyi_rota) + "\n")
        dosya.write(f"Ortalama mesafe: {ortalama_mesafe:.1f} km\n")
        dosya.write(f"En kötü mesafe: {en_kotu_mesafe:.1f} km\n")
        dosya.write(f"Standart sapma: {standart_sapma:.1f} km\n")

    grafikleri_olustur(
        en_iyi_yakin_sama,
        tum_yakin_samalar,
        en_iyi_sicakliklar,
        deneme_sonuclari,
        en_iyi_rota,
        en_iyi_baslangic_mesafesi
    )

    print("Grafikler ve sonuç dosyaları oluşturuldu.")
    print(f"Sonuc klasoru: {KLASOR}")


if __name__ == "__main__":
    main()
