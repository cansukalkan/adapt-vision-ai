# PatchCore: Literatürdeki Sonuçlar ile Projenin Sonuçlarının Karşılaştırılması

- **Proje:** ADAPT-Vision AI (bitirme tezi)
- **Tarih:** 24 Aralık 2026
- **Konu:** Projede kullanılan PatchCore tabanlı modelin MVTec AD sonuçlarının; PatchCore'un orijinal makalesi, Web of Science Core Collection taramasında bulunan dergi makaleleri ve bağımsız bir yazılım kütüphanesindeki sonuçlarla karşılaştırılması.
- **Kaynaklar:** Dergi makaleleri Web of Science Core Collection'da yapılan bir taramayla belirlenmiştir (Bölüm 2). Literatürdeki her değer, ilgili yayının kendi tablosundan alınmıştır; tablo numaraları her tablonun altında belirtilmiştir. Künyeler, DOI'ler ve bağlantılar ekteki "PatchCore Karşılaştırması: Kaynaklar ve Bağlantılar" belgesindedir.

## 1. Özet

| Kaynak | Yayın yeri | Görüntü düzeyi AUROC | Piksel düzeyi AUROC |
|---|---|---:|---:|
| Roth vd. (2022), PatchCore'un orijinal makalesi, coreset %10 | CVPR bildirisi (IEEE) | %99,0 | %98,1 |
| Feng vd. (2026), HR-Pro; PatchCore WideResNet-50, coreset %10 | *IEEE Access* (SCIE) | %99,0 | %97,4 |
| Jiang vd. (2024), FR-PatchCore | *Sensors* (SCIE) | %98,7 | %97,5 |
| Jeon vd. (2025), ViT-Core+ | *IEEE Access* (SCIE) | %98,7 | %97,6 |
| Ishida vd. (2023), SA-PatchCore | *IEEE Access* (SCIE) | %98,6 | — |
| Akcay vd. (2022), anomalib kütüphanesi | ICIP bildirisi (IEEE) ve açık kaynak kod | %98,0 | %98,0 |
| **Bu proje** | Kilitli final bölmesi (piksel: doğrulama bölmesi) | **%97,9** | **%97,9** |

*Tüm değerler MVTec AD'nin 15 ürününün ortalamasıdır. SCIE: Web of Science Core Collection, Science Citation Index Expanded. Dört dergi makalesinin tamamı Bölüm 2'deki Web of Science taramasının sonuçlarındandır.*

- **Literatürdeki aralık:**
  - Web of Science taramasındaki dergi makalelerinde PatchCore'un görüntü düzeyi sonucu %98,6 ile %99,0 arasındadır.
  - Orijinal makalenin tek omurgalı sonucu %99,0, üç omurgalı topluluk modeli %99,6'dır.
  - Bağımsız anomalib uygulaması %98,0 vermektedir.
- **Projenin konumu:** Projenin final sonucu (%97,9) bu aralığın altındadır:
  - Orijinal makalenin ve aynı omurga ile aynı coreset oranını kullanan Feng vd. (2026) yeniden üretiminin 1,1 puan gerisindedir.
  - Dergi makalelerindeki en düşük değerin (%98,6) 0,7 puan gerisindedir.
  - anomalib'in sonucuyla (%98,0) hemen hemen aynıdır.
- **Farkın kaynağı:** Fark büyük ölçüde tek bir üründen, diş fırçasından kaynaklanmaktadır. Bu ürünün final bölmesinde yalnızca 17 görüntü vardır (Bölüm 5).
- **Ürün düzeyinde:** 15 ürünün 12'sinde proje sonucu orijinal makaleyle aynı ya da makalenin üzerindedir.
- **Piksel düzeyinde:** Proje sonucu (%97,9), dergi makalelerindeki üç yeniden üretimin (%97,4–%97,6) üzerinde, orijinal makalenin 0,2 puan altındadır.

**Karşılaştırmanın sınırı.** Sonuçlar aynı test görüntüleri üzerinde elde edilmemiştir. Literatürdeki çalışmalar MVTec AD'nin resmî test kümesinin tamamını (1.725 görüntü) kullanmaktadır. Projede ise bu küme üç bölmeye ayrılmış, sonuç yalnızca bir kez açılan kilitli final bölmesinde (688 görüntü) raporlanmıştır (Bölüm 4). Bu nedenle tablolar yöntemleri sıralamak için değil, sonuçları yan yana değerlendirmek için sunulmuştur.

## 2. Web of Science taraması ve seçilen çalışmalar

PatchCore'un orijinal makalesi bir konferans bildirisidir (CVPR 2022). Sonuçların hakemli dergilerde nasıl yeniden üretildiğini görmek için Web of Science Core Collection'da şu tarama yapılmıştır:

| | |
|---|---|
| Veri tabanı | Web of Science Core Collection |
| Sorgu (gelişmiş arama) | `TS=(PatchCore) AND TS=(MVTec*)` |
| Süzgeçler | Belge türü: *Article*; dizin: *Science Citation Index Expanded (SCI-EXPANDED)* |
| Zaman aralığı | 1970–2026 (tümü) |
| Tarama tarihi | 24 Aralık 2026 |
| Sonuç | 21 makale; toplam 106 atıf; h-indeksi 5 |

**Seçim ölçütleri.** Bir makale, aşağıdaki iki koşulu birlikte sağladığında sayısal karşılaştırmaya alınmıştır:
1. PatchCore'u MVTec AD'nin 15 ürününün tamamında, tam eğitim kümesiyle çalıştırıp görüntü ya da piksel düzeyi AUROC sonucunu vermesi;
2. Bu değerin, orijinal makaledeki değerlerin aktarımı değil, yazarların kendi çalıştırmasının sonucu olması ya da en azından aktarım olduğunun belirtilmemiş olması.

Bu ölçütlere göre dört makale sayısal karşılaştırmaya alınmıştır. İki makale görüntü bozulmalarına dayanıklılık (Bölüm 8), bir makale hız ve donanım (Bölüm 9) tartışmasında kullanılmıştır. Kalan 14 makalenin neden kullanılmadığı, kaynak belgesinde her makale için ayrı ayrı belirtilmiştir.

| Çalışma | Dergi (Web of Science atıf sayısı) | PatchCore nasıl çalıştırılmış | Görüntü AUROC | Piksel AUROC | Kaynak tablo |
|---|---|---|---:|---:|---|
| Feng vd. (2026), *HR-Pro: Hierarchical Residual Prototype Memory for Efficient Industrial Anomaly Detection* | IEEE Access, 14 (0) | Yazarların aynı değerlendirme düzeninde yeniden çalıştırması; WideResNet-50 ve ResNet-50, coreset %1 / %10 / %25; 256'ya boyutlandırma ve 224 merkez kırpma; A100 GPU | 99,0 | 97,4 | Tablo 2 |
| Jiang vd. (2024), *FR-PatchCore: An Industrial Anomaly Detection Method for Improving Generalization* | Sensors, 24(5) (20) | Resmî kaynak koduyla yeniden çalıştırma | 98,7 | 97,5 | Tablo 1 |
| Jeon vd. (2025), *ViT-Core+: Lightweight Anomaly Detection Using Cut-Paste and Transformer-Based Feature Extractor* | IEEE Access, 13 (5) | Yazarların çalıştırması; ResNet tabanlı omurga, iki ara katman; 256'ya boyutlandırma ve 224 merkez kırpma; RTX 3090 GPU | 98,7 | 97,6 | Tablo 9, Tablo 10 |
| Ishida vd. (2023), *SA-PatchCore: Anomaly Detection in Dataset With Co-Occurrence Relationships Using Self-Attention* | IEEE Access, 11 (37) | Yalnızca ortalama verilmiş; çalıştırma ayrıntısı belirtilmemiş | 98,6 | — | Tablo 5 |
| **Bu proje** | — | Yalnızca CPU; özellik boyutu 512; kırpmasız 256 piksel | **97,9** | **97,9**¹ | — |

¹ Doğrulama bölmesinden (`dev_confirm`); final ısı haritaları saklanmamıştır.

*Jeon vd. değerleri 0–1 ölçeğinde dört basamakla verilmiştir (0,9865 ve 0,9755); tabloda yarım yukarı yuvarlanarak yüzdeye çevrilmiştir.*

**Değerlendirme:**
- **Yeniden üretimlerdeki yayılım:** Aynı yöntem, aynı veri setinde, farklı ekiplerce çalıştırıldığında görüntü düzeyi sonuç 98,6 ile 99,0 arasında, piksel düzeyi sonuç 97,4 ile 97,6 arasında değişmektedir. Bu yayılım; ön işleme, omurga, girdi boyutu ve yazılım sürümü gibi uygulama ayrıntılarından kaynaklanmaktadır.
- **En yakın kurulum:** Feng vd. (2026), PatchCore'u projeyle aynı omurga (WideResNet-50) ve aynı coreset oranıyla (%10) çalıştırmış ve orijinal makaleyle aynı sonucu (99,0) elde etmiştir. Projenin bu sonuca göre 1,1 puanlık farkı, Bölüm 3'te açıklanan hafifletilmiş kurulumdan ve daha küçük test bölmesinden kaynaklanmaktadır.
- **Piksel düzeyi:** Projenin piksel sonucu, dergi makalelerindeki üç yeniden üretimin de üzerindedir. Bu sonuç doğrulama bölmesinde ölçüldüğü için temkinli yorumlanmalıdır.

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

Feng vd. ve Jeon vd. orijinal makaledeki 224 piksel merkez kırpmayı ve GPU'yu kullanmaktadır; Jiang vd.'nin kullandığı resmî kodun varsayılan ayarı da 224 piksel merkez kırpmadır. Projede bu iki ayrıntı bilinçli olarak farklıdır.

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

| Ürün | Roth vd., coreset %10 | Jiang vd. (Sensors) | Jeon vd. (IEEE Access) | anomalib WRN-50 | **Proje, final** (görüntü sayısı) | Proje final − Roth vd. | Proje, `dev_confirm` |
|---|---:|---:|---:|---:|---:|---:|---:|
| Şişe | 100,0 | 100,0 | 100,0 | 100,0 | **100,0** (33) | ±0,0 | 100,0 |
| Kablo | 99,4 | 99,3 | 98,4 | 99,0 | **100,0** (60) | +0,6 | 99,5 |
| Kapsül² | 97,8 | 97,6 | 97,2 | 98,2 | **99,5** (52) | +1,7 | 97,1 |
| Halı | 98,7 | 98,0 | 98,0 | 98,4 | **99,5** (48) | +0,8 | 100,0 |
| Izgara | 97,9 | 97,5 | 97,4 | 95,9 | **98,9** (30) | +1,0 | 97,5 |
| Fındık | 100,0 | 100,0 | 100,0 | 100,0 | **100,0** (44) | ±0,0 | 100,0 |
| Deri | 100,0 | 100,0 | 100,0 | 100,0 | **100,0** (51) | ±0,0 | 100,0 |
| Metal somun | 100,0 | 99,7 | 99,7 | 99,4 | **100,0** (46) | ±0,0 | 100,0 |
| Hap | 96,0 | 95,9 | 94,0 | 92,4 | **94,9** (67) | −1,1 | 91,4 |
| Vida | 97,0 | 94,9 | 97,3 | 96,0 | **97,3** (64) | +0,3 | 98,5 |
| Fayans² | 98,9 | 99,4 | 98,7 | 100,0 | **100,0** (45) | +1,1 | 100,0 |
| Diş fırçası | 99,7 | 100,0 | 100,0 | 93,3 | **81,7** (17) | **−18,0** | 100,0 |
| Transistör | 100,0 | 99,9 | 100,0 | 100,0 | **100,0** (40) | ±0,0 | 100,0 |
| Ahşap | 99,0 | 98,9 | 99,5 | 98,9 | **99,5** (31) | +0,5 | 97,9 |
| Fermuar² | 99,5 | 99,2 | 99,6 | 98,2 | **97,5** (60) | −2,0 | 100,0 |
| **Ortalama** | **99,0** | **98,7** | **98,7** | **98,0** | **97,9** (688) | **−1,1** | **98,8** |

*Kaynaklar:*
- *Roth vd. (2022):* Ek Tablo S1; ortalama Tablo 1'den. Makaledeki ürün değerlerinden hesaplanan coreset %10 ortalaması 98,9'dur; fark yuvarlamadan kaynaklanır. Aynı tabloda coreset %25 (ortalama 99,1) ve %1 (ortalama 99,0) sonuçları da vardır.
- *Jiang vd. (2024):* Sensors, Tablo 1, "PatchCore" sütunu (resmî kodla yeniden çalıştırma; ortalama 98,69).
- *Jeon vd. (2025):* IEEE Access, Tablo 10, "PatchCore" sütunu (ortalama 0,9865).
- *Feng vd. (2026):* Ürün başına değerleri yalnızca ResNet-50 omurgası için verdiğinden (Tablo 5; ortalama 98,9) bu tabloya alınmamıştır.
- *anomalib:* Kütüphanenin PatchCore sonuç tablosu (WRN-50, tohum 42); değerler 0–1 ölçeğinden yüzdeye çevrilmiştir.
- *Proje:* Kilitli final ve doğrulama raporları.

**Değerlendirme:**

- **Genel tablo:** Proje, orijinal makaleye göre 7 üründe önde, 5 üründe aynıdır (beşi de %100,0). 3 üründe geridedir: diş fırçası, fermuar ve hap.
- **Diş fırçası:**
  - Bu ürün tek başına ortalamayı yaklaşık 1,2 puan düşürmektedir.
  - Final bölmesinde 17 görüntü vardır ve güven aralığı çok geniştir ([0,53; 1,00]). Aynı ürün doğrulama bölmesinde %100,0'dır.
  - Bu durum, düşük sonucun büyük olasılıkla küçük örneklemden kaynaklandığını düşündürmektedir.
  - anomalib'in yeniden üretimi de bu üründe diğer kaynakların gerisindedir (93,3).
- **Diş fırçası olmadan:** Ürün hesaptan çıkarıldığında proje ortalaması 99,1, makalenin ortalaması 98,9 olmaktadır. Bu hesap yalnızca farkın hangi üründe toplandığını göstermek içindir. Raporlanan sonuç, 15 ürünün tamamını içeren %97,9'dur.
- **Hap ve vida:** Bütün kaynaklarda görece zor ürünlerdir.
  - Hap: Roth vd. 96,0; Jiang vd. 95,9; Jeon vd. 94,0; anomalib 92,4; proje 94,9.
  - Vida: Roth vd. 97,0; Jiang vd. 94,9; Jeon vd. 97,3; anomalib 96,0; proje 97,3.
- **Fermuar:** Bu üründe sonuç ikinci değerlendirmedir; kesin bir karşılaştırma olarak yorumlanmamalıdır.

## 6. Ürün başına piksel düzeyi AUROC (%)

Piksel düzeyi AUROC, ısı haritasının kusurlu pikselleri ne ölçüde doğru gösterdiğini ölçer. Projenin final ısı haritaları saklanmadığından, bu tablodaki proje değerleri final bölmesinden değil, ayarlamada kullanılmayan doğrulama bölmesinden (`dev_confirm`, 342 görüntü) alınmıştır. Bu nedenle bu karşılaştırma, Bölüm 5'tekine göre daha sınırlıdır.

| Ürün | Roth vd., coreset %10 | Jiang vd. (Sensors) | Jeon vd. (IEEE Access) | anomalib WRN-50 | Proje, `dev_confirm` | Proje − Roth vd. |
|---|---:|---:|---:|---:|---:|---:|
| Şişe | 98,6 | 98,3 | 97,1 | 98,4 | 98,7 | +0,1 |
| Kablo | 98,5 | 98,9 | 97,9 | 98,8 | 98,9 | +0,4 |
| Kapsül | 98,9 | 98,5 | 98,7 | 98,8 | 99,0 | +0,1 |
| Halı | 99,1 | 98,9 | 98,6 | 98,8 | 98,8 | −0,3 |
| Izgara | 98,7 | 97,5 | 97,9 | 96,8 | 97,2 | −1,5 |
| Fındık | 98,7 | 98,4 | 98,4 | 98,7 | 99,1 | +0,4 |
| Deri | 99,3 | 99,1 | 98,8 | 99,1 | 99,3 | ±0,0 |
| Metal somun | 98,4 | 97,7 | 98,4 | 98,9 | 98,9 | +0,5 |
| Hap | 97,6 | 97,7 | 97,3 | 98,0 | 97,8 | +0,2 |
| Vida | 99,4 | 98,6 | 99,1 | 98,9 | 99,2 | −0,2 |
| Fayans | 95,9 | 94,9 | 94,7 | 96,1 | 97,0 | +1,1 |
| Diş fırçası | 98,7 | 97,2 | 98,7 | 98,8 | 98,6 | −0,1 |
| Transistör | 96,4 | 94,9 | 96,6 | 98,1 | 98,1 | +1,7 |
| Ahşap | 95,1 | 93,6 | 93,1 | 93,4 | 89,4 | −5,7 |
| Fermuar | 98,9 | 98,4 | 98,0 | 98,3 | 98,3 | −0,6 |
| **Ortalama** | **98,1** | **97,5** | **97,6** | **98,0** | **97,9** | **−0,2** |

*Kaynaklar:*
- *Roth vd.:* Ek Tablo S2; ortalama Tablo 2'den.
- *Jiang vd.:* Sensors, Tablo 1, PatchCore bölütleme sütunu (ortalama 97,51).
- *Jeon vd.:* IEEE Access, Tablo 10, PatchCore piksel AUROC sütunu (ortalama 0,9755).
- *anomalib:* Kütüphanenin PatchCore sonuç tablosu.
- *Proje:* Isı haritası, yama ızgarasının 256 piksele bilineer büyütülmesi ve σ = 4 Gauss yumuşatmasıyla elde edilmiştir.

**Değerlendirme.**
- **Ortalamalar:** Projenin ortalaması (97,9), dergi makalelerindeki iki yeniden üretimin (97,5 ve 97,6) üzerinde, orijinal makalenin (98,1) biraz altındadır.
- **Ahşap:** Belirgin biçimde geride kalınan tek üründür (89,4). Ahşap, tablodaki üç yeniden üretimde de orijinal makalenin gerisindedir (Jiang vd. 93,6; Jeon vd. 93,1; anomalib 93,4). Bu, ürünün piksel düzeyinde uygulama ayrıntılarına duyarlı olduğunu göstermektedir.
- **Olası neden:** Projede merkez kırpma yapılmaması ve ısı haritasının görüntünün tamamına yayılması, doku kenarlarında yanlış alarmı artırıyor olabilir. Bu yorum bir varsayımdır; ayrıca ölçülmemiştir.

## 7. Bölge düzeyi ölçüt (PRO / AUPRO)

| Kaynak | Ortalama |
|---|---:|
| Roth vd., coreset %10 (Tablo 3) | %93,5 |
| Roth vd., topluluk modeli (Tablo 4) | %94,9 |
| Proje, `dev_confirm` (AUPRO) | %92,4 |

PRO ölçütü büyük ve küçük kusurları eşit ağırlıkla değerlendirir. Web of Science taramasında seçilen dört dergi makalesi MVTec AD için PatchCore'un PRO değerini vermemektedir. Projenin değeri orijinal makalenin 1,1 puan gerisindedir ve yine doğrulama bölmesinde ölçülmüştür. Ürün düzeyinde en düşük değerler ızgara (84,8) ve ahşaptır (85,5).

## 8. Işık değişimine ve alan kaymasına dayanıklılık

Web of Science taramasındaki iki makale, PatchCore'un üretim koşullarındaki değişimlere duyarlılığını incelemektedir.

**Vo vd. (2026, *IEEE Access*):** PatchCore tarzı bir WideResNet modelini ve dört başka yöntemi, MVTec AD 2 veri setinin sekiz ürününde, eğitimsiz ve sabit bir protokolle sınamıştır.
- **Doğruluk:** MVTec AD 2, MVTec AD'den belirgin biçimde zordur. PatchCore tarzı modelin ortalama görüntü düzeyi AUROC'u 0,705, piksel düzeyi AUROC'u 0,855'tir (Tablo 3).
- **Işık değişimi:** Aynı sahnenin farklı ışıkta çekilmiş görüntülerinde, PatchCore tarzı modelin kalibre edilmiş kararlarının %16,5'i (açık test kümesi) ve %32,6'sı (gizli, karışık ışıklı test kümesi) değişmektedir (Tablo 3 ve Şekil 6).
- **Yazarların önerisi:** Güvenilir kullanım için ışık açısından çeşitli normal örnekler, fotometrik normalleştirme ya da **alan kayması tespiti** gerekebileceğini belirtmektedirler (tartışma bölümü).

**Chen vd. (2026, *Measurement Science and Technology*):** Işık değişimi, sensör bozulması ve malzeme farkından kaynaklanan alan kaymasını ölçen ve kademeli yanıt veren (izle / ayarla / durdur) bir çerçeve önermiştir.
- Kayma göstergesinin eşiklerinin, bir PatchCore modelinin bozulmaya başladığı noktalara karşılık geldiğini göstermiştir (Özet).

**Projedeki karşılık:**
- **Ölçüm:** Doğrulama bölmesinde aydınlatma bozulması sınanmıştır. En ağır şiddette AUROC 0,988'den 0,652'ye düşmüş; sabit eşik işlevini yitirmiş ve dengeli doğruluk 0,5'e inmiştir.
- **Uygulanan bozulma:** Projede görüntü karartılmıştır (parlaklık 0,28–0,55 katsayısı ve gama düzeltmesi). Vo vd. ise gerçek ışık değişimleri içeren çekimleri kullanmıştır. Koşullar farklı olduğundan iki sonuç sayısal olarak karşılaştırılamaz.
- **Önlem:** Projede bu duyarlılık, Vo vd.'nin önerdiği yönde, bir görüntü kalite denetimi ve modelin kendi özellikleri üzerinde çalışan bir dağılım dışı görüntü denetimiyle ele alınmıştır. Bu denetimlerden uyarı alan görüntüler otomatik karara bağlanmaz, insan incelemesine yönlendirilir. Chen vd.'nin kademeli yanıt yaklaşımı da benzer bir ilkeye dayanmaktadır.

## 9. Hız ve donanım

| | Görüntü başına süre | Donanım |
|---|---:|---|
| Roth vd., coreset %10 (Tablo 5) | 0,22 sn | GPU, faiss |
| Roth vd., coreset %1 (Tablo 5) | 0,17 sn | GPU, faiss |
| Feng vd., PatchCore coreset %10, WRN-50 (Tablo 2; saniyede 1,43 görüntü) | yaklaşık 0,70 sn | NVIDIA A100 GPU |
| Proje (uçtan uca, ajan zinciri dahil) | yaklaşık 1 sn | Yalnızca CPU |

- **Karşılaştırmanın sınırı:** Süreler aynı donanımda ve aynı ölçüm düzeninde elde edilmediğinden yalnızca büyüklük mertebesi hakkında fikir verir.
- **Projenin süresi:** Her görüntünün geçtiği 28 ajanlık denetim zincirini de içerir. Denetim katmanının toplam süredeki payı yaklaşık %2'dir.
- **Sürenin kaynağı:** Wachirathama ve Pao-La-Or (2026, *IEEE Access*), WideResNet-50 tabanlı PatchCore'u gömülü bir donanımda çalıştırmıştır. Gömülü ana bilgisayar aşamasındaki sürenin %94–97'sinin bellek bankasında en yakın komşu aramasından kaynaklandığını ölçmüşlerdir. Bu bulgu, projede bellek bankasının coreset ile %10'a indirilmesini ve özellik boyutunun 512'ye düşürülmesini destekler.

## 10. Sınırlılıklar

- **Test kümeleri farklıdır.** Literatürdeki çalışmalar 1.725, proje 688 görüntü kullanmaktadır. Tablolar yöntemlerin kesin bir sıralaması olarak okunmamalıdır.
- **Piksel ve bölge düzeyi sonuçlar final bölmesinden değildir.** Final ısı haritaları saklanmadığından doğrulama bölmesinden alınmıştır.
- **Üç üründe final sonucu ikinci değerlendirmedir** (kapsül, fayans, fermuar).
- **Literatürdeki kodlar bu çalışmada yeniden çalıştırılmamıştır.** Değerler yayımlanmış tablolardan alınmış, projenin bölmesinde yeniden ölçülmemiştir.
- **Uygulama ayrıntıları her makalede aynı açıklıkta verilmemiştir.**
  - Jeon vd. omurgayı "ResNet tabanlı" olarak tanımlamakta, adını açıkça vermemektedir.
  - Ishida vd. PatchCore değerinin nasıl elde edildiğini belirtmemektedir.
- **Tarama tek bir sorguyla sınırlıdır.**
  - Başlık, özet ve anahtar sözcüklerinde "PatchCore" ve "MVTec" geçmeyen dergi makaleleri sonuçlara girmemiştir.
  - Erişilemeyen iki makalenin tam metni incelenememiştir: *IEEE Transactions on Instrumentation and Measurement*'taki makale abonelik gerektirmekte, *The Visual Computer*'daki makalenin yayıncı sayfası tarama sırasında yanıt vermemiştir.
- **anomalib değerleri kütüphanenin yayımladığı sonuç tablosundandır.** Kullanılan sürüm ve ayarların tamamı tabloda ayrıntılı olarak verilmemiştir.
