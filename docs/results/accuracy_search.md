# Muayene Doğruluğu Araması (DEC-016) — Sonuçlar

- **Tarih:** 13 Aralık 2026
- **Ön kayıt:** [DEC-016](../decisions/DEC-016-inspection-accuracy-search-preregistration.md). Aday listesi, seçim ve terfi kuralları ölçümden önce commit edildi.
- **Veri:** Seçim yalnız `dev_search`te; `dev_confirm` yalnız seçilen aday için bir kez. **Final test açılmadı.**
- **Ham veriler:** `reports/model_search/v4_accuracy_search.json` (135 banka ölçümü), `v4_selection.json`, `v4_confirm.json`.

## Kısa sonuç

- 21 aday, 15 üründe ölçüldü. En yüksek `dev_search` ortalaması 0,9917; v3'ünki 0,9885.
- Kural gereği 0,002 içindeki 9 aday eşit sayıldı; en hızlısı **WRN-50, 320, %1, k=1** seçildi (0,9908, ~229 ms/görüntü).
- `dev_confirm`de ortalama AUROC 0,9880 → 0,9896 (fark 0,0015, %95 GA [-0,009, 0,013]); ortalama dengeli doğruluk 0,955 → 0,932.
- **Terfi kuralı sağlanmadı** (3 koşuldan yalnız 1'i sağlandı): dengeli doğruluk düştü ve ızgarada AUROC 0,050 düştü (sınır 0,02). **v3 etkin model olarak kalıyor.**
- Ensemble, en iyi tek omurga adaylarıyla aynı doğrulukta (fark 0,002 içinde) ama ~4 kat yavaş; literatürdeki ensemble kazancı bu veride görülmedi.

## 1. Bütün adaylar (`dev_search`, 15 ürün ortalaması)

| Sıra | Aday | Ort. AUROC | En düşük ürün | ms/görüntü (CPU) | Not |
|---|---|---|---|---|---|
| 1 | WRN-50, 448, %10, k=1 | 0,9917 | 0,969 | 590 | eşit (0,002 içinde) |
| 2 | Ensemble (WRN-101 + ResNeXt-101 + DenseNet-201), 320, %1, k=3 | 0,9917 | 0,959 | 912 | eşit (0,002 içinde) |
| 3 | WRN-50, 320, %10, k=1 | 0,9914 | 0,948 | 333 | eşit (0,002 içinde) |
| 4 | Ensemble (WRN-101 + ResNeXt-101 + DenseNet-201), 320, %1, k=1 | 0,9909 | 0,950 | 893 | eşit (0,002 içinde) |
| 5 | WRN-50, 320, %1, k=1 | 0,9908 | 0,963 | 229 | **seçilen** |
| 6 | WRN-50, 320, %10, k=3 | 0,9907 | 0,946 | 381 | eşit (0,002 içinde) |
| 7 | WRN-50, 320, %1, k=3 | 0,9903 | 0,953 | 237 | eşit (0,002 içinde) |
| 8 | WRN-50, 448, %1, k=3 | 0,9902 | 0,951 | 497 | eşit (0,002 içinde) |
| 9 | WRN-50, 448, %10, k=3 | 0,9899 | 0,964 | 681 | eşit (0,002 içinde) |
| 10 | WRN-50, 320, %10, k=9 | 0,9896 | 0,943 | 386 |  |
| 11 | WRN-50, 320, %1, k=9 | 0,9895 | 0,959 | 237 |  |
| 12 | WRN-50, 448, %1, k=1 | 0,9895 | 0,953 | 476 |  |
| 13 | WRN-50, 448, %10, k=9 | 0,9888 | 0,953 | 675 |  |
| 14 | WRN-50, 256, %10, k=1 | 0,9885 | 0,949 | 286 | v3 (etkin) |
| 15 | Ensemble (WRN-101 + ResNeXt-101 + DenseNet-201), 320, %1, k=9 | 0,9884 | 0,944 | 913 |  |
| 16 | WRN-50, 256, %10, k=3 | 0,9880 | 0,936 | 321 |  |
| 17 | WRN-50, 256, %1, k=1 | 0,9856 | 0,891 | 162 |  |
| 18 | WRN-50, 448, %1, k=9 | 0,9852 | 0,933 | 500 |  |
| 19 | WRN-50, 256, %10, k=9 | 0,9852 | 0,931 | 333 |  |
| 20 | WRN-50, 256, %1, k=3 | 0,9837 | 0,904 | 165 |  |
| 21 | WRN-50, 256, %1, k=9 | 0,9733 | 0,847 | 166 |  |

Süre: özellik çıkarma (8 görüntüde doğrudan ölçüm) + skorlama; ensemble'da üç omurganın toplamı. Bu bilgisayarda, GPU yok.

## 2. Ürün başına `dev_search` AUROC (seçilen, v3 ve ürün başına en iyi — keşifsel)

Ürün başına ayrı yapılandırma seçilmez (DEC-016 §3.2: ürün başına 5–24 sağlam görüntüyle aşırı uyum riski). Bu sütun yalnız bilgi içindir.

| Ürün | v3 | Seçilen | Ürün başına en iyi aday |
|---|---|---|---|
| şişe | 1,000 | 1,000 | 1,000 (WRN-50, 448, %10, k=1) |
| kablo | 0,996 | 0,994 | 1,000 (Ensemble (WRN-101 + ResNeXt-101 + DenseNet-201), 320, %1, k=3) |
| kapsül | 0,998 | 1,000 | 1,000 (Ensemble (WRN-101 + ResNeXt-101 + DenseNet-201), 320, %1, k=3) |
| halı | 0,971 | 0,997 | 1,000 (WRN-50, 448, %10, k=1) |
| ızgara | 1,000 | 1,000 | 1,000 (WRN-50, 448, %10, k=1) |
| fındık | 1,000 | 1,000 | 1,000 (WRN-50, 448, %10, k=1) |
| deri | 1,000 | 1,000 | 1,000 (WRN-50, 448, %10, k=1) |
| metal somun | 1,000 | 1,000 | 1,000 (WRN-50, 448, %10, k=1) |
| hap | 0,969 | 0,963 | 0,976 (WRN-50, 448, %1, k=3) |
| vida | 0,949 | 0,974 | 0,985 (WRN-50, 448, %10, k=1) |
| fayans | 0,996 | 0,998 | 1,000 (WRN-50, 448, %10, k=1) |
| diş fırçası | 0,967 | 0,967 | 0,983 (WRN-50, 448, %10, k=1) |
| transistör | 1,000 | 0,992 | 1,000 (Ensemble (WRN-101 + ResNeXt-101 + DenseNet-201), 320, %1, k=3) |
| ahşap | 0,989 | 0,977 | 0,994 (Ensemble (WRN-101 + ResNeXt-101 + DenseNet-201), 320, %1, k=3) |
| fermuar | 0,994 | 1,000 | 1,000 (Ensemble (WRN-101 + ResNeXt-101 + DenseNet-201), 320, %1, k=3) |

## 3. `dev_confirm` doğrulaması (bir kez, v3 ile eşleştirilmiş)

Eşikler her iki model için de `dev_search` Youden eşiği. v3'ün yeniden hesaplanan eşikleri ve `dev_confirm` sonuçları model kaydındakilerle birebir aynı çıktı (düzenek kontrolü).

| Ürün | Sağlam / kusurlu | AUROC v3 | AUROC seçilen | Dengeli doğ. v3 | Dengeli doğ. seçilen |
|---|---|---|---|---|---|
| şişe | 4 / 12 | 1,000 | 1,000 | 1,000 | 1,000 |
| kablo | 12 / 18 | 0,995 | 0,995 | 0,917 | 0,917 |
| kapsül | 5 / 21 | 0,971 | 1,000 | 0,900 | 0,800 |
| halı | 6 / 17 | 1,000 | 0,990 | 0,917 | 0,971 |
| ızgara | 4 / 10 | 0,975 | 0,925 | 0,950 | 0,950 |
| fındık | 8 / 14 | 1,000 | 1,000 | 1,000 | 1,000 |
| deri | 6 / 19 | 1,000 | 1,000 | 1,000 | 1,000 |
| metal somun | 4 / 19 | 1,000 | 1,000 | 1,000 | 0,974 |
| hap | 5 / 28 | 0,914 | 0,979 | 0,846 | 0,846 |
| vida | 8 / 25 | 0,985 | 0,975 | 0,917 | 0,812 |
| fayans | 7 / 17 | 1,000 | 1,000 | 1,000 | 1,000 |
| diş fırçası | 2 / 6 | 1,000 | 1,000 | 0,917 | 0,917 |
| transistör | 12 / 8 | 1,000 | 1,000 | 1,000 | 0,958 |
| ahşap | 4 / 12 | 0,979 | 0,979 | 0,958 | 0,833 |
| fermuar | 6 / 23 | 1,000 | 1,000 | 1,000 | 1,000 |
| **Ortalama** | | **0,9880** | **0,9896** | **0,955** | **0,932** |

**Terfi kuralı (DEC-016 §4):**

| Koşul | Sonuç |
|---|---|
| Ortalama AUROC v3'ten yüksek | ✅ (+0,0015; GA sıfırı içeriyor) |
| Ortalama dengeli doğruluk v3'ten düşük değil | ❌ (-0,023) |
| Hiçbir üründe AUROC düşüşü 0,02'den fazla değil | ❌ (ızgara -0,050) |

**Karar:** aday terfi etmedi; v3 (v3.2 kaydı) etkin model olarak kalıyor. Final test açılmadı.

## 4. Yorum

- **Fark küçük ve gürültü düzeyinde.** `dev_confirm`de ürün başına 2–12 sağlam görüntü var. Izgarada 4 sağlam × 10 kusurlu = 40 çift var; tek bir yanlış sıralanan çift AUROC'u 0,025 düşürür. Seçilen adayın ızgaradaki 0,05 düşüşü iki çifte karşılık gelir. Kapsülde (5 sağlam) tek bir fazladan yanlış alarm özgüllüğü 0,2 düşürür.
- **Tavan etkisi:** v3 `dev_search`te zaten 0,989, `dev_confirm`de 0,988. 15 ürünün 10'unda iki model de 1,000'a yakın; kazanılacak alan yalnız 4–5 üründe ve oradaki örnek sayısı çok küçük.
- **Daha büyük girdi ve ensemble belirgin kazanç getirmedi.** 448 piksel ve ensemble ortalamada en üstte ama 0,002 içinde. Hız maliyeti 2–4 kat.
- **Ön kayıt işe yaradı:** `dev_search` ortalamasına bakıp en iyiyi alsaydık bile (448/%10 ya da ensemble), aradaki fark doğrulama verisinin gürültüsünden küçük olurdu. Kural, gürültüye dayalı bir "iyileşme" iddiasını engelledi.

## 5. Literatürle karşılaştırma (dikkatle)

- PatchCore makalesi MVTec AD'de görüntü düzeyinde %99,1 (tek omurga) ve %99,6 (ensemble) AUROC raporlar. Bizim `dev_search` / `dev_confirm` ortalamalarımız 0,988–0,992 aralığında, yani aynı düzeyde.
- Final ortalamamız (v3, 0,979) daha düşük. Final kümesi MVTec test kümesinin ~%40'ı (688 / 1.725) ve ürün başına çok az sağlam görüntü var (diş fırçası: 5 sağlam, 12 kusurlu; tek yanlış sıralama ≈ 0,017). Bu nedenle birebir karşılaştırma yapılamaz.
- **EfficientAD** çalıştırılmadı: GPU ve eğitim gerektirir; makalenin 2 ms ve 600+ görüntü/sn rakamları GPU ölçümüdür. Tezde "gelecek çalışma" olarak, ölçülmemiş diye işaretli yer alır.

## 6. Kategori başına eşik

Görev listesindeki "kategori başına eşik" adımı zaten uygulanıyor: her ürünün kendi `dev_search` Youden eşiği var (DEC-010; `configs/models/registry.json` → `v3.2.thresholds`). Global eşik kullanılmıyor.
