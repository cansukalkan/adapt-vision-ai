# Tez Hazırlık Dosyası

**Başlık:** Veri Farkındalıklı Çok Ajanlı Yapay Zekâ ile Endüstriyel Görsel Anomali Tespitinde Adaptif Deney Planlama ve Güvenilir Veri Yönetimi

Bu dosya tez metni değildir. İçinde şunlar var:
- her bölüm için ne yazılacağı;
- hazır sonuç tabloları;
- olumsuz sonuçlar ve geçerlilik tehditleri;
- kaynakça.

Buradaki her sayı deponun bir ölçüm dosyasından alındı; kaynağı satırın yanında yazıyor. Yeni ölçüm yapılmadı.

---

## 1. Bölüm iskeleti

### 1. Giriş
- **Problem:** Görsel muayene modeli yanıldığında neden yalnız model değil veri de suçlu olabilir? Örnekler: bulanıklık, aydınlatma kayması, tekrar eden görüntü.
- **Amaç:** Veri ve model müdahalelerini bütçe altında birlikte seçen bir sistemin denenmesi. Seçim kuralının adı D-BADE.
- **Araştırma soruları:** RQ1–RQ5 ([needs.md](../needs.md) §3). Ana soru RQ1.
- **Katkılar:**
  - D-BADE sezgiseli ve ön kayıtlı değerlendirmesi;
  - uçtan uca yerel prototip (28 ajan, 3D ofis, PostgreSQL, Docker);
  - final testi bir kez açan ön kayıt düzeni;
  - **garantili insan yönlendirmesi** (DEC-020): otomatik kararların hata oranı için sonlu örnekte geçerli üst sınır; veri yetmediğinde sistemin güvenli tarafta kalması ve gereken veri miktarının sayısal sınırı;
  - **Güvenli Muayene Kıyası (GMK-1)** (DEC-020): 10 hata türlü 90 vakalık manifest ve yeni ölçü "sessiz hata oranı"; başka sistemlerin de koşabileceği biçimde.
  - **Görüntü Bekçisi** (DEC-021): PatchCore'un önbellekteki özelliklerinden eğitimsiz dağılım dışılık ve ezber denetimi; GMK-1'de sessiz hatayı %18'den %0'a indirdi;
  - **Kendini Kanıtlayan Sistem** (DEC-021): rastgele denetim ve her an geçerli e-süreciyle %1 garantisinin kullanım sırasında toplanması; garanti kartı ve gereken hatasız denetim sayısı.
- **Katkı olmayanlar** ([literature_matrix.md](literature_matrix.md) §2):
  - yeni bir anomali modeli değil;
  - MVTec AD'de en iyi sonuç iddiası yok;
  - ajanlar LLM tabanlı değil.

### 2. İlgili çalışmalar (Öncelik 9'da yeniden yazıldı)
Tam karşılaştırma tablosu ve notları: [literature_matrix.md](literature_matrix.md). Sütunlar: yöntem / yıl / eğitim gerekiyor mu / GPU / I-AUROC / P-AUROC / ajan var mı / insan onayı var mı.
- **Klasik yöntemler:** PaDiM (I/P-AUROC 95,3 / 97,5), PatchCore (99,1 / 98,1; ensemble 99,6), SimpleNet (99,6 / 98,1), EfficientAD (S 98,8, M 99,1; piksel ölçüsü AU-PRO). PaDiM ve PatchCore eğitimsiz; SimpleNet ve EfficientAD eğitim ve GPU istiyor.
- **LLM ve ajan tabanlı yöntemler (projeye en yakın grup):**
  - **AnomalyGPT:** görsel-dil modeli. Denetimsizde 97,4 / 93,1; VisA'da eğitilmiş modelle MVTec'te tek örnekte 94,1 / 95,3. Ajan değil.
  - **AutoIAD:** Yönetici ajan, Veri Hazırlama, Veri Yükleyici, Model Tasarımı ve Eğitici alt ajanlarını yönetir; modeli uçtan uca LLM'lerle geliştirir. Boru hattı düzeyinde AUROC en iyi %63,69. İnsan katılımı yok.
  - **IndusAgent:** araç kullanan 8B görsel-dil ajanı; SFT ve pekiştirmeli öğrenmeyle eğitilir. Son sürümde (v3) ana metrik dengeli doğruluk: 5 veri setinde %83,5. AUROC raporlamıyor.
- **Veri setleri:** MVTec AD (kullanıldı); VisA, MVTec LOCO, Real-IAD, MVTec AD 2 (kullanılmadı; rolleri matriste).
- **Konumlandırma:**
  - AutoIAD ve IndusAgent ajanları modeli geliştirmek ya da LLM ile çıkarım yapmak için kullanıyor. Bu tezde ajanlar deterministik, imzalı ve denetlenebilir.
  - Bu tezin eklediği dört şey:
    - CPU'da eğitimsiz çalışma;
    - bütçeli ve önceden kayıtlı deney seçimi (D-BADE);
    - kilitli final test;
    - zorunlu insan onayı.
  - **İddia doğrulukta en iyi olmak değil** (final ortalaması %97,9; klasik yöntemler %99'un üstünde). İddia güvenilirlik, tekrarlanabilirlik ve düşük maliyet.
- **Bütçeli deney seçimi ve veri merkezli yapay zekâ:** Bayesçi optimizasyon ve bandit yöntemleri. Bu kaynaklar henüz matriste yok; tez yazılırken eklenecek (bkz. §6).

### 3. Yöntem
- **Veri:** MVTec AD, 15 ürün, CC BY-NC-SA 4.0 lisanslı. `split_v1` kilitli: train / dev_search / dev_confirm / final_test. Sızıntı önlemi SHA-256 grup kimliğiyle sağlanıyor ([data_card.md](data_card.md)).
- **Muayene modeli:**
  - **v1:** MobileNetV3 patch-NN.
  - **v3:** PatchCore 256. WideResNet-50-2, layer2+3, coreset %10, en fazla 20.000 patch.
  - Eşik ürün başına `dev_search`'te Youden ile seçildi ([model_card.md](model_card.md)).
- **Ön işleme (veri hazır gelmedi):** MVTec ham PNG olarak gelir; hazır olan yalnız train/test ayrımı ve maskeler. Projede eklenenler: RGB'ye çevirme, (isteğe bağlı) kenar doldurma ve merkez kırpma, 256 × 256 bilineer yeniden boyutlandırma, ImageNet normalizasyonu. Tek modül (`vision/preprocessing.py`), her adım yapılandırmadan aç/kapa. Tablo, önce/sonra görseli, boyut ablasyonu (224/256/320/448) ve bellek bankası artırması: [preprocessing.md](results/preprocessing.md).
- **D-BADE:** puanlama, nominal bütçe, kabul ve durma kuralları ([needs.md](../needs.md) §11, [DEC-007](decisions/DEC-007-dbade-protocol-preregistration.md)).
- **Karşılaştırılan seçiciler:** sabit sıra, rastgele, kural. Ablation: maliyet terimsiz ve kalite sinyalsiz.
- **Ön kayıt düzeni:** kural sonuçtan önce commit edilir, paket dondurulur, final bir kez açılır.
  - DEC-008: v1 final.
  - DEC-010: v3 seçimi.
  - DEC-013: 9 yeni ürün.
  - Bunun kendisi de bir yöntem katkısı olarak anlatılabilir.

### 4. Sistem mimarisi
- **Katmanlar:**
  - FastAPI;
  - PostgreSQL (Alembic 0001–0008);
  - worker (torch);
  - Vite/Three.js arayüzü;
  - Docker Compose. API imajı ile worker imajı ayrı.
- **28 rol** (30'dan ölçümle sadeleşti, DEC-019): Supervisor ve uzmanlar. Koşullu yönlendirme: standart / kalite / belirsiz ([DEC-005](decisions/DEC-005-conditional-routing-and-messages.md), [DEC-006](decisions/DEC-006-thirty-agent-roster.md)).
- **Bileşenler:** MCP, A2A, TAG, RAG (BM25 + TF-IDF), CAG önbelleği, JSON Schema sözleşmeleri, Ed25519 imzalı mesajlar, WebSocket, Hakem (9 DoD kontrolü). Ayrıntılar: [architecture_components.md](architecture_components.md), DEC-011. LLM bilinçli olarak dışarıda.
- **Güvenilirlik:**
  - 60 dakikalık oturum ve devam etme;
  - hash doğrulamalı geri dönüş;
  - final alanı proje dışında ve ajanlara kapalı.
- **Arayüz:** Muayene, Ajanlar (3D ofis), Deneyler ve Proje sekmeleri. Ekran görüntüleri: `demo/`.

### 5. Deney düzeni
- **D-BADE matrisi:**
  - kapsül;
  - 3 koşul: temiz, aydınlatma kayması, bulanıklık;
  - 3 seed ve 8 seçici;
  - 72 kampanya.
- **Genişletilmiş D-BADE matrisi (DEC-015, `protocol_v2`):**
  - kapsül, vida, hap, ahşap;
  - 16 koşul: temiz + aydınlatma, bulanıklık, Gauss gürültüsü, JPEG sıkıştırma, kontrast düşürme (her biri 3 şiddet);
  - 5 seed ve aynı 8 seçici; 2.560 kampanya;
  - çıkarım birimi (ürün, koşul) kümesi (64 küme); Monte Carlo işaret çevirme testi, Holm.
- **Bozulma şiddeti eğrisi:** dondurulmuş v3, 15 ürünün dev_confirm görüntüleri, aynı 16 koşul; gürültüde 5 seed ortalaması ± ss ([robustness.md](results/robustness.md)).
- **Metrikler:** AUC_norm (arama süreci) ve final kazancı (sonuç). Bootstrap güven aralığı ve Holm düzeltmesi kullanıldı.
- **Muayene:** image AUROC, dengeli doğruluk, doğruluk, kesinlik, duyarlılık, özgüllük, F1, %95 GA, "hep kusurlu" taban çizgisi.
- **İnsan incelemesi:** 18 vaka ([report_rubric.md](report_rubric.md)).
- **Donanım:** Intel Core Ultra 7 155H, 31 GB RAM, yalnız CPU.

### 6. Sonuçlar
Hazır tablolar aşağıda, §2'de.
- **RQ1 (D-BADE):**
  - v1 (kapsül, 9 hücre): geliştirmede belirsiz, finalde sabit sıranın gerisinde; fark anlamlı değil.
  - v2 (DEC-015, 2.560 kampanya): AUC_norm'da D-BADE sabit sıradan +0,022 [+0,017, +0,027], rastgeleden +0,013, kuraldan +0,010 iyi; üçü de Holm p < 0,001. Kazanç hız ve maliyetten geliyor (yarı bütçe); bütçe sonundaki AUROC farkı anlamlı değil ([dbade_v2_findings.md](results/dbade_v2_findings.md)).
- **Sağlamlık:** AUROC temizde 0,988; en ağır şiddette aydınlatma 0,652, JPEG 0,836, bulanıklık 0,890, kontrast 0,916, gürültü 0,927. Sabit eşik ağır aydınlatmada çöker (dengeli doğruluk 0,50).
- **Muayene doğruluğu:** v3, 15 üründe final ortalama AUROC 0,979 (ilk kez açılan 12 üründe 0,976).
  - **Güven aralıkları ve MCC** (kayıtlı final skorlarından, final yeniden açılmadan; [metrics_ci.md](results/metrics_ci.md)): AUROC 0,979 [0,960; 0,993], dengeli doğruluk 0,940 [0,918; 0,961] (ürün ortalaması), F1 0,966 [0,955; 0,976], **MCC 0,880 [0,847; 0,915]**. En zayıf MCC: diş fırçası 0,207 [−0,251; 0,609] (17 görüntü), hap 0,712, vida 0,778.
  - **İkinci model (DEC-023, ön kayıtlı, dev_confirm):** aynı özellikler üzerinde PaDiM başlığı; PatchCore − PaDiM = **+0,090 [+0,057; +0,125]**, 8 üründe önde, 7 eşit, 0 geride. Fark konumu/yönü değişen ürünlerde (vida 0,985'e karşı 0,400). Model seçiminin ikinci gerekçesi ([padim_comparison.md](results/padim_comparison.md)).
  - Doğruluk araması (DEC-016, yalnız geliştirme verisi): 21 aday (girdi 256/320/448 × coreset %1/%10 × k 1/3/9 ve 3 omurgalı ensemble). En iyi `dev_search` ortalaması 0,9917, v3 0,9885. Kural gereği seçilen 320 / %1 / k=1, `dev_confirm`de AUROC'u 0,9880 → 0,9896 yaptı ama dengeli doğruluğu 0,955 → 0,932 düşürdü ve ızgarada AUROC 0,05 düştü. **Terfi kuralı sağlanmadı; v3 etkin kaldı, final açılmadı** ([accuracy_search.md](results/accuracy_search.md)).
- **Ek kanıt (Öncelik 6):** MVTec AD'de her örnek tek fotoğraf olduğu için "ek kanıt" gerçek başka açı olamaz; bunun yerine **dönüşüm altında tutarlılık** kuruldu (döndürülmüş, aynalanmış, yakınlaştırılmış 5–8 kopya). `dev_confirm`de modelin yanıldığı görüntülerin %50'sinde (7/14) kopyalar tutarsız, doğru bildiklerinin %19'unda. Kopyaların ortalaması AUROC'u düşürdüğü için (0,988 → 0,974; en çok vida) karar için kullanılmadı ([tta_consistency.md](results/tta_consistency.md)). Gerçek çok açılı kanıt (Real-IAD) gelecek çalışmaya bırakıldı: [DEC-017](decisions/DEC-017-real-iad-multiview-evidence-plan.md).
- **İnsan döngüde (Öncelik 7, [DEC-018](decisions/DEC-018-human-in-the-loop-preregistration.md), ön kayıtlı):**
  - **Belirsizliğe göre yönlendirme:** oran 0,85–1,15 bandında ya da v3 ile klasik model çelişiyorsa vaka insana gider, net vaka otomatik karar alır. `dev_confirm`de **insan iş yükü %40,9 azaldı** (140/342 vaka otomatik), **otomatik kararların doğruluğu %99,3** (139/140), v3'ün 14 hatasından 13'ü insana gitti. Yalnız bant kuralı aynı hataları %72,2 iş yükü azaltımıyla yakaladı; çelişki sinyali bu veride ek hata yakalamadı ([hitl_routing.md](results/hitl_routing.md)).
  - **Geri besleme döngüsü:** "reddet: aslında sağlam" → aday kuyruğu → ikinci insan onayı → bankaya ekleme + `dev_search` eşiği + `dev_confirm` güvenlik kapısı. Simülasyonda 11 üründe 47 görüntü eklendi; dengeli doğruluk −0,013, AUROC +0,0007: **ölçülebilir kazanç yok** ([feedback_loop.md](results/feedback_loop.md)).
  - **Değerlendirici çalışması:** 60 vakalık set (15 ürün × 2 sağlam + 2 kusurlu, `dev_confirm`) ve iki aşamalı (önce yalnız görüntü, sonra model önerisi) değerlendirme sayfası hazır; kappa hesabı otomatik. Kararlar bekleniyor, uydurulmadı ([rater_study.md](results/rater_study.md)).
  - **HITL haritası:** insanın karar verdiği 7 nokta tek şemada ([hitl_map.md](results/hitl_map.md)).
- **Neden ajan? (Öncelik 8, [DEC-019](decisions/DEC-019-agent-ablation-preregistration.md), ön kayıtlı):**
  - **Ablasyon:** aynı 90 vaka (5 ürün; 40 temiz + 50 kasıtlı hatalı) düz hatla (skor → eşik) ve ajan zinciriyle çalıştırıldı. Temiz vakalarda doğruluk **aynı** (%97,5): ajanlar doğruluk kazandırmıyor, katkıları **denetlenebilirlik ve güvenlik**. Hatalı vakaların **41/50'sini** ajan zinciri yakaladı (25'i hata koduyla durduruldu), düz hat 45'inde uyarısız karar verdi, 5'inde çöktü. Bedel: vaka başına 0,10 → 1,03 sn ([agent_ablation.md](results/agent_ablation.md)).
  - **Hata enjeksiyonu tablosu:** bozuk/değiştirilmiş/küçültülmüş dosya → Bütünlük Denetçisi; final test kaynağı ve split dışı kaynak → Split Bekçisi; karanlık/parlak/düşük kontrast/bulanık → Kalite Ölçümcüsü; eğitim kopyası → Tekrar Avcısı.
  - **R1b güvenlik eki:** enjeksiyon, kalite uyarısı alan vakanın otomatik geçebildiğini gösterdi; ön kayıtlı ek (kalite/tekrar uyarısı → insan) geliştirme verisinde otomatik oranı değiştirmeden yakalananları 34 → 41'e çıkardı.
  - **Öğrenen yönlendirici:** lojistik regresyon `dev_confirm`de otomatik oranı %40,9 → %77,5'e çıkardı ama 2 hatayı daha kaçırdı; karar ağacı kurala ulaşamadı ve bandın yarısını yeniden keşfetti. Kural tabanlı yönlendirici kaldı ([learned_router.md](results/learned_router.md)).
  - **Açıklama ajanı:** kararı değiştirmeyen Türkçe açıklama (şablon); LLM'li sürüm isteğe bağlı, kapalı, yalnız sayı gönderir (DEC-011 korunur). AnomalyGPT gibi görsel-dil modelleri yalnız bağlam olarak anılır, burada ölçülmedi.
  - **Sadeleştirme:** iş yapmayan 2 rol birleşti (Kuyruk Sorumlusu → Koordinatör, Bakım Danışmanı → Raporlayıcı): 30 → 28 ajan, her birinin ölçülmüş işi var.
- **Garantili yönlendirme ve güvenlik kıyası (Öncelik 10, [DEC-020](decisions/DEC-020-certified-routing-and-safety-benchmark-preregistration.md), ön kayıtlı):**
  - **Soru:** Otomatik verilen kararların hatası için "%95 güvenle en fazla %1" garantisi verilebilir mi? (Hedef ürün sahibinin seçimi.)
  - **Yöntem:** Learn then Test (Angelopoulos vd., 2021); sabit sıra ürün bandından (0,15) daralarak; kalibrasyon `dev_search`, değerlendirme `dev_confirm`, 1.000 tekrarlı bölme.
  - **Ana sonuç: garanti verilemedi, sistem güvenli tarafta kaldı.** Ailedeki hiçbir bant, çoklu test düzeltmesi yapılmasa bile, %1'i %95 güvenle kanıtlayamıyor (en iyi sınır %1,20). %1 / %95 için en az 299 hatasız otomatik karar gerekir; 695 görüntülük kalibrasyonda hatasız en geniş otomatik bölge 249 vaka. Eksik olan model değil, etiketli kalibrasyon verisi ([certified_router.md](results/certified_router.md)).
  - **Gevşetilmiş hedefler:** %2 / %5'te ürün bandı (0,15) garanti aldı; `dev_confirm`de otomatik oran %40,9, otomatik hata %0,71. %5 / %5'te bant 0,025'e daraldı; otomatik oran %55,0, hata %2,66. Seçilen bandın havuz riski hiçbir hücrede δ'dan sık α'yı aşmadı.
  - **GMK-1:** sessiz hata oranı yalın hatta %90 (45/50; kalan 5 çöktü), ajan zincirinde (R1b) %18 (9/50), temiz vakalarda otomatik doğruluk %100. Yalın hatlarda SHO = 1 − çökme oranıdır ve modelden bağımsızdır (PaDiM, PatchCore, SimpleNet aynı sonucu verir). Ana R1c hücresi güvenli tarafta kaldığı için SHO %0, ama insan yükü %72 ([safety_benchmark.md](results/safety_benchmark.md)).
  - **Tezdeki cümle:** Literatür doğruluğu ölçüyor; bu tez güvenliği ölçülebilir hale getiriyor ve garantinin bu veride nerede bittiğini sayıyla gösteriyor.
- **Görüntü Bekçisi ve Kendini Kanıtlayan Sistem (Öncelik 10 devamı, [DEC-021](decisions/DEC-021-image-guard-and-self-certifying-system-preregistration.md), ön kayıtlı):**
  - **Bekçi:** görüntü gömmesi (parça özelliklerinin ortalaması ⊕ standart sapması), ürünün `train` gömmelerine Ledoit–Wolf Mahalanobis uzaklığı (`ood`) ve en yakın `train` gömmesine uzaklık (`memorized`). Eğitimsiz, CPU'da; eşikler `dev_search`te (M* = 2,747, N* = 0,549).
  - **GMK-1:** sessiz hata R1b'de %18 (9/50), bekçi eklenince (R1d) **%0**. Kaçan 9 vakanın hepsi yakalandı: karanlık, parlak ve düşük kontrastlı 7 görüntü `ood`, 2 eğitim kopyası `memorized` bayrağı aldı. Temiz vakada otomatik oran %55 → %48 ([image_guard.md](results/image_guard.md)).
  - **`dev_confirm`:** bekçi 342 gerçek çekimden 5'ine bayrak koydu (%1,5); insana giden ek vaka 3 (%0,9). Otomatik hata 1 → 1, otomatik doğruluk %99,29 → %99,27.
  - **Ön kayıtlı kurala göre ürüne alma: hayır.** Üç koşuldan üçüncüsü (otomatik doğruluk düşmesin) tutmadı. Düşüş yeni bir hatadan değil, doğru üç kararın paydadan çıkmasından geliyor; kural sonradan değiştirilmedi.
  - **Ürün sahibi kararı ([DEC-022](decisions/DEC-022-image-guard-deployment-owner-decision.md)):** ölçümden sonra, gerekçesiyle bekçi ürüne alındı; yönlendirme R1d. Bekçi çalışamazsa vaka insana gider. Tezde ön kayıtlı sonuç değil, ayrı bir ürün kararı olarak anlatılır.
  - **Kendini Kanıtlayan Sistem:** otomatik kararların %10'u vaka kimliğinin özetiyle rastgele denetime seçilir; "Onayla" doğru, "Reddet" hata sayılır; e-süreci (üç bahis payının karışımı) E ≥ 20 olunca %1 / %95 garantisi verir. Laboratuvar başlangıcı (R1d, `dev_confirm`, 137 otomatik karar, 1 hata): E = 0,71, **garanti için 479 hatasız denetim** gerekli.
  - **Simülasyon ve geçerlilik:** gözlenen hata oranıyla (%0,47) akışların %96,7'si 5.000 denetim içinde garantiye ulaşıyor (ortanca 1.348). Gerçek hata tam %1 iken yanlış garanti oranı %4,7 (δ = %5 altında) ([self_certification.md](results/self_certification.md)).
  - **Üründe:** vaka zinciri denetim seçimini kaydeder; vaka listesinde "Rastgele denetim" rozeti; `GET /api/certification` ve Muayene sayfasında garanti kartı.
- **Diğer sonuçlar:** insan incelemesi, performans, yeniden üretilebilirlik.

### 7. Tartışma ve sınırlar
- v1'de neden D-BADE kazanamadı? Maliyet terimi pahalı ama güçlü eylemi engelledi; ablation bunu gösteriyor.
- v2'de aynı maliyet terimi avantaja döndü: 16 koşulun çoğunda ucuz eylemler yeterliydi, D-BADE bunları önce denedi. Küçük deneyin (9 hücre) sonuç veremeyeceği, büyük deneyin ise (64 küme) bunu gösterebildiği güç farkı tartışılmalı.
- AUC_norm ile final kazancı farklı soruları cevaplıyor.
- Olumsuz sonuçlar ve geçerlilik tehditleri §3'te.

### 8. Sonuç ve gelecek çalışma
- Önerilen sonuç cümlesi: [final_findings.md](results/final_findings.md) §5.
- **Gelecek çalışma:**
  - maliyet teriminin yeniden tasarımı;
  - D-BADE'in son AUROC'u da artıracak bir sürümü (v2'de yalnız hız/maliyet üstünlüğü var);
  - gerçek aydınlatma verisi (MVTec AD 2);
  - LLM'li ajan karşılaştırması (B2–B4 hiç çalıştırılmadı);
  - gerçek çok açılı ek kanıt (Real-IAD, CC BY-NC-SA 4.0; lisansı kontrol edilmiş plan DEC-017, uygulanmadı);
  - EfficientAD (GPU ve eğitim gerekir; makaledeki 2 ms / 600+ görüntü/sn GPU ölçümü, burada ölçülmedi) ve daha büyük bir doğrulama kümesiyle model karşılaştırması.

---

## 2. Hazır tablolar

### Tablo 1. Ana sonuç: D-BADE final testte
Kaynak: [final_findings.md](results/final_findings.md) §2, `final_9483e5e964`.

| Karşılaştırma | Ortalama fark | %95 GA | Kazanan / eşit / kaybeden | p (Holm) |
|---|---:|---|---|---:|
| D-BADE − sabit sıra (ana) | −0,039 | [−0,097, +0,004] | 1 / 5 / 3 | 1,00 |
| D-BADE − rastgele | −0,014 | [−0,053, +0,012] | 2 / 5 / 2 | 1,00 |
| D-BADE − kural | −0,041 | [−0,099, +0,000] | 0 / 7 / 2 | 1,00 |

Geliştirmede AUC_norm farkı +0,0089 idi (GA [−0,0014, +0,0201]), yani belirsiz ([s5_findings.md](results/s5_findings.md) §1). D-BADE bütçenin yarısından azını harcadı: 9,4 saniye, sabit sırada 20,5 saniye.

### Tablo 1b. Genişletilmiş D-BADE matrisi (DEC-015, dev_search, 64 küme)
Kaynak: [dbade_v2.md](results/dbade_v2.md), yorum [dbade_v2_findings.md](results/dbade_v2_findings.md).

| Karşılaştırma (AUC_norm) | Ortalama fark | %95 GA | Önde / eşit / geride | p (Holm) |
|---|---:|---|---|---:|
| D-BADE − sabit sıra (ana) | +0,022 | [+0,017, +0,027] | 63 / 1 / 0 | < 0,001 |
| D-BADE − rastgele | +0,013 | [+0,010, +0,017] | 56 / 1 / 7 | < 0,001 |
| D-BADE − kural | +0,010 | [+0,006, +0,014] | 48 / 0 / 16 | < 0,001 |

Ortalama nominal harcama: D-BADE 9,8 sn, sabit sıra 19,0 sn, kural 17,1 sn. Bütçe sonundaki AUROC farkı (D-BADE − sabit) +0,002, p 0,47: anlamlı değil. dev_confirm'de (keşifsel) son ayarın kazancı D-BADE − sabit +0,011, p 0,027.

### Tablo 1c. Bozulma şiddeti eğrisi (v3, 15 ürün, dev_confirm)
Kaynak: [robustness.md](results/robustness.md).

| Bozulma | Temiz | Şiddet 1 | Şiddet 2 | Şiddet 3 |
|---|---:|---:|---:|---:|
| Aydınlatma | 0,988 | 0,922 | 0,782 | 0,652 |
| JPEG | 0,988 | 0,953 | 0,881 | 0,836 |
| Bulanıklık | 0,988 | 0,974 | 0,931 | 0,890 |
| Kontrast | 0,988 | 0,964 | 0,946 | 0,916 |
| Gauss gürültüsü (5 seed) | 0,988 | 0,981 ± 0,004 | 0,972 ± 0,005 | 0,927 ± 0,010 |

AUROC; sabit eşikte dengeli doğruluk ve özgüllük raporda. Ağır aydınlatmada model her görüntüye "kusurlu" der (özgüllük 0); F1 bu durumda yanıltıcıdır.

### Tablo 2. Muayene modeli seçimi (dev_search, ön kayıtlı)
Kaynak: [model_v3_dev.md](results/model_v3_dev.md) §1, DEC-010.

| Aday | Ortalama AUROC (6 ürün) | ms / görüntü |
|---|---:|---:|
| v1 MobileNetV3 | 0,860 | 55 |
| PatchCore 224 | 0,967 | 194 |
| **PatchCore 256 (seçilen)** | **0,982** | 250 |
| PatchCore 320 | 0,985 | 336 |

Seçim kuralı: en yüksek ortalamaya 0,005'ten yakın olan adaylar içinde en hızlısı.

**Boyut ablasyonu (Öncelik 3, dev_confirm, aynı 6 ürün):** 224 / 256 / 320 / 448 → ort. AUROC 0,970 / 0,975 / 0,992 / 0,986; F1 0,966 / 0,970 / 0,967 / 0,963; ms/görüntü 194 / 250 / 336 / 653. 448 daha iyi değil ve 2,6 kat yavaş; çözünürlüğün etkisi ürüne bağlı ve tekdüze değil ([preprocessing.md](results/preprocessing.md)).

### Tablo 2b. Doğruluk araması (DEC-016, 15 ürün, dev_search → dev_confirm bir kez)
Kaynak: [accuracy_search.md](results/accuracy_search.md). 21 adayın tamamı orada.

| Aday | dev_search ort. AUROC | ms / görüntü (CPU) | Not |
|---|---:|---:|---|
| WRN-50, 448, %10, k=1 | 0,9917 | 590 | en yüksek (eşit) |
| Ensemble (WRN-101 + ResNeXt-101 + DenseNet-201), 320, %1, k=3 | 0,9917 | 912 | eşit, 4 kat yavaş |
| **WRN-50, 320, %1, k=1** | **0,9908** | **229** | **seçilen (eşitlerin en hızlısı)** |
| WRN-50, 256, %10, k=1 (v3) | 0,9885 | 286 | etkin model |

| dev_confirm (15 ürün) | v3 | Seçilen | Terfi koşulu |
|---|---:|---:|---|
| Ortalama AUROC | 0,9880 | 0,9896 | ✅ yüksek (GA [−0,009, +0,013]) |
| Ortalama dengeli doğruluk | 0,955 | 0,932 | ❌ düştü |
| En büyük ürün düşüşü | — | ızgara −0,050 | ❌ sınır 0,02 |

Sonuç: terfi yok, v3 etkin. Fark, ürün başına 2–12 sağlam görüntülük doğrulama kümesinin gürültüsünden küçük.

### Tablo 3. v3 final sonuçları, 15 ürün (her biri v3 ile bir kez)
Kaynak: [final_v3_all.md](results/final_v3_all.md). Ayrıntılı tablo (kesinlik, F1, karışıklık matrisi) o dosyada.

| Ürün | Görüntü | AUROC [%95 GA] | Dengeli doğruluk | Doğruluk |
|---|---:|---|---:|---:|
| Şişe | 33 | 1,000 [1,00–1,00] | %100,0 | %100,0 |
| Fındık | 44 | 1,000 [1,00–1,00] | %100,0 | %100,0 |
| Deri | 51 | 1,000 [1,00–1,00] | %100,0 | %100,0 |
| Transistör | 40 | 1,000 [1,00–1,00] | %97,9 | %97,5 |
| Ahşap | 31 | 0,995 [0,97–1,00] | %97,8 | %96,8 |
| Kablo | 60 | 1,000 [1,00–1,00] | %97,3 | %96,7 |
| Metal somun | 46 | 1,000 [1,00–1,00] | %95,9 | %93,5 |
| Halı | 48 | 0,995 [0,98–1,00] | %94,1 | %95,8 |
| Izgara | 30 | 0,989 [0,95–1,00] | %93,8 | %96,7 |
| Vida | 64 | 0,973 [0,93–1,00] | %91,7 | %90,6 |
| Hap | 67 | 0,949 [0,88–0,99] | %90,6 | %91,0 |
| Diş fırçası | 17 | 0,817 [0,55–1,00] | %60,8 | %52,9 |
| Kapsül ² | 52 | 0,995 | %97,7 | %96,2 |
| Fayans ² | 45 | 1,000 | %100,0 | %100,0 |
| Fermuar ² | 60 | 0,975 | %92,3 | %96,7 |
| **Ortalama (15)** | | **0,979** | **%94,0** | **%93,6** |
| Ortalama (ilk açılış 12) | | 0,976 | %93,3 | %92,6 |

² Kapsül, fayans, fermuar (DEC-014): final görüntüleri DEC-008'de v1 ile bir kez görülmüştü (v1 AUROC 0,842 / 0,909 / 0,784); v3 için ilk ve tek ölçüm, ayar yok. Tezde 'ikinci değerlendirme' olarak açıkça yazılmalı.

### Tablo 4. v1 → v3 aynı ürünlerde (final)
Kaynak: [model_card.md](model_card.md).

| Ürün | v1 AUROC | v3 AUROC |
|---|---:|---:|
| Vida | 0,592 | 0,973 |
| Hap | 0,796 | 0,949 |
| Ahşap | 1,000 | 0,995 |

### Tablo 5. İnsan incelemesi (18 vaka, geliştirme galerisi)
Kaynak: [human_review.md](results/human_review.md).

| Ölçü | Değer |
|---|---|
| İncelenen | 18/18 (15 onay, 3 ret) |
| Modelin veri seti etiketiyle uyumu | %100 |
| İnsanın "model doğru" yargısı ile gerçeğin uyumu | %83 |
| Cohen κ | hesaplanamaz (model hiç yanılmadı, varyans yok) |
| Hakem DoD geçme oranı | %100 |

3 ret de modelin doğru biçimde "sağlam" dediği görüntülerde. "Reddet" düğmesi büyük olasılıkla "kusur yok" anlamında kullanıldı. Bu bir arayüz bulgusu olarak yazılabilir; düğmeler sonradan açıklaştırıldı.

### Tablo 5b. Genişletilmiş metrikler (karışıklık matrisi, F1, AUPR, piksel düzeyi)
Kaynak: [metrics_extended.md](results/metrics_extended.md), `scripts/extended_metrics.py`.

| Ölçü | Değer | Not |
|---|---|---|
| TP / FP / TN / FN (15 ürün, final) | 476 / 8 / 178 / 26 | Dondurulmuş eşikte; kayıtlı skorlardan |
| Kesinlik / Duyarlılık / Özgüllük | %98,3 / %94,8 / %95,7 | Mikro (matrisler toplanarak) |
| F1 (dondurulmuş eşik) | 0,966 | |
| AUPR (I-PR) / F1-max (I-F1max) | 0,992 / 0,984 | Ürün ortalaması; F1-max üst sınır |
| P-AUROC / AUPRO (0,3) | 0,979 / 0,924 | dev_confirm, 15 ürün (geliştirme ölçümü) |
| P-AP / P-F1max | 0,585 / 0,590 | Piksel kusur oranı düşük olduğundan doğal olarak küçük |

**Yöntem katkısı olarak anlatılabilir:** Final test tek açılışlıdır (DEC-008/010/013). Yeni metrikler finali yeniden çalıştırmadan, final çalışmalarının kayıtlı görüntü skorlarından ve geliştirmede dondurulmuş eşikle hesaplandı; karışıklık matrisleri final kayıtlarıyla 15/15 birebir doğrulandı. Piksel metrikleri için final ısı haritaları saklanmadığından, ikinci bir final açılışı yerine ayarlamada kullanılmamış dev_confirm bölmesi raporlandı.

### Tablo 5c. Görsel analiz ve başarısızlık örnekleri
Kaynak: [visual_analysis.md](results/visual_analysis.md); şekiller `docs/results/figures/category_grid.png`, `failure_cases.png`.

- 15 ürünlük ızgara: 30 galeri görüntüsünün 29'unda doğru karar; tek hata hapta ince çatlak.
- %80 altı kusur türleri (final): diş fırçası defective 5/12, vida bozuk ön yüz 6/10, hap çatlak 7/10, ahşap delik 3/4, kablo yalıtımda delik 3/4, kapsül ve metal somun çizik 7/9.
- dev_confirm hataları (342 görüntü; 4 FP, 10 FN): yanlış alarmlar sınırda (eşiğin 1,06–1,13 katı); kaçırmalar küçük, ince ya da kenardaki kusurlar (256 px girdi, 8 px patch adımı).

### Tablo 6. Performans ve güvenilirlik
| Ölçü | Değer | Kaynak |
|---|---|---|
| v3 çıkarım süresi | ~250 ms / görüntü (CPU) | model_v3_dev.md |
| 3D ofis, 1280×720 | medyan 30 FPS (worker yükte ve boşta); düşük güç modu 12 FPS | releases/sprint-06/fps_720p.json |
| Yeniden üretim | 3/3 çalıştırma, fark 0 | releases/sprint-06/reproduce.json |
| Docker imajları | API 1,14 GB, worker 3,46 GB | releases/sprint-06/acceptance.md |
| Veri sağlığı | 5 hata türünde recall 1,00, 0 yanlış alarm | acceptance.md AC-02 |
| Kabul ölçütleri | AC-01–AC-34: 31'i karşılandı; AC-18, AC-19, AC-34 kapsam dışı (iddia yok) | releases/sprint-06/acceptance.md |
| Testler ve kapsam | 384 Python testi (gerçek PostgreSQL) + 33 arayüz testi; satır kapsamı %80 | pytest-cov, .github/workflows/ci.yml |
| Sürekli entegrasyon | Her gönderide ruff, pytest, tsc, vitest, vite build (GitHub Actions) | .github/workflows/ci.yml |
| Mimari bağımlılıklar | 9 katman kuralı otomatik testle korunur | tests/unit/test_architecture.py |
| Ajan denetim katmanının süresi | Zincir süresinin %2,0'ı (günlük kullanım, 156 iş) | results/agent_metrics.md |

---

## 3. Olumsuz sonuçlar ve geçerlilik tehditleri

**Olumsuz sonuçlar.** Hepsi raporda olduğu gibi yazılmalı.
1. **v1'de D-BADE ana hipotezi desteklenmedi.** Finalde ortalama fark −0,039 ve anlamlı değil. Geliştirmede de belirsizdi. Bu sonuç geri alınmaz; v2 (DEC-015) ayrı bir ön kayıtla, final açılmadan geliştirme verisinde yapıldı.
1b. **v2'de de D-BADE daha iyi son sonuç bulmadı.** Üstünlüğü yalnız AUC_norm'da (erken ve ucuz iyileşme); bütçe sonundaki AUROC farkı anlamlı değil, kural seçicinin son kazancı biraz yüksek.
2. **Maliyet terimi hata modu.** Karanlık görüntülerde en güçlü eylem ışık normalizasyonuydu, ama bütçenin %67–90'ını tutuyordu. D-BADE bu yüzden onu hiç denemedi. Maliyet terimsiz sürüm sabit sırayla aynı kazancı yakaladı.
3. **Kalite sinyalinin katkısı görülmedi.** Kalite sinyalsiz ablation, D-BADE ile birebir aynı sonucu verdi (RQ3 desteklenmedi). v2'de de 64 kümenin 58'inde birebir aynı.
4. **Diş fırçası zayıf:** dengeli doğruluk %60,8, 12 kusurun 7'si kaçtı. Eşik 5 sağlam görüntülü küçük bir setten seçildi.
5. **Fayansta v1 klasik referansın gerisinde:** final AUROC 0,909'a karşı 0,952. Geliştirmede sıralama tersti.
6. **İkincil karşılaştırmalar (B2–B4) çalıştırılmadı.** RQ2 (tek ajan / statik / dinamik maliyet karşılaştırması) ve RQ4 (doğrulayıcı açık/kapalı) için ölçülmüş üstünlük yok. Bunlar yalnız işlevsel olarak gösterildi. B2 (Optuna/TPE) için gerekçe: kampanya başına en fazla 4 deneme yapılabiliyor, TPE ilk 10 denemeyi rastgele seçtiği için bu bütçede rastgele aramaya (B1) eşittir; D-BADE B1'e karşı AUC_norm'da +0,013 [+0,010; +0,017], son kazançta fark yok ([dbade_vs_classical.md](results/dbade_vs_classical.md)).
7. **Doğruluk araması kazanç getirmedi (DEC-016).** Daha büyük girdi, farklı coreset/k ve 3 omurgalı ensemble geliştirme verisinde v3'ü en çok 0,003 geçti; seçilen aday doğrulamada terfi kuralını geçemedi. Literatürdeki ensemble kazancı bu veride görülmedi.
8. **"Ek kanıt" gerçek başka açı değil.** MVTec AD'de aynı nesnenin ikinci fotoğrafı yok; dönüşüm kopyaları yalnız kararın kırılgan olup olmadığını gösterir. Tutarsızlık özgül de değil: doğru kararların ~%19'unda da kopyalar tutarsız (en çok transistörde, ±5° döndürme normali de "farklı" gösteriyor).
9. **Geri besleme döngüsü doğruluğu artırmadı (DEC-018).** İnsan onaylı 47 sağlam görüntü bankaya eklenince AUROC değişmedi, dengeli doğruluk 0,013 düştü; az sayıda sağlamla yeniden seçilen eşik tek tek görüntüleri sınırın öbür yanına itiyor. Yönlendirmede de klasik modelle çelişki sinyali ek hata yakalamadan iş yükünü artırdı.
10. **Ajanlar doğruluk kazandırmadı; öğrenen yönlendirici kuralı geçemedi (DEC-019).** Aynı model ve eşikle ajan zinciri ile düz hat temiz vakalarda aynı kararı veriyor; ajanların katkısı hatalı girdiyi durdurma ve insana yönlendirmeyle sınırlı. Kalite ölçüsü karanlık/parlak/düşük kontrastlı görüntülerin bir kısmında uyarı eşiğine ulaşmıyor (9/50 hatalı vaka uyarısız geçti).
11. **%1 hata garantisi bu veriyle verilemedi (DEC-020).** Ürün sahibinin hedefi (%95 güvenle en fazla %1 otomatik hata) 695 görüntülük kalibrasyon kümesiyle kanıtlanamadı; sistem güvenli tarafta kaldı (her vaka insana). %90 güvenle w = 0,20 bandı kanıtlanabilirdi, ama ön kayıtlı sıra bu banda ulaşmıyor; sonradan seçmek garantiyi geçersiz kılacağı için seçilmedi. `dev_confirm` değerlendirmesi kör değildir (ön kayıttan önce uygulanabilirlik sayımı yapıldı, DEC-020 §0).
12. **Görüntü Bekçisi ön kayıtlı kuralı geçemedi (DEC-021).** Sessiz hatayı %18'den %0'a indirdi, ama `dev_confirm`de otomatik doğruluğu %99,29'dan %99,27'ye düşürdüğü için ürüne alınmadı. Düşüşün tek nedeni doğru üç kararın insana gitmesi; ölçüt "otomatik hata sayısı artmasın" diye yazılsaydı geçerdi. Bu, ölçütün kötü seçildiğini gösteren bir derstir; sonuç değiştirilmedi. Bekçi ürüne ölçümden sonra verilen ayrı bir ürün sahibi kararıyla girdi ([DEC-022](decisions/DEC-022-image-guard-deployment-owner-decision.md)); bu yüzden R1d sayıları kör bir değerlendirme değildir.
13. **Laboratuvar kanıtı garantiyi hızlandırmıyor (DEC-021).** `dev_confirm`deki tek hata yüzünden laboratuvar başlangıcında kanıt 1'in altında (R1d ile 0,71). %1 / %95 garantisi için kullanımda yaklaşık 479 hatasız denetim, %10 denetim oranıyla yaklaşık 4.790 otomatik karar gerekiyor. Garanti, denetime seçilen her vakanın incelenmesine dayanır; sistem bunu zorlayamaz.

**Geçerlilik tehditleri**
- **Dış:**
  - tek veri seti (MVTec AD);
  - sabit kamera ve ışık;
  - sentetik bozulmalar;
  - D-BADE v1'de yalnız kapsülde, v2'de 4 üründe; saha genellemesi yok (AC-20).
- **İç:**
  - D-BADE parametreleri Sprint 3 pilotundan sonra seçildi;
  - ön bilgi 2 kategori ve kova başına 2 gözleme dayanıyor;
  - v3'ü seçmek, kapsam kararından ([needs.md](../needs.md): "tam PatchCore çekirdekten çıkarıldı") sonra alınan ayrı bir karardır (DEC-010). Gerekçesi ve sırası commit'lerle kayıtlı.
- **İstatistiksel güç:**
  - v1'de 9 hücre (v2'de 64 küme / 320 hücre);
  - v3 final kümelerinde ürün başına 5–24 sağlam görüntü;
  - geniş güven aralıkları (diş fırçası AUROC 0,55–1,00);
  - bootstrap görüntü düzeyinde yapıldı.
- **Yapı:**
  - AUC_norm süreç ölçüsü, final kazancı ise sonuç ölçüsü;
  - nominal maliyet tek bir makinede kalibre edildi;
  - eşik az veriye dayanıyor: AUROC 1,000 iken doğruluk %93–97 olabiliyor.
- **İnsan incelemesi:**
  - tek inceleyici (ürün sahibi);
  - 18 vaka;
  - geliştirme görüntüleri;
  - model hiç yanılmadığı için κ hesaplanamadı (60 vakalık, 2–3 değerlendiricili çalışma DEC-018 ile hazırlandı; kararlar bekleniyor);
  - düğme anlamı karışıklığı.

---

## 4. Ön kayıt zinciri (yöntem bölümünde tablo olarak verilebilir)

| Karar | Ne | Final kaydı |
|---|---|---|
| DEC-007 | D-BADE matrisi ve ana hipotez | — (geliştirme) |
| DEC-008 | v1 + D-BADE final, bir kez | `final_9483e5e964` |
| DEC-010 | v3 seçimi; vida, hap, ahşap finali | `final_3460bce710` |
| DEC-013 | v3, 9 yeni ürün finali | `final_d40cb876c2` |
| DEC-014 | v3, kapsül/fayans/fermuar finali (ikinci değerlendirme) | `final_6e7380c533` |
| DEC-015 | Genişletilmiş D-BADE matrisi + bozulma eğrisi | — (geliştirme; final açılmadı) |
| DEC-016 | Muayene doğruluğu araması (21 aday); terfi kuralı sağlanmadı | — (geliştirme; final açılmadı) |
| DEC-017 | Real-IAD ile gerçek çok açılı ek kanıt (plan; lisans kontrol edildi; uygulanmadı, gelecek çalışma) | — |
| DEC-018 | İnsan döngüde: belirsizliğe göre yönlendirme, geri besleme döngüsü, 60 vakalık değerlendirici çalışması, HITL haritası (ön kayıt) | — |
| DEC-019 | Ajan ablasyonu, hata enjeksiyonu, R1b, öğrenen yönlendirici, açıklama ajanı, 30 → 28 rol (ön kayıt) | — |
| DEC-020 | Garantili insan yönlendirmesi (Learn then Test) ve Güvenli Muayene Kıyası GMK-1 (ön kayıt) | — |
| DEC-021 | Görüntü Bekçisi (Mahalanobis OOD + ezber) ve Kendini Kanıtlayan Sistem (rastgele denetim + e-süreci) (ön kayıt) | — |
| DEC-022 | Görüntü Bekçisi ürüne alındı (ürün sahibi kararı, ölçümden sonra; ön kayıt değil) | — |
| DEC-023 | İkinci model: PaDiM (aynı özellikler, d = 100, ε = 0,01), yalnız dev_confirm; ürün değişmez | `98532d1` |

Her finalde ikinci çalıştırma reddedildi (`releases/sprint-06/final_v4_run.log`).

---

## 5. Kaynakça (projede kullanılan ve künyesi doğrulanmış)

1. Bergmann, P., Fauser, M., Sattlegger, D., Steger, C. (2019). MVTec AD: A Comprehensive Real-World Dataset for Unsupervised Anomaly Detection. CVPR.
2. Roth, K., Pemula, L., Zepeda, J., Schölkopf, B., Brox, T., Gehler, P. (2022). Towards Total Recall in Industrial Anomaly Detection (PatchCore). CVPR. arXiv:2106.08265.
3. Defard, T., Setkov, A., Loesch, A., Audigier, R. (2021). PaDiM: A Patch Distribution Modeling Framework for Anomaly Detection and Localization. ICPR Workshops. arXiv:2011.08785.
4. Cohen, N., Hoshen, Y. (2020). Sub-Image Anomaly Detection with Deep Pyramid Correspondences (SPADE). arXiv:2005.02357.
5. Liu, J. vd. (2023). Deep Industrial Image Anomaly Detection: A Survey. arXiv:2301.11514.
6. Heckler-Kram, L. vd. (2025). The MVTec AD 2 Dataset. arXiv:2503.21622.
7. Zagoruyko, S., Komodakis, N. (2016). Wide Residual Networks. BMVC. (v3 omurgası)
8. Howard, A. vd. (2019). Searching for MobileNetV3. ICCV. (v1 omurgası)
9. Liu, Z., Zhou, Y., Xu, Y., Wang, Z. (2023). SimpleNet: A Simple Network for Image Anomaly Detection and Localization. CVPR. arXiv:2303.15140.
10. Batzner, K., Heckler, L., König, R. (2024). EfficientAD: Accurate Visual Anomaly Detection at Millisecond-Level Latencies. WACV, s. 128–138. arXiv:2303.14535.
11. Gu, Z. vd. (2024). AnomalyGPT: Detecting Industrial Anomalies Using Large Vision-Language Models. AAAI. arXiv:2308.15366.
12. Ji, D., Hu, B., Zhou, Y. (2025). AutoIAD: Manager-Driven Multi-Agent Collaboration for Automated Industrial Anomaly Detection. arXiv:2508.05503 (ön baskı).
13. Tan, R. vd. (2026). IndusAgent: Agentic Reinforcement Learning for Cross-Category Industrial Anomaly Detection. arXiv:2605.20682v3 (ön baskı; v1 başlığı "Reinforcing Open-Vocabulary Industrial Anomaly Detection with Agentic Tools").
14. Zou, Y., Jeong, J., Pemula, L., Zhang, D., Dabeer, O. (2022). SPot-the-Difference Self-Supervised Pre-training for Anomaly Detection and Segmentation (VisA veri seti). ECCV. arXiv:2207.14315.
15. Bergmann, P., Batzner, K., Fauser, M., Sattlegger, D., Steger, C. (2022). Beyond Dents and Scratches: Logical Constraints in Unsupervised Anomaly Detection and Localization (MVTec LOCO AD). IJCV.
16. Wang, C. vd. (2024). Real-IAD: A Real-World Multi-View Dataset for Benchmarking Versatile Industrial Anomaly Detection. CVPR. arXiv:2403.12580.
17. Angelopoulos, A. N., Bates, S., Candès, E. J., Jordan, M. I., Lei, L. (2021). Learn then Test: Calibrating Predictive Algorithms to Achieve Risk Control. arXiv:2110.01052.
18. Angelopoulos, A. N., Bates, S., Fisch, A., Lei, L., Schuster, T. (2022). Conformal Risk Control. arXiv:2208.02814.
19. Xu, Y., Guo, W., Wei, Z. (2025). Selective Conformal Risk Control. arXiv:2512.12844.
20. Thai, G. H., Anh, N. T. (2026). How Many Categories Are Enough? Distribution-Free Certification Limits for Few-Shot Anomaly Thresholds. arXiv:2610.00236.
21. Ledoit, O., Wolf, M. (2004). A well-conditioned estimator for large-dimensional covariance matrices. Journal of Multivariate Analysis, 88(2).
22. Lee, K., Lee, K., Lee, H., Shin, J. (2018). A Simple Unified Framework for Detecting Out-of-Distribution Samples and Adversarial Attacks. NeurIPS. arXiv:1807.03888.
23. Waudby-Smith, I., Ramdas, A. (2024). Estimating means of bounded random variables by betting. JRSS-B. arXiv:2010.09686.
24. Ramdas, A., Grünwald, P., Vovk, V., Shafer, G. (2023). Game-theoretic statistics and safe anytime-valid inference. Statistical Science. arXiv:2210.01948.

Künyeleri yazmadan önce yayın yerini ve yılını kontrol et. 1–6 ve 9–16 [literature_matrix.md](literature_matrix.md)'den, 7–8 model kartından geliyor. 9, 10, 13, 14 ve 16 arXiv üst verisinden; 11 ve 12 arXiv sayfalarından doğrulandı (15 Aralık 2026). 15 (MVTec LOCO) arXiv'de yok; künyesi dergiden kontrol edilmeli. 17–20 [DEC-020](decisions/DEC-020-certified-routing-and-safety-benchmark-preregistration.md)'den; arXiv üst verisinden doğrulandı (yayın yerleri arXiv'de yazmıyor, ön baskı olarak verildi). 21–24 [DEC-021](decisions/DEC-021-image-guard-and-self-certifying-system-preregistration.md)'den; 22–24'ün arXiv numaraları doğrulandı, 21'in ve 23'ün dergi künyeleri bellekten yazıldı, kontrol edilmeli.

## 6. Tez yazarken eklenecekler
- Bütçeli deney seçimi literatürü (Bayesçi optimizasyon, Hyperband ve bandit yöntemleri) ve veri merkezli yapay zekâ. Özgünlük iddiası bunlarla karşılaştırılmadan kurulmamalı (AC-17).
- Ekran görüntüleri: güncel arayüz `releases/sprint-06/screenshots/10–13-yeni-arayuz-*.png` (Muayene, Ajanlar 3D ofis, Deneyler, Proje).
- Mimari şeması: [architecture_components.md](architecture_components.md)'deki tablo şemaya dönüştürülebilir.
