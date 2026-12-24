# Literatür Matrisi ve Konumlandırma (AC-17, Öncelik 9)

- **İlk sürüm:** 16 Kasım 2026. **Yeniden yazıldı:** 15 Aralık 2026 (Öncelik 9).
- **Kural:** Tablodaki her sayı makalenin kendisinden okundu (arXiv sayfası; tablo ya da bölüm numarası satırın notunda). Makalede olmayan bir değer tahmin edilmedi; "raporlanmadı" yazıldı.
- **Uyarı:** Bu tezin sayıları kendi kilitli bölmemizde (`split_v1`, final bir kez açıldı) ölçüldü. MVTec AD'nin standart test kümesinin tamamı değil. Bu yüzden literatürdeki sayılarla **yan yana konur ama yarıştırılmaz**.
- **PatchCore ile ayrıntılı karşılaştırma:** ürün başına tablolar [patchcore_karsilastirma.md](patchcore_karsilastirma.md), kaynak bağlantıları [patchcore_kaynaklar.md](patchcore_kaynaklar.md).

## 1. Karşılaştırma tablosu

I-AUROC: görüntü düzeyi AUROC. P-AUROC: piksel düzeyi AUROC. Değerler MVTec AD ortalaması (%), aksi yazmıyorsa.

| Yöntem | Yıl, yayın yeri | Eğitim gerekiyor mu | GPU | I-AUROC | P-AUROC | Ajan var mı | İnsan onayı var mı |
|---|---|---|---|---:|---:|---|---|
| **Klasik (tek model)** | | | | | | | |
| PaDiM (WR50-Rd550) | 2020, ICPR çalıştayları | Hayır: derin ağ eğitilmez, normal görüntülerden Gauss dağılımı kestirilir (CPU'da ortalama 150 sn) | Gerekmiyor | 95,3 ¹ | 97,5 | Hayır | Hayır |
| PatchCore | 2022, CVPR | Hayır: ImageNet özellikleri + normal patch bellek bankası (coreset) | Makalede gerek olarak belirtilmiyor | 99,1 (coreset %25); 99,6 (3 omurgalı ensemble) ² | 98,1; 98,2 (ensemble) | Hayır | Hayır |
| SimpleNet | 2023, CVPR | Evet: ürün başına uyarlayıcı + ayırıcı, 160 epoch | Evet (hız ölçümü 3080 Ti, 77 FPS) | 99,6 | 98,1 | Hayır | Hayır |
| EfficientAD (S / M) | 2024, WACV | Evet: öğrenci–öğretmen + otokodlayıcı (yazarlara göre yaklaşık 20 dk) | Evet (gecikme A6000'de 2 ms) | 98,8 / 99,1 ³ | Tam aralıkta raporlanmadı (konumlandırma AU-PRO ile) ³ | Hayır | Hayır |
| **LLM ve ajan tabanlı** | | | | | | | |
| AnomalyGPT | 2024, AAAI | Evet: istem öğrenici ve kod çözücü eğitilir, LLM (Vicuna-7B) dondurulur | Evet (2 × RTX 3090) | 97,4 (denetimsiz); 94,1 (tek örnek) ⁴ | 93,1; 95,3 (tek örnek) | Hayır (çok turlu diyalog var, ajan yok) | Hayır |
| AutoIAD | 2025, arXiv ön baskı | Evet: ajanların ürettiği boru hattı model eğitir | Makalede belirtilmiyor | Standart I-AUROC yok: boru hattı düzeyinde AUROC %63,69 (en iyi LLM: Gemini-2.5-Flash) ⁵ | Raporlanmadı | Evet: LLM'li çok ajan (Yönetici → Veri Hazırlama, Veri Yükleyici, Model Tasarımı, Eğitici) | Hayır ("insan katılımı olmadan" çalışır; denetimi Yönetici ajan yapar) |
| IndusAgent | 2026, arXiv ön baskı (v3, Ekim 2026) | Evet: Qwen3-VL-8B üzerinde SFT + araçlı pekiştirmeli öğrenme (GRPO) | Evet (4 × A100 80 GB) | AUROC raporlanmadı: 5 veri setinde ortalama **dengeli doğruluk** %83,5; v1 tablosunda MVTec %83,6 ⁶ | Raporlanmadı | Evet: araç kullanan tek MLLM ajan (kırpma, iyileştirme, ölçme, karşılaştırma, doku analizi, dış model görüşü) | Hayır |
| **Bu tez (ADAPT-Vision AI)** | 2026 | **Hayır:** PatchCore tarzı bellek bankası; gradyanla eğitim yok | **Hayır:** yalnız CPU (Intel Core Ultra 7 155H) | 97,9 (15 ürün, kilitli final, tek açılış) ⁷ | 97,9 (`dev_confirm`, geliştirme ölçümü) ⁷ | **Evet:** 28 deterministik ajan, Ed25519 imzalı mesajlar, LLM karar döngüsünde yok | **Evet:** belirsiz, kalite uyarılı ve tekrar şüpheli vakalar insana gider; bellek bankasına ekleme ikinci bir insan onayı ister; net vakalar otomatik karar alır ama düzeltilebilir ⁸ |

**Notlar**

1. PaDiM Tablo V (tüm sınıflar), Tablo III (piksel). Aynı makalede EfficientNet-B5 omurgasıyla I-AUROC 97,9.
2. PatchCore Tablo 1–2 (coreset %25 / %10 / %1: 99,1 / 99,0 / 99,0). %99,6, Tablo 4'teki 3 omurgalı ve 320 piksel girdili ensemble'dan geliyor. Özetteki "%99,6'ya kadar" ifadesi bu satırdır.
3. EfficientAD Tablo 2 (MAD sütunu, 5 çalıştırma ortalaması). Makale MVTec AD'de piksel AUROC'u tam aralıkta vermiyor; konumlandırmayı AU-PRO ile ölçüyor (ek tablolarda S 93,1 / M 93,5).
4. AnomalyGPT Tablo 2–4. Tek örnekli sonuç, VisA'da eğitilmiş modelin MVTec AD'ye aktarılmasıyla alındı; hedef veride parametre eğitilmedi.
5. AutoIAD Tablo 2–3. Değer, ajanların uçtan uca ürettiği boru hattının başarısını ölçer (başarısız görevler sıfır sayılır). Görüntü/piksel ayrımı yapılmamış. Bu yüzden klasik yöntemlerin AUROC'uyla aynı ölçü değil.
6. IndusAgent'ın ilk sürümü (v1, Mayıs 2026) "açık sözlüklü, sıfır örnekli" olarak tanıtılmıştı ve MVTec AD, VisA, MPDD, DTD, SDD'de sıfır örnekli en iyi sonucu raporluyordu. Son sürümün (v3) başlığı "Agentic Reinforcement Learning for Cross-Category Industrial Anomaly Detection" oldu. Ana metrik dengeli doğruluk: ayrık ürün kategorilerinde 5 veri seti ortalaması %83,5. Doğrudan Qwen3-VL-Max çıkarımı aynı protokolde %79,4. Bu, AUROC ile karşılaştırılamaz.
7. Kaynak: [final_v3_all.md](results/final_v3_all.md), [metrics_extended.md](results/metrics_extended.md). 15 ürünün 3'ünde (kapsül, fayans, fermuar) final görüntüleri daha önce v1 ile bir kez görülmüştü; bu ürünler için v3 ölçümü "ikinci değerlendirme"dir (DEC-014). P-AUROC final ısı haritaları saklanmadığı için finalden değil, ayarlamada kullanılmamış `dev_confirm` bölmesinden.
8. İnsanın karar verdiği 7 nokta: [hitl_map.md](results/hitl_map.md). Yönlendirme kuralı R1b (DEC-019). `dev_confirm`de vakaların %40,9'u otomatik karar alır, bu kararların doğruluğu %99,3.

## 2. Veri setleri

| Veri seti | Yıl, yayın yeri | İçerik | Bu projede |
|---|---|---|---|
| MVTec AD (Bergmann vd.) | 2019, CVPR | 15 ürün/doku; eğitimde yalnız sağlam görüntü; piksel maskeleri | **Kullanıldı.** Tüm deneyler; kilitli `split_v1` |
| VisA (Zou vd.) | 2022, ECCV | 12 nesne, 3 alan; 10.821 görüntü (9.621 sağlam, 1.200 anomali); görüntü ve piksel etiketi | Kullanılmadı. AnomalyGPT'nin tek örnekli sonucu bu veride eğitilmiş modelden |
| MVTec LOCO AD (Bergmann vd.) | 2022, IJCV | Yapısal ve **mantıksal** anomaliler (yanlış sıra, eksik parça) | Kullanılmadı. Patch tabanlı yöntemlerin zayıf olduğu mantıksal anomaliler kapsam dışı |
| Real-IAD (Wang vd.) | 2024, CVPR | 30 nesne, yaklaşık 150 bin görüntü, **çok açılı** çekim, örnek düzeyi metrikler. Yazarlara göre MVTec'te yöntemler %99 AUROC'ta doygunluğa ulaştı | Kullanılmadı. Çok açılı ek kanıt planı yazıldı ama uygulanmadı ([DEC-017](decisions/DEC-017-real-iad-multiview-evidence-plan.md)). IndusAgent'ın eğitim verisi bu setten |
| MVTec AD 2 (Heckler-Kram vd.) | 2025, arXiv | Aydınlatma değişimi gibi zorlaştırılmış senaryolar | Kullanılmadı. Sentetik aydınlatma kaymamızın gerekçesi |

## 3. Bu tez nerede duruyor?

### 3.1 Ajanların rolü farklı

- **AutoIAD**, LLM ajanlarını **modeli geliştirmek** için kullanıyor: veri hazırlar, kod yazar, model eğitir. Çıktısı her çalıştırmada değişebilir; başarı LLM'e göre %0 ile %63,69 arasında oynuyor.
- **IndusAgent**, ajanı **çıkarımın kendisi** için kullanıyor: 8B parametreli bir görsel-dil modeli, araç çağırarak her görüntüye karar veriyor.
- **AnomalyGPT** ajan değil. Bir görsel-dil modeline anomali tespiti ve çok turlu soru-cevap ekliyor.
- **Bu tezde** ajanlar kararı LLM ile vermiyor. Kararı ölçülmüş bir model (PatchCore tarzı) ve sabit eşik veriyor. 28 ajanın işi şunlar:
  - dosyanın bütünlüğünü, kaynağını ve split'ini denetlemek;
  - kaliteyi ölçmek;
  - vakayı insana yönlendirmek;
  - her adımı imzalı mesajla kaydetmek.

  Aynı girdi her seferinde aynı çıktıyı verir.

### 3.2 Bu tezin farkları

1. **Deterministik, imzalı ve denetlenebilir ajanlar.**
   - Her mesaj Ed25519 ile imzalı, JSON Schema sözleşmesine uygun.
   - Ajan ablasyonunda (DEC-019) düz hat kasıtlı hatalı 50 vakanın hiçbirini yakalamadı; ajan zinciri 41'ini yakaladı. Doğruluk iki yolda aynı.
2. **CPU'da eğitimsiz çalışma.** Gradyanla eğitim yok, GPU yok. Yeni ürün eklemek, normal görüntülerden bellek bankası kurmak ve `dev_search`te eşik seçmekten ibaret.
3. **Bütçeli ve önceden kayıtlı deney seçimi (D-BADE).**
   - Veri ve model eylemleri aynı bütçe altında seçilir.
   - Kural sonuç görülmeden commit edilir (DEC-007, DEC-015).
   - Genişletilmiş matriste D-BADE sabit sıradan +0,022 AUC_norm iyi (Holm p < 0,001). Kazanç hız ve maliyetten geliyor; bütçe sonundaki AUROC farkı anlamlı değil.
4. **Kilitli final test.** Final alanı proje dışında ve ajanlara kapalı; her dondurulmuş paket için bir kez açılır. İkinci çalıştırma reddedilir.
5. **Zorunlu insan onayı.**
   - İnsana giden vakalar: belirsiz, kalite uyarılı ya da tekrar şüpheli olanlar.
   - Bellek bankasına görüntü eklemek iki insan adımı ister: reddeden kişi ve ayrı bir onay (DEC-018).
   - Net vakalar otomatik karar alır ama insan düzeltebilir.
6. **Garanti ve güvenlik ölçüsü (DEC-020, bu tezin kendi katkısı).**
   - *Garantili yönlendirme:* otomatik kararların hata oranı için "%(1 − δ) güvenle en fazla α" üst sınırı (Learn then Test). Garanti verilemiyorsa sistem güvenli tarafta kalır ve bunu söyler. Ürün sahibinin %1 / %95 hedefi bu veriyle verilemedi; en az 299 hatasız otomatik karar gerekir ([certified_router.md](results/certified_router.md)).
   - *Güvenli Muayene Kıyası (GMK-1):* 10 hata türlü 90 vaka, manifestli. Yeni ölçü sessiz hata oranı: yalın hat %90, ajan zinciri %18 ([safety_benchmark.md](results/safety_benchmark.md)).
   - *Görüntü Bekçisi ve Kendini Kanıtlayan Sistem (DEC-021):* eğitimsiz Mahalanobis OOD ve ezber denetimi GMK-1'de sessiz hatayı %18'den %0'a indirdi ([image_guard.md](results/image_guard.md)); ön kayıtlı ürüne alma kuralını küçük bir farkla geçemedi, ürün sahibi kararıyla ürüne alındı (DEC-022). Rastgele denetim ve her an geçerli e-süreci, %1 garantisi için eksik veriyi kullanımda topluyor: bugün 479 hatasız denetim gerekli ([self_certification.md](results/self_certification.md)). Mahalanobis OOD (Lee vd. 2018) ve bahisle güven dizileri (Waudby-Smith ve Ramdas) literatürde var; katkı bunların muayene hattına bağlanması.
   - *Özgünlük sınırı:* Konformal risk kontrolü (Angelopoulos vd. 2021, 2022), seçici risk kontrolü (Xu vd. 2025) ve anomali eşiği için dağılımdan bağımsız sertifika sınırları (Thai ve Anh 2026) literatürde var. Katkı yöntem değil; bunların deterministik bir ajan zincirindeki insan yönlendirmesine bağlanması, veri yetmezliği sınırının ölçülmesi ve güvenlik kıyasıyla birlikte raporlanması.

### 3.3 İddia

- **Kurulmayan iddia:** "Doğrulukta en iyi." Bu tez doğrulukta en iyi değildir.
  - MVTec AD'de PatchCore, SimpleNet ve EfficientAD %99'un üstünde I-AUROC raporluyor; bizim 15 üründeki final ortalamamız %97,9.
  - Daha büyük girdi ve ensemble denemesi (DEC-016) bu farkı kapatmadı.
- **Kurulan iddia:** **güvenilirlik, tekrarlanabilirlik ve düşük maliyet.**
  - *Güvenilirlik:* hatalı girdiler sessizce karara dönüşmez (sessiz hata %90 → %18); otomatik kararların doğruluğu %99,3; garanti istenip veri yetmediğinde sistem güvenli tarafta kalır.
  - *Tekrarlanabilirlik:* deterministik ajanlar, ön kayıtlı kurallar, tek açılışlı final, hash doğrulamalı kayıtlar.
  - *Düşük maliyet:* GPU yok, eğitim yok, LLM çağrısı yok. Vaka başına yaklaşık 1 saniye, yalnız CPU.

## 4. Bu tezin katkısı ne değildir

- Yeni bir anomali tespit modeli değildir. Model, literatürdeki patch-NN ailesinin küçük bir CPU örneğidir.
- MVTec AD üzerinde en iyi sonuç iddiası değildir.
- LLM tabanlı ajan sistemi değildir. Ajanlar kural tabanlıdır (DEC-005). İsteğe bağlı LLM açıklama ajanı kararı değiştirmez ve varsayılan olarak kapalıdır (DEC-011, DEC-019).
- AutoIAD veya IndusAgent ile aynı görevde ölçülmüş bir karşılaştırma değildir. Bu sistemler çalıştırılmadı; tablo yalnız makalelerin kendi raporladıklarını gösterir.

## 5. Diğer kaynaklar (önceki matristen)

| Kaynak | Bu projede rolü |
|---|---|
| Cohen ve Hoshen, 2020: SPADE (arXiv 2005.02357) | Önceden eğitilmiş özelliklerle kNN; `m_knn_3` eylemi ve kNN'nin temel yaklaşım olarak seçilmesi |
| Liu vd., 2023: Endüstriyel anomali tespiti taraması (arXiv 2301.11514) | Giriş ve ilgili çalışmalar çerçevesi |
| Heckler-Kram vd., 2025: MVTec AD 2 (arXiv 2503.21622) | Aydınlatma kayması koşulunun gerekçesi |

## 6. Literatür taramasında açık kalanlar

1. Bütçeli hiperparametre arama (TPE, Hyperband, BOHB) ile D-BADE'nin karşılaştırılması: B2, çalıştırılmadı.
2. Veri merkezli yapay zekâ ve otomatik veri temizleme literatürü.
3. AutoIAD ve IndusAgent ile aynı bölmede ölçülmüş karşılaştırma: GPU ve LLM gerektirir, bu tezin kapsamı dışında.
