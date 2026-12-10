"""Büyük örnek için veriyi ham KGM ve TÜİK dosyalarından üretir.

Girdi : veri/kgm_ilmesafe.xlsx          KGM İller Arası Mesafe Cetveli (A1 hücresi 03.03.2026)
        veri/tuik_adnks_2025_il_nufus.xls TÜİK ADNKS 2025, "İllere göre il/ilçe merkezi,
                                         belde/köy nüfusu ve yıllık nüfus artış hızı"
        (ikisi de indirildiği haliyle, değiştirilmeden)
Çıktı : veri/buyuk/mesafeler.csv  depo + en yakın N il, karayolu km
        veri/buyuk/iller.csv      seçilen iller, depoya uzaklık ve sıra
        veri/buyuk/talepler.csv   2025 nüfusu ve talep = yuvarla(nüfus / 100.000)
Ayrıca küçük örneğin mesafelerinin ve taleplerinin bu kaynaklarla aynı olduğunu kontrol eder.

Kullanım: py veri_hazirla.py
"""

import csv
from pathlib import Path

import openpyxl
import pandas as pd

PROJE = Path(__file__).resolve().parent.parent
HAM_KGM = PROJE / "veri" / "kgm_ilmesafe.xlsx"
HAM_TUIK = PROJE / "veri" / "tuik_adnks_2025_il_nufus.xls"
KUCUK_MESAFE = PROJE / "veri" / "mesafeler.csv"
CIKTI = PROJE / "veri" / "buyuk"

DEPO = "ANTALYA"
IL_SAYISI = 40
TALEP_BOLENI = 100000   # H6 ile aynı ölçek

# H6'daki küçük örnek talepleri (kontrol için)
KUCUK_TALEPLER = {
    "Ankara": 59, "İzmir": 45, "Konya": 23, "Adana": 23, "Mersin": 20, "Manisa": 15,
    "Aydın": 12, "Muğla": 11, "Denizli": 11, "Eskişehir": 9, "Afyonkarahisar": 8,
    "Isparta": 4, "Nevşehir": 3, "Burdur": 3,
}


def tr_buyuk(metin):
    """Türkçe büyük harf (i -> İ, ı -> I)."""
    return metin.replace("i", "İ").replace("ı", "I").upper()


def kgm_oku():
    ws = openpyxl.load_workbook(HAM_KGM, read_only=True).active
    satirlar = list(ws.iter_rows(values_only=True))

    baslik = [str(x).strip() for x in satirlar[1][2:]]
    veri = [r for r in satirlar[2:] if r[1] is not None]   # sondaki boş satırlar atılır
    iller = [str(r[1]).strip() for r in veri]

    if len(iller) != 81 or baslik != iller:
        raise ValueError("Cetvel beklenen 81 x 81 yapıda değil.")

    mesafe = {}
    for i, a in enumerate(iller):
        for j, b in enumerate(iller):
            deger = veri[i][2 + j]
            if i == j:
                if deger not in (None, 0):
                    raise ValueError(f"Köşegen boş değil: {a}")
                mesafe[a, b] = 0
            else:
                if not isinstance(deger, (int, float)) or deger <= 0:
                    raise ValueError(f"Geçersiz mesafe: {a}-{b} = {deger}")
                mesafe[a, b] = int(deger)

    for a in iller:
        for b in iller:
            if mesafe[a, b] != mesafe[b, a]:
                raise ValueError(f"Simetrik değil: {a}-{b}")

    return iller, mesafe


def kucuk_ornegi_kontrol_et(mesafe):
    with open(KUCUK_MESAFE, encoding="utf-8-sig") as f:
        satirlar = list(csv.reader(f))
    adlar = satirlar[0][1:]
    fark = 0
    for i, a in enumerate(adlar):
        for j, b in enumerate(adlar):
            if float(satirlar[i + 1][j + 1]) != mesafe[tr_buyuk(a), tr_buyuk(b)]:
                fark += 1
    cift = len(adlar) * (len(adlar) - 1)
    print(f"Küçük örnek kontrolü: {cift // 2} il çifti, KGM ile farklı olan {fark // 2}")
    return adlar


def tuik_oku():
    """İl adı (Türkçe büyük harf) -> 2025 toplam nüfus."""
    df = pd.read_excel(HAM_TUIK, header=None)

    # Başlık kontrolü: 2. sütun "Toplam", altında 2024 ve 2025
    if "Toplam" not in str(df.iloc[2, 1]) or int(float(df.iloc[3, 2])) != 2025:
        raise ValueError("TÜİK tablosu beklenen biçimde değil (Toplam / 2025 sütunu bulunamadı).")

    turkiye = int(float(df.iloc[4, 2]))
    nufus = {}
    for i in range(5, len(df)):
        ad, deger = df.iloc[i, 0], df.iloc[i, 2]
        if isinstance(ad, str) and isinstance(deger, (int, float)) and pd.notna(deger):
            nufus[tr_buyuk(ad.strip())] = int(deger)
        if len(nufus) == 81:
            break

    if len(nufus) != 81:
        raise ValueError(f"TÜİK tablosunda 81 il bulunamadı ({len(nufus)}).")
    if sum(nufus.values()) != turkiye:
        raise ValueError("İl nüfuslarının toplamı Türkiye toplamına eşit değil.")

    toplam_metin = f"{turkiye:,}".replace(",", ".")
    print(f"TÜİK 2025 okundu: 81 il, toplam {toplam_metin} (il toplamıyla aynı).")
    return nufus


def kgm_adi_ile_nufus(il, nufus):
    """KGM adları bazen parantezli: 'KOCAELİ (İZMİT)' -> 'KOCAELİ'."""
    if il in nufus:
        return nufus[il]
    kisa = il.split(" (")[0]
    if kisa in nufus:
        return nufus[kisa]
    raise KeyError(f"TÜİK'te bulunamadı: {il}")


def talep(n):
    return int(round(n / TALEP_BOLENI))


def main():
    iller, mesafe = kgm_oku()
    print(f"KGM cetveli okundu: {len(iller)} il, simetrik, eksik değer yok.")

    kucuk = kucuk_ornegi_kontrol_et(mesafe)

    siralama = sorted((mesafe[DEPO, il], il) for il in iller if il != DEPO)
    secilen = [il for _, il in siralama[:IL_SAYISI]]
    sinir = siralama[IL_SAYISI - 1][0]
    sonraki = siralama[IL_SAYISI]
    print(f"En yakın {IL_SAYISI} il seçildi (en uzak {sinir} km; dışarıda kalan ilk il: "
          f"{sonraki[1]}, {sonraki[0]} km).")

    eksik = [a for a in kucuk if tr_buyuk(a) not in secilen and tr_buyuk(a) != DEPO]
    print("Küçük örneğin bütün illeri büyük örnekte:", "evet" if not eksik else f"hayır, eksik: {eksik}")

    CIKTI.mkdir(parents=True, exist_ok=True)
    noktalar = [DEPO] + secilen

    with open(CIKTI / "mesafeler.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["Şehir"] + noktalar)
        for a in noktalar:
            w.writerow([a] + [mesafe[a, b] for b in noktalar])

    with open(CIKTI / "iller.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["Sira", "Il", "Depoya_Uzaklik_km"])
        for k, (km, il) in enumerate(siralama[:IL_SAYISI], start=1):
            w.writerow([k, il, km])

    # --- Talepler ---
    nufus = tuik_oku()
    farkli = {a: (t, talep(nufus[tr_buyuk(a)])) for a, t in KUCUK_TALEPLER.items()
              if talep(nufus[tr_buyuk(a)]) != t}
    print("Küçük örnek talepleri TÜİK 2025 ile:", "aynı" if not farkli else f"FARKLI {farkli}")

    talepler = {il: talep(kgm_adi_ile_nufus(il, nufus)) for il in secilen}
    sifir = [il for il, t in talepler.items() if t <= 0]
    if sifir:
        raise ValueError(f"Talebi 0 çıkan il var: {sifir}")

    with open(CIKTI / "talepler.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["Il", "Nufus_2025", "Talep"])
        for il in secilen:
            w.writerow([il, kgm_adi_ile_nufus(il, nufus), talepler[il]])

    en_buyuk = max(talepler.items(), key=lambda kv: kv[1])
    print(f"Toplam talep: {sum(talepler.values())} koli; en büyük: {en_buyuk[0]} {en_buyuk[1]}")
    print(f"Yazıldı: veri/buyuk/mesafeler.csv ({len(noktalar)} x {len(noktalar)}), "
          f"veri/buyuk/iller.csv, veri/buyuk/talepler.csv")


if __name__ == "__main__":
    main()
