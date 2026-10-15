# Kısıtlı Gezgin Satıcı Probleminin Tabu Arama Algoritması ile Çözümü: Antalya Merkezli Rota Optimizasyonu

## 1. Proje Hakkında

Bu proje, Antalya'da göreve başlayan bir saha temsilcisinin Antalya dâhil 15 şehirdeki müşteri veya bayi noktalarını ziyaret ederek başlangıç noktasına dönmesini amaçlayan Kısıtlı Gezgin Satıcı Problemini (Traveling Salesperson Problem, TSP) ele almaktadır.

Problem, Python programlama dili kullanılarak Tabu Arama algoritmasıyla çözülmektedir. Amaç, belirlenen rota kısıtlarını sağlayarak toplam seyahat mesafesini en aza indirmektir.

Tabu Arama algoritmasının bulduğu en iyi sonuç, Held–Karp dinamik programlama yöntemiyle hesaplanan optimum değerle karşılaştırılmaktadır. Held–Karp bu projede ana çözüm algoritması değil, Tabu Arama sonuçlarını kontrol etmek için kullanılan karşılaştırma yöntemidir.

## 2. Problem Kısıtları

- Rota Antalya'da başlar ve Antalya'da biter.
- Antalya dışındaki 14 şehrin her biri tam olarak bir kez ziyaret edilir.
- İzmir, Antalya'dan sonraki ilk veya ikinci durakta ziyaret edilir.
- Adana ile Eskişehir arasında doğrudan geçiş yapılamaz.
- Toplam seyahat mesafesi en aza indirilir.

## 3. Proje Dosyaları

Proje klasöründe aşağıdaki dosyalar bulunur:

- `proje.py`: Tabu Arama algoritmasını, Held–Karp optimum kontrolünü ve grafik oluşturma işlemlerini içeren Python kodu.
- `mesafeler.csv`: Şehirler arasındaki mesafeleri içeren veri dosyası.
- `requirements.txt`: Projenin çalışması için gerekli Python kütüphanelerinin listesi.
- `README.md`: Projenin amacı, kısıtları, kurulumu ve çalıştırılması hakkında açıklamalar.

Program çalıştırıldığında aşağıdaki grafik dosyaları proje klasörüne kaydedilir:

- `01_tabu_tekrar_sonuclari.png`
- `02_tabu_held_karp_karsilastirma.png`
- `03_tabu_sonuc_dagilimi.png`
- `04_tabu_en_iyi_rota_agi.png`

## 4. Gereksinimler

Projenin çalışması için Python 3 ve aşağıdaki kütüphaneler gereklidir:

- NumPy
- pandas
- Matplotlib

Gerekli kütüphaneleri kurmak için proje klasöründe PowerShell veya Komut İstemi açılarak şu komut çalıştırılabilir:

```bash
py -m pip install -r requirements.txt
```

`requirements.txt` dosyasının içeriği:

```text
numpy
pandas
matplotlib
```

## 5. Projenin Çalıştırılması

1. Python 3'ün kurulu olduğundan emin olun.
2. `proje.py`, `mesafeler.csv` ve `requirements.txt` dosyalarının proje klasöründe bulunduğunu kontrol edin.
3. Proje klasöründe PowerShell veya Komut İstemi açın.
4. Gerekli kütüphaneleri kurun:

   ```bash
   py -m pip install -r requirements.txt
   ```

5. Programı çalıştırın:

   ```bash
   py proje.py
   ```

Program, sonuçları terminale yazdırır ve dört grafiği PNG biçiminde proje klasörüne kaydeder. Grafikler çalıştırma sırasında otomatik olarak açılmaz.

## 6. Veri Seti

`mesafeler.csv` dosyası, 15 şehre ait mesafe matrisini içerir. İlk sütunda şehir adları, sütun başlıklarında ise aynı şehirlerin adları bulunur. Mesafeler sayısal değerlerden oluşur.

Kod, mesafe matrisindeki pozitif mesafeleri kullanarak şehirler arasında çift yönlü, ağırlıklı bir grafik oluşturur. Adana–Eskişehir bağlantısı problem kısıtı gereği kullanılmaz. İki yönde de pozitif mesafe bulunmadığında ilgili bağlantı kullanılmaz. İki yöndeki mesafeler farklıysa ortalamaları alınır; yalnızca bir yönde pozitif mesafe varsa o değer kullanılır.

Mesafe verilerinin kaynağı Karayolları Genel Müdürlüğünün iller arası mesafe bilgileridir.

## 7. Tabu Arama Algoritması

Tabu Arama, mevcut çözümün komşularını değerlendirerek iyi çözümler arayan sezgisel bir optimizasyon yöntemidir. Algoritma, yakın zamanda yapılan bazı hamleleri tabu listesinde tutarak aynı çözümler arasında sürekli gidip gelme riskini azaltmayı amaçlar.

Bu projede başlangıçta problem kısıtlarını sağlayan bir tur oluşturulur. Komşu turlar, Antalya'nın başlangıç ve bitiş konumları korunarak iki şehrin yerlerinin değiştirilmesiyle elde edilir. İzmir'in ilk veya ikinci durak konumu her çalıştırma boyunca sabit tutulur. Böylece İzmir kısıtının ihlal edilmesi önlenir. Diğer kısıtları ihlal eden turlar değerlendirmeye alınmaz.

Tabu listesinde bulunan bir hamle normal koşullarda seçilmez. Ancak bu hamle, şimdiye kadar bulunan en iyi turdan daha iyi bir sonuç oluşturuyorsa aspirasyon koşulu uygulanarak kabul edilebilir.

Algoritma, belirlenen iterasyon sınırına ulaşana veya uygun bir komşu hamle bulunamayana kadar aramayı sürdürür. Her çalıştırmanın en iyi sonucu kaydedilir. Tüm çalıştırmaların sonuçları karşılaştırılarak genel en iyi tur ve ortalama tur uzunluğu hesaplanır.

## 8. Algoritma Parametreleri

Kodda kullanılan temel parametreler:

```python
TEKRAR = 200
ITERASYON = 100
TABU_SURESI = 8
```

- `TEKRAR`: Algoritmanın bağımsız başlangıç turlarıyla kaç kez çalıştırılacağını belirtir.
- `ITERASYON`: Her çalıştırmada gerçekleştirilebilecek en fazla arama adımını belirtir.
- `TABU_SURESI`: Yapılan bir hamlenin tabu listesinde ne kadar süre tutulacağını belirler.

Kodda `random.seed(42)` ve `np.random.seed(42)` kullanılması, aynı veri ve yazılım ortamında sonuçların tekrarlanabilirliğini destekler.

## 9. Held–Karp ile Optimum Kontrolü

Held–Karp, Gezgin Satıcı Probleminin optimum çözümünü dinamik programlama yaklaşımıyla hesaplayan bir yöntemdir. Bu projede Tabu Arama algoritmasının bulduğu en iyi tur uzunluğunu karşılaştırmak için kullanılır.

Held–Karp uygulaması, İzmir'in en geç ikinci durakta ziyaret edilmesi koşulunu ve Adana–Eskişehir arasındaki yasaklı bağlantıyı dikkate alır. İzmir kısıtı, ikinci şehir seçildiğinde İzmir'in ziyaret edilmiş olmasını gerektiren kontrolle uygulanır.

Held–Karp yönteminin hesaplama ve bellek gereksinimleri şehir sayısı arttıkça hızla büyür. Bu nedenle yöntem, bu projedeki 15 şehirlik problemde optimum kontrolü amacıyla kullanılmıştır.

## 10. Sonuçlar

Programın mevcut sürümünde elde edilen sonuçlar şöyledir:

| Ölçüt | Sonuç |
|---|---:|
| Şehir sayısı | 15 |
| Başlangıç ve bitiş şehri | Antalya |
| Tabu Arama çalıştırma sayısı | 200 |
| En iyi tur uzunluğu | 2.801 km |
| Ortalama tur uzunluğu | 2.954,6 km |
| Held–Karp optimum değeri | 2.801 km |
| Optimuma ulaşan çalıştırma sayısı | 25 / 200 |
| Optimuma ulaşma oranı | %12,5 |
| En iyi sonuç ile optimum arasındaki fark | %0 |

### En İyi Rota

```text
Antalya
→ Denizli
→ İzmir
→ Manisa
→ Aydın
→ Muğla
→ Burdur
→ Isparta
→ Afyonkarahisar
→ Eskişehir
→ Ankara
→ Nevşehir
→ Adana
→ Mersin
→ Konya
→ Antalya
```

Tabu Arama, toplam 2.801 km uzunluğunda geçerli bir tur bulmuştur. Bu değer, Held–Karp yöntemiyle hesaplanan optimum değerle aynıdır. Dolayısıyla en iyi Tabu Arama sonucu, kullanılan veri seti ve problem kısıtları için hesaplanan optimumla eşleşmiştir.

Bununla birlikte Tabu Arama sezgisel bir yöntem olduğundan her çalıştırmada optimum sonucu bulmayı garanti etmez. Nitekim 200 çalıştırmanın 25'inde optimum değere ulaşılmıştır.

## 11. Grafikler

### Grafik 1: Tabu Arama Sonuçlarının Sıralı Dağılımı

**Dosya:** `01_tabu_tekrar_sonuclari.png`

200 çalıştırmada elde edilen en iyi tur uzunluklarını küçükten büyüğe sıralanmış biçimde gösterir. En iyi ve ortalama tur uzunlukları yatay çizgilerle belirtilir. Böylece çalıştırmalar arasındaki sonuç farklılıkları görülebilir.

### Grafik 2: Tabu Arama ve Held–Karp Karşılaştırması

**Dosya:** `02_tabu_held_karp_karsilastirma.png`

Tabu Arama ile elde edilen en iyi tur uzunluğunu Held–Karp yöntemiyle hesaplanan optimum değerle karşılaştırır. Mevcut sonuçlarda iki değer de 2.801 km'dir.

### Grafik 3: Tabu Arama Sonuçlarının Dağılımı

**Dosya:** `03_tabu_sonuc_dagilimi.png`

Her çalıştırmada elde edilen tur uzunluğunun optimum değerden ne kadar farklı olduğunu gösterir. Ayrıca optimuma ulaşan çalıştırma sayısı ve başarı oranı belirtilir.

### Grafik 4: En İyi Rotanın Şematik Gösterimi

**Dosya:** `04_tabu_en_iyi_rota_agi.png`

Tabu Arama ile bulunan en iyi turun ziyaret sırasını oklarla gösterir. Antalya başlangıç ve bitiş noktası olarak, İzmir ise ilk iki durak kısıtını vurgulamak amacıyla farklı renklerle gösterilir.

Bu grafik gerçek şehir koordinatlarına dayalı bir Türkiye haritası değildir; ziyaret sırasını görselleştirmek için oluşturulmuş şematik bir gösterimdir.

## 12. Kaynakça

- Glover, F. (1989). Tabu search—Part I. *ORSA Journal on Computing, 1*(3), 190–206. https://doi.org/10.1287/ijoc.1.3.190
- Glover, F., & Laguna, M. (1997). *Tabu search*. Kluwer Academic Publishers.
- Held, M., & Karp, R. M. (1962). A dynamic programming approach to sequencing problems. *Journal of the Society for Industrial and Applied Mathematics, 10*(1), 196–210. https://doi.org/10.1137/0110015
- Karayolları Genel Müdürlüğü (KGM). (t.y.). *İller arası mesafe cetveli*. https://www.kgm.gov.tr/
- Reinelt, G. (1994). *The traveling salesman: Computational solutions for TSP applications*. Springer.
