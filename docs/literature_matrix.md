# Literatür Matrisi

**Durum:** Başlangıç taslağı · 2026-11-10
**Kural (needs §3, §26):** Matris tamamlanmadan “ilk”, “benzersiz” veya “state of the art” ifadesi kullanılmaz. `doğrulanacak` etiketli satırlar, birincil kaynak okunup künye ve içerik teyit edilene kadar tezde kanıt olarak kullanılmaz.

## Sütun tanımları

Çalışma/yıl · Görev · Veri rejimi · Veri müdahalesi · Model müdahalesi · Bütçe modeli · Deney seçici · Ajan yapısı · Test erişimi · Referans yöntemler · Yeniden üretim · Bu projeyle fark · Geçerlilik sınırı · Durum

## A. Veri setleri ve modeller (needs §26'da kontrol edilmiş kaynaklar)

| ID | Çalışma | Görev | Bu projedeki rolü | Durum |
|---|---|---|---|---|
| S1 | Bergmann vd., MVTec AD, IJCV | Endüstriyel anomali tespiti benchmark | Ana veri seti | kaynak kontrol edildi; lisans indirilen dosyadan arşivlenecek |
| S2 | Zou vd., SPot-the-Difference / VisA, ECCV 2022 | Anomali tespiti, ön eğitim | İkinci alan doğrulaması (SHOULD) | kaynak kontrol edildi |
| S3 | MVTec AD 2 resmi sayfası | Zorlu koşullar | Opsiyonel dış değerlendirme | kaynak kontrol edildi |
| S4 | Roth vd., PatchCore, CVPR 2022 | Memory bank tabanlı tespit/lokalizasyon | Ana model | kaynak kontrol edildi |
| S5 | Batzner, Heckler, König, EfficientAD, WACV 2024 | Student–teacher tespit | İkinci model ailesi | kaynak kontrol edildi |
| S6 | Dwork vd., adaptif veri analizi / reusable holdout | Validation aşırı uyumu | Protokol gerekçesi | kaynak kontrol edildi |

## B. Karşılaştırma ekseni — tarama kuyruğu

Aşağıdaki çalışmalar ilgili alanların bilinen temel referanslarıdır; künye ve içerik birincil kaynaktan **doğrulanacak**, ardından sütunlar doldurulacaktır.

| Alan | Aday çalışma | Neden ilgili | Durum |
|---|---|---|---|
| Klasik HPO | Bergstra vd., TPE, NeurIPS 2011 | B2 referansının algoritması | doğrulanacak |
| Bütçe duyarlı HPO | Li vd., Hyperband, JMLR 2018 | Bütçe tahsisi yaklaşımı | doğrulanacak |
| Bütçe duyarlı HPO | Falkner, Klein, Hutter, BOHB, ICML 2018 | Bayesçi + bandit hibrit | doğrulanacak |
| HPO çerçevesi | Akiba vd., Optuna, KDD 2019 | B2 implementasyonu | doğrulanacak |
| Contextual bandit | Li, Chu, Langford, Schapire, LinUCB, WWW 2010 | D-BADE skorunun bandit ile ilişkisi (UCB terimi) | doğrulanacak |
| Agentic ML | Huang vd., MLAgentBench, ICML 2024 | LLM ajanlarıyla ML deney yürütme | doğrulanacak |
| Anomali kütüphanesi | Akcay vd., Anomalib, ICIP 2022 | Model implementasyon kaynağı (ADR-001) | doğrulanacak |
| Data-centric AI | Zha vd., Data-centric AI survey, 2023 | Veri müdahalelerinin konumlandırılması | doğrulanacak |
| Aktif öğrenme | tarama yapılacak | Etiket bütçesi ile ilişki | aranacak |
| Data-centric AutoML | tarama yapılacak | Veri + model aramasının birlikte yapılması (RQ1'in en yakın rakibi) | aranacak |
| Maliyet duyarlı / çok kaynaklı bütçe | tarama yapılacak | Bütçe vektörü yaklaşımı | aranacak |

## C. Özgünlük sınırı (taslak)

D-BADE bu projede önerilen addır. Olası fark adayları (doğrulanmamış): (1) veri ve model eylemlerinin aynı açık katalogda, çok boyutlu bütçe vektörü altında seçilmesi; (2) veri kalite sinyalinin ve hata profilinin karar girdisi olması; (3) dinamik uzman aktivasyonunun maliyetiyle birlikte kontrollü ablation'ı; (4) final test erişimi yapısal olarak kilitli yeniden üretilebilir paket. Her farkın B bölümündeki en yakın çalışmaya karşı gösterilmesi gerekir.
