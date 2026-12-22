# Final Sonuçları: Güven Aralıkları, MCC ve Kesinlik–Duyarlılık Eğrileri

Güncelleme: 2026-12-22T05:45:38+00:00. Üreten: `scripts/metrics_ci.py`.

> **Final yeniden açılmadı.** Model çalıştırılmadı, final görüntüsüne erişilmedi. Kayıtlı final skorları okundu; dondurulmuş eşikle hesaplanan karışıklık matrisleri final kayıtlarıyla birebir karşılaştırıldı (15/15 aynı). Eşik geliştirmede (dev_search) seçilmiştir; burada hiçbir şey ayarlanmadı.

**Yöntem.** %95 güven aralığı, 2000 tabakalı bootstrap yeniden örneklemesiyle (sabit tohum 20261222): her üründe sağlam ve kusurlu görüntüler ayrı ayrı yeniden örneklenir. Genel satırda aynı yeniden örneklemelerden AUROC ürün ortalaması (makro), dengeli doğruluk / F1 / MCC ise toplanmış karışıklık matrisinden (mikro) hesaplanır.

**MCC** (Matthews korelasyon katsayısı): −1 ile +1 arası; dört hücrenin (TP, FP, TN, FN) hepsini hesaba katar, sınıflar dengesizken doğruluktan daha güvenilir bir özettir. 1 = kusursuz, 0 = rastgele.

## 1. Genel (15 ürün, 688 final görüntüsü)

| Ölçü | Değer | %95 güven aralığı |
|---|---:|---|
| AUROC (ürün ortalaması) | 0,979 | [0,960; 0,993] |
| Dengeli doğruluk (ürün ortalaması; model kartındaki sayı) | 0,940 | [0,918; 0,961] |
| Dengeli doğruluk (bütün görüntüler toplanarak) | 0,953 | [0,936; 0,968] |
| F1 | 0,966 | [0,955; 0,976] |
| MCC | 0,880 | [0,847; 0,915] |

## 2. Ürün bazında (dondurulmuş eşik)

| Ürün | Görüntü (kusurlu) | AUROC [%95 GA] | Dengeli doğruluk [%95 GA] | F1 [%95 GA] | MCC [%95 GA] |
|---|---:|---|---|---|---|
| Ahşap | 31 (23) | 0,995 [0,967; 1,000] | 0,978 [0,935; 1,000] | 0,978 [0,930; 1,000] | 0,922 [0,795; 1,000] |
| Deri | 51 (38) | 1,000 [1,000; 1,000] | 1,000 [1,000; 1,000] | 1,000 [1,000; 1,000] | 1,000 [1,000; 1,000] |
| Diş fırçası | 17 (12) | 0,817 [0,533; 1,000] | 0,608 [0,367; 0,833] | 0,556 [0,250; 0,800] | 0,207 [-0,251; 0,609] |
| Fayans | 45 (32) | 1,000 [1,000; 1,000] | 1,000 [1,000; 1,000] | 1,000 [1,000; 1,000] | 1,000 [1,000; 1,000] |
| Fermuar | 60 (47) | 0,975 [0,931; 1,000] | 0,923 [0,808; 1,000] | 0,979 [0,949; 1,000] | 0,901 [0,746; 1,000] |
| Fındık | 44 (28) | 1,000 [1,000; 1,000] | 1,000 [1,000; 1,000] | 1,000 [1,000; 1,000] | 1,000 [1,000; 1,000] |
| Halı | 48 (37) | 0,995 [0,978; 1,000] | 0,941 [0,837; 1,000] | 0,973 [0,932; 1,000] | 0,882 [0,697; 1,000] |
| Hap | 67 (57) | 0,949 [0,886; 0,995] | 0,906 [0,797; 0,982] | 0,945 [0,897; 0,982] | 0,712 [0,526; 0,897] |
| Izgara | 30 (22) | 0,989 [0,949; 1,000] | 0,938 [0,812; 1,000] | 0,978 [0,936; 1,000] | 0,915 [0,742; 1,000] |
| Kablo | 60 (37) | 1,000 [1,000; 1,000] | 0,973 [0,932; 1,000] | 0,972 [0,928; 1,000] | 0,933 [0,843; 1,000] |
| Kapsül | 52 (43) | 0,995 [0,977; 1,000] | 0,977 [0,942; 1,000] | 0,976 [0,938; 1,000] | 0,883 [0,754; 1,000] |
| Metal somun | 46 (37) | 1,000 [1,000; 1,000] | 0,959 [0,919; 1,000] | 0,958 [0,912; 1,000] | 0,830 [0,709; 1,000] |
| Transistör | 40 (16) | 1,000 [1,000; 1,000] | 0,979 [0,938; 1,000] | 0,970 [0,914; 1,000] | 0,950 [0,858; 1,000] |
| Vida | 64 (48) | 0,973 [0,931; 0,996] | 0,917 [0,833; 0,979] | 0,935 [0,874; 0,979] | 0,778 [0,620; 0,923] |
| Şişe | 33 (25) | 1,000 [1,000; 1,000] | 1,000 [1,000; 1,000] | 1,000 [1,000; 1,000] | 1,000 [1,000; 1,000] |

## 3. Okuma

- En zayıf üç ürün (MCC'ye göre): Diş fırçası (0,207), Hap (0,712), Vida (0,778). Diş fırçasında aralık çok geniştir: yalnız 17 final görüntüsü vardır; bu ürünün sonucu tek başına güçlü bir yargıya dayanak olamaz.
- AUROC aralıkları dar, eşikli ölçülerin (dengeli doğruluk, MCC) aralıkları daha geniştir: sıralama iyi, ama tek bir eşikteki karar az sayıda sınır görüntüsüne duyarlıdır. Sınıra yakın vakaların insana yönlendirilmesi (R1d) bu nedenle vardır.
- Bu aralıklar yalnız görüntü örneklemesinin belirsizliğini içerir; eşik seçimi ve ürün seçimi belirsizliği dahil değildir.

## 4. Kesinlik–duyarlılık eğrileri

![Kesinlik–duyarlılık eğrileri](figures/pr_curves.png)

Mavi çizgi eğri, kırmızı nokta dondurulmuş eşikteki çalışma noktası, gri çizgi rastgele tahmin düzeyidir (kusurlu oranı). Nokta eğrinin sağ üst köşesine ne kadar yakınsa eşik o kadar iyi yerleşmiştir.
