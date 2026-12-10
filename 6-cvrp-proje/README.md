# Antalya Depolu Kapasiteli Araç Rotalama Problemi (CVRP)

YBS5037 Evrimsel ve Sezgisel Algoritmalar · Elanur Aydın

Antalya'daki depodan aynı anda yola çıkan kamyonlar, kapasiteleri aşılmadan illerin taleplerini karşılar. Her il yalnızca bir kamyon tarafından bir kez ziyaret edilir, her kamyon rotasını tamamlayıp depoya döner. Amaç toplam karayolu mesafesini en aza indirmektir.

## Hızlı kontrol

**Bütün sonuçlar `sonuclar/` klasöründe hazırdır.** Rapordaki tabloları ve grafikleri görmek için deneyleri yeniden çalıştırmak gerekmez.

Kodun çalıştığını ve aynı sonuçları verdiğini görmek için (birkaç dakika):

```bash
py kod/deney.py --yontemler de de_ya ybs abc      # küçük örnek (14 il), 4 yeni yöntem
py kod/testler.py                                  # özet tablo ve testler
```

Tohumlar sabit olduğu için bu komutlar `sonuclar/kucuk/` içindeki sayıların aynısını üretir. Büyük örneğin deneyleri (40 il, 100.000 değerlendirme) uzun sürer; onların sonuçları `sonuclar/buyuk/` içindedir.

## Problem örnekleri

| | Küçük örnek | Büyük örnek |
|---|---|---|
| İl sayısı (depo hariç) | 14 (H6 problemi) | 40 (Antalya'ya karayoluyla en yakın 40 il) |
| Araç sayısı | 3 | 4 |
| Araç kapasitesi | 100 koli | 180 koli |
| Toplam talep | 246 koli | 594 koli |
| Doluluk | %82,0 | %82,5 |
| Kıyas noktası | Kesin optimum: 3.498 km (Held-Karp) | En iyi bilinen çözüm: 7.366 km (kesin optimum değildir) |

Küçük örneğin 14 ilinin hepsi büyük örneğin içindedir.

## Veri kaynakları

- **Mesafeler:** Karayolları Genel Müdürlüğü (KGM), İller Arası Mesafe Cetveli (03.03.2026). İl merkezleri arası karayolu mesafesi (km). Dosya: `veri/kgm_ilmesafe.xlsx`
- **Nüfus:** TÜİK, Adrese Dayalı Nüfus Kayıt Sistemi Sonuçları 2025 (31.12.2025 itibarıyla, 09.02.2026'da yayımlandı), "İllere göre il/ilçe merkezi, belde/köy nüfusu ve yıllık nüfus artış hızı" tablosu. Dosya: `veri/tuik_adnks_2025_il_nufus.xls`
- **Talep:** il nüfusu / 100.000, en yakın tam sayıya yuvarlanmış.
- Ham dosyalar indirildiği haliyle, değiştirilmeden tutulmuştur. Küçük örneğin mesafeleri ve talepleri bu kaynaklarla birebir aynıdır (`veri_hazirla.py` bunu kontrol eder).

## Klasör yapısı

```
ElanurAydın_YBS5037_CVRP-Proje/
├── README.md
├── requirements.txt
├── kod/
│   ├── ortak.py                  veri, kontroller, değerlendirme bütçesi (Butce sınıfı)
│   ├── ornek_secimi.py           --ornek kucuk/buyuk seçeneğini ortak.py'ye iletir
│   ├── veri_hazirla.py           ham KGM ve TÜİK dosyalarından büyük örneği üretir
│   ├── tepe_tirmanma.py
│   ├── tabu_arama.py
│   ├── tavlama_benzetimi.py
│   ├── genetik_algoritma.py
│   ├── memetik_ga.py             genetik algoritma + yerel arama
│   ├── karinca_kolonisi.py       Ant System ve MAX-MIN Ant System
│   ├── pso.py                    parçacık sürü optimizasyonu ve PSO + yerel arama
│   ├── diferansiyel_gelisim.py   DE/rand/1/bin ve DE + yerel arama
│   ├── yapay_bagisiklik.py       klonal seçim (CLONALG)
│   ├── yapay_ari.py              yapay arı kolonisi (ABC)
│   ├── abc_limit_deneyi.py       ABC'de limit parametresinin etkisi
│   ├── kesin_cozum.py            küçük örnekte kesin optimum (Held-Karp)
│   ├── zorluk_testi.py           büyük örneğin yeterince zor olup olmadığını ölçer
│   ├── parametre_ayari.py        ayar tohumlarıyla parametre ayarı (büyük örnek)
│   ├── deney.py                  bütün yöntemleri aynı tohum ve bütçeyle çalıştırır
│   ├── testler.py                özet tablo ve istatistik testleri
│   └── grafikler.py              büyük örneğin grafikleri
├── veri/
│   ├── kgm_ilmesafe.xlsx         ham KGM cetveli
│   ├── tuik_adnks_2025_il_nufus.xls   ham TÜİK tablosu
│   ├── mesafeler.csv             küçük örnek (14 il)
│   └── buyuk/                    veri_hazirla.py üretir: mesafeler, iller, talepler
└── sonuclar/
    ├── kucuk/                    küçük örneğin sonuçları
    └── buyuk/                    büyük örneğin sonuçları ve grafikler/
```

## Kurulum

Python 3.13 ile denenmiştir.

```bash
pip install -r requirements.txt
```

## Çalıştırma

Komutlar proje klasöründen (kod/ klasörünün bir üstü) çalıştırılır. `--ornek` yazılmazsa küçük örnek kullanılır. Deneyler işlemci sayısı kadar koşuyu aynı anda çalıştırır; daha az işlemcili bir bilgisayarda süreler uzar.

```bash
# 1) Veri (büyük örnek)                                        birkaç saniye
py kod/veri_hazirla.py

# 2) Küçük örnek
py kod/kesin_cozum.py                                          birkaç saniye
py kod/deney.py                                                birkaç dakika
py kod/testler.py

# 3) Büyük örnek
py kod/zorluk_testi.py --ornek buyuk                           birkaç dakika
py kod/parametre_ayari.py                                      uzun (isteğe bağlı)
py kod/deney.py --ornek buyuk --butceler 100000                uzun
py kod/testler.py --ornek buyuk
py kod/abc_limit_deneyi.py                                     birkaç dakika
py kod/grafikler.py                                            birkaç saniye
```

Bir yöntemin çalıştığını hızlıca görmek için yöntem dosyası doğrudan çalıştırılabilir (ör. `py kod/diferansiyel_gelisim.py`: küçük örnekte 1 koşu, birkaç saniye).

Yalnız bazı yöntemleri çalıştırmak için `--yontemler` kullanılır (ör. `--yontemler de ybs`). Bu durumda dosyadaki diğer yöntemlerin sonuçları korunur. Yöntem kısaltmaları: `hc`, `tabu`, `tavlama`, `ga`, `mga` (memetik GA), `kk_as`, `kk_mmas`, `pso`, `pso_ya` (PSO + yerel arama), `de`, `de_ya` (DE + yerel arama), `ybs` (yapay bağışıklık), `abc` (yapay arı kolonisi). `parametre_ayari.py` de `--yontemler` alır.

Kapasite duyarlılığı için `--kapasite` kullanılır (ör. `py kod/deney.py --ornek buyuk --butceler 100000 --kapasite 160 --yontemler kk_mmas`, ardından `py kod/testler.py --ornek buyuk --kapasite 160`). Sonuçlar ayrı klasöre (`sonuclar/buyuk_kapasite160`) yazılır, ana sonuçlar değişmez.

## Deney düzeni

- **Değerlendirme:** bir aday çözümün toplam mesafesinin bir kez hesaplanması = 1 değerlendirme. Bütün yöntemler mesafeyi yalnız `ortak.Butce` üzerinden hesaplar; bütçe aşılırsa program hata verir.
- **Eşit bütçe:** küçük örnekte 1.000 / 3.000 / 10.000, büyük örnekte 100.000 değerlendirme. Bütün yöntemler aynı bütçeyle karşılaştırılır.
- **Tekrar:** her yöntem, her bütçede 30 bağımsız koşu.
- **Tohumlar:** test tohumları 1000-1029 (rapordaki bütün sonuçlar), ayar tohumları 0-9 (zorluk testi ve parametre ayarı; rapordaki sonuçlarda kullanılmaz). Aynı tohum, kaç işlemci kullanılırsa kullanılsın aynı sonucu verir.
- **İstatistik:** Kruskal-Wallis, ikili Mann-Whitney U (iki yönlü), her bütçede Holm düzeltmesi, Vargha-Delaney A12 etki büyüklüğü. Anlamlılık düzeyi 0,05.
- **Parametre ayarı:** `parametre_ayari.py`, büyük örnekte (bütçe 100.000) ve ayar tohumlarıyla (0-9) her yöntem için 4 ayar dener; 10 koşunun ortalaması en küçük olan ayar seçilir. İlk ayar, ayar öncesinde kullanılan ayardır. PSO, ders slaytındaki 4 sürü karakteriyle; DE, slayttaki 4 F/CR ayarıyla (CR için 0,9 ve 0,1 denenir) ayarlanır. Yerel aramalı sürümler (PSO + YA, DE + YA) ayrıca ayarlanır. Tepe tırmanmanın ayarlanacak parametresi yoktur. Seçilen ayarlar yöntem dosyalarına yazılmıştır; değişen her satırda önceki değer not edilmiştir.
- **Kullanılan parametreler (ayar sonrası):**

| Yöntem | Parametreler |
|---|---|
| Tepe tırmanma | en dik iniş, yerel optimumda yeniden başlatma |
| Tabu arama | tabu süresi 8, adım başına 60 komşu (önceki: 30) |
| Tavlama benzetimi | başlangıç sıcaklığı 100 (önceki: 1000), en düşük 0,1, bütçeye bağlı üstel soğuma |
| Genetik algoritma | popülasyon 50 (önceki: 100), mutasyon 0,5 (önceki: 0,2), çaprazlama 0,9, turnuva 3, 2 elit |
| Memetik GA | GA ile aynı + yerel arama olasılığı 0,05 (önceki: 0,1), en fazla 50 başarısız deneme (önceki: 20) |
| Karınca Kolonisi (AS) | alfa 1, beta 2, 30 karınca, rho 0,5 |
| Karınca Kolonisi (MMAS) | alfa 1, beta 2, 30 karınca, rho 0,1 (önceki: 0,02) |
| PSO | rastgele anahtar (il başına bir sıra anahtarı [0, 1] ve bir araç anahtarı [0, 4)), 30 parçacık, "inatçı" karakter: w 0,729, c1 2,5, c2 0,5 (önceki: dengeli, c1 = c2 = 1,494), hız sınırı aralığın %20'si |
| PSO + yerel arama | PSO ile aynı temsil; "taklitçi" karakter: w 0,729, c1 0,5, c2 2,5 (önceki: dengeli); her yeni konum 0,05 olasılıkla taşıma ve 2-opt ile cilalanır (en fazla 50 başarısız deneme) |
| Diferansiyel gelişim | DE/rand/1/bin, PSO ile aynı rastgele anahtar temsili, 50 birey, F 0,5, CR 0,9; deneme vektörü hedef vektörden kötü değilse onun yerine geçer (düello) |
| DE + yerel arama | DE ile aynı; F 0,2 (önceki: 0,5), CR 0,9; düellodan sonra her birey 0,05 olasılıkla taşıma ve 2-opt ile cilalanır |
| Yapay bağışıklık | klonal seçim (CLONALG), 20 antikor, beta 1, rho 5 (önceki: 3), her nesilde en kötü 2 antikor rastgele yenilenir; mutasyon, memetik GA'nın taşıma ve 2-opt hamleleriyle yapılır (en iyi antikor 1, en kötü 10 hamle) |
| Yapay arı kolonisi | 20 kaynak, limit = kaynak sayısı × il sayısı (büyük örnekte 800), gözcü seçimi uygunluk = 1 / (1 + mesafe) ile rulet |

## Çıktılar

| Dosya | İçerik |
|---|---|
| `sonuclar/<örnek>/ham_sonuclar.csv` | her koşunun sonucu (yöntem, bütçe, tohum, mesafe, kullanılan değerlendirme, süre) |
| `sonuclar/<örnek>/ozet_tablo.csv` | ortalama, medyan, en iyi, en kötü, standart sapma, kıyas noktasına uzaklık |
| `sonuclar/<örnek>/ikili_testler.csv` | Mann-Whitney p, Holm düzeltmeli p, A12 |
| `sonuclar/kucuk/kesin_optimum.csv` | küçük örneğin kesin optimumu |
| `sonuclar/buyuk/en_iyi_bilinen.csv` | büyük örneğin en iyi bilinen çözümü (kıyas noktası) |
| `sonuclar/buyuk/ayar_sonuclari.csv` | parametre ayarında denenen her ayarın sonuçları ve seçilen ayar |
| `sonuclar/buyuk/abc_limit.csv` | ABC limit deneyi: 4 limit değeri × 30 koşu |
| `sonuclar/buyuk/yakinsama.csv` | her koşuda en iyi çözümün gelişimi |
| `sonuclar/buyuk/grafikler/` | kutu grafiği ve yakınsama grafikleri |

## Notlar

- KGM cetvelinde bazı il çiftlerinde doğrudan mesafe, üçüncü bir il üzerinden gidilen yoldan uzundur. Cetvel olduğu gibi kullanılmıştır.
- H6'dan değişenler: bütün yöntemler eşit değerlendirme bütçesine bağlandı, tepe tırmanma ve tabu aramaya yeniden başlatma eklendi, tavlamanın soğuma planı bütçeye bağlandı, genetik algoritmadaki ters çevirme mutasyonu hatası (i > j) düzeltildi.
- PSO ve DE sürekli yöntemlerdir; kesikli rota problemine rastgele anahtar temsiliyle uygulanmıştır. Vektör, genetik algoritmadaki kapasite onarımı ve rota kurma fonksiyonlarıyla plana çevrilir; böylece PSO, DE ve GA aynı çözüm temsilini kullanır. Saf ve yerel aramalı sürümler yan yana verilmiştir (yerel aramanın katkısı).
- Yapay bağışıklık ve ABC doğrudan rota planı üzerinde çalışır (kesikli).
- Grafiklerde aynı yöntemin iki sürümü aynı rengi taşır, ikincisi desenle ayrılır (taralı kutu, kesik-noktalı çizgi).
- Zaman penceresi ve sürücü çalışma süresi kısıtları modelde yoktur.
Değerlendirme için `sonuclar/<örnek>/ozet_tablo.csv` ve `ikili_testler.csv` yeterlidir (birkaç KB). `yakinsama.csv` ve `ham_sonuclar.csv` büyük ham verilerdir; okunmaları gerekmez, grafikler `sonuclar/buyuk/grafikler/` içinde hazırdır.