import os
from pathlib import Path

import numpy as np
import pandas as pd


# --------------------------------------------------
# 1. PROJE AYARLARI
# --------------------------------------------------
# Örnek seçimi: CVRP_ORNEK ortam değişkeni ("kucuk" ya da "buyuk").
# deney.py / testler.py / kesin_cozum.py bunu --ornek seçeneğiyle ayarlar.
# Belirtilmezse küçük örnek kullanılır.

PROJE_KLASORU = Path(__file__).resolve().parent.parent   # kod/ klasörünün bir üstü
VERI_KLASORU = PROJE_KLASORU / "veri"

ORNEKLER = {
    # 14 il; H6 problemi. Kesin optimum bilinir.
    "kucuk": {
        "mesafe": VERI_KLASORU / "mesafeler.csv",
        "talep": None,                       # aşağıdaki sözlük
        "kaynak": "Antalya",
        "arac_sayisi": 3,
        "arac_kapasitesi": 100,
    },
    # Antalya'ya karayoluyla en yakın 40 il (veri_hazirla.py üretir).
    "buyuk": {
        "mesafe": VERI_KLASORU / "buyuk" / "mesafeler.csv",
        "talep": VERI_KLASORU / "buyuk" / "talepler.csv",
        "kaynak": "ANTALYA",
        "arac_sayisi": 4,
        "arac_kapasitesi": 180,
    },
}

ORNEK = os.environ.get("CVRP_ORNEK", "kucuk")
if ORNEK not in ORNEKLER:
    raise ValueError(f"Bilinmeyen örnek: {ORNEK} (kucuk ya da buyuk olmalı)")
_AYAR = ORNEKLER[ORNEK]

CSV_DOSYASI = _AYAR["mesafe"]
SONUC_KLASORU = PROJE_KLASORU / "sonuclar" / ORNEK

# Deney düzeni (bütün yöntemler için aynı)
AYAR_TOHUMLARI = list(range(0, 10))        # yalnızca parametre ayarı için
TEST_TOHUMLARI = list(range(1000, 1030))   # rapordaki bütün sonuçlar bunlardan
BUTCELER = [1000, 3000, 10000]             # küçük örnek: değerlendirme bütçeleri

KAYNAK = _AYAR["kaynak"]

ARAC_SAYISI = _AYAR["arac_sayisi"]
ARAC_KAPASITESI = _AYAR["arac_kapasitesi"]

# Kapasite duyarlılığı: --kapasite ile (CVRP_KAPASITE ortam değişkeni) araç
# kapasitesi değiştirilebilir. Varsayılandan farklıysa sonuçlar ayrı klasöre
# yazılır (ör. sonuclar/buyuk_kapasite160); ana sonuçlara dokunulmaz.
if os.environ.get("CVRP_KAPASITE"):
    ARAC_KAPASITESI = int(os.environ["CVRP_KAPASITE"])
    if ARAC_KAPASITESI != _AYAR["arac_kapasitesi"]:
        SONUC_KLASORU = PROJE_KLASORU / "sonuclar" / f"{ORNEK}_kapasite{ARAC_KAPASITESI}"


# --------------------------------------------------
# 2. ŞEHİR TALEPLERİ
# --------------------------------------------------

if _AYAR["talep"] is None:
    # Küçük örnek (H6): nüfus / 100.000, yuvarlanmış (TÜİK ADNKS 2025)
    TALEPLER = {
        "Ankara": 59,
        "İzmir": 45,
        "Konya": 23,
        "Adana": 23,
        "Mersin": 20,
        "Manisa": 15,
        "Aydın": 12,
        "Muğla": 11,
        "Denizli": 11,
        "Eskişehir": 9,
        "Afyonkarahisar": 8,
        "Isparta": 4,
        "Nevşehir": 3,
        "Burdur": 3
    }
else:
    _t = pd.read_csv(_AYAR["talep"], encoding="utf-8-sig")
    TALEPLER = {str(il).strip(): int(t) for il, t in zip(_t["Il"], _t["Talep"])}

SEHIRLER = [KAYNAK] + list(TALEPLER)


# --------------------------------------------------
# 3. MESAFE MATRİSİNİ YÜKLEME
# --------------------------------------------------

def mesafeleri_yukle():

    if not CSV_DOSYASI.exists():
        raise FileNotFoundError(
            f"Mesafe dosyası bulunamadı: {CSV_DOSYASI}"
        )

    df = pd.read_csv(
        CSV_DOSYASI,
        encoding="utf-8-sig"
    )

    df.columns = df.columns.astype(str).str.strip()

    ilk_sutun = df.columns[0]
    df = df.set_index(ilk_sutun)

    df.index = df.index.astype(str).str.strip()
    df.columns = df.columns.astype(str).str.strip()

    if set(df.index) != set(SEHIRLER):
        raise ValueError("Mesafe dosyasındaki şehirler hatalı.")

    if set(df.columns) != set(SEHIRLER):
        raise ValueError("Mesafe sütunları hatalı.")

    df = df.loc[SEHIRLER, SEHIRLER]
    df = df.apply(pd.to_numeric, errors="coerce")

    if df.isna().any().any():
        raise ValueError("Mesafe tablosunda geçersiz değer var.")

    mesafe = df.to_numpy(dtype=float)

    if not np.isfinite(mesafe).all():
        raise ValueError("Mesafe tablosunda sonlu olmayan değer var.")

    if (mesafe < 0).any():
        raise ValueError("Negatif mesafe bulunamaz.")

    if not np.allclose(mesafe, mesafe.T):
        raise ValueError("Mesafe matrisi simetrik değil.")

    if not np.allclose(np.diag(mesafe), 0):
        raise ValueError("Köşegen değerleri sıfır olmalıdır.")

    return mesafe


MESAFE = mesafeleri_yukle()

SEHIR_NO = {
    sehir: i
    for i, sehir in enumerate(SEHIRLER)
}

TALEP_TOPLAMI = sum(TALEPLER.values())
if TALEP_TOPLAMI > ARAC_SAYISI * ARAC_KAPASITESI:
    raise ValueError("Toplam talep araçların toplam kapasitesini aşıyor.")
if max(TALEPLER.values()) > ARAC_KAPASITESI:
    raise ValueError("Bir ilin talebi tek aracın kapasitesini aşıyor.")

DOLULUK = TALEP_TOPLAMI / (ARAC_SAYISI * ARAC_KAPASITESI)


# --------------------------------------------------
# 4. ROTA KONTROLLERİ
# --------------------------------------------------

def rota_yuku(rota):
    return sum(TALEPLER[sehir] for sehir in rota)


def rotalar_gecerli_mi(rotalar):

    if len(rotalar) != ARAC_SAYISI:
        return False

    if any(len(rota) == 0 for rota in rotalar):
        return False

    ziyaretler = []

    for rota in rotalar:

        if any(sehir not in TALEPLER for sehir in rota):
            return False

        if rota_yuku(rota) > ARAC_KAPASITESI:
            return False

        ziyaretler.extend(rota)

    return (
        len(ziyaretler) == len(TALEPLER)
        and len(set(ziyaretler)) == len(TALEPLER)
        and set(ziyaretler) == set(TALEPLER)
    )


# --------------------------------------------------
# 5. MESAFE HESAPLAMA
# --------------------------------------------------

def rota_mesafesi(rota):

    duraklar = [KAYNAK] + list(rota) + [KAYNAK]

    toplam = 0.0

    for i in range(len(duraklar) - 1):

        a = SEHIR_NO[duraklar[i]]
        b = SEHIR_NO[duraklar[i + 1]]

        toplam += MESAFE[a, b]

    return toplam


def toplam_mesafe(rotalar):
    """Bütçeden düşmeyen hesap: yalnızca raporlama ve kontrol için."""
    return sum(rota_mesafesi(rota) for rota in rotalar)


# --------------------------------------------------
# 5b. DEĞERLENDİRME BÜTÇESİ
# --------------------------------------------------
# Tanım: 1 değerlendirme = bir aday çözümün toplam mesafesinin
# bir kez hesaplanması (tam ya da kısmi hesap ayrımı yapılmaz).
# Algoritmalar aday çözümleri YALNIZCA Butce.degerlendir ile
# hesaplar; bütçe bitmişken çağrı yapılırsa hata verilir.

class Butce:

    def __init__(self, limit):
        self.limit = limit
        self.kullanilan = 0
        self.en_iyi = float("inf")
        self.gecmis = []   # (kaçıncı değerlendirme, o ana kadarki en iyi)

    def bitti(self):
        return self.kullanilan >= self.limit

    def kalan(self):
        return self.limit - self.kullanilan

    def degerlendir(self, rotalar):
        if self.bitti():
            raise RuntimeError("Değerlendirme bütçesi aşıldı.")
        self.kullanilan += 1
        deger = toplam_mesafe(rotalar)
        if deger < self.en_iyi - 1e-9:
            self.en_iyi = deger
            self.gecmis.append((self.kullanilan, deger))
        return deger


# --------------------------------------------------
# 6. TÜM ARAÇLARIN KONTROLÜ
# --------------------------------------------------

def tum_kisitlar_gecerli_mi(rotalar):
    return rotalar_gecerli_mi(rotalar)