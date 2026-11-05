# Genetik Algoritma ile Kısıtlı Gezgin Satıcı Problemi

## 1. Proje Açıklaması

Bu projede, Antalya'dan başlayıp Antalya dahil toplam 15 şehirdeki noktaları ziyaret ederek başlangıç noktasına geri dönen bir saha temsilcisinin toplam seyahat mesafesini en aza indirmek amaçlanmıştır.

Problem, Genetik Algoritma kullanılarak çözülmüştür. Algoritma, farklı şehir ziyaret sıralarını değerlendirerek kısıtları sağlayan ve toplam mesafeyi azaltan bir rota arar.

## 2. Problem Kısıtları

- Başlangıç ve bitiş şehri Antalya'dır.
- Her şehir bir kez ziyaret edilir.
- İzmir, Antalya'dan sonraki ilk iki duraktan biri olmalıdır.
- Adana ile Eskişehir arasında doğrudan geçiş yapılamaz.
- Amaç, toplam rota mesafesini en aza indirmektir.

## 3. Kullanılan Algoritma

Projede Genetik Algoritma kullanılmıştır. Algoritma, olası rotaları bir popülasyon içinde temsil eder ve yeni rotalar üretmek için seçim, çaprazlama ve mutasyon işlemlerinden yararlanır.

Kısıtların korunması için yeni oluşturulan rotalara onarım işlemi uygulanır. Her nesilde en iyi iki birey, elitizm yöntemiyle sonraki nesle aktarılır.

## 4. Parametreler

| Parametre | Değer |
|---|---:|
| Deneme sayısı | 200 |
| Rastgelelik tohumu | 42 |
| Popülasyon büyüklüğü | 100 |
| Nesil sayısı | 100 |
| Elit birey sayısı | 2 |
| Turnuva büyüklüğü | 3 |
| Çaprazlama olasılığı | 0,9 |
| Mutasyon olasılığı | 0,2 |

## 5. Gerekli Dosyalar ve Kütüphaneler

Projenin çalışması için aşağıdaki dosyalar aynı klasörde bulunmalıdır:

- `proje_ga.py`: Genetik Algoritma kodu.
- `mesafeler.csv`: Şehirler arasındaki mesafeleri içeren veri dosyası.

Gerekli Python kütüphaneleri:

- `numpy`
- `pandas`
- `matplotlib`

Kütüphaneler kurulu değilse terminal üzerinden şu komut çalıştırılabilir:

```bash
py -m pip install numpy pandas matplotlib
```

## 6. Programın Çalıştırılması

Proje klasöründe terminal açılarak aşağıdaki komut çalıştırılır:

```bash
py proje_ga.py
```

Program, 200 bağımsız denemeyi gerçekleştirir. İşlem tamamlandığında en iyi rota ve performans ölçütleri ekrana yazdırılır; grafikler ve sonuç dosyaları proje klasörüne kaydedilir.

## 7. Çıktı Dosyaları

| Dosya | Açıklama |
|---|---|
| `ga_tekrar_sonuclari.csv` | 200 denemenin sonuçları |
| `ga_en_iyi_rota.txt` | En iyi rota ve temel performans ölçütleri |
| `ga_01_yakinsama.png` | En iyi denemenin yakınsama grafiği |
| `ga_02_ortalama_yakinsama.png` | Denemeler genelinde ortalama yakınsama grafiği |
| `ga_03_populasyon_ortalamasi.png` | Popülasyon ortalaması ile en iyi mesafenin karşılaştırması |
| `ga_04_tekrar_sonuclari.png` | Denemelerin sonuç grafiği |
| `ga_05_en_iyi_rota.png` | En iyi rotanın yaklaşık koordinatlarla gösterimi |

## 8. Sonuçlar

200 denemelik çalışmada elde edilen sonuçlar:

| Ölçüt | Sonuç |
|---|---:|
| En iyi mesafe | 2801 km |
| Ortalama mesafe | 2830,4 km |
| En kötü mesafe | 2897 km |
| Standart sapma | 18,3 km |

En iyi rota:

**Antalya → Denizli → İzmir → Manisa → Aydın → Muğla → Burdur → Isparta → Afyonkarahisar → Eskişehir → Ankara → Nevşehir → Mersin → Adana → Konya → Antalya**

Bulunan en iyi rota, belirtilen İzmir sıralama kısıtını ve Adana–Eskişehir doğrudan geçiş yasağını sağlamaktadır.

## 9. Değerlendirme

Sonuçlar, Genetik Algoritmanın verilen problem için 2801 km uzunluğunda bir rota bulabildiğini göstermektedir. Ortalama mesafe ve standart sapma, 200 denemedeki performansın değerlendirilmesine yardımcı olur. Elde edilen sonuçlar kullanılan parametrelere ve rastgele başlangıçlara bağlıdır.
