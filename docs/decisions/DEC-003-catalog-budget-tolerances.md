# DEC-003 — Eylem kataloğu, EfficientAD adım sayısı, bütçe, toleranslar ve matris kapsamı

- **Durum:** Kabul edildi · 2026-11-12 · S3 çıkış kapısı (needs §22 Hafta 6, §25 "Aday katalog, bütçe ve toleranslar")
- **Girdi:** S3 Colab koşuları (T4, seed 0; yalnız `dev_search`). Ana koşular `sprint3_main_seed0`, pilot `sprint3_pilot_capsule_seed0` (capsule).
  - Pilot tablosu: [`docs/scrum/sprint-3/pilot_costs.csv`](../scrum/sprint-3/pilot_costs.csv). Notebook çıktısından aktarıldı; sayılar 4 ondalık basamağa yuvarlı. PatchCore yapılandırma anahtarları yerelde yeniden hesaplanarak Colab çıktısıyla birebir eşleştirildi.
- **Sonuç görülme durumu:** Katalog içeriği, adım seçim kuralı ve toleranslar pilottan önce yazılmıştır. Pilot yalnız maliyetleri ve kuralın girdisini sağladı. Bu kararlar `dev_confirm` ve final test görülmeden alınmıştır.

## 1. EfficientAD adım sayısı: 10 000

**Kural** (`d299e14` commit mesajında, sonuçlardan önce kaydedildi): capsule `dev_search`'te {2500, 5000, 10000} içinden, temiz AUROC'u ve ortalama dev AUROC'u 10 000 adımın en fazla 0,01 altında kalan en küçük adım sayısı seçilir.

| Adım | Temiz AUROC | Ort. dev AUROC | AUPRO | Fit (s) | GPU (s) | Kural |
|---:|---:|---:|---:|---:|---:|---|
| 2 500 | 0,5631 | 0,5084 | 0,6935 | 372 | 435 | ✗ (eşik 0,6289 / 0,5674) |
| 5 000 | 0,5202 | 0,5354 | 0,5629 | 735 | 799 | ✗ |
| 10 000 | 0,6389 | 0,5774 | 0,5570 | 1 536 | 1 605 | referans |

Seçim **10 000** adımdır; `EAD_BASE_STEPS` değişmez.

Capsule'da üç adım sayısında da EfficientAD zayıftır; %95 GA [0,46; 0,81] rastgele düzeyi kapsar. Makaledeki 70 000 adıma göre eksik eğitim olası bir açıklamadır. Bu kategori için ek ayar yapılmaz. Ayar hem bütçeyi aşar hem de sonuç güdümlü olurdu. Bulgu sınırlılık olarak raporlanır ([main_results](../scrum/sprint-3/main_results.md)).

## 2. Bütçe birimi ve bütçe

- **Birim:** Bir politika koşusu = politika × kategori × hedef koşul × seed. Bu, protokol §4'teki "politika/koşul/tekrar" tanımı ve §7'deki eşleştirilmiş istatistik birimi (kategori × bozulma × seed) ile tutarlıdır.
- **Önceki hata:** S3 fizibilite kodu üç kategoriyi tek bütçeye sığdırmaya çalışıyordu; düzeltildi (`5d22fa3`).
- **Bütçe:** Politika koşusu başına **en fazla 8 pahalı fit** ve **2 GPU-saat**. İkisinden önce dolan bağlayıcıdır. Bütçeden önbelleksiz sanal maliyet düşülür (needs §11.4).
- **Kapı:** Eylem seçilmeden önce dondurulmuş üst maliyet rezerve edilir, ardından gerçek maliyetle uzlaştırılır. Rezerve edilemeyen eylem aday dışı kalır; durma nedeni `budget_exhausted` olarak kaydedilir. Kural bütün politikalar için aynıdır.
- **Fizibilite** (`adapt feasibility`; güvenlik payı 1,5; üst maliyet = tam deney, yani fit + 7 koşulda değerlendirme):

| Aile | Deney üst (s) | Eylem ort. (s) | 8 fit en kötü | 8 fit beklenen | En kötüde fit | Karar |
|---|---:|---:|---:|---:|---:|---|
| PatchCore | 1 485 (flatfield) | 487 | 3,30 GPU-h | 1,08 GPU-h | 4 | Arama ailesi |
| EfficientAD | 2 407 | 2 407 | 5,35 GPU-h | 5,35 GPU-h | 2 | Arama dışı (§4) |

PatchCore'da beklenen koşu bütçeye sığar. Yalnız flatfield'dan oluşan en kötü durum 4 fit'te bütçeyi doldurur. Bu, kapının kendisi tarafından adil biçimde yönetilir; bütçe büyütülmez.

## 3. Eylem kataloğu `actions_v1` (dondurulmuş)

- **Dosya:** [`configs/action_catalog_v1.json`](../../configs/action_catalog_v1.json)
- **SHA-256:** `b5df796434d6506558e4494048c9877a3bfc244c9937affe0cb893b5f977e8ea`
- **Pilot referansı:** `sprint3_pilot_capsule_seed0`
- **Komut:** `adapt freeze-catalog --pilot-csv docs/scrum/sprint-3/pilot_costs.csv --out configs/action_catalog_v1.json --pilot-ref sprint3_pilot_capsule_seed0 --family patchcore`
- **İçerik:** 10 eylem.
  - D: `d_illum_gain`, `d_illum_flatfield`, `d_aug_photometric`, `d_resize_320`
  - M: `m_pc_coreset_001`, `m_pc_coreset_025`, `m_pc_neighbors_3`
  - A: `a_quality_profile`, `a_error_subgroups`
  - `stop`
  
  Üst maliyetler, pilotta ölçülen en kötü maliyetin 1,5 katıdır.
- **Çıkarılanlar:** `m_ead_medium` ve `m_ead_steps_long`. Yalnız EfficientAD'ye uygulanırlar ve EfficientAD arama dışıdır (§4). Bu nedenle ölçülmediler (pilot aşama B koşulmadı). Çıkarma kararı maliyete dayanır, kalite sonucuna dayanmaz. Aday tanımları kodda (`build_catalog_v1`) durur.
- **flatfield maliyeti:** FFT'li arka plan hesabı (`5d22fa3`) çıktıyı değiştirmez ve yerelde yaklaşık 1,5–2 kat hızlıdır. Dondurulmuş üst maliyet eski ölçümden (990 s) gelir; yeni kod için güvenli bir üst sınırdır. Yeniden ölçülmedi.
- **Değiştirme:** Katalog değişirse yeni sürüm (`actions_v2`) ve yeni DEC kaydı gerekir.

## 4. Matris kapsamı

- **Arama ekseni (E1–E4, B0–B6):** model ailesi **PatchCore**; 3 kategori × 4 hedef koşul (temiz, aydınlatma, blur, çözünürlük) × 3 seed.
- **EfficientAD**, needs §12.2'deki ikinci CV ailesidir ve AC-04'ün gereğidir. **E0 referansı** olarak koşar: adaptasyon yok, 3 kategori × 7 dev koşulu × 3 seed. Final değerlendirmeye aynı protokolle girer. Seed 0 tamamdır; seed 1–2 için tahmini maliyet 6 × 1 605 s ≈ 2,7 GPU-saattir.
- **Gerekçe:** needs §12.2'ye göre "pahalı model geçişleri pilotla bütçelenir". Pilot, 2 GPU-saatlik bütçede EfficientAD'yle en fazla 2 fit yapılabildiğini gösterdi. Bu, aramayı anlamsız kılar. Kapsam düşürmesi deneylerden önce kaydedilir (needs §22). Tezdeki "iki aile" iddiası E0 ve dayanıklılık karşılaştırmasıyla sınırlanır; D-BADE kazanımları yalnız PatchCore için iddia edilir.
- **Gerçek hesap ve önbellek:** Fit hedef koşula ve politikaya bağlı değildir (bir deney 7 koşulun tamamını değerlendirir). Bu yüzden ortak önbellek anahtarı yapılandırma × kategori × seed'dir (needs §11.4).
  - PatchCore yapılandırma uzayı 3 × 2 × 2 × 3 × 2 = 72 olduğundan benzersiz deney sayısının **katı üst sınırı** 72 × 3 × 3 = 648 deneydir. Ortalama 325 s ile bu yaklaşık **58 GPU-saat** eder.
  - Önbelleksiz (naive) toplam 390 GPU-saattir. Bu yalnız sanal bütçe muhasebesidir, gerçek hesap değildir.
- **Kaynak:** Colab T4 ve gerektiğinde Kaggle (ADR-003). S5'te ilk olarak politikalar yalnız capsule'da doğrulanır (needs §12.2). Gerçek benzersiz fit sayısı oradan projekte edilir. Projeksiyon S5'in kaynağını aşarsa kapsam düşürme ana deneylerden önce yeni bir DEC ile kaydedilir. Asgari matris (needs §12.2: 3 kategori, 3 bozulma türü, ≥3 seed, B1–B6) korunur; düşürme önce ikinci veri setinden (PB-42) yapılır.

## 5. Kabul ve durma toleransları (protokol §4)

| Parametre | Değer | Gerekçe |
|---|---|---|
| Minimum geliştirme kazanımı | 0,005 AUROC | dev_search'te AUROC çözünürlüğü 1/(P·N): capsule 44 kusur × 9 normal → 0,0025; metal_nut 37 × 9 → 0,0030; tile 33 × 13 → 0,0023. 0,005, en az iki sıralama çiftinin değişmesi demektir; tek çift oynamasını kazanım saymaz. Bootstrap GA genişliği (capsule PatchCore 0,07) bunun çok üstündedir. Eşik anlamlılık değil mühendislik eşiğidir (needs §11.4); aşırı uyuma karşı koruma `dev_confirm` tek kullanımıdır. |
| Temiz koşul gerileme toleransı | ≤ 0,01 mutlak AUROC | needs §11.4 önerisi; yaklaşık 4 sıralama çifti. Pilotta temiz AUROC eylemlerle −0,028 … +0,018 aralığında oynadı. Tolerans `m_pc_neighbors_3` (−0,028) gibi gerilemeleri ayırt eder. |
| Lokalizasyon koruması | AUPRO düşüşü ≤ 0,02 | Lokalizasyonu bozan kabulleri önler. AUPRO yalnız maskeli kusurlarda hesaplanır, bu yüzden görüntü AUROC'undan daha gürültülüdür; tolerans iki katı seçildi. |
| Ardışık kazanımsız deney sonrası durma | 3 | needs §11.4. |
| Pratik eşdeğerlik marjı (protokol §7) | 0,01 AUROC | Temiz gerileme toleransıyla aynı ölçek. Fark GA'sı tamamen ±0,01 içindeyse yöntemler pratikte eşdeğer sayılır. |

Toleranslar her kategoride aynıdır. Kategoriye özel ayar sonuç güdümlü olurdu.

## 6. Token bütçesi: ertelendi (S4)

Ajanlar S4'te kurulacağından token tüketimi henüz ölçülemez. Token bütçesi, S4'teki ajan pilotunda (prompt registry ve CAG ile, ADR-011) ölçülür. S5 protokol dondurmasından önce yeni bir DEC ile sabitlenir. `llm_input_tokens` ve `llm_output_tokens` ayrı bütçe kalemleridir (ADR-009). LLM'siz politikalar (B0, B1, B2, B6) için token bütçesi sıfırdır.

## Etkilenen belgeler
- [`docs/protocol.md`](../protocol.md) §4, §5, §7: değerler ve bu kayda bağlantı.
- [`ADR-010`](ADR-010-efficientad-training.md): 10 000 adım teyit edildi.
- Backlog: PB-23 kapandı; PB-31/32'nin kapsamı §4'e göre.
