# Veri Kartı

**Sürüm:** 0.1 (taslak) · **Tarih:** 2026-11-10 · **Sahip:** Veri sorumlusu (PO)

## 1. Kaynak envanteri

| Kaynak | Rol | Lisans | Erişim | Durum |
|---|---|---|---|---|
| MVTec AD [S1] | Ana benchmark | **CC BY-NC-SA 4.0** (paketteki `license.txt` ve `readme.txt` ile teyit edildi; © 2019 MVTec Software GmbH; ticari olmayan kullanım) | Resmi sayfa, lisans kabulü | **Edinildi** 2026-11-10 · arşiv `mvtec_anomaly_detection.tar.xz` (5 264 982 680 bayt) SHA-256 `cf4313b13603bec67abb49ca959488f7eedce2a9f7795ec54446c649ac98cd3d` · konum `ADAPT_DATA_ROOT/raw/mvtec_ad/` |
| VisA [S2] | İkinci alan (SHOULD) | Veri CC BY 4.0; kod lisansı ayrı | Resmi depo | Sprint 6'da değerlendirilecek |
| MVTec AD 2 [S3] | Opsiyonel dış değerlendirme | Resmi koşullar | Resmi sayfa | Kapsam dışı (şimdilik) |
| Sentetik bozulmalar | Kontrollü stres | Proje üretimi | — | Sprint 3 |

Kaynağı veya lisansı bilinmeyen veri yayın paketine girmez (needs §6.1). Ham veri ve lisans dosyası `ADAPT_DATA_ROOT/raw/` altında değiştirilmeden saklanır.

## 2. MVTec AD yapısı (beklenen)

15 kategori (10 nesne, 5 doku). Her kategoride `train/good` (yalnız normal), `test/good` ve `test/<kusur_tipi>`, piksel maskeleri `ground_truth/<kusur_tipi>/*_mask.png`.

**Ölçülen (2026-11-10, `adapt scan-mvtec`):** 6612 PNG = 3629 eğitim (normal) + 1725 test (467 normal, 1258 anormal) + 1258 maske; tüm kategorilerde maske kapsamı 1,0. Ayrıntı: [`data_coverage_mvtec.md`](data_coverage_mvtec.md). Atıf için readme ayrıca CVPR 2019 sürümünü gösterir (Bergmann, Fauser, Sattlegger, Steger).

**Seçilen ana kategoriler:** `tile`, `capsule`, `metal_nut` — gerekçe [DEC-001](decisions/DEC-001-category-selection.md).

## 3. Hedef kusur kapsam matrisi (needs §5.1)

| Hedef | Gereken etiket | MVTec AD'de durum | Karar |
|---|---|---|---|
| Çatlak | Görüntü etiketi + maske | **Teyit edildi:** `crack` tipi capsule, hazelnut, pill, tile'da; maskeli | Seçilenlerde tile/crack, capsule/crack → `crack` adayı (adlandırma düzeyinde) |
| Korozyon | Uzman doğrulamalı sınıf/maske | **Yok** (tarama: hiçbir kategoride rust/corrosion/oxid tipi yok); `color` tipleri korozyon sayılmaz | Korozyon iddiasından çekinme; R01 gerçekleşti |
| Deformasyon | Sınıf/maske veya referans geometri | **Teyit edildi:** bent/squeeze/fold tipleri 7 kategoride | Seçilenlerde capsule/squeeze, metal_nut/bent → görsel şekil anomalisi; fiziksel miktar yok |
| Diğer anomali | Normal/anormal + maske | Tüm kategoriler | Genel tespit/lokalizasyon (ana ölçülen görev) |

## 4. Kategori seçim kuralı (sonuç görülmeden, önceden kayıtlı)

Tarama raporuna göre 3 kategori şu sırayla seçilir; seçim ve gerekçe protokol §5'e yazılır:

1. **Maske kapsamı** ≥ 0,95 (piksel metrikleri için).
2. Dev/final ayrımına izin verecek **anormal örnek sayısı**: kusur tipi başına geliştirme ve final için en az birkaç örnek kalabilmeli (kesin eşik PB-13'te).
3. Hedef ontolojiyle **ilişki**: en az bir kategoride `crack` adayı, en az birinde `deformation` adayı.
4. **Çeşitlilik**: en az bir nesne ve bir doku kategorisi.
5. **Hesaplama maliyeti**: eşitlikte daha küçük eğitim kümesi/çözünürlük tercih edilir.

Bu kural model sonuçlarına bakılmadan uygulanır. Kurala bakmadan seçim değiştirilirse sapma olarak kaydedilir.

## 5. Bilinen sınırlılıklar

- Ekipman kimliği yok → grup kimlikleri hash/yakın benzerlik ile türetilecek; metadata sınırlılığı raporlanacak.
- Açık benchmark olduğu için ImageNet ön eğitim kontaminasyonu tamamen dışlanamaz (needs §5.3).
- Laboratuvar çekim koşulları gerçek fabrika koşullarını temsil etmez; saha genellemesi iddia edilmez.

## Harici ön eğitim varlıkları (Sprint 3)

| Varlık | Kaynak | Kullanım | Lisans / koşul |
|---|---|---|---|
| EfficientAD teacher ağırlıkları (`pretrained_teacher_small/medium.pth`) | Anomalib sürüm varlığı `efficientad_pretrained_weights.zip` | Donuk teacher (ADR-010) | Anomalib deposu Apache-2.0; ağırlıklar ImageNet üzerinde damıtılmış |
| Imagenette (`imagenette2`) | fast.ai | Yalnız EfficientAD ceza terimi; değerlendirilmez, dağıtılmaz | ImageNet alt kümesi; ticari olmayan araştırma koşulları |
| ResNet-18 ImageNet1K_V1 | torchvision | Drift için sabit encoder | torchvision (BSD-3) ağırlıkları; ImageNet koşulları |
| WideResNet-50-2 | timm / Anomalib | PatchCore backbone'u | ImageNet ön eğitimi |

Her koşu, kullanılan ağırlığın SHA-256'sını veya kimliğini `metrics.json` dosyasına yazar.

**S3 koşusunda doğrulanan SHA-256 değerleri** (Colab ASSETS hücresi, 2026-11-12):

| Dosya | SHA-256 |
|---|---|
| `pretrained_teacher_small.pth` | `a16ded54719674435576aee641152616a640dfc6dc2b83115dab6e226610ae7d` |
| `pretrained_teacher_medium.pth` | `f7356663c8e00ada12ae01fb8c8aad0a1de2f800f8eadf252a46d29bbdfdf718` |
| `imagenette2.tgz` (9 469 train görüntüsü) | `6cbfac238434d89fe99e651496f0812ebc7a10fa62bd42d6874042bf01de4efd` |
| ResNet-18 | torchvision `resnet18-f37072fd.pth` (dosya adındaki hash öneki) |
