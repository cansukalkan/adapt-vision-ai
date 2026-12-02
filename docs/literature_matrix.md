# Literatür Matrisi ve Özgünlük Sınırları (AC-17)

- **Tarih:** 16 Kasım 2026
- **Kapsam:** Bu matris yalnız lisansı ve künyesi doğrulanmış kaynakları içerir; bunlar Kanıt Araştırmacısı'nın koleksiyonudur: `configs/evidence/sources.json`, arXiv üst verisi, CC0.
  - Tezin tam literatür taraması bu tabloyla sınırlı değildir. Ancak aşağıda olmayan bir çalışmaya dayanarak özgünlük iddiası kurulmaz.

## 1. Kaynaklar ve bu projedeki rolleri

| Kaynak | Ne söylüyor (özetten) | Bu projede nasıl kullanıldı | Sınır |
|---|---|---|---|
| Roth vd., 2021: PatchCore (arXiv 2106.08265) | Normal patch özelliklerinden oluşan bir bellek bankası; MVTec AD'de görüntü AUROC'u %99,6'ya kadar | Muayene modeli aynı aileden: dondurulmuş ImageNet özellikleri + normal patch bankası + en yakın komşu | v1: küçük MobileNetV3, rastgele örneklenmiş banka (coreset yok). v3 (DEC-010): PatchCore tarzı uygulama (WideResNet-50-2, layer2+3, greedy coreset %10, girdi 256, CPU). Makaledeki tam kurulum (girdi boyutu, coreset oranı, kırpma) birebir değil; sonuçlarımız makaleyle doğrudan karşılaştırılmaz, kendi kilitli split'imizde ölçüldü. |
| Defard vd., 2020: PaDiM (arXiv 2011.08785) | Patch gömmeleri için çok değişkenli Gauss dağılımı; tespit ve konumlandırma | Isı haritası ve pixel-AUROC'un literatürdeki yeri | PaDiM uygulanmadı. |
| Cohen ve Hoshen, 2020: SPADE (arXiv 2005.02357) | Önceden eğitilmiş derin özelliklerle kNN güçlü bir anomali tespit yöntemidir; çok çözünürlüklü özellik piramidiyle konumlandırma | `m_knn_3` eylemi (k = 3 komşu) ve kNN'nin temel yaklaşım olarak seçilmesi | Piramit uygulanmadı; tek katman. |
| Liu vd., 2023: Endüstriyel görüntü anomali tespiti taraması (arXiv 2301.11514) | Mimari, denetim düzeyi, kayıp, metrik ve veri setlerine göre kapsamlı tarama; açık sorunlar | Tez giriş ve ilgili çalışmalar çerçevesi | Tarama, D-BADE türü bütçeli deney seçimini ele almıyor; özet bunu söylemiyor, tam metin okunmalı. |
| Heckler-Kram vd., 2025: MVTec AD 2 (arXiv 2503.21622) | Mevcut kıyaslar doygunluğa yaklaştı; aydınlatma değişimiyle dayanıklılık senaryoları | Aydınlatma kayması koşulunun (`illumination_s1`) gerekçesi; kanıt koleksiyonunda aydınlatma iddiasının dayanağı | MVTec AD 2 verisi kullanılmadı; bizim aydınlatma kaymamız sentetik ve deterministik (`conditions-v1`). |

## 2. Bu tezin katkısı ne değildir

- Yeni bir anomali tespit modeli değildir. Model, literatürdeki patch-NN ailesinin küçük bir CPU örneğidir.
- MVTec AD üzerinde en iyi sonuç iddiası değildir.
- LLM tabanlı ajan sistemi değildir. Ajanlar kural tabanlıdır (DEC-005).

## 3. Önerilen yöntem ve sınanan iddia

- **D-BADE** (Data-Aware Budgeted Adaptive Diagnostic Experimentation) bu tezde **önerilen yöntemdir**. Veri ve model eylemlerini tek bir bütçeli seçim kuralıyla birlikte değerlendiren bir sezgiseldir.
- **Sınanan iddia** (ön kayıtlı, DEC-007): Aynı nominal bütçeyle D-BADE, sabit sıradan daha yüksek kalite–maliyet alanı (`AUC_norm`) elde eder.
  - **Geliştirme sonucu:** belirsiz (s5_findings.md).
  - **Final sonucu:** final_v1.md.
- **Özgünlük sınırı:**
  - Bütçeli hiperparametre arama (örneğin Bayesçi optimizasyon, bandit yöntemleri) ve veri merkezli yapay zekâ yaklaşımları literatürde geniş yer tutar. Bu matrisin kaynakları bunları kapsamıyor.
  - Bu yüzden "veri ve model eylemlerini birlikte bütçeyle seçen ilk yöntem" gibi bir iddia **kurulmaz**. İddia, bu projedeki kurulumda yapılan ölçümle sınırlıdır.

## 4. Literatür taramasında açık kalanlar

1. Bütçeli HPO (TPE, Hyperband, BOHB) ile D-BADE'nin karşılaştırılması: B2, çalıştırılmadı.
2. Veri merkezli yapay zekâ ve otomatik veri temizleme literatürü.
3. Ajan tabanlı deney planlama literatürü: LLM'li ve LLM'siz.

Bu başlıklar tez metninde "ilgili çalışmalar" ve "geçerlilik tehditleri" bölümlerinde ele alınmalıdır.
