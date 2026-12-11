# DEC-014: v3 Modelinin Kapsül, Fayans ve Fermuarda Final Ölçümü (Ön Kayıt)

- **Tarih:** 11 Aralık 2026
- **Durum:** Kabul edildi. **Hiçbir ölçüm yapılmadan önce** yazıldı ve commit edildi.
- **Karar veren:** Ürün sahibi ("Ön kayıtla bir kez çalıştır"; 15 kategorinin tamamında final sonucu).
- **İlgili kararlar:**
  - [DEC-008](DEC-008-final-evaluation-protocol.md): bu üç ürünün final testi v1 ile bir kez açıldı;
  - [DEC-010](DEC-010-inspection-model-v3-preregistration.md): v3 modeli ve eşik kuralı; bu üç ürünün v3 eşikleri burada dev_search'te seçildi;
  - [DEC-013](DEC-013-final-v4-nine-categories-preregistration.md): aynı ölçüm altyapısı.

## Amaç

Dondurulmuş v3 modelinin (PatchCore 256) başarısını kapsül, fayans ve fermuarda final testte **bir kez** ölçmek. Böylece 15 MVTec AD ürününün tamamında v3 final sonucu olur.

## Bu ölçüm neden ayrı bir karardır (açık beyan)

- Bu üç ürünün final görüntüleri **daha önce bir kez görüldü**: DEC-008'de v1 modeli (MobileNetV3 + patch-NN) bu görüntülerde ölçüldü ve sonuçları raporlandı (`final_v1.md`).
- v3 bu görüntülerde **hiç** ölçülmedi. v3'ün yapılandırması ve bu üç ürünün eşikleri DEC-010'da (17 Kasım 2026) yalnız `dev_search` kullanılarak seçildi ve o tarihten beri değişmedi. Final görüntüleri hiçbir seçimde ya da ayarda kullanılmadı.
- Yine de aynı final görüntülerine ikinci bir modelle bakmak, "her final görüntüsü bir kez" kuralının dışındadır. Bu yüzden:
  - sonuç **"ikinci değerlendirme: aynı final görüntüleri, farklı ve önceden dondurulmuş model"** diye etiketlenir;
  - v1'in DEC-008 sonuçları değişmez ve yan yana gösterilir;
  - toplu tablolarda bu üç ürün ayrı işaretlenir; 12 ürünlük ön kayıtlı ortalama (DEC-010 + DEC-013) ayrıca korunur.

## Kurallar (DEC-010 / DEC-013 ile birebir aynı)

1. **Model:** `pc256`, değişiklik yok. Aday araması, yeni yapılandırma ya da ürüne özel ayar yapılmaz.
2. **Banka:** Her ürünün `train` bölmesinden kurulur; demo görüntüleri hariç tutulur. Banka anahtarı pakete yazılır.
3. **Eşik:** DEC-010'da `dev_search`'te seçilen Youden eşiği (`reports/model_search/v3_search.json`, `configs/models/registry.json` v3.1 ile aynı): kapsül 0,4445 · fayans 0,7368 · fermuar 0,4981. İkincil eşik: normal referansın en yüksek skoru.
4. **Paket:** `configs/protocol/final_v5.json`'da dondurulur ve final açılmadan commit edilir.
5. **Final:** `final_test` bölmesi ayrı final alanından, manifest özeti doğrulanarak **bir kez** ölçülür. İkinci çalıştırma tekil kayıtla reddedilir.
6. **Raporlanan metrikler:** DEC-013 ile aynı: AUROC, AUPRC (%95 GA), doğruluk, dengeli doğruluk (%95 GA), kesinlik, duyarlılık, özgüllük, F1, karışıklık matrisi, "hep kusurlu" taban doğruluğu, kusur türüne göre yakalama oranı.

## Dürüstlük kuralları

- Sonuç ne çıkarsa çıksın raporlanır; eşik ya da model sonradan değiştirilmez.
- v1 ile v3 karşılaştırması bu üç üründe "aynı görüntüler, iki model" olarak sunulur; v3 lehine bir seçim yanlılığı iddiası olmadığı açıkça yazılır (v3 bu görüntüleri görmeden donduruldu), ama görüntülerin ikinci kez kullanıldığı da gizlenmez.
