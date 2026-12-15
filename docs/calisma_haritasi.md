# ADAPT-Vision AI — Çalışma Haritası

Bu dosya projeyi baştan sona öğrenmen için hazırlandı. Amaç: jüri hangi noktadan sorarsa sorsun, ne yaptığını, **neden** öyle yaptığını ve sayısını söyleyebilmen.

**Nasıl kullanılır?** 8 aşama var. Her aşamada:
- **Öğreneceğin:** o aşamanın özü, sade dille;
- **Oku:** sırayla açacağın dosyalar;
- **Kendini sına:** kitabı kapatıp sesli cevaplayacağın sorular. Cevaplayamadığın soru varsa aşamayı bitmiş sayma.

Sonda üç ek var: **ezber sayı kartı**, **terimler sözlüğü** ve **jüri soruları**.

Önerilen tempo: günde bir aşama (Aşama 4 ve 6 için ikişer gün). Yaklaşık 10 gün.

---

## Aşama 1 — Büyük resim (1 gün)

### Öğreneceğin
**Tek cümlelik özet:** Fabrikada ürün fotoğraflarındaki kusurları bulan, eğitim gerektirmeyen ve CPU'da çalışan bir muayene sistemi. Etrafında 28 deterministik ajan var; bu ajanlar her kararı denetler, kayda geçirir ve gerektiğinde insana sorar.

**Tezin iddiası doğruluk değil.** Final ortalaması %97,9 AUROC; literatürdeki en iyi yöntemler %99'un üstünde. İddia: **güvenilirlik, tekrarlanabilirlik, düşük maliyet**.

**Bir görüntünün yolculuğu** (bunu ezbere anlatabilmelisin):
1. Kullanıcı sitede görüntüyü seçer, vaka açılır.
2. Koordinatör işi alır.
3. **Kontroller:** dosya bozuk mu (Bütünlük Denetçisi), final testten mi geliyor (Split Bekçisi), karanlık ya da bulanık mı (Kalite Ölçümcüsü), eğitim görüntüsünün kopyası mı (Tekrar Avcısı).
4. **Muayene:** PatchCore görüntüyü normal örneklerle karşılaştırır, bir skor ve ısı haritası üretir.
5. **Denetim:** Şema Kapısı ve İzin Kapısı mesajları kontrol eder. Denetçi kararın sınırlarını yazar. Kanıt Araştırmacısı iddialara kaynak bulur.
6. **Yönlendirme (R1d):** Vaka net mi? Netse otomatik karar alır, değilse İnsan Onay Masası'na gider. Görüntü Bekçisi de burada çalışır.
7. **Hakem:** 9 maddelik "bitti mi" (DoD) kontrolünü yapar. Koordinatör vakayı kapatır.
8. Otomatik kararların %10'u rastgele denetime seçilir; senin onayın garanti kanıtına eklenir.

### Oku
1. [README.md](../README.md): projenin vitrini, her önceliğin bir satır özeti.
2. [thesis_outline.md](thesis_outline.md) §1 (bölüm iskeleti): tezin kendisi bu dosyanın üzerine yazılacak.
3. [needs.md](../needs.md) §1–§3: ilk istek, problem ve araştırma soruları RQ1–RQ5.

### Kendini sına
- Projeyi 30 saniyede anlat.
- Neden "en doğru model" iddiası kurmuyoruz?
- Bir vaka hangi durumda insana gider? En az 5 neden say.
- RQ1 nedir?

---

## Aşama 2 — Veri ve dürüstlük düzeni (1 gün)

### Öğreneceğin
- **Veri seti: MVTec AD.** 15 ürün (şişe, kablo, kapsül, halı, ızgara, fındık, deri, metal somun, hap, vida, fayans, diş fırçası, transistör, ahşap, fermuar). Lisansı CC BY-NC-SA 4.0, yani yalnız ticari olmayan kullanım. Her örnek tek fotoğraf.
- **Kilitli bölünme `split_v1`, toplam 5.354 görüntü:**
  - `train` 3.629: yalnız sağlam görüntüler; modelin "normal" bilgisi.
  - `dev_search` 695: eşik ve ayar seçmek için.
  - `dev_confirm` 342: seçilen şeyi bir kez doğrulamak için.
  - `final_test` 688: tezin asıl sonucu; **her paket için yalnız bir kez açılır**.
- **Sızıntı önlemi:** aynı görüntünün kopyaları SHA-256 grup kimliğiyle aynı bölüme düşer.
- **Final alanı korumalı:** final görüntüleri proje klasörünün dışında duruyor ve ajanlar onlara erişemiyor. Split Bekçisi final görüntüsünü görürse vakayı durdurur.
- **Ön kayıt:** Her deneyde kural sonuçtan **önce** yazılıp commit ediliyor, sonra ölçülüyor. Kural tutmazsa sonuç değiştirilmiyor. 22 karar belgesi (DEC-001 … DEC-022) bu zinciri oluşturuyor.

**Neden bu kadar katı?** Eşiği ya da modeli final verisine bakarak seçersen, final sonucu gerçek performansı değil senin seçimini ölçer (aşırı uyum). Ön kayıt bunu önler ve tezin en güçlü yöntem tarafıdır.

### Oku
1. [data_card.md](data_card.md): veri kartı.
2. [DEC-003](decisions/DEC-003-category-and-split-lock.md) (bölünme kilidi), [DEC-008](decisions/DEC-008-final-evaluation-protocol.md) (finalin bir kez açılması).
3. [thesis_outline.md](thesis_outline.md) §4: ön kayıt zinciri tablosu.
4. Kod (bakman yeter): `src/adapt_vision/data/split_guard.py`, finale erişimi engelleyen bekçi.

### Kendini sına
- Dört bölümün adını, sayısını ve her birinin ne için kullanıldığını söyle.
- `dev_search` ile `dev_confirm` neden ayrı?
- "Final bir kez açılır" kuralı neden önemli? Bir kez daha açsaydık ne olurdu?
- Kapsül, fayans ve fermuar finali neden "ikinci değerlendirme" sayılıyor? (İpucu: DEC-014)

---

## Aşama 3 — Muayene modeli (1 gün)

### Öğreneceğin
**PatchCore'un sade anlatımı:**
1. ImageNet'te önceden eğitilmiş bir ağ (WideResNet-50-2) görüntüyü küçük parçalara (patch) ayırır ve her parçayı bir sayı dizisiyle (özellik) temsil eder. **Ağı yeniden eğitmiyoruz.**
2. Sağlam `train` görüntülerinin parça özellikleri bir **bellek bankasında** toplanır. Banka küçültülür (coreset %10, en fazla 20.000 parça).
3. Yeni görüntünün her parçası bankadaki en yakın normal parçayla karşılaştırılır. En uzak parçanın uzaklığı görüntünün **anomali skorudur**; uzaklıkların haritası da **ısı haritasıdır**.
4. Skor, ürüne özel **eşikle** karşılaştırılır. Eşik `dev_search`te Youden kuralıyla seçildi: duyarlılık + özgüllük − 1 en büyük olacak şekilde.

**Sürümler:**
- **v1:** MobileNetV3 + patch-NN. Hızlı ama zayıf (dev_search ortalaması 0,860).
- **v3:** PatchCore, 256 piksel girdi, layer2+3 özellikleri. dev_search ortalaması 0,982; görüntü başına yaklaşık 250 ms (CPU).

**Seçim kuralı:** "En yüksek ortalamaya 0,005'ten yakın adaylar içinde en hızlısı." Bu yüzden 320 piksel (0,985) yerine 256 piksel seçildi.

**Sonuçlar:**
- Final, 15 ürün: ortalama AUROC **0,979**, dengeli doğruluk %94,0. İlk kez açılan 12 üründe 0,976.
- En zayıf ürün diş fırçası: AUROC 0,817, dengeli doğruluk %60,8. Eşik yalnız 5 sağlam görüntüden seçildi.
- **Doğruluk araması (DEC-016):** 21 aday denendi. Doğrulamada terfi kuralını geçen olmadı; v3 kaldı.
- **Sağlamlık:** temizde 0,988. En ağır bozulmada aydınlatma 0,652, JPEG 0,836, bulanıklık 0,890. Ağır aydınlatmada sabit eşik çöker.

**Önemli ayrım:** AUROC eşikten bağımsızdır, doğruluk eşiğe bağlıdır. Bu yüzden AUROC 1,000 iken doğruluk %93 olabilir: sıralama kusursuz, ama eşik az veriyle seçildi.

### Oku
1. [model_card.md](model_card.md).
2. [model_v3_dev.md](results/model_v3_dev.md), [final_v3_all.md](results/final_v3_all.md).
3. [accuracy_search.md](results/accuracy_search.md), [robustness.md](results/robustness.md).
4. Kod: `src/adapt_vision/vision/patchcore.py` (`fit`, `greedy_coreset`, `PatchCoreModel.score`).

### Kendini sına
- PatchCore neden "eğitimsiz"? Neyi öğreniyor, neyi öğrenmiyor?
- Coreset nedir, neden var?
- AUROC ile dengeli doğruluk arasındaki fark ne?
- Neden 320 değil 256? Neden ensemble değil?
- Diş fırçası neden zayıf?

---

## Aşama 4 — Ajanlar ve sistem mimarisi (2 gün)

### Öğreneceğin
**Ajan burada ne demek?** Her ajan, belirli bir yeteneği olan ve kaydı tutulan **deterministik bir yazılım rolü**. LLM değil. Karar döngüsünde LLM bilinçli olarak yok (DEC-005, DEC-011), çünkü LLM aynı girdiye her zaman aynı cevabı vermez ve denetlenmesi zordur.

**28 rol.** Başta 30'du; iş yapmayan 2 rol birleştirildi (DEC-019). Hangi adımı hangi rolün yaptığı görev dağıtım grafından (TAG) gelir; elle eşleme yok.

**Mimari katmanlar:**
- **Arka uç:** FastAPI.
- **Veri tabanı:** PostgreSQL, şeması Alembic ile sürümlü.
- **Worker:** torch'lu analiz süreci.
- **Arayüz:** Vite + Three.js (3D ofis).
- **Kurulum:** Docker Compose.

**Mimari bileşenleri bir cümleyle bil:**
- **MCP:** araçları dış istemcilere açan protokol.
- **A2A:** ajanlar arası görev devri.
- **TAG:** görev → rol ataması.
- **RAG:** BM25 + TF-IDF ile kaynak pasajı arama. **CAG:** bu aramanın önbelleği.
- **JSON Schema:** her mesajın biçim sözleşmesi.
- **Ed25519:** her ajan mesajının imzası; kimin ne dediği inkâr edilemez.
- **Hakem:** 9 maddelik "bitti mi" (DoD) kontrolü.
- **WebSocket:** canlı olay akışı.

**Güvenilirlik:**
- 60 dakikalık oturum ve kaldığı yerden devam;
- yarıda kalan iş aynı rotayla sürer;
- hash doğrulamalı geri dönüş;
- 3/3 yeniden üretimde fark 0.

**Yönlendirme kuralının evrimi** (önemli; jüri sorabilir):

| Kural | Karar | Ne ekledi? |
|---|---|---|
| R1 | DEC-018 | Oran 0,85–1,15 bandındaysa ya da v3 ile klasik model çelişiyorsa insana; net vaka otomatik |
| R1b | DEC-019 | + kalite uyarısı ya da yakın kopya → insan |
| R1c | DEC-020 | İstatistiksel garanti denemesi; üründe değil |
| **R1d** | **DEC-022** | **+ Görüntü Bekçisi bayrağı → insan (şu an üründe)** |

**"Neden ajan?" sorusunun ölçülmüş cevabı (DEC-019 ablasyonu):** Aynı 90 vaka hem düz hattan (skor → eşik) hem ajan zincirinden geçti.
- Temiz vakalarda doğruluk **aynı** (%97,5). Ajanlar doğruluk kazandırmıyor.
- 50 kasıtlı hatalı vakada ajan zinciri 41'ini yakaladı. Düz hat 45'inde uyarısız karar verdi, 5'inde çöktü.
- Bedel: vaka başına 0,10 sn yerine 1,03 sn.

**Sonuç:** Ajanların katkısı **güvenlik ve denetlenebilirlik**.

### Oku
1. [architecture_components.md](architecture_components.md).
2. [DEC-005](decisions/DEC-005-conditional-routing-and-messages.md), [DEC-006](decisions/DEC-006-thirty-agent-roster.md), [DEC-011](decisions/DEC-011-architecture-components-no-llm.md).
3. [agent_ablation.md](results/agent_ablation.md), [learned_router.md](results/learned_router.md).
4. Kod: `src/adapt_vision/agents/pipeline.py` (dosyanın başındaki adım listesi), `src/adapt_vision/agents/router.py` (`triage` fonksiyonu).
   - Not: pipeline.py'nin başındaki açıklama `features`/`match` adımlarında hâlâ "MobileNetV3" yazıyor. O v1'den kalma; v3'te bu adımları PatchCore yapıyor.
5. **Uygulama:** Siteyi aç, bir vaka oluştur, **Ajanlar** sekmesinde adımları canlı izle (aşağıda Aşama 8).

### Kendini sına
- Bir vakanın adımlarını sırayla ve rolleriyle say. En az 15 adım.
- Neden LLM kullanmadık? LLM nerede var? (İpucu: açıklama ajanı, kapalı ve kararı değiştirmiyor.)
- Mesajlar neden imzalı?
- Ajanlar doğruluğu artırmıyorsa neden varlar? Sayıyla cevap ver.
- Öğrenen yönlendirici neden üründe değil? (Otomatik oranı %77,5'e çıkardı ama hataları daha az yakaladı.)

---

## Aşama 5 — D-BADE: bütçeli deney seçimi (1 gün)

### Öğreneceğin
**Problem:** Model kötüleştiğinde (ör. karanlık görüntüler) ne yapmalı? Veriyi mi düzeltmeli (ışık normalizasyonu, çözünürlük), modeli mi değiştirmeli (banka büyütme, k-NN)? Bütçe sınırlı.

**D-BADE (adı bu projede kondu; belgelerde resmî bir açılımı yok, jüri sorarsa "veri farkındalıklı, bütçeli deney seçimi" diye anlat):** Her aday eylem için beklenen faydayı, belirsizliği ve maliyeti tahmin eder, en iyi oranı seçer:

```
score(a) = [ beklenen kazanç + β · belirsizlik ] / [ ε + maliyet payı ]
```

- **Eylem kataloğu:** veri eylemleri (`d_illum_norm`, `d_resolution_320`, `d_bank_brightness_aug`) ve model eylemleri (`m_bank_10k`, `m_knn_3`, `m_layer_7`).
- **Karşılaştırılanlar:** sabit sıra, rastgele, kural, D-BADE ve ablasyonları (maliyetsiz, kalite sinyalsiz).

**Sonuçlar (iki yüzüyle anlatabilmelisin):**
- **v1 (kapsül, 9 hücre), final:** D-BADE sabit sıranın gerisinde (−0,039), anlamlı değil. **Ana hipotez desteklenmedi.** Nedeni: maliyet terimi pahalı ama en güçlü eylemi (ışık normalizasyonu) engelledi.
- **v2 (DEC-015, 4 ürün, 16 koşul, 2.560 kampanya, yalnız geliştirme verisi):** AUC_norm'da D-BADE sabit sıradan +0,022, rastgeleden +0,013, kuraldan +0,010 iyi; üçü de Holm p < 0,001. Kazanç **hız ve maliyetten** geliyor; bütçe sonundaki AUROC farkı anlamlı değil.
- **Kalite sinyalinin katkısı görülmedi (RQ3):** sinyalsiz sürüm aynı sonucu verdi.

**AUC_norm ne?** Bütçe boyunca kalite eğrisinin altındaki alan, yani "ne kadar erken ve ucuz iyileşti". Final kazancı ise "sonunda ne kadar iyi". İki ölçü farklı soruları cevaplar.

### Oku
1. [needs.md](../needs.md) §11 (algoritma), [DEC-004](decisions/DEC-004-action-catalog-and-guardrails.md) (eylem kataloğu), [DEC-007](decisions/DEC-007-dbade-protocol-preregistration.md).
2. [final_findings.md](results/final_findings.md), [dbade_v2_findings.md](results/dbade_v2_findings.md).
3. Kod: `src/adapt_vision/experiments/selector.py`, `src/adapt_vision/experiments/dbade.py`.

### Kendini sına
- D-BADE formülünü yaz ve her terimi açıkla.
- v1'de neden kaybetti, v2'de neden kazandı?
- "D-BADE daha iyi model buluyor" demek doğru mu? (Hayır: daha **hızlı ve ucuz** iyileştiriyor.)
- Holm düzeltmesi neden gerekli?

---

## Aşama 6 — Senin katkıların: insan, güvenlik, garanti (2 gün)

Tezin en özgün kısmı burası. Her birini **problem → yöntem → sayı → sınır** sırasıyla anlatabilmelisin.

### 6.1 İnsan döngüde (DEC-018)
- **Problem:** Her vakayı insana göstermek pahalı, hiçbirini göstermemek riskli.
- **Çözüm:** Net vakalar otomatik karar alır, belirsizler insana gider.
- **Sayı:** `dev_confirm`de insan yükü %40,9 azaldı (342 vakadan 140'ı otomatik). Otomatik kararların doğruluğu %99,3 (140'ta 139). v3'ün 14 hatasından 13'ü insana gitti.
- **Geri besleme döngüsü:** insan onaylı sağlam görüntüler bankaya eklendi, ama ölçülebilir kazanç olmadı (dürüst olumsuz sonuç).

### 6.2 Güvenli Muayene Kıyası GMK-1 (DEC-020)
- **Problem:** Literatür yalnız temiz görüntüde doğruluk ölçüyor. Bozuk dosya, karanlık çekim ya da eğitim kopyası gelince ne oluyor, kimse raporlamıyor.
- **Yöntem:** 90 vaka (40 temiz, 50 hatalı; 10 hata türü × 5 ürün) ve başkalarının da koşabileceği bir manifest. Yeni ölçü: **sessiz hata oranı**, yani hatalı girdinin uyarısız karara dönüşme oranı.
- **Sayı:** yalın hat %90, ajan zinciri (R1b) %18, bekçiyle (R1d) %0.
- Yalın hatta bu oran modelden bağımsız; PaDiM ya da PatchCore koysan da %90 çıkar.

### 6.3 Garantili yönlendirme (DEC-020)
- **Soru:** "Otomatik kararların hatası %95 güvenle %1'in altında" denebilir mi?
- **Yöntem:** Learn then Test. Bandı sabit bir sırayla daraltıp her adımda binom testi yapar.
- **Sonuç: bu veriyle hayır.** Hiç hata görmeden bile %1 / %95 için en az **299** otomatik karar gerekir (formül: n ≥ ln δ / ln(1−α)). Kalibrasyon verisindeki hatasız en geniş bölge 249 vaka.
- %2 / %95 hedefi garanti aldı.
- **Mesaj:** Eksik olan model değil, etiketli veri. Sistem garanti veremeyince bunu söyleyip güvenli tarafta kalıyor.

### 6.4 Görüntü Bekçisi (DEC-021, DEC-022)
- **Problem:** 9 hatalı vaka (karanlık, parlak, düşük kontrast, eğitim kopyası) R1b'den uyarısız geçti.
- **Yöntem:**
  - Görüntünün parça özelliklerinin ortalaması ve standart sapması bir "parmak izi" (gömme) oluşturur.
  - **Mahalanobis uzaklığı** (Ledoit–Wolf kovaryansıyla): "normal çekimlere benziyor mu?" → `ood` bayrağı.
  - En yakın eğitim gömmesine uzaklık: "kopya mı?" → `memorized` bayrağı.
  - Eğitimsiz, ek model yok, CPU.
- **Eşikler:** `dev_search`te seçildi. M* = 2,747 (%99'luk dilim), N* = 0,549 (%1'lik dilim).
- **Sayı:**
  - GMK-1 sessiz hata %18'den %0'a indi; 9 vakanın 9'u yakalandı.
  - `dev_confirm`de 3 vaka (%0,9) fazladan insana gitti; otomatik hata 1'den 1'e, değişmedi.
- **Ön kayıt hikâyesi (çok önemli, dürüstlük örneği):** Üçüncü koşul "otomatik doğruluk düşmesin" idi. Oran %99,29'dan %99,27'ye düştü; çünkü doğru üç karar insana gidince payda küçüldü. Kural gereği bekçi ürüne **alınmadı**. Sonra ürün sahibi olarak sen, gerekçesiyle ayrı bir kararla aldın (DEC-022). Tezde böyle anlatılır: ön kayıt sonucu değiştirilmedi, ürün kararı ayrıca kayda geçti.
- **Bekçi çalışamazsa** vaka yine insana gider (güvenli taraf).

### 6.5 Kendini Kanıtlayan Sistem (DEC-021)
- **Problem:** Garanti için veri yetmiyor (6.3).
- **Çözüm:** Veriyi sistem kullanıldıkça kendisi toplasın.
  - Otomatik kararların %10'u, vaka kimliğinin SHA-256 özetiyle rastgele denetime seçilir. Seçim tekrarlanabilir ve önceden bilinemez.
  - "Onayla" doğru, "Reddet" hata sayılır.
  - **E-süreci:** her sonuçla çarpılan bir kanıt sayacı, E = ∏ (1 + λ(α − X)). Üç bahis payının (c = 0,5 / 0,7 / 0,9) ortalaması alınır. E ≥ 20 (= 1/δ) olunca garanti verilir.
  - **Neden e-süreci?** Sabit testlerde sonuca tekrar tekrar bakmak geçersizdir. E-sürecinde ise her an bakılabilir; Ville eşitsizliği bunu garanti eder.
- **Sayı:**
  - Laboratuvar başlangıcı (R1d, `dev_confirm`): 137 karar, 1 hata, E = 0,71. Garanti için **479 hatasız denetim** gerekiyor.
  - Simülasyonda akışların %96,7'si 5.000 denetim içinde garantiye ulaşıyor.
  - Gerçek hata tam %1 iken yanlış garanti oranı %4,7, yani %5 sınırının altında. Sistem doğru çalışıyor.
- **Sınır:** Denetime seçilen her vaka incelenmeli. Yalnız kolay olanları incelersen kanıt yanlı olur.

### Oku
1. [hitl_routing.md](results/hitl_routing.md), [hitl_map.md](results/hitl_map.md).
2. [safety_benchmark.md](results/safety_benchmark.md), [certified_router.md](results/certified_router.md).
3. [image_guard.md](results/image_guard.md), [self_certification.md](results/self_certification.md).
4. [DEC-020](decisions/DEC-020-certified-routing-and-safety-benchmark-preregistration.md), [DEC-021](decisions/DEC-021-image-guard-and-self-certifying-system-preregistration.md), [DEC-022](decisions/DEC-022-image-guard-deployment-owner-decision.md).
5. Kod: `src/adapt_vision/vision/image_guard.py` (kısa, tamamını oku), `src/adapt_vision/agents/certification.py` (kısa, tamamını oku).

### Kendini sına
- Sessiz hata oranını tanımla. Neden yeni ve önemli bir ölçü?
- 299 sayısı nereden geliyor? Formülü göster.
- Mahalanobis uzaklığı Öklid uzaklığından neden daha iyi? Ledoit–Wolf neden gerekli? (İpucu: 1.024 boyut, birkaç yüz örnek.)
- Bekçi ön kayıtlı kuralı geçemediği hâlde neden üründe? Bunu savunurken ne dersin?
- E-süreci nedir? Neden 20? "Her an bakılabilir" ne demek?
- 479 denetim kaç otomatik karar eder? (%10 oranla yaklaşık 4.790.)

---

## Aşama 7 — Olumsuz sonuçlar ve sınırlar (1 gün)

Jüri en çok buradan sorar. **Olumsuz sonucu saklamamak tezin gücüdür;** her birini "ne oldu, neden, ne öğrendik" diye anlatabilmelisin.

### Ezberlemen gereken olumsuz sonuçlar
1. v1'de D-BADE ana hipotezi desteklenmedi (final −0,039).
2. v2'de de D-BADE daha iyi **son** sonuç bulmadı; üstünlüğü hız ve maliyette.
3. Maliyet terimi en güçlü eylemi engelledi.
4. Kalite sinyalinin katkısı görülmedi (RQ3).
5. Diş fırçası zayıf (%60,8).
6. B2–B4 karşılaştırmaları çalıştırılmadı (RQ2, RQ4 için ölçüm yok).
7. Doğruluk araması kazanç getirmedi.
8. "Ek kanıt" gerçek başka açı değil (MVTec'te ikinci fotoğraf yok).
9. Geri besleme döngüsü doğruluğu artırmadı.
10. Ajanlar doğruluk kazandırmadı.
11. %1 garantisi bu veriyle verilemedi.
12. Bekçi ön kayıtlı kuralı geçemedi; ürün kararı ayrıca verildi.
13. Garanti için kullanımda yaklaşık 479 hatasız denetim gerekiyor.

### Geçerlilik tehditleri (4 başlık)
- **Dış:** tek veri seti, sabit kamera ve ışık, sentetik bozulmalar.
- **İç:** D-BADE parametreleri pilottan sonra seçildi.
- **İstatistiksel güç:** ürün başına az sayıda sağlam görüntü, geniş güven aralıkları.
- **İnsan:** tek inceleyici, 18 vaka; 60 vakalık değerlendirici çalışmasının kararları bekleniyor.

### Oku
[thesis_outline.md](thesis_outline.md) §3 (olumsuz sonuçlar ve tehditler, tamamı) ve [literature_matrix.md](literature_matrix.md) §3–§4 (nerede duruyoruz, ne iddia etmiyoruz).

### Kendini sına
- En büyük üç zayıflığını söyle ve her birine nasıl cevap verdiğini anlat.
- Tez neden yine de değerli?

---

## Aşama 8 — Demo pratiği (1 gün)

### Çalıştırma
Sunum için tek komut (ayrı demo veri tabanını kullanır, asıl veri tabanına dokunmaz):

```
powershell -ExecutionPolicy Bypass -File scripts/demo_start.ps1
```

Elle çalıştırma (proje klasöründe, üç ayrı terminalde):

```
docker compose up -d db
uv run adapt serve
uv run adapt worker
```

Site: http://127.0.0.1:8000. Worker kapalıysa site sarı bir uyarı gösterir ve yeni vaka analiz edilmez.

### 10 dakikalık gösterim akışı (prova et)
1. **Proje sekmesi:** veri bölümleri, model, final sonuçları, karar listesi.
2. **Muayene:** net bir kusurlu görüntüyle vaka aç. Otomatik karar, ısı haritası, açıklama kutusu.
3. **Ajanlar:** aynı vakanın adımlarını 3D ofiste canlı izle.
4. Sınıra yakın bir vaka: "İnsana yönlendirildi", Onayla / Reddet.
5. **Bekçi örneği:** karanlık bir görüntü. "Görüntü Bekçisi: normal çekimlere benzemiyor" uyarısı.
6. **Garanti kartı:** "Garanti için 479 hatasız denetim daha gerekli"; rastgele denetim rozeti.
7. **Deneyler:** D-BADE kampanyası ve sonuç grafiği.

### Kendini sına
- Siteyi sıfırdan kendi başına aç.
- Gösterim sırasında worker kapanırsa ne yaparsın?
- Her ekranda "bu ne gösteriyor?" sorusuna bir cümle hazırla.

---

## Ek A — Ezber sayı kartı

| Konu | Sayı |
|---|---|
| Bölünme | train 3.629 · dev_search 695 · dev_confirm 342 · final 688 (toplam 5.354) |
| Ürün sayısı / ajan sayısı | 15 / 28 (30'dan indi) |
| v3 final ortalama AUROC | 0,979 (ilk açılış 12 ürün: 0,976) |
| v3 final dengeli doğruluk | %94,0 |
| En zayıf ürün | diş fırçası, AUROC 0,817, dengeli doğruluk %60,8 |
| v3 hızı | ~250 ms / görüntü, CPU |
| Final karışıklık matrisi | TP 476 · FP 8 · TN 178 · FN 26 |
| Literatür (I-AUROC) | PatchCore 99,1 · SimpleNet 99,6 · PaDiM 95,3 · EfficientAD 98,8/99,1 |
| D-BADE v1 final | −0,039 (anlamlı değil) |
| D-BADE v2 AUC_norm | sabit sıraya +0,022 · rastgeleye +0,013 · kurala +0,010 (Holm p < 0,001) |
| İnsan yükü azalması | %40,9 (140/342 otomatik), otomatik doğruluk %99,3 |
| Ajan ablasyonu | temiz doğruluk %97,5 (eşit), hatalı vakada yakalanan 41/50 |
| Sessiz hata (GMK-1) | yalın %90 · R1b %18 · R1d %0 |
| %1 / %95 için gereken | ≥ 299 hatasız karar |
| Bekçi eşikleri | M* = 2,747 · N* = 0,549 |
| Bekçi dev_confirm | 5 bayrak (%1,5), 3 ek insan (%0,9), hata 1 → 1 |
| Kendini Kanıtlayan Sistem | denetim %10 · E = 0,71 · 479 hatasız denetim · yanlış garanti %4,7 |
| Yeniden üretim | 3/3, fark 0 |
| Testler | 362 Python + 33 arayüz |

## Ek B — Terimler sözlüğü

- **AUROC:** Modelin kusurluyu sağlamdan ayırma başarısı, eşikten bağımsız. 1 kusursuz, 0,5 yazı tura.
- **Dengeli doğruluk:** (duyarlılık + özgüllük) / 2. Sınıflar dengesizken doğruluktan daha adil.
- **Duyarlılık / özgüllük:** Kusurluların ne kadarını yakaladı / sağlamların ne kadarına doğru "sağlam" dedi.
- **Youden eşiği:** duyarlılık + özgüllük − 1'i en büyük yapan eşik.
- **Coreset:** Bellek bankasını temsil gücünü koruyarak küçültme.
- **OOD (dağılım dışı):** Modelin gördüğü verilere hiç benzemeyen girdi.
- **Mahalanobis uzaklığı:** Verinin yayılımını hesaba katan uzaklık; bazı yönlerde farklılık doğal, bazılarında alarm.
- **Ledoit–Wolf:** Örnek azken kovaryansı kararlı tahmin etmek için "büzme".
- **Ön kayıt:** Kuralı sonuçtan önce yazıp commit etmek.
- **Holm düzeltmesi:** Çok sayıda test yapınca şans eseri anlamlılığı önleyen düzeltme.
- **Bootstrap güven aralığı:** Veriyi yeniden örnekleyerek belirsizliği ölçmek.
- **Learn then Test (LTT):** Bir ayarın hata oranını istatistiksel garantiyle seçme yöntemi.
- **Binom testi / Clopper–Pearson:** Hata sayısından "gerçek hata oranı en fazla şu" demek.
- **E-süreci / Ville eşitsizliği:** Her an bakılabilen kanıt sayacı ve bunun geçerliliğini sağlayan sınır.
- **α / δ:** Hedef hata oranı (%1) / garantinin yanılma payı (%5, yani %95 güven).
- **Sessiz hata oranı:** Hatalı girdinin uyarısız karara dönüşme payı (bu tezde tanımlandı).
- **DoD:** "Definition of Done"; Hakem'in 9 maddelik bitti kontrolü.
- **AUC_norm:** Bütçe boyunca kalite eğrisinin normalize alanı; ne kadar erken ve ucuz iyileşildiğini ölçer.

## Ek C — Jüri soruları ve cevap iskeletleri

1. **"Neden PatchCore'dan daha iyi değilsiniz?"**
   Yeni model iddiam yok. PatchCore'u CPU'da, eğitimsiz kullanıp etrafına güvenlik ve denetim kurdum. Literatürün ölçmediği şeyi ölçtüm: sessiz hata. Yalın hatta %90, benim sistemimde %0.
2. **"Ajanlar olmadan da aynı doğruluğu alıyorsunuz; ajanlar gereksiz değil mi?"**
   Ölçtüm, doğruluk aynı. Ama 50 hatalı vakanın 41'ini ajan zinciri yakaladı, düz hat hiçbirini; bekçiyle 50'nin 50'si. Ajanların işi doğruluk değil güvenlik. Bedeli vaka başına yaklaşık 1 saniye.
3. **"Neden LLM kullanmadınız? Literatür LLM ajanlarına gidiyor."**
   Kararın tekrarlanabilir ve denetlenebilir olması gerekiyordu. LLM aynı girdiye farklı cevap verebilir. LLM'i yalnız açıklama için isteğe bağlı tuttum; kararı değiştirmiyor.
4. **"D-BADE işe yaramadı mı?"**
   v1'de ana hipotez desteklenmedi; bunu saklamadım. v2'de 2.560 kampanyada D-BADE anlamlı biçimde daha hızlı ve ucuz iyileşiyor. Ama daha iyi son model bulmuyor.
5. **"Bekçiyi kural tutmadığı hâlde ürüne almanız ön kaydı çiğnemek değil mi?"**
   Hayır. Ön kayıt sonucunu değiştirmedim; raporda "alınmadı" yazıyor. Ürün kararını ölçümden sonra, gerekçesiyle ayrı bir belgede (DEC-022) verdim. Gerekçe: hata sayısı değişmedi, sessiz hata %18'den %0'a indi. Ve bu sayıların artık kör bir değerlendirme olmadığını açıkça yazdım.
6. **"%1 garantiniz yok, o zaman ne garanti ediyorsunuz?"**
   Bugün %2 / %95 garantisi var. %1 için verinin yetmediğini sayıyla gösterdim (en az 299 hatasız karar). Sistem bu veriyi kullanımda topluyor ve 479 hatasız denetimde garantiyi kendisi veriyor. Yanlış garanti oranı simülasyonda %4,7.
7. **"Sadece MVTec AD; gerçek fabrikada çalışır mı?"**
   Bu en büyük dış geçerlilik tehdidim; tezde açıkça yazıyor. Gelecek çalışma: MVTec AD 2 (gerçek ışık), Real-IAD (çok açı; planı DEC-017'de hazır).
8. **"Final testi kaç kez açtınız?"**
   Her donmuş paket için bir kez. İkinci çalıştırma sistem tarafından reddediliyor; kaydı var. Kapsül, fayans ve fermuar için v3 ölçümü "ikinci değerlendirme" olarak işaretli.
9. **"Diş fırçası neden bu kadar kötü?"**
   Eşik yalnız 5 sağlam görüntüden seçildi; final kümesi 17 görüntü, güven aralığı 0,55–1,00. Az veri sorunu. Sonuçta gizlemedim.
10. **"Sizin özgün katkınız tam olarak ne?"**
    Yöntemlerin kendisi (PatchCore, LTT, Mahalanobis, e-süreçleri) literatürde var. Katkım bunları deterministik bir ajan zincirinde birleştirmek: GMK-1 kıyası ve sessiz hata ölçüsü, veri yetmezliği sınırının sayıyla gösterilmesi, Görüntü Bekçisi ve garantisini kullanımda kendisi toplayan sistem. Hepsi ön kayıtlı ve final testi korunarak.

---

**Son tavsiye:** Her aşamanın sonunda "Kendini sına" sorularını sesli cevapla, mümkünse birine anlat. Bir soruda takılırsan ilgili sonuç dosyasına geri dön. Tüm sayıların kaynağı `docs/results/` klasöründe.
