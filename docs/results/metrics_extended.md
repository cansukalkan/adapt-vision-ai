# Genişletilmiş Metrikler: Görüntü ve Piksel Düzeyi

Güncelleme: 2026-12-11T09:03:53+00:00. Üreten: `scripts/extended_metrics.py`.

> **Final yeniden açılmadı.** Görüntü düzeyi final metrikleri, final çalışmalarının kayıtlı skorlarından hesaplandı; eşik geliştirmede (dev_search, Youden) seçilip dondurulmuş eşiktir. Hesaplanan karışıklık matrisleri final kayıtlarıyla birebir karşılaştırıldı (12/12 aynı). Piksel metrikleri için final ısı haritaları saklanmadığından ölçüm, ayarlamada hiç kullanılmamış **dev_confirm** bölmesinde yapıldı; bunlar geliştirme ölçümüdür.

Metrik sözlüğü:
- **TP/FP/TN/FN:** doğru kusurlu / yanlış alarm / doğru sağlam / kaçan kusur.
- **Kesinlik:** "kusurlu" denenlerin gerçekten kusurlu olanı. **Duyarlılık:** kusurluların yakalananı. **Özgüllük:** sağlamlara "sağlam" deme oranı. **F1:** kesinlik ile duyarlılığın uyumlu ortalaması.
- **AUPR (I-PR):** eşiksiz kesinlik–duyarlılık alanı. **F1-max:** bütün eşikler içinde en iyi F1; eşik ölçülen veride seçildiği için **üst sınırdır**, karar eşiği değildir.
- **P-AUROC / P-AP / P-F1max:** aynı ölçüler piksel düzeyinde (kusur maskesine göre). **AUPRO:** her kusur bölgesine eşit ağırlık veren örtüşme eğrisinin FPR ≤ 0,3 alanı.

## 1. Final, görüntü düzeyi (12 ürün, her biri bir kez açılmış finalin kayıtlı skorları)

| Ürün | Görüntü | TP | FP | TN | FN | Kesinlik | Duyarlılık | Özgüllük | F1 | AUROC | AUPR | F1-max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Ahşap | 31 | 22 | 0 | 8 | 1 | %100,0 | %95,7 | %100,0 | 0,978 | 0,995 | 0,998 | 0,979 |
| Deri | 51 | 38 | 0 | 13 | 0 | %100,0 | %100,0 | %100,0 | 1,000 | 1,000 | 1,000 | 1,000 |
| Diş fırçası | 17 | 5 | 1 | 4 | 7 | %83,3 | %41,7 | %80,0 | 0,556 | 0,817 | 0,915 | 0,923 |
| Fındık | 44 | 28 | 0 | 16 | 0 | %100,0 | %100,0 | %100,0 | 1,000 | 1,000 | 1,000 | 1,000 |
| Halı | 48 | 36 | 1 | 10 | 1 | %97,3 | %97,3 | %90,9 | 0,973 | 0,995 | 0,999 | 0,987 |
| Hap | 67 | 52 | 1 | 9 | 5 | %98,1 | %91,2 | %90,0 | 0,945 | 0,949 | 0,991 | 0,964 |
| Izgara | 30 | 22 | 1 | 7 | 0 | %95,7 | %100,0 | %87,5 | 0,978 | 0,989 | 0,996 | 0,978 |
| Kablo | 60 | 35 | 0 | 23 | 2 | %100,0 | %94,6 | %100,0 | 0,972 | 1,000 | 1,000 | 1,000 |
| Metal somun | 46 | 34 | 0 | 9 | 3 | %100,0 | %91,9 | %100,0 | 0,958 | 1,000 | 1,000 | 1,000 |
| Transistör | 40 | 16 | 1 | 23 | 0 | %94,1 | %100,0 | %95,8 | 0,970 | 1,000 | 1,000 | 1,000 |
| Vida | 64 | 43 | 1 | 15 | 5 | %97,7 | %89,6 | %93,8 | 0,935 | 0,973 | 0,991 | 0,960 |
| Şişe | 33 | 25 | 0 | 8 | 0 | %100,0 | %100,0 | %100,0 | 1,000 | 1,000 | 1,000 | 1,000 |
| **Toplam / ortalama** | 531 | 356 | 6 | 145 | 24 | %98,3 | %93,7 | %96,0 | 0,960 | 0,976 | 0,991 | 0,983 |

Toplam satırında kesinlik/duyarlılık/özgüllük/F1 bütün ürünlerin karışıklık matrisleri toplanarak (mikro), AUROC/AUPR/F1-max ürün ortalaması (makro) olarak verildi.

## 2. dev_confirm, piksel ve görüntü düzeyi (15 ürün, geliştirme ölçümü)

| Ürün | Görüntü | P-AUROC | P-AP | P-F1max | AUPRO (0,3) | I-AUROC | I-AUPR | I-F1max | F1 (dondurulmuş eşik) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Ahşap | 16 | 0,894 | 0,418 | 0,408 | 0,855 | 0,979 | 0,994 | 0,960 | 0,957 |
| Deri | 25 | 0,993 | 0,526 | 0,499 | 0,972 | 1,000 | 1,000 | 1,000 | 1,000 |
| Diş fırçası | 8 | 0,986 | 0,691 | 0,658 | 0,889 | 1,000 | 1,000 | 1,000 | 0,909 |
| Fayans | 24 | 0,970 | 0,664 | 0,648 | 0,866 | 1,000 | 1,000 | 1,000 | 1,000 |
| Fermuar | 29 | 0,983 | 0,544 | 0,583 | 0,939 | 1,000 | 1,000 | 1,000 | 1,000 |
| Fındık | 22 | 0,991 | 0,547 | 0,622 | 0,952 | 1,000 | 1,000 | 1,000 | 1,000 |
| Halı | 23 | 0,988 | 0,614 | 0,562 | 0,935 | 1,000 | 1,000 | 1,000 | 0,971 |
| Hap | 33 | 0,978 | 0,786 | 0,728 | 0,944 | 0,914 | 0,981 | 0,982 | 0,926 |
| Izgara | 14 | 0,972 | 0,230 | 0,302 | 0,848 | 0,975 | 0,991 | 0,952 | 0,947 |
| Kablo | 30 | 0,989 | 0,640 | 0,668 | 0,954 | 0,995 | 0,997 | 0,973 | 0,909 |
| Kapsül | 26 | 0,990 | 0,488 | 0,534 | 0,877 | 0,971 | 0,993 | 0,977 | 0,977 |
| Metal somun | 23 | 0,989 | 0,896 | 0,849 | 0,941 | 1,000 | 1,000 | 1,000 | 1,000 |
| Transistör | 20 | 0,981 | 0,673 | 0,697 | 0,967 | 1,000 | 1,000 | 1,000 | 1,000 |
| Vida | 33 | 0,992 | 0,325 | 0,335 | 0,963 | 0,985 | 0,995 | 0,980 | 0,960 |
| Şişe | 16 | 0,987 | 0,731 | 0,750 | 0,951 | 1,000 | 1,000 | 1,000 | 1,000 |
| **Ortalama** | 342 | 0,979 | 0,585 | 0,590 | 0,924 | 0,988 | 0,997 | 0,988 | 0,970 |

Harita: patch ızgarası → 256 × 256 bilineer → σ = 4 Gauss (arayüzdeki ısı haritasıyla aynı). Maskeler en yakın komşu ile aynı boyuta getirildi. dev_confirm küçük bir bölmedir (ürün başına 8–33 görüntü); güven aralıkları geniştir.

## Okuma notları

- Görüntü düzeyindeki final sayıları, `final_v3_all.md` ile aynı final çalışmalarından gelir (`final_3460bce710`, `final_d40cb876c2`); yeni bir final ölçümü değildir.
- Literatürle karşılaştırırken: PatchCore makalesi tam MVTec test kümesini kullanır; burada final_test ve dev_confirm kilitli `split_v1`'in alt kümeleridir. Sayılar doğrudan karşılaştırılmaz, yalnız ölçek fikri verir.
- Kapsül, fayans ve fermuarın final testi v1 ile açıldığı için (DEC-008) bu üçünde v3'ün yalnız dev_confirm sonucu vardır.
