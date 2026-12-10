"""Küçük örnek için kesin optimum (dinamik programlama).

1) Held-Karp: depodan çıkıp her müşteri alt kümesini gezip depoya dönen
   en kısa tur (yalnızca kapasiteyi aşmayan alt kümeler için).
2) Müşterileri ARAC_SAYISI kadar boş olmayan, kapasiteye uygun alt kümeye
   bölmenin en ucuz yolu (bütün araçlar kullanılır; ortak.py kuralı).
Sonuç sonuclar/kesin_optimum.csv dosyasına yazılır.
Süre: 14 müşteride birkaç saniye; müşteri sayısıyla üstel büyür.
"""

import csv

import numpy as np

import ornek_secimi  # noqa: F401  (--ornek kucuk/buyuk; ortak'tan önce)
import ortak


def kesin_optimum():
    if len(ortak.TALEPLER) > 16:
        raise SystemExit(f"{len(ortak.TALEPLER)} müşteride kesin çözüm (DP) uygulanamaz; "
                         "bu yöntem yalnızca küçük örnek içindir.")
    M = ortak.MESAFE
    musteri = list(ortak.TALEPLER)
    n = len(musteri)
    if ortak.ARAC_SAYISI != 3:
        raise NotImplementedError("Bölme adımı 3 araç için yazıldı.")

    idx = [ortak.SEHIR_NO[s] for s in musteri]
    depo = ortak.SEHIR_NO[ortak.KAYNAK]
    talep = [ortak.TALEPLER[s] for s in musteri]
    K = ortak.ARAC_KAPASITESI
    INF = float("inf")
    N = 1 << n

    # 1) Held-Karp
    dp = np.full((N, n), INF)
    for j in range(n):
        dp[1 << j][j] = M[depo, idx[j]]
    for S in range(1, N):
        for j in range(n):
            if not (S >> j) & 1:
                continue
            v = dp[S][j]
            if v == INF:
                continue
            for k in range(n):
                if (S >> k) & 1:
                    continue
                T = S | (1 << k)
                w = v + M[idx[j], idx[k]]
                if w < dp[T][k]:
                    dp[T][k] = w

    yuk = [0] * N
    for S in range(1, N):
        en_dusuk = (S & -S).bit_length() - 1
        yuk[S] = yuk[S & (S - 1)] + talep[en_dusuk]

    tur = [INF] * N
    for S in range(1, N):
        if yuk[S] <= K:
            tur[S] = min(dp[S][j] + M[idx[j], depo] for j in range(n) if (S >> j) & 1)

    def altkumeler(T):
        s = T
        while s:
            yield s
            s = (s - 1) & T

    # 2) İki araca en iyi bölme (her alt küme için)
    iki, iki_arg = [INF] * N, [0] * N
    for T in range(1, N):
        en_dusuk = T & -T
        for S in altkumeler(T):
            if not (S & en_dusuk) or S == T:
                continue
            v = tur[S] + tur[T ^ S]
            if v < iki[T]:
                iki[T], iki_arg[T] = v, S

    # Üç araca bölme
    TUM = N - 1
    en_iyi, en_iyi_S = INF, 0
    for S in altkumeler(TUM):
        if not (S & 1) or S == TUM:
            continue
        v = tur[S] + iki[TUM ^ S]
        if v < en_iyi:
            en_iyi, en_iyi_S = v, S

    kalan = TUM ^ en_iyi_S
    kumeler = [en_iyi_S, iki_arg[kalan], kalan ^ iki_arg[kalan]]
    gruplar = [[musteri[i] for i in range(n) if (S >> i) & 1] for S in kumeler]
    return en_iyi, [(g, yuk[S], tur[S]) for g, S in zip(gruplar, kumeler)]


if __name__ == "__main__":
    deger, gruplar = kesin_optimum()
    print(f"Kesin optimum: {deger:.1f} km")
    for g, y, km in gruplar:
        print(f"  {', '.join(g)} | yük {y} | {km:.0f} km")

    ortak.SONUC_KLASORU.mkdir(parents=True, exist_ok=True)
    with open(ortak.SONUC_KLASORU / "kesin_optimum.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["Kesin_Optimum_km"])
        w.writerow([deger])
    print(f"Yazıldı: {ortak.SONUC_KLASORU / 'kesin_optimum.csv'}")
