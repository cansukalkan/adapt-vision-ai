# PatchCore: Literatürdeki Sonuçlar ile Projenin Sonuçlarının Karşılaştırılması

- **Proje:** ADAPT-Vision AI (bitirme tezi)
- **Tarih:** 24 Aralık 2026
- **Konu:** Projede kullanılan PatchCore tabanlı modelin MVTec AD sonuçlarının, PatchCore'un orijinal makalesi, Web of Science'ta dizinlenen dergilerde yayımlanmış yeniden üretimler ve bağımsız bir yazılım kütüphanesindeki sonuçlarla karşılaştırılması.
- **Kaynaklar:** Literatürdeki her değer, ilgili yayının kendi tablosundan alınmıştır; tablo numaraları her tablonun altında belirtilmiştir. Künyeler, DOI'ler, Web of Science dizin bilgileri ve bağlantılar ekteki "PatchCore Karşılaştırması: Kaynaklar ve Bağlantılar" belgesindedir.

## 1. Özet

| Kaynak | Yayın türü | Görüntü düzeyi AUROC | Piksel düzeyi AUROC |
|---|---|---:|---:|
| Roth vd. (2022), PatchCore'un orijinal makalesi, coreset %10 | CVPR bildirisi (IEEE) | %99,0 | %98,1 |
| Xie vd. (2024), IM-IAD karşılaştırma çalışması | *IEEE Transactions on Cybernetics* (SCIE) | %99,2 | %99,4 |
| Jiang vd. (2024), FR-PatchCore | *Sensors* (SCIE) | %98,7 | %97,5 |
| Titko vd. (2026), bozulmaya dayanıklılık çalışması | *Electronics* (SCIE) | %98,3 | %97,9 |
| Akcay vd. (2022), anomalib kütüphanesi | ICIP bildirisi (IEEE) ve açık kaynak kod | %98,0 | %98,0 |
| **Bu proje** | Kilitli final bölmesi (piksel: doğrulama bölmesi) | **%97,9** | **%97,9** |

*Tüm değerler MVTec AD'nin 15 ürününün ortalamasıdır. SCIE: Web of Science Core Collection, Science Citation Index Expanded.*

- **Literatürdeki aralık:** PatchCore'un tek omurgalı (WideResNet-50) kurulumu için yayımlanmış görüntü düzeyi sonuçlar, uygulamaya göre %98,0 ile %99,2 arasında değişmektedir. Orijinal makalenin üç omurgalı topluluk modeli %99,6'ya ulaşmaktadır.
- **Projenin konumu:** Projenin final sonucu (%97,9) bu aralığın alt sınırındadır:
  - orijinal makalenin aynı coreset oranındaki sonucunun 1,1 puan gerisinde;
  - SCIE dergilerindeki yeniden üretimlerin en düşüğünün (%98,3) 0,4 puan gerisinde;
  - anomalib'in yeniden üretimiyle (%98,0) hemen hemen aynı.
- **Farkın kaynağı:** Fark büyük ölçüde tek bir üründen, diş fırçasından kaynaklanmaktadır. Bu ürünün final bölmesinde yalnızca 17 görüntü vardır (Bölüm 5).
- **Ürün düzeyinde:** 15 ürünün 12'sinde proje sonucu orijinal makaleyle aynı ya da makalenin üzerindedir.
- **Piksel düzeyinde:** Proje sonucu (%97,9) literatür aralığının (%97,5–%99,4) içindedir.

**Karşılaştırmanın sınırı.** Sonuçlar aynı test görüntüleri üzerinde elde edilmemiştir. Literatürdeki çalışmalar MVTec AD'nin resmî test kümesinin tamamını (1.725 görüntü) kullanmaktadır. Projede ise bu küme üç bölmeye ayrılmış, sonuç yalnızca bir kez açılan kilitli final bölmesinde (688 görüntü) raporlanmıştır (Bölüm 4). Bu nedenle tablolar yöntemleri sıralamak için değil, sonuçları yan yana değerlendirmek için sunulmuştur.

## 2. Web of Science'ta dizinlenen dergilerde raporlanan PatchCore sonuçları

PatchCore'un orijinal makalesi bir konferans bildirisidir (CVPR 2022). Sonuçların hakemli dergilerde de doğrulanıp doğrulanmadığını görmek için, PatchCore'u MVTec AD üzerinde **kendisi yeniden çalıştıran** ve Web of Science Core Collection'da SCIE kapsamındaki dergilerde yayımlanmış üç çalışma incelenmiştir. Dergilerin dizin bilgisi Clarivate'in Master Journal List kaydından kontrol edilmiştir.

| Çalışma | Dergi | PatchCore nasıl çalıştırılmış | Görüntü AUROC | Piksel AUROC | PRO | Kaynak tablo |
|---|---|---|---:|---:|---:|---|
| Xie vd. (2024), *IM-IAD: Industrial Image Anomaly Detection Benchmark in Manufacturing* | IEEE Transactions on Cybernetics, 54(5) | Yazarların tek tip karşılaştırma ortamında; girdi 256 piksel | 99,2 | 99,4 | 94,3 | Tablo VI |
| Jiang vd. (2024), *FR-PatchCore: An Industrial Anomaly Detection Method for Improving Generalization* | Sensors, 24(5) | Resmî kaynak koduyla yeniden çalıştırma | 98,7 | 97,5 | — | Tablo 1 |
| Titko vd. (2026), *Robustness of Unsupervised Anomaly Detection to Image Degradation* | Electronics, 15(24) | anomalib 2.5.0 varsayılan ayarları; 3 tohum ortalaması | 98,3 | 97,9 | — | Tablo 5 |
| **Bu proje** | — | Yalnızca CPU; özellik boyutu 512; kırpmasız 256 piksel | **97,9** | **97,9**¹ | **92,4**¹ | — |

¹ Doğrulama bölmesinden (`dev_confirm`); final ısı haritaları saklanmamıştır.

**Değerlendirme:**
- **Yeniden üretimlerdeki yayılım:** Aynı yöntem, aynı veri setinde, farklı ekiplerce çalıştırıldığında görüntü düzeyi sonuç 98,3 ile 99,2 arasında değişmektedir. Bu yaklaşık 1 puanlık yayılım; ön işleme, özellik boyutu, girdi boyutu ve yazılım sürümü gibi uygulama ayrıntılarından kaynaklanmaktadır.
- **Projenin sonucu:** Bu yayılımın 0,4 puan altındadır. Projenin daha küçük bir test bölmesi kullanması ve bilinçli olarak hafifletilmiş kurulumu (Bölüm 3) bu farkı açıklayan başlıca etkenlerdir.
- **IM-IAD'nin yüksek piksel sonucu:** IM-IAD'nin piksel düzeyi sonucu (99,4) orijinal makalenin (98,1) belirgin biçimde üzerindedir. Bu, ısı haritası üretimindeki uygulama farklarının piksel ölçütünü önemli ölçüde etkileyebildiğini göstermektedir.

## 3. Kurulum karşılaştırması

| | PatchCore makalesi (Roth vd., 2022) | Bu proje |
|---|---|---|
| Omurga | WideResNet-50-2, ImageNet | WideResNet-50-2, ImageNet (torchvision `IMAGENET1K_V1`) |
| Özellik katmanları | layer2 + layer3 | layer2 + layer3 |
| Yerel komşuluk | 3×3 yama | 3×3 ortalama havuzlama |
| Özellik boyutu | 1024 | **512** |
| Girdi | 256'ya boyutlandırma, **224 merkez kırpma** | 256 × 256, **merkez kırpma yok** |
| Bellek bankası | Yaklaşık açgözlü coreset (%25 / %10 / %1) | Açgözlü coreset %10, en fazla 20.000 yama |
| Görüntü skoru | En uzak yama mesafesi ve komşuluğa göre **yeniden ağırlıklandırma** (makale, Denklem 7) | En uzak yamanın en yakın normal yamaya mesafesi (yeniden ağırlıklandırma yok) |
| Komşu sayısı (k) | 1 | 1 |
| Donanım | GPU (faiss ile en yakın komşu araması) | **Yalnızca CPU** (Intel Core Ultra 7 155H) |
| Eşik | Eşik seçilmemiş; yalnızca AUROC raporlanmış | Ürün başına eşik, `dev_search` bölmesinde Youden ölçütüyle seçilmiş |
| Test görüntüleri | MVTec AD test kümesinin tamamı (1.725) | Kilitli final bölmesi: 688 görüntü (test kümesinin %40'ı) |

Diğer çalışmaların kurulumları:
- **IM-IAD:** 256 piksel girdi.
- **Sensors (Jiang vd.):** Resmî kod.
- **Electronics (Titko vd.):** anomalib varsayılanları.
- **anomalib:** WideResNet-50, layer2 + layer3.

**Kurulumun gerekçesi.** Tezin amacı en yüksek doğruluğu elde etmek değil; güvenilir, tekrarlanabilir ve düşük maliyetli bir muayene sistemi kurmaktır. Bu nedenle:

- **Donanım:** Model yalnızca CPU üzerinde çalışacak şekilde kurulmuştur.
- **Özellik boyutu:** Bellek ve süre gereksinimini azaltmak için 512'ye indirilmiştir.
- **Girdi boyutu ve kırpma:** Önceden kayda alınmış bir aday araması ile belirlenmiştir. Dört aday denenmiş, en yüksek ortalamaya 0,005'ten daha yakın olan en hızlı aday (256 piksel, kırpmasız) seçilmiştir.
- **Doğruluğu artırma denemesi:**
  - Daha büyük girdi ve topluluk modelleri de yalnızca geliştirme verisinde denenmiştir.
  - Doğrulama bölmesinde AUROC 0,9880'den 0,9896'ya yükselmiş, ancak dengeli doğruluk 0,955'ten 0,932'ye düşmüştür.
  - Önceden belirlenen kabul kuralı sağlanmadığı için model değiştirilmemiştir.

## 4. Test görüntülerindeki fark

MVTec AD'nin resmî bölünmesinde 3.629 hatasız eğitim görüntüsü ve 1.725 test görüntüsü bulunur (toplam 5.354). Literatürdeki sonuçlar bu 1.725 görüntünün tamamında raporlanır.

Projede eşik seçimi ve deneyler için etiketli veri gerektiğinden resmî test kümesi üç bölmeye ayrılmıştır. Aynı nesneye ait görüntülerin farklı bölmelere düşmemesi sağlanmıştır:

| Bölme | Görüntü | Kullanım amacı |
|---|---:|---|
| Eğitim (`train`) | 3.629 | Bellek bankası (resmî eğitim kümesinin tamamı; yalnızca hatasız görüntüler) |
| `dev_search` | 695 | Eşik seçimi ve deneyler |
| `dev_confirm` | 342 | Ayarlamada kullanılmayan doğrulama |
| `final_test` | 688 | Kilitli final değerlendirmesi; dondurulmuş her model paketi için bir kez açılır |

Bu düzenin sonuçlara etkisi:

- **Küçük örneklem:** Final bölmesi küçüktür. Diş fırçasında yalnızca 17 görüntü vardır; tek bir yanlış sıralama AUROC'u birkaç puan değiştirebilir. Bu ürün için %95 bootstrap güven aralığı [0,53; 1,00] olarak hesaplanmıştır.
- **Ayarlama ile değerlendirmenin ayrılması:** Literatürdeki çalışmalar eşik seçmeden test kümesinin tamamını raporlar. Projede eşik ayrı bir bölmede seçilmiş ve final bölmesi ayarlamada hiç kullanılmamıştır. Bu, projenin sonucunu daha temkinli kılan etkenlerden biridir.
- **İkinci değerlendirme:** Kapsül, fayans ve fermuar ürünlerinin final görüntüleri, modelin önceki bir sürümüyle bir kez değerlendirilmişti. Bu üç üründe güncel sonuç ikinci değerlendirmedir ve tablolarda ² ile işaretlenmiştir.

## 5. Ürün başına görüntü düzeyi AUROC (%)

| Ürün | Roth vd., coreset %25 | Roth vd., coreset %10 | Jiang vd. (Sensors) | anomalib WRN-50 | **Proje, final** (görüntü sayısı) | Proje final − Roth vd. %10 | Proje, `dev_confirm` |
|---|---:|---:|---:|---:|---:|---:|---:|
| Şişe | 100,0 | 100,0 | 100,0 | 100,0 | **100,0** (33) | ±0,0 | 100,0 |
| Kablo | 99,5 | 99,4 | 99,3 | 99,0 | **100,0** (60) | +0,6 | 99,5 |
| Kapsül² | 98,1 | 97,8 | 97,6 | 98,2 | **99,5** (52) | +1,7 | 97,1 |
| Halı | 98,7 | 98,7 | 98,0 | 98,4 | **99,5** (48) | +0,8 | 100,0 |
| Izgara | 98,2 | 97,9 | 97,5 | 95,9 | **98,9** (30) | +1,0 | 97,5 |
| Fındık | 100,0 | 100,0 | 100,0 | 100,0 | **100,0** (44) | ±0,0 | 100,0 |
| Deri | 100,0 | 100,0 | 100,0 | 100,0 | **100,0** (51) | ±0,0 | 100,0 |
| Metal somun | 100,0 | 100,0 | 99,7 | 99,4 | **100,0** (46) | ±0,0 | 100,0 |
| Hap | 96,6 | 96,0 | 95,9 | 92,4 | **94,9** (67) | −1,1 | 91,4 |
| Vida | 98,1 | 97,0 | 94,9 | 96,0 | **97,3** (64) | +0,3 | 98,5 |
| Fayans² | 98,7 | 98,9 | 99,4 | 100,0 | **100,0** (45) | +1,1 | 100,0 |
| Diş fırçası | 100,0 | 99,7 | 100,0 | 93,3 | **81,7** (17) | **−18,0** | 100,0 |
| Transistör | 100,0 | 100,0 | 99,9 | 100,0 | **100,0** (40) | ±0,0 | 100,0 |
| Ahşap | 99,2 | 99,0 | 98,9 | 98,9 | **99,5** (31) | +0,5 | 97,9 |
| Fermuar² | 99,4 | 99,5 | 99,2 | 98,2 | **97,5** (60) | −2,0 | 100,0 |
| **Ortalama** | **99,1** | **99,0** | **98,7** | **98,0** | **97,9** (688) | **−1,1** | **98,8** |

*Kaynaklar:*
- *Roth vd. (2022):* Ek Tablo S1; ortalamalar Tablo 1'den. Makaledeki ürün değerlerinden hesaplanan coreset %10 ortalaması 98,9'dur; fark yuvarlamadan kaynaklanır. Coreset %1 sonuçları (ortalama 99,0) aynı tablodadır.
- *Jiang vd. (2024):* Sensors, Tablo 1, "PatchCore" sütunu (resmî kodla yeniden çalıştırma; ortalama 98,69).
- *anomalib:* Kütüphanenin PatchCore sonuç tablosu (WRN-50, tohum 42); değerler 0–1 ölçeğinden yüzdeye çevrilmiştir.
- *Proje:* Kilitli final ve doğrulama raporları.

**Değerlendirme:**

- **Genel tablo:** Proje, orijinal makaleye göre 7 üründe önde, 5 üründe aynıdır (beşi de %100,0). 3 üründe geridedir: diş fırçası, fermuar ve hap.
- **Diş fırçası:**
  - Bu ürün tek başına ortalamayı yaklaşık 1,2 puan düşürmektedir.
  - Final bölmesinde 17 görüntü vardır ve güven aralığı çok geniştir ([0,53; 1,00]). Aynı ürün doğrulama bölmesinde %100,0'dır.
  - Bu durum, düşük sonucun büyük olasılıkla küçük örneklemden kaynaklandığını düşündürmektedir.
  - anomalib'in yeniden üretimi de bu üründe makalenin gerisindedir (93,3).
- **Diş fırçası olmadan:** Ürün hesaptan çıkarıldığında proje ortalaması 99,1, makalenin ortalaması 98,9 olmaktadır. Bu hesap yalnızca farkın hangi üründe toplandığını göstermek içindir. Raporlanan sonuç, 15 ürünün tamamını içeren %97,9'dur.
- **Hap ve vida:** Bütün kaynaklarda görece zor ürünlerdir.
  - Hap: Roth vd. 96,0, Jiang vd. 95,9, anomalib 92,4, proje 94,9.
  - Vida: Roth vd. 97,0, Jiang vd. 94,9, anomalib 96,0, proje 97,3.
- **Fermuar:** Bu üründe sonuç ikinci değerlendirmedir; kesin bir karşılaştırma olarak yorumlanmamalıdır.

## 6. Ürün başına piksel düzeyi AUROC (%)

Piksel düzeyi AUROC, ısı haritasının kusurlu pikselleri ne ölçüde doğru gösterdiğini ölçer. Projenin final ısı haritaları saklanmadığından, bu tablodaki proje değerleri final bölmesinden değil, ayarlamada kullanılmayan doğrulama bölmesinden (`dev_confirm`, 342 görüntü) alınmıştır. Bu nedenle bu karşılaştırma, Bölüm 5'tekine göre daha sınırlıdır.

| Ürün | Roth vd., coreset %10 | Jiang vd. (Sensors) | anomalib WRN-50 | Proje, `dev_confirm` | Proje − Roth vd. |
|---|---:|---:|---:|---:|---:|
| Şişe | 98,6 | 98,3 | 98,4 | 98,7 | +0,1 |
| Kablo | 98,5 | 98,9 | 98,8 | 98,9 | +0,4 |
| Kapsül | 98,9 | 98,5 | 98,8 | 99,0 | +0,1 |
| Halı | 99,1 | 98,9 | 98,8 | 98,8 | −0,3 |
| Izgara | 98,7 | 97,5 | 96,8 | 97,2 | −1,5 |
| Fındık | 98,7 | 98,4 | 98,7 | 99,1 | +0,4 |
| Deri | 99,3 | 99,1 | 99,1 | 99,3 | ±0,0 |
| Metal somun | 98,4 | 97,7 | 98,9 | 98,9 | +0,5 |
| Hap | 97,6 | 97,7 | 98,0 | 97,8 | +0,2 |
| Vida | 99,4 | 98,6 | 98,9 | 99,2 | −0,2 |
| Fayans | 95,9 | 94,9 | 96,1 | 97,0 | +1,1 |
| Diş fırçası | 98,7 | 97,2 | 98,8 | 98,6 | −0,1 |
| Transistör | 96,4 | 94,9 | 98,1 | 98,1 | +1,7 |
| Ahşap | 95,1 | 93,6 | 93,4 | 89,4 | −5,7 |
| Fermuar | 98,9 | 98,4 | 98,3 | 98,3 | −0,6 |
| **Ortalama** | **98,1** | **97,5** | **98,0** | **97,9** | **−0,2** |

*Kaynaklar:*
- *Roth vd.:* Ek Tablo S2; ortalama Tablo 2'den.
- *Jiang vd.:* Sensors, Tablo 1, PatchCore bölütleme sütunu (ortalama 97,51).
- *anomalib:* Kütüphanenin PatchCore sonuç tablosu.
- *Proje:* Isı haritası, yama ızgarasının 256 piksele bilineer büyütülmesi ve σ = 4 Gauss yumuşatmasıyla elde edilmiştir.

**Değerlendirme.**
- **Ortalamalar:** Projenin ortalaması (97,9), Sensors'taki yeniden üretimin (97,5) üzerinde, orijinal makalenin (98,1) biraz altındadır.
- **Ahşap:** Belirgin biçimde geride kalınan tek üründür (89,4). Ahşap, tablodaki iki yeniden üretimde de orijinal makalenin gerisindedir (Sensors 93,6, anomalib 93,4). Bu, ürünün piksel düzeyinde uygulama ayrıntılarına duyarlı olduğunu göstermektedir.
- **Olası neden:** Projede merkez kırpma yapılmaması ve ısı haritasının görüntünün tamamına yayılması, doku kenarlarında yanlış alarmı artırıyor olabilir. Bu yorum bir varsayımdır; ayrıca ölçülmemiştir.

## 7. Bölge düzeyi ölçüt (PRO / AUPRO)

| Kaynak | Ortalama |
|---|---:|
| Roth vd., coreset %10 (Tablo 3) | %93,5 |
| Roth vd., topluluk modeli (Tablo 4) | %94,9 |
| Xie vd. (IEEE Trans. Cybernetics), Tablo VI | %94,3 |
| Proje, `dev_confirm` (AUPRO) | %92,4 |

PRO ölçütü büyük ve küçük kusurları eşit ağırlıkla değerlendirir. Projenin değeri orijinal makalenin 1,1 puan gerisindedir ve yine doğrulama bölmesinde ölçülmüştür. Ürün düzeyinde en düşük değerler ızgara (84,8) ve ahşaptır (85,5).

## 8. Görüntü bozulmalarına dayanıklılık

Titko vd. (2026, *Electronics*), PatchCore'u anomalib varsayılanlarıyla, MVTec AD'nin 15 ürününde yedi bozulma türü altında sınamıştır:
- **Kayıp:** En yüksek sınanan parlaklık ve kontrast artışında görüntü düzeyi AUROC'ta en fazla 0,100 ve 0,106 kayıp ölçülmüştür (Tablo 8).
- **Dayanıklılık sınırı:** Temiz AUROC'un %90'ı, parlaklık ve kontrastta 1,75 katsayısına kadar korunmaktadır.

Projede de doğrulama bölmesinde aydınlatma bozulması sınanmıştır:
- **Kayıp:** En ağır şiddette AUROC 0,988'den 0,652'ye düşmüştür (kayıp 0,336).
- **Eşik:** Sabit eşik bu koşulda işlevini yitirmiş, dengeli doğruluk 0,5'e inmiştir.
- **Uygulanan bozulma:** Projede görüntü karartılmıştır (parlaklık 0,28–0,55 katsayısı ve gama düzeltmesi). Titko vd. ise parlaklığı artırmıştır. Bozulmaların yönü ve şiddeti farklı olduğundan iki sonuç sayısal olarak karşılaştırılamaz.

İki çalışma da PatchCore'un ışık koşullarındaki değişime duyarlı olduğunu göstermektedir. Projede bu durum bir görüntü kalite denetimiyle ele alınmıştır: kalite uyarısı alan görüntüler otomatik karara bağlanmaz, insan incelemesine yönlendirilir.

## 9. Hız ve donanım

| | Görüntü başına süre | Donanım |
|---|---:|---|
| Roth vd., coreset %10 (Tablo 5) | 0,22 sn | GPU, faiss |
| Roth vd., coreset %1 (Tablo 5) | 0,17 sn | GPU, faiss |
| Proje (uçtan uca, ajan zinciri dahil) | yaklaşık 1 sn | Yalnızca CPU |

Süreler aynı donanımda ölçülmediğinden yalnızca büyüklük mertebesi hakkında fikir verir. Projenin süresi, her görüntünün geçtiği 28 ajanlık denetim zincirini de içerir; denetim katmanının toplam süredeki payı yaklaşık %2'dir.

## 10. Sınırlılıklar

- **Test kümeleri farklıdır.** Literatürdeki çalışmalar 1.725, proje 688 görüntü kullanmaktadır. Tablolar yöntemlerin kesin bir sıralaması olarak okunmamalıdır.
- **Piksel ve bölge düzeyi sonuçlar final bölmesinden değildir.** Final ısı haritaları saklanmadığından doğrulama bölmesinden alınmıştır.
- **Üç üründe final sonucu ikinci değerlendirmedir** (kapsül, fayans, fermuar).
- **Literatürdeki kodlar bu çalışmada yeniden çalıştırılmamıştır.** Değerler yayımlanmış tablolardan alınmış, projenin bölmesinde yeniden ölçülmemiştir.
- **IM-IAD değerleri makalenin açık erişimli ön baskı sürümünden okunmuştur.** Bu sürüm, dergi sürümüyle aynı çalışmadır. Dergi sürümü abonelik gerektirdiğinden tablo değerleri ayrıca dergi sürümüyle karşılaştırılmamıştır.
- **anomalib değerleri kütüphanenin yayımladığı sonuç tablosundandır.** Kullanılan sürüm ve ayarların tamamı tabloda ayrıntılı olarak verilmemiştir.
