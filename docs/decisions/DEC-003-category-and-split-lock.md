# DEC-003: Ana kategori seçimi ve split kilidi

- **Durum:** Kabul edildi · 15 Kasım 2026
- **Karar veren:** Ürün sahibinin onayıyla (sıradaki iş planı)
- **Etkilenen gereksinimler:** needs §5.1, §5.3, §12.2, §25 ("İlk kategori ve kusur kapsamı", "Anormal geliştirme etiketi rejimi")

## Sonuç görülmeden mi? (şeffaflık)

Kısmen. Bu karardan **önce** görülen tek model çıktısı, 6 demo görüntüsündeki duman testi skorlarıydı (Sprint 2 ara teslimi). Orada capsule çatlağı normal referans aralığının içinde kalmıştı (oran 0,94); yani capsule görülen en **zayıf** sonuçtu. Seçim aşağıdaki önceden tanımlanmış ölçütlerle yapıldı ve bu skorlar ölçütlere girmedi. Hiçbir geliştirme veya final metriği (AUROC vb.) hesaplanmadan önce karar verildi.

## Ölçütler (sırayla uygulanır)

| # | Ölçüt | Gerekçe |
|---|---|---|
| 1 | Resmi eğitim kümesinde en az **100 normal** görüntü | Normal banka 90 + referans 10 görüntü kullanır |
| 2 | Tezin hedef türlerinden en az biri (çatlak veya deformasyon) **maskeyle** var | needs §5.1: hedef türleri ölçülebilir olmalı |
| 3 | `dev_confirm` bölmesinde en az **5**, `final_test` bölmesinde en az **8** normal görüntü | AUROC için iki sınıf da yeterli sayıda gerekli |
| 4 | Kalanlar arasında **iki hedef türü birlikte** taşıyan kategori ana kategoridir; yoksa toplam hedef örneği en çok olan | Hedef kapsamını en geniş tutmak |

## Uygulama (veri: `split_draft_v0`, 15 kategori)

| Kategori | Normal eğitim | Çatlak | Deformasyon | dev_confirm normal | final normal | Sonuç |
|---|---:|---:|---:|---:|---:|---|
| toothbrush | 60 | 0 | 0 | 2 | 5 | ✕ ölçüt 1 |
| bottle, carpet, screw, wood | ≥209 | 0 | 0 | – | – | ✕ ölçüt 2 |
| metal_nut | 220 | 0 | 25 | 4 | 9 | ✕ ölçüt 3 |
| grid | 264 | 0 | 12 | 4 | 8 | ✕ ölçüt 3 |
| **capsule** | 219 | **23** | **20** | 5 | 9 | ✓ **iki hedef türü birlikte** |
| hazelnut, pill, tile | ≥230 | 17–26 | 0 | 5–8 | 9–16 | ✓ (tek tür) |
| cable, leather, transistor, zipper | ≥213 | 0 | 10–17 | 6–12 | 13–24 | ✓ (tek tür) |

## Karar

1. **Ana kategori: `capsule`.** Ölçüt 4'ü karşılayan tek kategori (23 çatlak + 20 "squeeze" deformasyonu, hepsi maskeli).
2. **İkincil kategoriler (kaynak pilotu uygun olursa, needs §12.2): `tile` ve `zipper`.**
   - `tile`: doku kategorisi, çatlak hedefi var. Aynı sayıda hedef örneği olan `leather` ile eşitlikte, tezin birincil hedefi çatlak olduğu için seçildi.
   - `zipper`: nesne kategorisi, en çok deformasyon örneği onda (16).
3. **Split kilitlenir:** `split_draft_v0` → `manifests/split_v1.json`. Kilitli dosya içerik özetini taşır; sonradan değiştirilirse yüklenmez.
4. **Final test erişimi:**
   - Ham veri (`data/raw`) değiştirilmez.
   - Araştırma tarafındaki kod (ajanlar, görsel model, API) final test görüntülerine ve maskelerine kod kapısıyla erişemez (`SPLIT_VIOLATION`).
   - Final test görüntüleri ve maskeleri, proje dışındaki değerlendirme alanına (`ADAPT_FINAL_ROOT`, bu bilgisayarda `C:/adapt-final/v3`; aynı klasörün üst dizinindeki eski v2 dosyalarına dokunulmaz) manifestle kopyalanır.
5. **Etiket rejimi:**
   - Normal banka yalnız `train` bölmesindeki normal görüntülerden kurulur.
   - Kusurlu etiketler yalnız `dev_search` ve `dev_confirm` bölmelerinde ölçüm için kullanılır.
   - Bu nedenle yöntem "tam etiketsiz" diye adlandırılmaz (needs §5.3).

## Sınırlılıklar

- Bu seçim resmi MVTec AD protokolünden sapar: resmi test kümesinden geliştirme örnekleri ayrılmıştır. Sonuçlar resmi leaderboard sayılarıyla doğrudan karşılaştırılamaz.
- Kod kapısı, bu projenin kodunun final test dosyalarını okumasını engeller. İşletim sistemi düzeyinde bir erişim engeli değildir: dosyalar `data/raw` içinde fiziksel olarak durmaya devam eder (tam veri setini projede tutma kararı, DEC-001).
