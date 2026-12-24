# PatchCore: literatürdeki sonuçlar ve bu projenin sonuçları

- **Tarih:** 24 Aralık 2026
- **Amaç:** Projede kullanılan PatchCore tarzı modelin MVTec AD sonuçlarını, PatchCore'un orijinal makalesindeki ve bağımsız bir yeniden üretimdeki sonuçlarla karşılaştırmak.
- **Kaynaklar:** Her literatür sayısı kaynağın kendi tablosundan okundu; hangi tablodan geldiği her tablonun altında yazıyor. Bağlantılar ve künyeler: [patchcore_kaynaklar.md](patchcore_kaynaklar.md).
- **Projenin sayıları:** [results/final_v3_all.md](results/final_v3_all.md) (kilitli final, tek açılış) ve [results/metrics_extended.md](results/metrics_extended.md) (`dev_confirm`). Bu belge için final test yeniden açılmadı; kayıtlı sonuçlar kullanıldı.

## 1. Kısaca sonuç

| | Görüntü AUROC (I-AUROC), 15 ürün ortalaması |
|---|---:|
| PatchCore, orijinal makale (Roth vd., CVPR 2022), coreset %10 | %99,0 |
| PatchCore, orijinal makale, coreset %25 (makalenin ana sonucu) | %99,1 |
| PatchCore, orijinal makale, 3 omurgalı ensemble (en yüksek sonuç) | %99,6 |
| PatchCore, anomalib kütüphanesinin bağımsız yeniden üretimi (WRN-50) | %98,0 |
| **Bu proje, kilitli final testi** | **%97,9** |
| Bu proje, `dev_confirm` (ayarlamada kullanılmamış geliştirme bölmesi) | %98,8 |

- Projenin final sonucu, orijinal makalenin aynı ayarına (coreset %10) göre **1,1 puan geride**.
- Bağımsız yeniden üretimle (anomalib, %98,0) neredeyse aynı.
- Farkın çoğu tek üründen geliyor: diş fırçası (final testte yalnız 17 görüntü). Diş fırçası çıkarılınca proje ortalaması %99,1, makaleninki %98,9 (Bölüm 4).
- Proje bilerek daha hafif çalışıyor: GPU yok, özellik boyutu yarı yarıya (512 / 1024), merkez kırpma ve skor yeniden ağırlıklandırması yok.

**Önemli uyarı:** Sayılar aynı test görüntüleri üzerinde ölçülmedi. Makale MVTec AD'nin resmî test setinin tamamını (1.725 görüntü) kullanıyor. Proje bu test setini üç bölmeye ayırıyor ve sonucu yalnız kilitli final bölmesinde (688 görüntü) raporluyor (Bölüm 3). Bu yüzden tablo yan yana bir okuma sunar; "biri diğerinden kesin şu kadar iyi" diye okunmamalı.

## 2. Kurulum karşılaştırması

| | PatchCore makalesi (Roth vd., 2022) | anomalib yeniden üretimi | Bu proje (v3.2) |
|---|---|---|---|
| Omurga | WideResNet-50-2, ImageNet | WideResNet-50-2 | WideResNet-50-2, ImageNet (torchvision `IMAGENET1K_V1`) |
| Özellik katmanları | layer2 + layer3 | layer2 + layer3 | layer2 + layer3 |
| Yerel komşuluk | 3×3 patch | README'de ayrıca belirtilmiyor | 3×3 ortalama havuzlama |
| Özellik boyutu | 1024 | README'de belirtilmiyor | **512** |
| Girdi | 256'ya boyutlandır, **224 merkez kırp** | README'de belirtilmiyor | 256 × 256, **merkez kırpma yok** |
| Bellek bankası (coreset) | Yaklaşık açgözlü coreset, %25 / %10 / %1 | Coreset | Açgözlü coreset %10, en fazla 20.000 patch |
| Görüntü skoru | En uzak patch mesafesi + komşuluğa göre **yeniden ağırlıklandırma** (makale, Denklem 7) | Kütüphanenin uygulaması | En uzak patch'in en yakın normal patch'e mesafesi (yeniden ağırlıklandırma yok) |
| Komşu sayısı (k) | 1 | Kütüphanenin uygulaması | 1 |
| Donanım | GPU (faiss ile en yakın komşu araması) | README'de belirtilmiyor | **Yalnız CPU** (Intel Core Ultra 7 155H) |
| Eşik | Eşik yok; yalnız AUROC raporlanıyor | Eşik yok; AUROC ve F1 | Ürün başına eşik, `dev_search`te Youden ile seçildi |
| Test görüntüleri | MVTec AD test setinin tamamı (1.725) | MVTec AD test setinin tamamı | Kilitli final bölmesi: 688 görüntü (test setinin %40'ı) |

**Neden farklı kurduk?** Tezin iddiası doğrulukta en iyi olmak değil; güvenilirlik, tekrarlanabilirlik ve düşük maliyet ([literature_matrix.md](literature_matrix.md), Bölüm 3.3). Bu yüzden:
- **Model yalnız CPU'da çalışıyor.**
- **Özellik boyutu 512'ye indirildi.** Bellek ve süre azalıyor.
- **Girdi boyutu ve kırpma, ön kayıtlı bir aramayla seçildi** (DEC-010): v1, pc224, pc256 ve pc320 adayları denendi. En yüksek ortalamaya 0,005'ten yakın olan en hızlı aday seçildi; bu aday pc256'ydı.
- **Daha büyük girdi ve ensemble de denendi** (DEC-016). `dev_confirm`de AUROC 0,9880'den yalnız 0,9896'ya çıktı, dengeli doğruluk 0,955'ten 0,932'ye düştü; terfi kuralı sağlanmadığı için model değiştirilmedi.

## 3. Test görüntüleri neden farklı?

MVTec AD'nin resmî bölünmesinde 3.629 sağlam eğitim görüntüsü ve 1.725 test görüntüsü vardır (toplam 5.354). Literatür sonucu bu 1.725 görüntünün tamamında raporlar.

Proje, eşik seçmek ve deney yapmak için etiketli veriye ihtiyaç duyar. Bu yüzden resmî test setini, aynı nesnenin görüntüleri iki bölmeye dağılmayacak şekilde üçe böldü (`manifests/split_v1.json`):

| Bölme | Görüntü | Ne için |
|---|---:|---|
| `train` | 3.629 | Bellek bankası (resmî eğitim setinin tamamı, yalnız sağlam görüntü) |
| `dev_search` | 695 | Eşik seçimi ve deneyler |
| `dev_confirm` | 342 | Ayarlamada kullanılmayan doğrulama |
| `final_test` | 688 | Kilitli final; her dondurulmuş paket için bir kez açılır |

Sonuçları:
- **Projenin final testi daha küçük.** Diş fırçasında yalnız 17 görüntü var. Tek bir yanlış sıralama AUROC'u birkaç puan oynatabilir; %95 güven aralığı [0,53; 1,00] ([metrics_ci.md](results/metrics_ci.md)).
- **Makale ayarlama yapmadan bütün testi raporluyor.** Proje ise eşiği ayrı bir bölmede seçiyor ve finale dokunmuyor. Bu da sayının daha temkinli olmasının bir nedeni.
- **Üç üründe final ikinci değerlendirme.** Kapsül, fayans ve fermuar finalleri daha önce v1 ile bir kez görülmüştü; v3 sonucu bunlarda "ikinci değerlendirme"dir (DEC-014, tabloda ² ile işaretli).

## 4. Ürün başına görüntü AUROC (I-AUROC, %)

| Ürün | Makale, coreset %25 | Makale, coreset %10 | Makale, coreset %1 | anomalib WRN-50 | **Proje, final** (görüntü sayısı) | Proje final − makale %10 | Proje, `dev_confirm` |
|---|---:|---:|---:|---:|---:|---:|---:|
| Şişe | 100,0 | 100,0 | 100,0 | 100,0 | **100,0** (33) | ±0,0 | 100,0 |
| Kablo | 99,5 | 99,4 | 99,3 | 99,0 | **100,0** (60) | +0,6 | 99,5 |
| Kapsül² | 98,1 | 97,8 | 98,0 | 98,2 | **99,5** (52) | +1,7 | 97,1 |
| Halı | 98,7 | 98,7 | 98,0 | 98,4 | **99,5** (48) | +0,8 | 100,0 |
| Izgara | 98,2 | 97,9 | 98,6 | 95,9 | **98,9** (30) | +1,0 | 97,5 |
| Fındık | 100,0 | 100,0 | 100,0 | 100,0 | **100,0** (44) | ±0,0 | 100,0 |
| Deri | 100,0 | 100,0 | 100,0 | 100,0 | **100,0** (51) | ±0,0 | 100,0 |
| Metal somun | 100,0 | 100,0 | 99,7 | 99,4 | **100,0** (46) | ±0,0 | 100,0 |
| Hap | 96,6 | 96,0 | 97,0 | 92,4 | **94,9** (67) | −1,1 | 91,4 |
| Vida | 98,1 | 97,0 | 96,4 | 96,0 | **97,3** (64) | +0,3 | 98,5 |
| Fayans² | 98,7 | 98,9 | 99,4 | 100,0 | **100,0** (45) | +1,1 | 100,0 |
| Diş fırçası | 100,0 | 99,7 | 100,0 | 93,3 | **81,7** (17) | **−18,0** | 100,0 |
| Transistör | 100,0 | 100,0 | 99,9 | 100,0 | **100,0** (40) | ±0,0 | 100,0 |
| Ahşap | 99,2 | 99,0 | 99,2 | 98,9 | **99,5** (31) | +0,5 | 97,9 |
| Fermuar² | 99,4 | 99,5 | 99,2 | 98,2 | **97,5** (60) | −2,0 | 100,0 |
| **Ortalama** | **99,1** | **99,0** | **99,0** | **98,0** | **97,9** (688) | **−1,1** | **98,8** |

**Kaynaklar:**
- Makale sütunları: Roth vd. (2022), ek Tablo S1. Ortalamalar makalenin Tablo 1'i. Makalenin sınıf değerlerinden bizim hesapladığımız coreset %10 ortalaması 98,9; fark yuvarlamadan geliyor.
- anomalib: kütüphanenin PatchCore README'sindeki MVTec AD tablosu (WRN-50, seed 42), 0–1 ölçeğinden yüzdeye çevrildi.
- Proje: [final_v3_all.md](results/final_v3_all.md) ve [metrics_extended.md](results/metrics_extended.md) §2.

**Nasıl okunur?**
- **15 ürünün 12'sinde proje, makaleyle aynı ya da önde.** 7 üründe önde, 5 üründe eşit (hepsi 100,0), 3 üründe geride: diş fırçası, fermuar, hap.
- **Diş fırçası tek başına ortalamayı yaklaşık 1,2 puan düşürüyor.** Final testte yalnız 17 diş fırçası görüntüsü var ve güven aralığı çok geniş ([0,53; 1,00]). Aynı ürün `dev_confirm`de 100,0. Bu, modelin diş fırçasını hiç ayıramadığını değil, küçük örneklemde sonucun oynak olduğunu gösteriyor. anomalib de diş fırçasında makalenin gerisinde (93,3).
- **Diş fırçası hariç ortalama:** proje 99,1, makale (coreset %10) 98,9. Bu bir karşılaştırma hilesi olarak kullanılmamalı. Yalnız farkın nerede toplandığını gösteriyor; tezde raporlanan sayı yine 97,9'dur.
- **Hapta üç kaynak da zorlanıyor.** Makale 96,0, anomalib 92,4, proje 94,9.
- **Fermuar ikinci değerlendirme.** Bu ürünün finali daha önce v1 ile bir kez görülmüştü; bu yüzden fermuar sonucu kesin bir kıyas sayılmamalı.

## 5. Ürün başına piksel AUROC (P-AUROC, %)

Piksel AUROC, ısı haritasının kusurlu pikselleri ne kadar iyi gösterdiğini ölçer. Projenin final ısı haritaları saklanmadığı için bu tablo **finalden değil, `dev_confirm` bölmesinden** (342 görüntü). Bu yüzden Bölüm 4'teki final tablosundan daha zayıf bir karşılaştırmadır.

| Ürün | Makale, coreset %10 | anomalib WRN-50 | Proje, `dev_confirm` | Proje − makale |
|---|---:|---:|---:|---:|
| Şişe | 98,6 | 98,4 | 98,7 | +0,1 |
| Kablo | 98,5 | 98,8 | 98,9 | +0,4 |
| Kapsül | 98,9 | 98,8 | 99,0 | +0,1 |
| Halı | 99,1 | 98,8 | 98,8 | −0,3 |
| Izgara | 98,7 | 96,8 | 97,2 | −1,5 |
| Fındık | 98,7 | 98,7 | 99,1 | +0,4 |
| Deri | 99,3 | 99,1 | 99,3 | ±0,0 |
| Metal somun | 98,4 | 98,9 | 98,9 | +0,5 |
| Hap | 97,6 | 98,0 | 97,8 | +0,2 |
| Vida | 99,4 | 98,9 | 99,2 | −0,2 |
| Fayans | 95,9 | 96,1 | 97,0 | +1,1 |
| Diş fırçası | 98,7 | 98,8 | 98,6 | −0,1 |
| Transistör | 96,4 | 98,1 | 98,1 | +1,7 |
| Ahşap | 95,1 | 93,4 | 89,4 | −5,7 |
| Fermuar | 98,9 | 98,3 | 98,3 | −0,6 |
| **Ortalama** | **98,1** | **98,0** | **97,9** | **−0,2** |

**Kaynaklar:** Makale ek Tablo S2 (ortalama Tablo 2'de); anomalib PatchCore README'si; proje [metrics_extended.md](results/metrics_extended.md) §2 (ısı haritası: patch ızgarası → 256'ya bilineer büyütme → σ = 4 Gauss yumuşatma).

**Nasıl okunur?** Ortalamada üç kaynak neredeyse aynı (98,1 / 98,0 / 97,9). Belirgin geri kalınan tek ürün ahşap (89,4). anomalib de ahşapta makalenin gerisinde (93,4). Projenin merkez kırpma yapmaması ve haritayı tam 256 görüntüye yayması, doku kenarlarında yanlış alarmı artırıyor olabilir. Bu bir tahmin; ayrıca ölçülmedi.

## 6. Bölge düzeyi ölçü (PRO / AUPRO)

| Kaynak | Ortalama |
|---|---:|
| Makale, coreset %10 (Tablo 3) | %93,5 |
| Makale, ensemble (Tablo 4) | %94,9 |
| Proje, `dev_confirm` (AUPRO, [metrics_extended.md](results/metrics_extended.md) §2) | %92,4 |

PRO, büyük ve küçük kusurları eşit ağırlıkla sayar. Projenin değeri makalenin 1,1 puan gerisinde ve yine `dev_confirm` bölmesinde ölçüldü. Ürün başına en düşük değerler ızgara (84,8) ve ahşap (85,5).

## 7. Hız ve donanım

| | Görüntü başına süre | Donanım |
|---|---:|---|
| Makale, coreset %10 (Tablo 5) | 0,22 sn | GPU, faiss |
| Makale, coreset %1 | 0,17 sn | GPU, faiss |
| Proje (uçtan uca vaka, ajan zinciri dahil) | yaklaşık 1 sn | Yalnız CPU |

Süreler aynı donanımda ölçülmedi. Yalnız ölçek fikri vermek için konuldu. Projenin süresine 28 ajanlık denetim zinciri de dahil; denetim katmanı toplam sürenin yaklaşık %2'sini alıyor ([results/agent_metrics.md](results/agent_metrics.md)).

## 8. Hocaya kısa cevap

> "Modelimiz PatchCore'un CPU'da çalışan, daha hafif bir uygulaması. Makalenin aynı ayarı MVTec AD'de %99,0 görüntü AUROC'u raporluyor; bizim kilitli final testimizde %97,9. Bağımsız bir yeniden üretim olan anomalib %98,0 buluyor, yani biz yeniden üretimle aynı düzeydeyiz. Farkın büyük kısmı yalnız 17 görüntülü diş fırçasından geliyor; 15 ürünün 12'sinde makaleyle aynı ya da öndeyiz. Ölçümler aynı görüntülerde yapılmadı: makale resmî test setinin tamamını kullanıyor, biz eşiği ayrı bir bölmede seçip sonucu test setinin %40'ını oluşturan, bir kez açılan kilitli bir final bölmesinde raporluyoruz. Piksel düzeyinde ortalamalar neredeyse aynı (98,1 ile 97,9)."

## 9. Sınırlar

- **Test kümeleri farklı.** Makale 1.725 görüntü, proje 688 görüntü. Tablolar yan yana okuma içindir; kesin bir sıralama değildir.
- **Piksel ve PRO sonuçları finalden değil.** Final ısı haritaları saklanmadığı için `dev_confirm`den alındı.
- **Üç üründe final ikinci değerlendirme** (kapsül, fayans, fermuar; DEC-014).
- **Makalenin kodu bu projede çalıştırılmadı.** Literatür sayıları yayımlanmış tablolardan alındı; aynı bölmede yeniden ölçülmedi.
- **anomalib sonuçları kütüphanenin README'sinden.** Sürüm ve tam ayarlar README'de ayrıntılı yazmıyor; sayılar "bağımsız bir yeniden üretim" olarak verildi.
