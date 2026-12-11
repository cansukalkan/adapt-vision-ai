# Genişletilmiş Metrikler: Görüntü ve Piksel Düzeyi

Güncelleme: 2026-12-11T09:19:30+00:00. Üreten: `scripts/extended_metrics.py`.

> **Final yeniden açılmadı.** Görüntü düzeyi final metrikleri, final çalışmalarının kayıtlı skorlarından hesaplandı; eşik geliştirmede (dev_search, Youden) seçilip dondurulmuş eşiktir. Hesaplanan karışıklık matrisleri final kayıtlarıyla birebir karşılaştırıldı (15/15 aynı). Piksel metrikleri için final ısı haritaları saklanmadığından ölçüm, ayarlamada hiç kullanılmamış **dev_confirm** bölmesinde yapıldı; bunlar geliştirme ölçümüdür.

Metrik sözlüğü:
- **TP/FP/TN/FN:** doğru kusurlu / yanlış alarm / doğru sağlam / kaçan kusur.
- **Kesinlik:** "kusurlu" denenlerin gerçekten kusurlu olanı. **Duyarlılık:** kusurluların yakalananı. **Özgüllük:** sağlamlara "sağlam" deme oranı. **F1:** kesinlik ile duyarlılığın uyumlu ortalaması.
- **AUPR (I-PR):** eşiksiz kesinlik–duyarlılık alanı. **F1-max:** bütün eşikler içinde en iyi F1; eşik ölçülen veride seçildiği için **üst sınırdır**, karar eşiği değildir.
- **P-AUROC / P-AP / P-F1max:** aynı ölçüler piksel düzeyinde (kusur maskesine göre). **AUPRO:** her kusur bölgesine eşit ağırlık veren örtüşme eğrisinin FPR ≤ 0,3 alanı.

## 1. Final, görüntü düzeyi (15 ürün; her ürün v3 ile bir kez ölçüldü, kayıtlı skorlar)

| Ürün | Görüntü | TP | FP | TN | FN | Kesinlik | Duyarlılık | Özgüllük | F1 | AUROC | AUPR | F1-max |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Ahşap | 31 | 22 | 0 | 8 | 1 | %100,0 | %95,7 | %100,0 | 0,978 | 0,995 | 0,998 | 0,979 |
| Deri | 51 | 38 | 0 | 13 | 0 | %100,0 | %100,0 | %100,0 | 1,000 | 1,000 | 1,000 | 1,000 |
| Diş fırçası | 17 | 5 | 1 | 4 | 7 | %83,3 | %41,7 | %80,0 | 0,556 | 0,817 | 0,915 | 0,923 |
| Fayans ² | 45 | 32 | 0 | 13 | 0 | %100,0 | %100,0 | %100,0 | 1,000 | 1,000 | 1,000 | 1,000 |
| Fermuar ² | 60 | 47 | 2 | 11 | 0 | %95,9 | %100,0 | %84,6 | 0,979 | 0,975 | 0,993 | 0,979 |
| Fındık | 44 | 28 | 0 | 16 | 0 | %100,0 | %100,0 | %100,0 | 1,000 | 1,000 | 1,000 | 1,000 |
| Halı | 48 | 36 | 1 | 10 | 1 | %97,3 | %97,3 | %90,9 | 0,973 | 0,995 | 0,999 | 0,987 |
| Hap | 67 | 52 | 1 | 9 | 5 | %98,1 | %91,2 | %90,0 | 0,945 | 0,949 | 0,991 | 0,964 |
| Izgara | 30 | 22 | 1 | 7 | 0 | %95,7 | %100,0 | %87,5 | 0,978 | 0,989 | 0,996 | 0,978 |
| Kablo | 60 | 35 | 0 | 23 | 2 | %100,0 | %94,6 | %100,0 | 0,972 | 1,000 | 1,000 | 1,000 |
| Kapsül ² | 52 | 41 | 0 | 9 | 2 | %100,0 | %95,3 | %100,0 | 0,976 | 0,995 | 0,999 | 0,988 |
| Metal somun | 46 | 34 | 0 | 9 | 3 | %100,0 | %91,9 | %100,0 | 0,958 | 1,000 | 1,000 | 1,000 |
| Transistör | 40 | 16 | 1 | 23 | 0 | %94,1 | %100,0 | %95,8 | 0,970 | 1,000 | 1,000 | 1,000 |
| Vida | 64 | 43 | 1 | 15 | 5 | %97,7 | %89,6 | %93,8 | 0,935 | 0,973 | 0,991 | 0,960 |
| Şişe | 33 | 25 | 0 | 8 | 0 | %100,0 | %100,0 | %100,0 | 1,000 | 1,000 | 1,000 | 1,000 |
| **Toplam / ortalama** | 688 | 476 | 8 | 178 | 26 | %98,3 | %94,8 | %95,7 | 0,966 | 0,979 | 0,992 | 0,984 |

Toplam satırında kesinlik/duyarlılık/özgüllük/F1 bütün ürünlerin karışıklık matrisleri toplanarak (mikro), AUROC/AUPR/F1-max ürün ortalaması (makro) olarak verildi. ² Kapsül, fayans, fermuar: DEC-014 ikinci değerlendirme (final görüntüleri DEC-008'de v1 ile görülmüştü).

## 1b. Kusur türüne göre yakalama oranı (final, dondurulmuş eşik)

Hangi kusurların kaçtığını gösterir. Her satır bir kusur türü; *yakalanan / toplam*.

| Ürün | Kusur türü | Yakalanan / toplam | Duyarlılık |
|---|---|---:|---:|
| Ahşap | color | 3 / 3 | %100,0 |
| Ahşap | combined | 4 / 4 | %100,0 |
| Ahşap | hole | 3 / 4 | %75,0 ⚠ |
| Ahşap | liquid | 4 / 4 | %100,0 |
| Ahşap | scratch | 8 / 8 | %100,0 |
| Deri | color | 8 / 8 | %100,0 |
| Deri | cut | 8 / 8 | %100,0 |
| Deri | fold | 7 / 7 | %100,0 |
| Deri | glue | 8 / 8 | %100,0 |
| Deri | poke | 7 / 7 | %100,0 |
| Diş fırçası | defective | 5 / 12 | %41,7 ⚠ |
| Fayans | crack | 6 / 6 | %100,0 |
| Fayans | glue_strip | 7 / 7 | %100,0 |
| Fayans | gray_stroke | 6 / 6 | %100,0 |
| Fayans | oil | 7 / 7 | %100,0 |
| Fayans | rough | 6 / 6 | %100,0 |
| Fermuar | broken_teeth | 8 / 8 | %100,0 |
| Fermuar | combined | 6 / 6 | %100,0 |
| Fermuar | fabric_border | 7 / 7 | %100,0 |
| Fermuar | fabric_interior | 6 / 6 | %100,0 |
| Fermuar | rough | 7 / 7 | %100,0 |
| Fermuar | split_teeth | 7 / 7 | %100,0 |
| Fermuar | squeezed_teeth | 6 / 6 | %100,0 |
| Fındık | crack | 7 / 7 | %100,0 |
| Fındık | cut | 7 / 7 | %100,0 |
| Fındık | hole | 7 / 7 | %100,0 |
| Fındık | print | 7 / 7 | %100,0 |
| Halı | color | 8 / 8 | %100,0 |
| Halı | cut | 7 / 7 | %100,0 |
| Halı | hole | 7 / 7 | %100,0 |
| Halı | metal_contamination | 7 / 7 | %100,0 |
| Halı | thread | 7 / 8 | %87,5 |
| Hap | color | 8 / 10 | %80,0 |
| Hap | combined | 7 / 7 | %100,0 |
| Hap | contamination | 8 / 8 | %100,0 |
| Hap | crack | 7 / 10 | %70,0 ⚠ |
| Hap | faulty_imprint | 8 / 8 | %100,0 |
| Hap | pill_type | 4 / 4 | %100,0 |
| Hap | scratch | 10 / 10 | %100,0 |
| Izgara | bent | 5 / 5 | %100,0 |
| Izgara | broken | 5 / 5 | %100,0 |
| Izgara | glue | 4 / 4 | %100,0 |
| Izgara | metal_contamination | 4 / 4 | %100,0 |
| Izgara | thread | 4 / 4 | %100,0 |
| Kablo | bent_wire | 5 / 5 | %100,0 |
| Kablo | cable_swap | 4 / 5 | %80,0 |
| Kablo | combined | 4 / 4 | %100,0 |
| Kablo | cut_inner_insulation | 6 / 6 | %100,0 |
| Kablo | cut_outer_insulation | 4 / 4 | %100,0 |
| Kablo | missing_cable | 5 / 5 | %100,0 |
| Kablo | missing_wire | 4 / 4 | %100,0 |
| Kablo | poke_insulation | 3 / 4 | %75,0 ⚠ |
| Kapsül | crack | 9 / 9 | %100,0 |
| Kapsül | faulty_imprint | 9 / 9 | %100,0 |
| Kapsül | poke | 8 / 8 | %100,0 |
| Kapsül | scratch | 7 / 9 | %77,8 ⚠ |
| Kapsül | squeeze | 8 / 8 | %100,0 |
| Metal somun | bent | 10 / 10 | %100,0 |
| Metal somun | color | 8 / 9 | %88,9 |
| Metal somun | flip | 9 / 9 | %100,0 |
| Metal somun | scratch | 7 / 9 | %77,8 ⚠ |
| Transistör | bent_lead | 4 / 4 | %100,0 |
| Transistör | cut_lead | 4 / 4 | %100,0 |
| Transistör | damaged_case | 4 / 4 | %100,0 |
| Transistör | misplaced | 4 / 4 | %100,0 |
| Vida | manipulated_front | 6 / 10 | %60,0 ⚠ |
| Vida | scratch_head | 9 / 10 | %90,0 |
| Vida | scratch_neck | 10 / 10 | %100,0 |
| Vida | thread_side | 9 / 9 | %100,0 |
| Vida | thread_top | 9 / 9 | %100,0 |
| Şişe | broken_large | 8 / 8 | %100,0 |
| Şişe | broken_small | 9 / 9 | %100,0 |
| Şişe | contamination | 8 / 8 | %100,0 |

⚠ duyarlılık %80'in altında. En çok kaçırılan kusur türleri: Diş fırçası · defective (5/12); Vida · manipulated_front (6/10); Hap · crack (7/10); Ahşap · hole (3/4); Kablo · poke_insulation (3/4).
Kusur türü başına örnek sayısı küçüktür (çoğunda 3–10); tek tek oranlar geniş aralıkla okunmalıdır.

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
