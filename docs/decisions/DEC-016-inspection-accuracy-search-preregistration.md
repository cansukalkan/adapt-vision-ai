# DEC-016: Muayene Doğruluğunu Artırma Araması (Ön Kayıt)

- **Tarih:** 12 Aralık 2026
- **Durum:** Kabul edildi. Aday listesi, seçim kuralı ve terfi kuralı **hiçbir aday ölçülmeden önce** yazıldı ve commit edildi.
- **Karar veren:** Ürün sahibi (Öncelik 5: "kolaydan zora: girdi boyutu, kategori başına eşik, coreset ve k-NN ızgarası yalnız dev_search üzerinde, backbone ensemble, EfficientAD gelecek çalışma").
- **İlgili kararlar:** [DEC-010](DEC-010-inspection-model-v3-preregistration.md) (v3 seçimi, eşik kuralı), [DEC-013](DEC-013-final-v4-nine-categories-preregistration.md) ve [DEC-014](DEC-014-final-v5-capsule-tile-zipper-v3-preregistration.md) (v3 final ölçümleri).

## Amaç

Etkin model v3 (PatchCore, WideResNet-50-2, girdi 256, coreset %10, en yakın komşu k = 1) 15 üründe final ortalama AUROC 0,979 verdi. Literatürde PatchCore MVTec AD'de görüntü düzeyinde %99,1 (tek omurga) ve %99,6'ya (omurga ensemble'ı, 320 piksel) kadar AUROC raporlar (Roth vd., CVPR 2022). Bu karar, farkı kapatabilecek adayları **yalnız geliştirme verisinde** sınamanın kurallarını sabitler.

**Karşılaştırma uyarısı (sonuçtan bağımsız yazıldı):** Literatür rakamları MVTec AD test kümesinin tamamındadır. Bizim final kümemiz o test kümesinin yaklaşık %40'ıdır (1.725 görüntünün 688'i). Ürün başına sağlam görüntü sayısı 5–24'tür; örneğin diş fırçasında 5 sağlam ve 12 kusurlu görüntü vardır ve tek bir yanlış sıralama AUROC'u yaklaşık 0,017 düşürür. Bu yüzden rakamlar birebir kıyaslanamaz; tez bunu açıkça yazar.

## Kurallar

### 1. Veri

- Banka: her ürünün `train` bölümü (demo görüntüleri hariç), v3 ile aynı banka / referans ayrımı.
- **Seçim yalnız `dev_search`'te.** `dev_confirm` yalnız seçilen aday için **bir kez** ölçülür ve seçime geri beslenmez.
- **Final test bu kararla açılmaz.** Seçilen model finalde ölçülecekse bu ayrı bir ön kayıt ve ürün sahibinin onayını gerektirir. Final görüntülerinin v3 ile zaten görüldüğü ("ikinci değerlendirme") orada açıkça yazılır.
- Adaylar **15 ürünün hepsinde** ölçülür. Zayıf ürünlerin final sonucuna (ör. diş fırçası 0,817) bakılarak yalnız o ürünlere özel bir aday ya da ayar seçilmez; böylece final bilgisi seçime sızmaz.

### 2. Aday listesi (kolaydan zora)

| Grup | Aday | Değişen |
|---|---|---|
| A. Girdi boyutu | 256 (v3), 320, 448 | WideResNet-50-2, coreset %10, k = 1 |
| B. Kategori başına eşik | — | Zaten uygulanıyor: her ürünün kendi Youden eşiği (`dev_search`). Global eşik kullanılmıyor; değişiklik yok. |
| C. Coreset ve k-NN ızgarası | coreset {%1, %10} × k {1, 3, 9} | A'daki her boyut için. Banka üst sınırı v3'teki gibi 20.000 patch. k: patch skorunun bankadaki en yakın k komşuya ortalama uzaklığı (k = 1 v3'ün kendisi). |
| D. Omurga ensemble'ı | WideResNet-101-2 + ResNeXt-101 (32×8d) + DenseNet-201, girdi 320, coreset %1 | Roth vd.'nin ensemble ayarı. Her omurga kendi bankasını kurar; görüntü skoru, her omurganın skorunun kendi referans skorlarıyla z-normalize edilip ortalamasıdır. ResNet türlerinde `layer2 + layer3`, DenseNet'te `denseblock2 + denseblock3`. k ∈ {1, 3, 9}. |
| E. EfficientAD | **çalıştırılmaz** | GPU ve eğitim gerektirir; makaledeki 2 ms / 600+ görüntü/sn rakamları GPU ölçümüdür. Tezde "gelecek çalışma / karşılaştırma satırı" olarak, ölçülmemiş diye işaretli yer alır. |

Toplam: A×C = 3 boyut × 2 coreset × 3 k = 18 tek omurga adayı; D = 3 ensemble adayı (k).

Not: D CPU'da yavaştır. Süre beklenenden çok uzarsa (ör. 12 saati aşarsa) D, 15 ürünün hepsinde değil **`dev_search` ortalamasına göre** en zayıf 5 üründe çalıştırılır ve bu, sonuçta "kısmi" diye işaretlenir. Bu yedek kural ölçümden önce yazıldı.

### 3. Seçim kuralı (`dev_search`)

1. Her aday için ürün başına `dev_search` AUROC'u ölçülür; birincil ölçü **15 ürünün ortalama AUROC'u**.
2. **Tek bir yapılandırma** seçilir (bütün ürünlerde aynı). Gerekçe: `dev_search`'te ürün başına 5–24 sağlam görüntü var; ürün başına ayrı yapılandırma seçmek bu küçük kümelere aşırı uyum riski taşır. Ürün başına en iyi aday yalnız keşifsel olarak raporlanır.
3. Ortalaması en yüksek adaydan en çok **0,002** gerideki adaylar eşit sayılır; eşitler arasında **en hızlı** olan (görüntü başına ms) seçilir.
4. Seçilen aday v3 (`pc256`, k = 1) ise değişiklik yapılmaz.
5. Eşikler: seçilen yapılandırmada her ürün için `dev_search` Youden eşiği (DEC-010 ile aynı kural).

### 4. Doğrulama ve terfi kuralı (`dev_confirm`, bir kez)

Seçilen aday `dev_confirm`'de bir kez ölçülür ve v3 ile eşleştirilmiş olarak karşılaştırılır (ürün başına AUROC, dengeli doğruluk; ürünler üzerinde bootstrap %95 GA).

Seçilen aday, ancak şu üç koşulun hepsi sağlanırsa etkin model (v4) olarak terfi eder:
- 15 ürünün `dev_confirm` ortalama AUROC'u v3'ten **yüksek**;
- `dev_confirm` ortalama dengeli doğruluğu v3'ten **düşük değil**;
- hiçbir ürünün `dev_confirm` AUROC'u v3'e göre **0,02'den fazla düşmüyor**.

Koşullar sağlanmazsa v3 etkin kalır ve sonuç olduğu gibi raporlanır.

### 5. Raporlama

- Bütün adayların `dev_search` tablosu (ürün başına ve ortalama, görüntü başına süre) seçimden bağımsız olarak yayımlanır.
- Kazanç çıkmazsa ya da ensemble beklenen farkı kapatmazsa bu da yazılır.
- Daha önce görülmüş geliştirme sonuçları (açık beyan): Öncelik 3'te `pc320` ve `pc448` 6 üründe `dev_confirm`'de ölçülmüştü (AUROC 0,992 / 0,986). Bu yüzden seçim `dev_search`'e dayanır ve `dev_confirm` yalnız seçilen aday için kullanılır.
