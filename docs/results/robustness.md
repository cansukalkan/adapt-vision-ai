# Bozulma Şiddeti Eğrisi: Muayene Modeli v3

Güncelleme: 2026-12-11T13:13:32+00:00. Üreten: `scripts/robustness_curve.py`. Model v3.2 (pc256), banka ve eşik değişmeden; 15 ürünün dev_confirm görüntüleri (342 görüntü), bozulma yalnız skorlanan görüntüye. Koşullar `configs/actions/catalog_v2.json`.

![Şiddet eğrisi](figures/robustness_curve.png)

Eşikli ölçüler DEC-010 dondurulmuş eşiğiyle. **Dengeli doğruluk** = (duyarlılık + özgüllük) / 2; her şeye "kusurlu" diyen model 0,5 alır.

| Koşul | Şiddet | AUROC (15 ürün ort.) | Dengeli doğruluk | Özgüllük | F1 | Seed |
|---|---|---:|---:|---:|---:|---:|
| Temiz | — | 0,988 | 0,955 | 0,954 | 0,970 | 1 |
| Aydınlatma kayması (şiddet 1) | 1 | 0,922 | 0,640 | 0,281 | 0,880 | 1 |
| Aydınlatma kayması (şiddet 2) | 2 | 0,782 | 0,500 | 0,000 | 0,834 | 1 |
| Aydınlatma kayması (şiddet 3) | 3 | 0,652 | 0,500 | 0,000 | 0,834 | 1 |
| Bulanıklık (şiddet 1) | 1 | 0,974 | 0,926 | 0,898 | 0,958 | 1 |
| Bulanıklık (şiddet 2) | 2 | 0,931 | 0,721 | 0,449 | 0,898 | 1 |
| Bulanıklık (şiddet 3) | 3 | 0,890 | 0,566 | 0,140 | 0,854 | 1 |
| Gauss gürültüsü (şiddet 1, σ=8) | 1 | 0,981 ± 0,004 | 0,862 ± 0,003 | 0,766 ± 0,008 | 0,945 ± 0,001 | 5 |
| Gauss gürültüsü (şiddet 2, σ=16) | 2 | 0,972 ± 0,005 | 0,809 ± 0,006 | 0,649 ± 0,010 | 0,939 ± 0,003 | 5 |
| Gauss gürültüsü (şiddet 3, σ=32) | 3 | 0,927 ± 0,010 | 0,700 ± 0,011 | 0,417 ± 0,021 | 0,896 ± 0,004 | 5 |
| JPEG sıkıştırma (şiddet 1, kalite 40) | 1 | 0,953 | 0,846 | 0,722 | 0,952 | 1 |
| JPEG sıkıştırma (şiddet 2, kalite 20) | 2 | 0,881 | 0,730 | 0,469 | 0,907 | 1 |
| JPEG sıkıştırma (şiddet 3, kalite 10) | 3 | 0,836 | 0,646 | 0,307 | 0,875 | 1 |
| Kontrast düşürme (şiddet 1, ×0.6) | 1 | 0,964 | 0,836 | 0,706 | 0,940 | 1 |
| Kontrast düşürme (şiddet 2, ×0.4) | 2 | 0,946 | 0,726 | 0,467 | 0,897 | 1 |
| Kontrast düşürme (şiddet 3, ×0.25) | 3 | 0,916 | 0,664 | 0,328 | 0,885 | 1 |

## Okuma

- **Temiz:** AUROC 0,988. En ağır şiddette (3) düşüş: Aydınlatma kayması -0,336; JPEG sıkıştırma -0,152; Bulanıklık -0,098; Kontrast düşürme -0,072; Gauss gürültüsü -0,061.
- Gürültü 5 seed ile ölçüldü (ortalama ± standart sapma). Diğer bozulmalar deterministik: aynı görüntü aynı çıktıyı verir, seed sonucu değiştirmez; bu yüzden tek ölçüm ve std yok.
- Banka yalnız temiz görüntülerden kurulu; bozulmuş görüntüdeki her değişiklik 'normalden farklı' sayılır. Bu yüzden bozulma büyüdükçe sağlam görüntüler de eşiği geçer: **özgüllük çöker** (yanlış alarm), duyarlılık ise 1'e yaklaşır.
- **F1 burada yanıltıcıdır.** Aydınlatma şiddet 2 ve 3'te özgüllük 0,000 / 0,000: model her görüntüye "kusurlu" diyor. Kusurlu oranı yüksek olduğu için F1 yine ~0,83 kalır; bu bir başarı değildir. Dengeli doğruluk bu durumda 0,5'e iner ve tabloda/grafikte asıl eşikli ölçü olarak o kullanıldı.
- AUROC eşikten bağımsızdır: sıralama hâlâ kısmen doğru olabilir (ör. aydınlatma s2'de 0,78) ama sabit eşik artık işe yaramaz. Pratik sonuç: bozulma varken ya eşik yeniden ayarlanmalı ya da görüntü/banka düzeltilmelidir (D-BADE'in eylemleri).
- Bu eğri, D-BADE'in neden var olduğunu gösterir: bozulma türüne göre doğru düzeltme (veri ya da model eylemi) seçilmezse başarı belirgin düşer. D-BADE matrisi: [dbade_v2.md](dbade_v2.md).

## Ürün başına AUROC (temiz → şiddet 3)

| Ürün | Temiz | Aydınlatma kayması | Bulanıklık | Gauss gürültüsü | JPEG sıkıştırma | Kontrast düşürme |
|---|---:|---:|---:|---:|---:|---:|
| Ahşap | 0,979 | 0,938 | 1,000 | 1,000 | 1,000 | 1,000 |
| Deri | 1,000 | 0,728 | 1,000 | 1,000 | 1,000 | 1,000 |
| Diş fırçası | 1,000 | 0,500 | 0,833 | 0,883 | 1,000 | 0,917 |
| Fayans | 1,000 | 0,941 | 0,983 | 1,000 | 1,000 | 1,000 |
| Fermuar | 1,000 | 0,906 | 0,993 | 0,720 | 1,000 | 0,942 |
| Fındık | 1,000 | 0,420 | 1,000 | 1,000 | 0,839 | 1,000 |
| Halı | 1,000 | 0,892 | 0,990 | 0,982 | 0,951 | 0,971 |
| Hap | 0,914 | 0,614 | 0,807 | 0,713 | 0,293 | 0,750 |
| Izgara | 0,975 | 0,425 | 0,625 | 0,995 | 1,000 | 0,850 |
| Kablo | 0,995 | 0,625 | 0,926 | 0,971 | 0,981 | 0,949 |
| Kapsül | 0,971 | 0,524 | 0,886 | 0,762 | 0,505 | 0,695 |
| Metal somun | 1,000 | 0,355 | 1,000 | 0,976 | 0,816 | 1,000 |
| Transistör | 1,000 | 0,604 | 0,990 | 1,000 | 0,812 | 0,979 |
| Vida | 0,985 | 0,345 | 0,320 | 0,935 | 0,655 | 0,690 |
| Şişe | 1,000 | 0,958 | 1,000 | 0,963 | 0,688 | 1,000 |
