# Graf Algoritmaları ve Tepe Tırmanma

Bu projede aynı 15 şehirlik veri seti üzerinde graf algoritmaları ve Tepe Tırmanma yöntemi uygulanmıştır.

Kullanılan yöntemler:

* Dijkstra (en kısa yol)
* Bellman-Ford (en kısa yol)
* Prim (en küçük kapsayan ağaç)
* Kruskal (en küçük kapsayan ağaç)
* Tepe Tırmanma (en kısa yol, en küçük kapsayan ağaç ve kısıtlı gezgin satıcı problemi)

Dijkstra ve Bellman-Ford en kısa yol problemi için, Prim ve Kruskal en küçük kapsayan ağaç problemi için kullanılmıştır. Tepe Tırmanma ise bu problem türlerine ve ayrıca kısıtlı gezgin satıcı problemine uygulanmıştır.

## Veri Seti

`mesafeler.csv` dosyasında 15 şehir ve şehirler arasındaki mesafeler (km) bulunmaktadır.

Graf yönsüz olarak oluşturulmuştur. Adana ile Eskişehir arasındaki doğrudan bağlantı problem koşulu gereği kullanılmadığından graf 15 düğüm ve 104 kenardan oluşmaktadır.

Başlangıç şehri Antalya'dır.

## Problem Koşulları

* Başlangıç şehri Antalya'dır.
* En kısa yol hesaplamalarında kaynak şehir Antalya'dır.
* Adana ile Eskişehir arasındaki doğrudan bağlantı kullanılmamaktadır.
* Gezgin satıcı probleminde tur Antalya'dan başlar ve Antalya'da sona erer.
* Gezgin satıcı probleminde İzmir en geç ikinci durak olmalıdır.
* Gezgin satıcı probleminde her şehir bir kez ziyaret edilmektedir.

## Dosyalar

* `proje.py` : Algoritmaların uygulanması ve grafiklerin oluşturulması
* `mesafeler.csv` : Veri seti
* `requirements.txt` : Gerekli Python kütüphaneleri
* `ElanurAydin_YBS5037_Rapor_TepeTırmanma.docx` : Proje raporu

Program çalıştırıldığında karşılaştırma grafikleri otomatik olarak oluşturulur.

## Çalıştırma

1. Python 3 kurulu olmalıdır.

2. Gerekli kütüphaneleri kurun:

```bash
pip install -r requirements.txt
```

3. `proje.py` ve `mesafeler.csv` dosyalarının aynı klasörde olduğundan emin olun.

4. Programı çalıştırın:

```bash
python proje.py
```

Sonuçlar ekrana yazdırılır ve karşılaştırma grafikleri aynı klasöre kaydedilir.

## Kullanılan Yöntemler

### Dijkstra

Dijkstra algoritması, Antalya kaynak alınarak diğer tüm şehirlere olan en kısa yolları hesaplamak için kullanılmıştır.

### Bellman-Ford

Bellman-Ford algoritması da Antalya kaynak alınarak diğer tüm şehirlere olan en kısa yolları hesaplamak için kullanılmıştır. Sonuçlar Dijkstra ile karşılaştırılmıştır.

### Prim

Prim algoritması, Antalya başlangıç noktası alınarak şehirler arasındaki en küçük kapsayan ağacın oluşturulması için kullanılmıştır.

### Kruskal

Kruskal algoritması, aynı şehir ağı üzerinde en küçük kapsayan ağacın oluşturulması için kullanılmıştır. Sonuçlar Prim ile karşılaştırılmıştır.

### Tepe Tırmanma

Tepe Tırmanma yöntemi üç farklı problem üzerinde uygulanmıştır:

* Antalya'dan diğer şehirlere en kısa yol
* En küçük kapsayan ağaç
* Kısıtlı gezgin satıcı problemi

Tepe Tırmanma yöntemi 200 farklı rastgele başlangıç ile çalıştırılmıştır. `random.seed(42)` kullanıldığı için aynı kod ve veri setiyle çalıştırıldığında sonuçlar tekrarlanabilir.

Gezgin satıcı probleminde komşu çözüm oluşturmak için şehirlerin yerleri değiştirilerek (swap) yeni turlar oluşturulmuştur.

## Sonuçlar

| Algoritma     | Problem                                 | Sonuç                                                         |
| ------------- | --------------------------------------- | ------------------------------------------------------------- |
| Dijkstra      | Antalya'dan tüm şehirlere en kısa yol   | Adana 539 km, Ankara 514 km                                   |
| Bellman-Ford  | Antalya'dan tüm şehirlere en kısa yol   | Dijkstra ile aynı                                             |
| Prim          | En küçük kapsayan ağaç                  | 2042 km                                                       |
| Kruskal       | En küçük kapsayan ağaç                  | 2042 km                                                       |
| Tepe Tırmanma | Antalya'dan diğer şehirlere en kısa yol | Adana 550 km, Ankara 542 km; diğer sonuçlar Dijkstra ile aynı |
| Tepe Tırmanma | En küçük kapsayan ağaç                  | 3732 km km                                                       |
| Tepe Tırmanma | Kısıtlı gezgin satıcı problemi          | En iyi sonuç 3979 km                                          |

Tepe Tırmanma sezgisel bir yöntem olduğu için elde edilen sonuçlar, kesin çözüm veren graf algoritmalarından farklılık gösterebilmektedir. Bu nedenle sonuçlar problem türlerine göre karşılaştırılmıştır.

## Grafikler

Program çalıştırıldığında aşağıdaki karşılaştırma grafikleri oluşturulur:

* `01_dijkstra_bellman_ford.png` : Dijkstra ve Bellman-Ford sonuçları
* `02_prim_kruskal.png` : Prim ve Kruskal sonuçları
* `03_dijkstra_hill_climbing.png` : Dijkstra ve Tepe Tırmanma en kısa yol sonuçları
* `04_mst_karsilastirma.png` : Prim, Kruskal ve Tepe Tırmanma MST sonuçları
* `05_hill_climbing_tur_sonuclari.png` : Tepe Tırmanma TSP sonuçlarının dağılımı

## Not

Aynı veri seti kullanılarak farklı problem türleri çözülmüştür. Dijkstra ve Bellman-Ford en kısa yol, Prim ve Kruskal en küçük kapsayan ağaç problemini çözmektedir. Tepe Tırmanma ise bu problemlere sezgisel bir yöntem olarak uygulanmış ve ayrıca kısıtlı gezgin satıcı problemi üzerinde kullanılmıştır.
