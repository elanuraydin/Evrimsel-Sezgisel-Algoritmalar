"""Yapay Arı Kolonisi (ABC) - Karaboğa (2005), Karaboğa ve Baştürk (2007).

Algoritmanın akışı:
    Kaşif arı aşaması (başlangıç): her besin kaynağı için rastgele bir plan
    TEKRARLA
        Görevli arı aşaması
        İzleyici arı aşaması
        Kaşif arı aşaması
    ... değerlendirme bütçesi bitene kadar ("gün batımı")

CVRP'ye uyarlama:
  - Besin kaynağı = tam bir plan (her aracın rotası). Nektar miktarı =
    uygunluk = 1 / (1 + toplam mesafe).
  - Görevli arı kendi kaynağının yakınında yeni bir plan dener. Asıl ABC'de
    yeni çözüm rastgele seçilen başka bir kaynak kullanılarak üretilir. Burada
    da arı rastgele bir il seçer, başka bir kaynağın planında o ilden hemen
    sonra gelen ili bulur ve kendi planında o ili seçtiği ilin hemen arkasına
    taşır (başka arının bulduğu bağlantıyı kopyalar). Kapasite izin vermezse
    ya da plan değişmiyorsa takas, taşıma veya ters çevirme (2-opt)
    hareketlerinden biri rastgele yapılır.
  - Açgözlü seçim: yeni plan daha kısaysa eski planın yerine geçer ve deneme
    sayacı sıfırlanır; değilse sayaç 1 artar.
  - İzleyici arılar kaynakları rulet ile seçer ve görevli arı ile aynı
    hareketi yapar. SECIM = "orijinal": olasılık uygunlukla orantılı
    (Karaboğa ve Baştürk 2007). SECIM = "sira": olasılık sıralamayla orantılı
    (en iyi kaynağın ağırlığı KAYNAK_SAYISI, en kötününki 1). Mesafeler
    büyükken orijinal formülde olasılıklar birbirine çok yakın çıkar.
  - Deneme sayacı limiti aşan kaynak terk edilir (her turda en fazla bir
    kaynak); kaşif arı onun yerine rastgele yeni bir uygun plan bulur.
  - O ana kadarki en iyi plan ayrıca saklanır (terk edilse bile kaybolmaz).
  - Her plan hesabı ortak.Butce ile sayılır (1 plan = 1 değerlendirme).

Parametreler: 20 besin kaynağı, 20 görevli + 20 izleyici arı (koloni 40),
limit = kaynak sayısı x il sayısı (Karaboğa ve Baştürk 2007'deki SN x D).
"""

import random

import ortak

ARAC_SAYISI = ortak.ARAC_SAYISI
ARAC_KAPASITESI = ortak.ARAC_KAPASITESI
TALEPLER = ortak.TALEPLER
ILLER = list(TALEPLER)

KAYNAK_SAYISI = 20         # besin kaynağı = görevli arı = izleyici arı sayısı
SECIM = "orijinal"         # izleyici arı seçimi: "orijinal" ya da "sira"
# limit: deneme sayacı bu değeri aşan kaynak terk edilir. None ise
# KAYNAK_SAYISI x il sayısı (literatürün önerisi; 20 kaynakla büyük örnekte
# 800, küçük örnekte 280). float("inf") verilirse kaşif arı hiç çıkmaz.
# Limitin etkisi abc_limit_deneyi.py ile ayrıca incelenir.
LIMIT = None
HAREKET_DENEME_SAYISI = 30


# --------------------------------------------------
# 1. YARDIMCILAR (plan = her aracın il listesi, depo yazılmaz)
# --------------------------------------------------

def yukler(plan):
    return [sum(TALEPLER[il] for il in rota) for rota in plan]


def il_konumu(plan, il):
    """İlin (araç, sıra) konumu."""
    for a, rota in enumerate(plan):
        if il in rota:
            return a, rota.index(il)
    raise ValueError(il)


# --------------------------------------------------
# 2. RASTGELE UYGUN PLAN (başlangıç ve kaşif arı)
# --------------------------------------------------

def rastgele_plan(rng):
    """İller rastgele sırayla rastgele araçlara geri izlemeli yerleştirilir.
    Çok uzun sürerse (büyük örnekte İstanbul 158 birim) iller talebe göre
    büyükten küçüğe dizilip yeniden denenir (tavlama ve tabu ile aynı yaklaşım).
    """
    iller = ILLER[:]
    rng.shuffle(iller)
    plan = _yerlestir(iller, rng, 100_000)
    if plan is None:
        iller.sort(key=lambda il: TALEPLER[il], reverse=True)
        plan = _yerlestir(iller, rng, None)
    if plan is None:
        raise RuntimeError("Uygun plan oluşturulamadı.")
    for rota in plan:
        rng.shuffle(rota)
    return plan


def _yerlestir(iller, rng, sinir):
    plan = [[] for _ in range(ARAC_SAYISI)]
    yuk = [0] * ARAC_SAYISI
    adim = [0]

    def yerlestir(sira):
        adim[0] += 1
        if sinir is not None and adim[0] > sinir:
            return None
        if sira == len(iller):
            return all(plan)
        il = iller[sira]
        araclar = list(range(ARAC_SAYISI))
        rng.shuffle(araclar)
        for a in araclar:
            if yuk[a] + TALEPLER[il] > ARAC_KAPASITESI:
                continue
            plan[a].append(il)
            yuk[a] += TALEPLER[il]
            sonuc = yerlestir(sira + 1)
            if sonuc:
                return True
            plan[a].pop()
            yuk[a] -= TALEPLER[il]
            if sonuc is None:
                return None
        return False

    return plan if yerlestir(0) else None


# --------------------------------------------------
# 3. YENİ PLAN ÜRETİMİ (görevli ve izleyici arılar)
# --------------------------------------------------

def ortak_hareket(plan, ortak_plan, rng):
    """Başka bir kaynağın bağlantısını kopyalar. Olmazsa None döner."""
    il = rng.choice(ILLER)
    a, i = il_konumu(ortak_plan, il)
    if i + 1 >= len(ortak_plan[a]):
        return None                      # ortak planda bu ilden sonra depoya dönülüyor
    sonraki = ortak_plan[a][i + 1]

    a1, i1 = il_konumu(plan, il)
    a2, i2 = il_konumu(plan, sonraki)
    if a1 == a2 and i2 == i1 + 1:
        return None                      # bu bağlantı zaten var, plan değişmez
    if a1 != a2:
        if len(plan[a2]) == 1:
            return None                  # araç boş kalır
        if yukler(plan)[a1] + TALEPLER[sonraki] > ARAC_KAPASITESI:
            return None                  # kapasite aşılır

    yeni = [rota[:] for rota in plan]
    yeni[a2].remove(sonraki)
    yeni[a1].insert(yeni[a1].index(il) + 1, sonraki)
    return yeni


def rastgele_hareket(plan, rng):
    """Takas, taşıma ya da ters çevirme (2-opt). Bulunamazsa None."""
    yuk = yukler(plan)
    for _ in range(HAREKET_DENEME_SAYISI):
        yeni = [rota[:] for rota in plan]
        hareket = rng.choice(["takas", "tasima", "2opt"])

        if hareket == "takas":
            a1, a2 = rng.sample(range(ARAC_SAYISI), 2)
            i = rng.randrange(len(yeni[a1]))
            j = rng.randrange(len(yeni[a2]))
            il1, il2 = yeni[a1][i], yeni[a2][j]
            fark = TALEPLER[il2] - TALEPLER[il1]
            if yuk[a1] + fark > ARAC_KAPASITESI or yuk[a2] - fark > ARAC_KAPASITESI:
                continue
            yeni[a1][i], yeni[a2][j] = il2, il1

        elif hareket == "tasima":
            a1, a2 = rng.sample(range(ARAC_SAYISI), 2)
            if len(yeni[a1]) <= 1:
                continue
            il = yeni[a1].pop(rng.randrange(len(yeni[a1])))
            if yuk[a2] + TALEPLER[il] > ARAC_KAPASITESI:
                continue
            yeni[a2].insert(rng.randint(0, len(yeni[a2])), il)

        else:
            a = rng.randrange(ARAC_SAYISI)
            if len(yeni[a]) < 2:
                continue
            i, j = sorted(rng.sample(range(len(yeni[a])), 2))
            yeni[a][i:j + 1] = reversed(yeni[a][i:j + 1])

        return yeni
    return None


def yeni_plan(kaynaklar, k, rng):
    """k numaralı kaynağın yakınında yeni plan. Önce ortak hareket denenir."""
    ortak_no = rng.choice([j for j in range(len(kaynaklar)) if j != k])
    yeni = ortak_hareket(kaynaklar[k], kaynaklar[ortak_no], rng)
    if yeni is None:
        yeni = rastgele_hareket(kaynaklar[k], rng)
    return yeni


# --------------------------------------------------
# 4. YAPAY ARI KOLONİSİ
# --------------------------------------------------

def calistir(rng, butce):

    limit = KAYNAK_SAYISI * len(ILLER) if LIMIT is None else LIMIT
    kaynaklar, mesafeler = [], []
    deneme = []
    en_iyi, en_iyi_mesafe = None, float("inf")
    terk_sayisi = 0

    def kaydet(plan, mesafe):
        nonlocal en_iyi, en_iyi_mesafe
        if mesafe < en_iyi_mesafe:
            en_iyi, en_iyi_mesafe = [r[:] for r in plan], mesafe

    def ari_calis(k):
        """Bir arının k kaynağında yaptığı iş: yeni plan + açgözlü seçim."""
        yeni = yeni_plan(kaynaklar, k, rng)
        if yeni is None:
            deneme[k] += 1
            return
        mesafe = butce.degerlendir(yeni)
        kaydet(yeni, mesafe)
        if mesafe < mesafeler[k]:
            kaynaklar[k], mesafeler[k], deneme[k] = yeni, mesafe, 0
        else:
            deneme[k] += 1

    # Kaşif arı aşaması (başlangıç): ilk besin kaynakları
    for _ in range(KAYNAK_SAYISI):
        if butce.bitti():
            break
        plan = rastgele_plan(rng)
        mesafe = butce.degerlendir(plan)
        kaynaklar.append(plan)
        mesafeler.append(mesafe)
        deneme.append(0)
        kaydet(plan, mesafe)

    while not butce.bitti():

        # Görevli arı aşaması: her kaynağa bir arı
        for k in range(KAYNAK_SAYISI):
            if butce.bitti():
                break
            ari_calis(k)

        # İzleyici arı aşaması: uygunluğa göre rulet ile kaynak seçimi
        if SECIM == "orijinal":
            uygunluk = [1.0 / (1.0 + m) for m in mesafeler]
        else:   # sıralama: en kısa plan KAYNAK_SAYISI, en uzun 1
            sira = sorted(range(KAYNAK_SAYISI), key=lambda j: mesafeler[j], reverse=True)
            uygunluk = [0] * KAYNAK_SAYISI
            for derece, j in enumerate(sira, start=1):
                uygunluk[j] = derece
        for _ in range(KAYNAK_SAYISI):
            if butce.bitti():
                break
            k = rng.choices(range(KAYNAK_SAYISI), weights=uygunluk)[0]
            ari_calis(k)

        # Kaşif arı aşaması: limiti aşan kaynak terk edilir
        k = max(range(KAYNAK_SAYISI), key=lambda j: deneme[j])
        if deneme[k] > limit and not butce.bitti():
            plan = rastgele_plan(rng)
            mesafe = butce.degerlendir(plan)
            kaynaklar[k], mesafeler[k], deneme[k] = plan, mesafe, 0
            kaydet(plan, mesafe)
            terk_sayisi += 1

    return en_iyi, en_iyi_mesafe, {"terk_edilen_kaynak": terk_sayisi}


if __name__ == "__main__":
    # Hızlı deneme: 1 koşu, 10.000 değerlendirme
    b = ortak.Butce(10000)
    rotalar, mesafe, bilgi = calistir(random.Random(1000), b)
    print(f"{mesafe:.1f} km, {b.kullanilan} değerlendirme, {bilgi}")
    for r in rotalar:
        print(" -> ".join([ortak.KAYNAK] + r + [ortak.KAYNAK]))
