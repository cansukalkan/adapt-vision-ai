# Final v4: v3 Modeli, Final Testi Hiç Açılmamış 9 Ürün (DEC-013) — BİR KEZ

- **Çalışma:** `final_d40cb876c2` · paket `final_v4` (özet `2c5be85be5a45d12…`) · ön kayıt DEC-013 (commit `93ea4ea`)
- **Sıra (git):** ön kayıt `93ea4ea` → geliştirme ölçümü `25e7eed` → paket donduruldu `0452c3f` → final bir kez çalıştı. İkinci çalıştırma reddedildi.
- **Model:** DEC-010'da seçilen v3 (PatchCore 256); değişiklik yok. Eşikler final açılmadan `dev_search`'te seçildi; finalde ayar yapılmadı.
- **Veri:** MVTec AD, kilitli `split_v1` `final_test`; 621 dosya manifest özetiyle doğrulandı.

## 1. Sonuç

| Ürün | Görüntü | AUROC [%95 GA] | Dengeli doğruluk [%95 GA] | Doğruluk | Kesinlik | Duyarlılık | Özgüllük | F1 | TP/FN/FP/TN | "Hep kusurlu" |
|---|---:|---|---|---:|---:|---:|---:|---:|---|---:|
| Şişe | 33 | 1,000 [1,00–1,00] | %100,0 [%100,0–%100,0] | %100,0 | %100,0 | %100,0 | %100,0 | 1,000 | 25/0/0/8 | %75,8 |
| Kablo | 60 | 1,000 [1,00–1,00] | %97,3 [%93,2–%100,0] | %96,7 | %100,0 | %94,6 | %100,0 | 0,972 | 35/2/0/23 | %61,7 |
| Halı | 48 | 0,995 [0,98–1,00] | %94,1 [%83,7–%100,0] | %95,8 | %97,3 | %97,3 | %90,9 | 0,973 | 36/1/1/10 | %77,1 |
| Izgara | 30 | 0,989 [0,95–1,00] | %93,8 [%81,2–%100,0] | %96,7 | %95,7 | %100,0 | %87,5 | 0,978 | 22/0/1/7 | %73,3 |
| Fındık | 44 | 1,000 [1,00–1,00] | %100,0 [%100,0–%100,0] | %100,0 | %100,0 | %100,0 | %100,0 | 1,000 | 28/0/0/16 | %63,6 |
| Deri | 51 | 1,000 [1,00–1,00] | %100,0 [%100,0–%100,0] | %100,0 | %100,0 | %100,0 | %100,0 | 1,000 | 38/0/0/13 | %74,5 |
| Metal somun | 46 | 1,000 [1,00–1,00] | %95,9 [%90,5–%100,0] | %93,5 | %100,0 | %91,9 | %100,0 | 0,958 | 34/3/0/9 | %80,4 |
| Diş fırçası | 17 | 0,817 [0,55–1,00] | %60,8 [%36,7–%79,2] | %52,9 | %83,3 | %41,7 | %80,0 | 0,556 | 5/7/1/4 | %70,6 |
| Transistör | 40 | 1,000 [1,00–1,00] | %97,9 [%93,8–%100,0] | %97,5 | %94,1 | %100,0 | %95,8 | 0,970 | 16/0/1/23 | %40,0 |

**Ortalama (9 ürün):** AUROC 0,978, dengeli doğruluk %93,3.

## 2. Yorum ve sınırlar

- **8 üründe güçlü sonuç.** AUROC 0,989–1,000, dengeli doğruluk %93,8–100.
- **Diş fırçası zayıf:** AUROC 0,817, dengeli doğruluk %60,8; 12 kusurun 7'si kaçtı.
  - Eşik, yalnız 5 sağlam görüntülü küçük bir geliştirme setinde seçildi ve o sete fazla uydu.
  - Ön kayıt gereği ürün çıkarılmadı, eşik sonradan değiştirilmedi.
  - Final görüntüsüne bakarak eşik ayarlamak, test verisine ayar yapmak olurdu.
- **AUROC 1,000 iken düz doğruluk %100 olmayan ürünler** (metal somun %93,5, kablo %96,7): model kusurluyu sağlamdan kusursuz ayırıyor, ama geliştirmede seçilen eşik biraz yüksek kaldı. Eşik seçimi, sağlam örneği az olan geliştirme verisinin sınırıdır.
- **Az örnek:** Sağlam görüntü sayısı 5–24. Güven aralıkları buna göre okunmalı.
- Bu ürünlerin final testi ilk kez açıldı. capsule, tile ve zipper için tek final sonuç v1'dir (DEC-008).
