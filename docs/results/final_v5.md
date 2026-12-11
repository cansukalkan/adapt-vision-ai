# Final v5: v3 Modeli, Kapsül · Fayans · Fermuar (DEC-014) — BİR KEZ

- **Çalışma:** `final_6e7380c533` · paket `final_v5` (özet `9198baea74153d22…`) · ön kayıt DEC-014 (commit `a59ce8d`)
- **Sıra (git):** ön kayıt `a59ce8d` → paket donduruldu `852a310` → final bir kez çalıştı (`releases/sprint-06/final_v5_run.log`). İkinci çalıştırma reddedildi.
- **Model ve eşikler:** v3 (PatchCore 256), DEC-010'da seçildi; bu üç ürünün eşikleri DEC-010'da `dev_search`'te seçildi ve o tarihten beri değişmedi.
- **Veri:** MVTec AD, kilitli `split_v1` `final_test`; 279 dosya manifest özetiyle doğrulandı.
- **Açık beyan:** Bu üç ürünün final görüntüleri DEC-008'de **v1 ile bir kez görüldü**. v3 için ilk ve tek değerlendirmedir; final görüntüleri hiçbir seçimde ya da ayarda kullanılmadı. Yine de aynı görüntülerin ikinci kez kullanıldığı bilinmeli; bu yüzden bu üç ürün toplu tablolarda ayrı işaretlenir.

## 1. Sonuç

| Ürün | Görüntü | AUROC [%95 GA] | Dengeli doğruluk [%95 GA] | Doğruluk | Kesinlik | Duyarlılık | Özgüllük | F1 | TP/FN/FP/TN | "Hep kusurlu" |
|---|---:|---|---|---:|---:|---:|---:|---:|---|---:|
| Kapsül | 52 | 0,995 [0,98–1,00] | %97,7 [%94,2–%100,0] | %96,2 | %100,0 | %95,3 | %100,0 | 0,976 | 41/2/0/9 | %82,7 |
| Fayans | 45 | 1,000 [1,00–1,00] | %100,0 [%100,0–%100,0] | %100,0 | %100,0 | %100,0 | %100,0 | 1,000 | 32/0/0/13 | %71,1 |
| Fermuar | 60 | 0,975 [0,93–1,00] | %92,3 [%80,8–%100,0] | %96,7 | %95,9 | %100,0 | %84,6 | 0,979 | 47/0/2/11 | %78,3 |

**Ortalama (3 ürün):** AUROC 0,990, dengeli doğruluk %96,7.

## 2. Aynı final görüntülerinde v1 ve v3

| Ürün | v1 AUROC (DEC-008) | v3 AUROC (DEC-014) | Fark |
|---|---:|---:|---:|
| Kapsül | 0,842 | 0,995 | +0,153 |
| Fayans | 0,909 | 1,000 | +0,091 |
| Fermuar | 0,784 | 0,975 | +0,191 |

v3 bu görüntüleri görmeden donduruldu; fark bir seçim yanlılığından gelmez. v1 sonuçları değişmedi.

## 3. Yorum

- **Fayans:** kusursuz (AUROC 1,000; 32 kusurun hepsi yakalandı, yanlış alarm yok).
- **Kapsül:** 43 kusurun 41'i yakalandı, yanlış alarm yok.
- **Fermuar:** bütün kusurlar yakalandı; 13 sağlam görüntünün 2'si yanlış alarm.
- Sağlam görüntü sayısı 9–13; güven aralıkları buna göre okunmalı.
