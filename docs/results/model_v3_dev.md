# Muayene Modeli v3: Geliştirme Sonuçları (DEC-010)

> **Bu bir geliştirme ölçümüdür, final sonucu değildir.** Yalnız `dev_search` (seçim ve eşik) ve `dev_confirm` (rapor) kullanıldı; `final_test`'e dokunulmadı. Kurallar sonuçtan önce yazıldı: [DEC-010](../decisions/DEC-010-inspection-model-v3-preregistration.md) (commit `50bfe58`).

- Veri: MVTec AD (Bergmann vd., CVPR 2019), kilitli `split_v1` · Güncelleme: 2026-11-17T10:00:57+00:00
- Metrik sözlüğü:
  - **AUROC:** eşiksiz ayırma gücü (1 = kusursuz, 0,5 = yazı-tura);
  - **dengeli doğruluk:** (duyarlılık + özgüllük) / 2;
  - **duyarlılık:** kusurluların yakalanan oranı;
  - **özgüllük:** sağlamlara 'sağlam' deme oranı.

## 1. Aday seçimi (dev_search, DEC-010 §3)

| Aday | Kapsül | Fayans | Fermuar | Vida | Hap | Ahşap | **Ortalama** | ms/görüntü |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| v1 MobileNetV3 (mevcut) | 0,852 | 0,956 | 0,947 | 0,662 | 0,771 | 0,971 | **0,860** | 55 |
| PatchCore 224 | 0,998 | 1,000 | 0,995 | 0,863 | 0,956 | 0,989 | **0,967** | 194 |
| PatchCore 256 ✅ | 0,998 | 0,996 | 0,994 | 0,949 | 0,969 | 0,989 | **0,982** | 250 |
| PatchCore 320 | 1,000 | 0,998 | 0,998 | 0,982 | 0,948 | 0,983 | **0,985** | 336 |

**Seçilen:** PatchCore 256. Gerekçe: en yüksek ortalama dev_search AUROC 0.9849; 0.005 içindeki adaylardan en hızlısı (küçük girdi).

## 2. v1 MobileNetV3 (mevcut): dev_confirm (ayarlamada kullanılmadı)

Eşik: dev_search'te dengeli doğruluğu en yüksek yapan skor (Youden).

| Ürün | AUROC [%95 GA] | Dengeli doğruluk [%95 GA] | Doğruluk | Kesinlik | Duyarlılık | Özgüllük | F1 | TP/FN/FP/TN | "Hep kusurlu" doğruluğu |
|---|---|---|---:|---:|---:|---:|---:|---|---:|
| Kapsül | 0,695 [0,38–0,95] | %67,6 [%47,6–%90,0] | %84,6 | %87,0 | %95,2 | %40,0 | 0,909 | 20/1/3/2 | %80,8 |
| Fayans | 0,992 [0,95–1,00] | %97,1 [%91,2–%100,0] | %95,8 | %100,0 | %94,1 | %100,0 | 0,970 | 16/1/0/7 | %70,8 |
| Fermuar | 0,978 [0,91–1,00] | %89,1 [%80,4–%97,8] | %82,8 | %100,0 | %78,3 | %100,0 | 0,878 | 18/5/0/6 | %79,3 |
| Vida | 0,730 [0,49–0,93] | %59,2 [%40,5–%77,8] | %57,6 | %82,4 | %56,0 | %62,5 | 0,667 | 14/11/3/5 | %75,8 |
| Hap | 0,807 [0,56–1,00] | %72,9 [%49,3–%94,6] | %81,8 | %92,3 | %85,7 | %60,0 | 0,889 | 24/4/2/3 | %84,8 |
| Ahşap | 0,958 [0,81–1,00] | %70,8 [%45,8–%95,8] | %81,2 | %84,6 | %91,7 | %50,0 | 0,880 | 11/1/2/2 | %75,0 |

## 3. PatchCore 256: dev_confirm (ayarlamada kullanılmadı)

Eşik: dev_search'te dengeli doğruluğu en yüksek yapan skor (Youden).

| Ürün | AUROC [%95 GA] | Dengeli doğruluk [%95 GA] | Doğruluk | Kesinlik | Duyarlılık | Özgüllük | F1 | TP/FN/FP/TN | "Hep kusurlu" doğruluğu |
|---|---|---|---:|---:|---:|---:|---:|---|---:|
| Kapsül | 0,971 [0,89–1,00] | %90,0 [%70,0–%100,0] | %96,2 | %95,5 | %100,0 | %80,0 | 0,977 | 21/0/1/4 | %80,8 |
| Fayans | 1,000 [1,00–1,00] | %100,0 [%100,0–%100,0] | %100,0 | %100,0 | %100,0 | %100,0 | 1,000 | 17/0/0/7 | %70,8 |
| Fermuar | 1,000 [1,00–1,00] | %100,0 [%100,0–%100,0] | %100,0 | %100,0 | %100,0 | %100,0 | 1,000 | 23/0/0/6 | %79,3 |
| Vida | 0,985 [0,94–1,00] | %91,8 [%77,2–%100,0] | %93,9 | %96,0 | %96,0 | %87,5 | 0,960 | 24/1/1/7 | %75,8 |
| Hap | 0,914 [0,72–1,00] | %84,6 [%64,6–%98,2] | %87,9 | %96,2 | %89,3 | %80,0 | 0,926 | 25/3/1/4 | %84,8 |
| Ahşap | 0,979 [0,88–1,00] | %95,8 [%87,5–%100,0] | %93,8 | %100,0 | %91,7 | %100,0 | 0,957 | 11/1/0/4 | %75,0 |

## 4. İkincil eşik: yalnız normal görüntülerden (kusur görmeden)

| Ürün | Eşik | Dengeli doğruluk | Duyarlılık | Özgüllük |
|---|---:|---:|---:|---:|
| Kapsül | 0,485 | %82,9 | %85,7 | %80,0 |
| Fayans | 0,633 | %100,0 | %100,0 | %100,0 |
| Fermuar | 0,476 | %100,0 | %100,0 | %100,0 |
| Vida | 0,567 | %89,8 | %92,0 | %87,5 |
| Hap | 0,723 | %75,0 | %50,0 | %100,0 |
| Ahşap | 0,606 | %75,0 | %100,0 | %50,0 |

## 5. Okuma notları

- Geliştirme bölmelerinde sağlam görüntü azdır (4–17). Özgüllük ve dengeli doğruluk aralıkları bu yüzden geniştir.
- "Hep kusurlu" sütunu, her görüntüye kusurlu diyen bir modelin alacağı düz doğruluktur. Düz doğruluk bu değerin üstünde değilse anlamlı değildir.
- capsule, tile ve zipper için final sonuçları (`final_v1`, v1 modeli) değişmez. Buradaki sayılar geliştirme doğrulamasıdır.
- Yeniden üretmek: `uv run python scripts/model_search_v3.py` ve `uv run python scripts/render_model_search.py`.
