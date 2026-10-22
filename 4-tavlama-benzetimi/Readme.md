# Kısıtlı Gezgin Satıcı Probleminin Tavlama Benzetimi Algoritması ile Çözümü

Bu proje, Antalya merkezli 15 şehirden oluşan kısıtlı Gezgin Satıcı Problemi'nin (TSP) Tavlama Benzetimi (Simulated Annealing) algoritması ile çözümünü içerir.

## Problem

- Başlangıç ve bitiş noktası: Antalya
- Antalya dışındaki 14 şehrin her biri bir kez ziyaret edilir
- İzmir, Antalya'dan sonraki ilk iki duraktan biri olmalıdır
- Adana ile Eskişehir arasında doğrudan geçiş yasaktır (her iki yön için)
- Amaç: bu kısıtları sağlayan en kısa turu bulmaktır

## Kullanılan Yöntem

- Tavlama Benzetimi (Simulated Annealing)
- Python 3.13
- pandas, NumPy, Matplotlib

## Deneysel Parametreler

| Parametre | Değer |
|---|---|
| Deneme sayısı | 200 |
| Rastgelelik tohumu | 42 |
| Başlangıç sıcaklığı | 1000 |
| Soğuma oranı | 0,995 |
| Minimum sıcaklık | 0,1 |
| Sıcaklık başına adım | 20 |

## Çalıştırma

```bash
pip install -r requirements.txt
python proje.py
```

`mesafeler.csv` dosyası proje klasöründe bulunmalıdır.

## Çıktılar

- `01_yakin_sama.png` – En iyi denemenin yakınsama grafiği
- `02_ortalama_yakin_sama.png` – 200 denemenin ortalama yakınsama grafiği
- `03_sicaklik_degisim.png` – Sıcaklık değişimi grafiği
- `04_tekrar_sonuclari.png` – 200 denemenin sonuç grafiği
- `05_en_iyi_rota.png` – En iyi rotanın görselleştirilmesi
- `tekrar_sonuclari.csv` – Deneme sonuçları
- `en_iyi_rota.txt` – En iyi rota ve özet istatistikler

## Sonuçlar

- En iyi rota uzunluğu: 2.801 km
- Ortalama rota uzunluğu: 2.890,4 km
- En kötü rota uzunluğu: 3.213 km
- Standart sapma: 84,1 km

## En İyi Rota

Antalya → Denizli → İzmir → Manisa → Aydın → Muğla → Burdur → Isparta → Afyonkarahisar → Eskişehir → Ankara → Nevşehir → Mersin → Adana → Konya → Antalya