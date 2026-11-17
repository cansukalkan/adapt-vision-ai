# Final v3: Vida, Hap, Ahşap (DEC-010) — final test BİR KEZ

- **Çalışma:** `final_3460bce710` · paket `final_v3` (özet `61c1453e2bfad62c…`, commit `d76a1dd`) · ön kayıt DEC-010 (commit `50bfe58`)
- **Sıra kanıtı (git):** ön kayıt `50bfe58` → geliştirme araması `56b475b` → paket donduruldu `d76a1dd` → final bir kez çalıştı. İkinci çalıştırma reddedildi.
- **Veri:** MVTec AD (Bergmann vd., CVPR 2019), kilitli `split_v1` `final_test` bölmesi. Bu üç kategorinin final görüntüleri ilk kez açıldı; 290 dosya manifest özetiyle doğrulandı.
- **Eşikler:** final açılmadan, `dev_search`'te seçildi (Youden). Finalde ayar yapılmadı.

## 1. Ana sonuç

| Ürün | Model | AUROC [%95 GA] | Dengeli doğruluk [%95 GA] | Doğruluk | Kesinlik | Duyarlılık | Özgüllük | F1 | TP/FN/FP/TN | "Hep kusurlu" |
|---|---|---|---|---:|---:|---:|---:|---:|---|---:|
| Vida | **v3 PatchCore 256** | **0,973** [0,93–1,00] | **%91,7** [%84,3–%97,9] | %90,6 | %97,7 | %89,6 | %93,8 | 0,935 | 43/5/1/15 | %75,0 |
| Vida | v1 MobileNetV3 | 0,592 [0,41–0,78] | %59,4 [%44,8–%72,9] | %60,9 | %81,1 | %62,5 | %56,2 | 0,706 | 30/18/7/9 | %75,0 |
| Hap | **v3 PatchCore 256** | **0,949** [0,88–0,99] | **%90,6** [%78,9–%98,2] | %91,0 | %98,1 | %91,2 | %90,0 | 0,945 | 52/5/1/9 | %85,1 |
| Hap | v1 MobileNetV3 | 0,796 [0,61–0,94] | %71,0 [%55,1–%86,0] | %71,6 | %93,2 | %71,9 | %70,0 | 0,812 | 41/16/3/7 | %85,1 |
| Ahşap | **v3 PatchCore 256** | **0,995** [0,97–1,00] | **%97,8** [%93,5–%100,0] | %96,8 | %100,0 | %95,7 | %100,0 | 0,978 | 22/1/0/8 | %74,2 |
| Ahşap | v1 MobileNetV3 | 1,000 [1,00–1,00] | %100,0 [%100,0–%100,0] | %100,0 | %100,0 | %100,0 | %100,0 | 1,000 | 23/0/0/8 | %74,2 |

**Ortalama (3 ürün):** v3 AUROC 0,972, dengeli doğruluk %93,4 · v1 AUROC 0,796, dengeli doğruluk %76,8.

## 2. Kusur türüne göre yakalama oranı (v3, Youden eşiği)

| Ürün | Kusur türü | Örnek | Yakalanan | AUROC |
|---|---|---:|---:|---:|
| Vida | ön yüz bozuk | 10 | %60,0 | 0,887 |
| Vida | baş çiziği | 10 | %90,0 | 0,981 |
| Vida | boyun çiziği | 10 | %100,0 | 1,000 |
| Vida | diş yanı | 9 | %100,0 | 1,000 |
| Vida | diş üstü | 9 | %100,0 | 1,000 |
| Hap | renk | 10 | %80,0 | 0,930 |
| Hap | birden çok | 7 | %100,0 | 1,000 |
| Hap | kirlenme | 8 | %100,0 | 0,988 |
| Hap | çatlak | 10 | %70,0 | 0,830 |
| Hap | hatalı baskı | 8 | %100,0 | 0,963 |
| Hap | yanlış hap | 4 | %100,0 | 1,000 |
| Hap | çizik | 10 | %100,0 | 0,990 |
| Ahşap | renk | 3 | %100,0 | 1,000 |
| Ahşap | birden çok | 4 | %100,0 | 1,000 |
| Ahşap | delik | 4 | %75,0 | 0,969 |
| Ahşap | sıvı lekesi | 4 | %100,0 | 1,000 |
| Ahşap | çizik | 8 | %100,0 | 1,000 |

## 3. İkincil eşik (yalnız normal görüntülerden, kusur görmeden)

| Ürün | Model | Dengeli doğruluk | Duyarlılık | Özgüllük |
|---|---|---:|---:|---:|
| Vida | v3 PatchCore 256 | %88,5 | %77,1 | %100,0 |
| Vida | v1 MobileNetV3 | %46,9 | %0,0 | %93,8 |
| Hap | v3 PatchCore 256 | %76,3 | %52,6 | %100,0 |
| Hap | v1 MobileNetV3 | %53,8 | %17,5 | %90,0 |
| Ahşap | v3 PatchCore 256 | %75,0 | %100,0 | %50,0 |
| Ahşap | v1 MobileNetV3 | %100,0 | %100,0 | %100,0 |

## 4. Yorum ve sınırlar

- **Vida ve hapta v3 belirgin şekilde daha iyi.**
  - Vida: AUROC 0,592 → 0,973; dengeli doğruluk %59 → %92.
  - Hap: AUROC 0,796 → 0,949; dengeli doğruluk %71 → %91.
  - Güven aralıkları örtüşmüyor (vida) ya da çok az örtüşüyor (hap).
- **Ahşapta v1 finalde kusursuz çıktı:** AUROC 1,000, dengeli doğruluk %100. v3 bunun biraz altında kaldı: 0,995 ve %97,8; bir delik görüntüsü kaçtı.
  - Fark tek bir görüntüdür ve güven aralıkları örtüşür.
  - Geliştirmede (dev_confirm) ise v3 daha iyiydi: %95,8 ve %70,8.
  - Bunu olduğu gibi raporluyoruz; tek ürünlük farktan genel bir sonuç çıkarılmaz.
- **v3'ün zayıf noktaları:**
  - vidada "ön yüz bozuk" türünün yalnız %60'ı yakalandı;
  - hapta "çatlak" türünün %70'i yakalandı.
- **Sağlam örnek sayısı küçük:** 8–16 görüntü. Özgüllük ve dengeli doğruluk aralıkları bu yüzden geniştir.
- **Kusur oranı yüksek (%74–85).** "Hep kusurlu" sütunu, her şeye kusurlu diyen bir modelin düz doğruluğudur. v3'ün düz doğruluğu üç üründe de bu değerin üstündedir. v1 ise vida ve hapta bu değerin altında kaldı.
- **Normal-referans eşiği (ikincil)** Youden eşiğinden daha zayıf çıktı: kusur hiç görülmeden seçilen eşik daha temkinsizdir.
- capsule, tile ve zipper için final sonucu `final_v1`'dir (v1 modeli, DEC-008) ve değişmedi.
