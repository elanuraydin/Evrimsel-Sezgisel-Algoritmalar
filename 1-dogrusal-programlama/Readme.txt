GEZGİN SATICI PROBLEMİ (TSP)
0-1 Tamsayılı Doğrusal Programlama ve Simpleks Algoritması

PROJE AÇIKLAMASI

Bu proje, Antalya’da göreve başlayan bir saha temsilcisinin 15 şehirdeki
müşteri veya bayi noktalarını ziyaret ederek tekrar Antalya’ya dönmesini
amaçlayan Gezgin Satıcı Problemini ele almaktadır. Problem, PuLP ve CBC
çözücüsü kullanılarak 0-1 tamsayılı doğrusal programlama modeli ile
çözülmektedir.

Modelde her şehir yalnızca bir kez ziyaret edilmekte, toplam seyahat
mesafesi en küçüklenmekte ve saha temsilcisinin Antalya’dan başlayarak
turunu tekrar Antalya’da tamamlaması sağlanmaktadır. Ayrıca TSP
verilerinden oluşturulan küçük bir LP alt modeli, tablo temelli Simpleks
algoritması ile çözülmektedir.

ÖZEL KOŞULLAR
- Antalya başlangıç ve bitiş şehridir.
- İzmir en geç ikinci durakta ziyaret edilir.
- Adana ile Eskişehir arasında doğrudan geçiş yasaktır.

ÇALIŞTIRMA ADIMLARI

1. Python 3 kurulu olmalıdır.

2. Gerekli kütüphaneler kurulu değilse PowerShell veya Komut
   İstemi üzerinde aşağıdaki komut çalıştırılmalıdır:

py -m pip install pandas numpy matplotlib pulp

3. Programı çalıştırmak için proje klasöründe aşağıdaki komut
   yazılmalıdır:

py proje.py

GİRDİ DOSYASI
- mesafeler.csv

ÇIKTI DOSYALARI
- mesafe_matrisi.png
- mesafe_dagilimi.png
- rota_adim_mesafeleri.png
- kumulatif_mesafe.png
- optimal_rota_haritasi.png

BULUNAN OPTİMAL ÇÖZÜM
Toplam mesafe: 2801 km

Optimal rota:
Antalya -> Denizli -> İzmir -> Manisa -> Aydın -> Muğla ->
Burdur -> Isparta -> Afyonkarahisar -> Eskişehir -> Ankara ->
Nevşehir -> Adana -> Mersin -> Konya -> Antalya