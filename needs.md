# ADAPT-Vision AI — Proje Gereksinimleri ve Tez Mimarisi

**Türkçe tez başlığı:** Veri Farkındalıklı Çok Ajanlı Yapay Zekâ ile Endüstriyel Görsel Anomali Tespitinde Adaptif Deney Planlama ve Güvenilir Veri Yönetimi  
**İngilizce tez başlığı:** Data-Aware Multi-Agent Adaptive Experimentation and Reliable Data Management for Industrial Visual Anomaly Detection  
**Belge:** `needs.md` · **Sürüm:** 1.0 · **Tarih:** 10 Kasım 2026  
**Durum:** Uygulama ve deney planı; doğrulanmış araştırma sonucu değildir.  
**Planlama varsayımı:** Tek geliştirici, yaklaşık 12 hafta, sınırlı GPU ve LLM bütçesi. Donanım ve veri erişimi ilk hafta kesinleştirilecektir.

> Bu belge, “Multi Agent Proje Fikirleri” konuşmasında seçilen dengeli V2 kapsamını somutlaştırır. Endüstriyel görsel muayene ana uygulama; veri ve model müdahaleleri arasında bütçe farkındalıklı seçim yapan D-BADE ana araştırma eksenidir. Buradaki algoritma, eşikler, süreler ve başarı hedefleri önerilen tasarımdır; ölçülmüş sonuç veya özgünlük garantisi değildir.

## İçindekiler

1. [Amaç ve problem tanımı](#1-amaç-ve-problem-tanımı)
2. [Kapsam, öncelikler ve sınırlar](#2-kapsam-öncelikler-ve-sınırlar)
3. [Araştırma soruları ve katkı adayları](#3-araştırma-soruları-ve-katkı-adayları)
4. [Kullanıcılar ve uçtan uca senaryolar](#4-kullanıcılar-ve-uçtan-uca-senaryolar)
5. [Veri stratejisi ve etiketleme](#5-veri-stratejisi-ve-etiketleme)
6. [Veri mühendisliği ve lineage](#6-veri-mühendisliği-ve-lineage)
7. [CV, DL ve ML bileşenleri](#7-cv-dl-ve-ml-bileşenleri)
8. [Sensör füzyonu ve bakım karar desteği](#8-sensör-füzyonu-ve-bakım-karar-desteği)
9. [Sistem mimarisi](#9-sistem-mimarisi)
10. [Ajanlar ve dinamik orkestrasyon](#10-ajanlar-ve-dinamik-orkestrasyon)
11. [D-BADE algoritması](#11-d-bade-algoritması)
12. [Deney, baseline ve ablation protokolü](#12-deney-baseline-ve-ablation-protokolü)
13. [Metrikler ve istatistiksel analiz](#13-metrikler-ve-istatistiksel-analiz)
14. [Fonksiyonel gereksinimler](#14-fonksiyonel-gereksinimler)
15. [Fonksiyonel olmayan gereksinimler](#15-fonksiyonel-olmayan-gereksinimler)
16. [Veri modelleri ve sözleşmeler](#16-veri-modelleri-ve-sözleşmeler)
17. [Arayüzler ve araç sözleşmeleri](#17-arayüzler-ve-araç-sözleşmeleri)
18. [Kullanıcı arayüzü](#18-kullanıcı-arayüzü)
19. [Teknoloji kararları ve repo yapısı](#19-teknoloji-kararları-ve-repo-yapısı)
20. [Güvenlik ve kontrollü otomasyon](#20-güvenlik-ve-kontrollü-otomasyon)
21. [Test ve doğrulama planı](#21-test-ve-doğrulama-planı)
22. [Kilometre taşları ve kaynak planı](#22-kilometre-taşları-ve-kaynak-planı)
23. [Riskler ve azaltma planı](#23-riskler-ve-azaltma-planı)
24. [Kabul ölçütleri ve teslim paketi](#24-kabul-ölçütleri-ve-teslim-paketi)
25. [Açık kararlar ve değişiklik yönetimi](#25-açık-kararlar-ve-değişiklik-yönetimi)
26. [Kaynaklar ve literatür tarama planı](#26-kaynaklar-ve-literatür-tarama-planı)

## 1. Amaç ve problem tanımı

ADAPT-Vision AI; fabrika ekipmanları, parçalar ve üretim yüzeylerindeki **çatlak, korozyon, deformasyon ve diğer görsel anomalileri** görüntülerden inceleyen, bulgularını konumlandıran, kanıtları izlenebilir biçimde birleştiren ve insan denetimine sunan bir araştırma prototipidir.

Sistem iki döngü içerir:

- **Muayene döngüsü:** Görüntü → kalite kontrolü → kusur/anomali analizi → gerektiğinde ek kanıt → doğrulanmış bulgular ve bakım inceleme önerisi.
- **Araştırma döngüsü:** Geliştirme verisindeki hata profili → veri/model hipotezleri → bütçe altında deney seçimi → kontrollü yürütme → doğrulama → aday sürümü kabul etme veya reddetme.

Görsel model başarısız olduğunda yalnızca modeli büyütmek veya yeniden eğitmek yeterli olmayabilir. Bulanıklık, çözünürlük kaybı, veri tekrarı, aydınlatma kayması veya uygunsuz ön işleme de hata üretebilir. Sistem bu açıklamaları **denenebilir hipotezler** olarak ele alır; tek bir hata görüntüsünden sorunun kesin kaynağını bildiğini varsaymaz.

**Beklenen çıktılar:** Isı haritası/maske, görüntü düzeyinde anomali skoru, destekleniyorsa kusur sınıfı, kalite bayrakları, belirsizlik veya çekimserlik gerekçesi, kaynaklı kanıt özeti, insan incelemesi için öneri, deney karar izi, veri/model sürümü ve maliyet raporu.

## 2. Kapsam, öncelikler ve sınırlar

**MUST:** Tez teslimi için zorunlu. **SHOULD:** Çekirdek tamamlandıktan sonra hedeflenir. **COULD:** Veri ve zaman uygunsa yapılır. Bu sıralama teknoloji sayısından önce deneyin tamamlanmasını korur.

| Bileşen | Öncelik | Somut kapsam |
|---|---|---|
| Görsel anomali tespiti ve lokalizasyon | MUST | Bir ana veri setinin önceden seçilmiş 3 kategorisi; iki model ailesi |
| Çatlak/korozyon/deformasyon alan tanımı | MUST | Etiket ontolojisi ve veri kapsamı matrisi; mevcut olmayan sınıflar açıkça belirtilir |
| Üç kusur türünde doğrulanmış semantik sınıflandırma | COULD | Her tür için uygun gerçek etiket ve bağımsız değerlendirme bulunursa |
| Veri alımı, kalite kontrolü, sürümleme ve lineage | MUST | Manifest, hash, split kilidi, dönüşüm geçmişi ve karantina |
| Kontrollü veri/model deneyleri | MUST | Sınırlı, önceden tanımlı aday eylem kataloğu |
| D-BADE ve dinamik çok ajanlı koordinasyon | MUST | Bütçe kontrollü araç seçimi, koşullu uzman çağırma ve karar izi |
| Kural, rastgele ve klasik optimizasyon referansları | MUST | Ajan yaklaşımının katkısını sınamak için |
| Kanıta dayalı bakım inceleme raporu | MUST | Küçük, onaylı belge koleksiyonu veya yapılandırılmış uzman kuralları |
| İkinci veri setiyle doğrulama | SHOULD | Protokol dondurulduktan sonra; yeni alan sonucu olarak raporlanır |
| Sensör ve bakım geçmişi füzyonu | COULD | Eşleşmiş ekipman/zaman verisi bulunması şartıyla |
| Denetimli arıza riski modeli | COULD | Tanımlı sonuç, zaman ufku ve yeterli geçmiş olay varsa |
| Canlı kamera, gerçek zamanlı akış | Gelecek | Tez çekirdeğine dahil değil |
| PLC/SCADA/CMMS yazma, otomatik bakım emri | Gelecek | Fiziksel veya operasyonel otomasyon yapılmaz |
| Dijital ikiz, Kafka, Spark, Kubernetes | Gelecek | Bu ölçek için zorunlu değil |

### 2.1. İddia sınırları

1. **Anomali skoru arıza olasılığı değildir.** Ölçeklenmiş skor da kalibre olasılık sayılmaz.
2. Görsel bir çatlak benzeri iz; malzeme yorulması, kesin kök neden veya yakın arıza kanıtı değildir. İki boyutlu görüntüden doğrulanmamış fiziksel derinlik, hacim veya deformasyon miktarı çıkarılmaz.
3. Korozyon benzeri renk değişimi için malzeme, ortam ve uzman doğrulaması gerekebilir. Semantik etiket desteklenmiyorsa çıktı `unknown_anomaly` olur.
4. Kalan faydalı ömür (RUL), gerçek arıza zamanı veya nedensel bakım etkisi çekirdek kapsamın dışındadır.
5. Bakım çıktısı inceleme ve kanıt toplama önerisidir; ekipmanın çalıştırılabilirliğine ilişkin sertifika değildir. Operasyonel karar yetkili insandadır.
6. Sentetik bozulma ve sentetik sensör verisi altyapıyı sınar; gerçek fabrika genellemesini veya gerçek arıza riskini kanıtlamaz.
7. Olumsuz veya eşit sonuç geçerli tez sonucudur. Başarı, D-BADE'nin mutlaka kazanması koşuluna bağlanmaz.

## 3. Araştırma soruları ve katkı adayları

**Ana soru (RQ1):** Eşit toplam kaynak bütçesinde, veri ve model müdahaleleri arasında hata/kalite kanıtına göre seçim yapan D-BADE; yalnızca model optimizasyonuna ve sabit karma plana göre daha iyi kalite–maliyet dengesi sağlayabilir mi?

| Soru | Sınanacak hipotez | Gerekli karşılaştırma |
|---|---|---|
| RQ1 | Veri ve model eylemlerinin adaptif seçimi bazı hata koşullarında daha verimli olabilir | Data-only, model-only, fixed-hybrid, D-BADE |
| RQ2 | Dinamik uzman aktivasyonu, tüm ajanları her zaman çalıştırmaya göre maliyeti azaltabilir | Tek ajan, statik çok ajan, dinamik çok ajan, ajansız kural |
| RQ3 | Veri kalite sinyalleri karar politikasına yararlı bilgi sağlar | Tam sistem ve kalite sinyalleri kapalı sürüm |
| RQ4 | Kaynak/kanıt doğrulama, desteklenmeyen bakım iddialarını azaltabilir | Doğrulayıcı açık/kapalı; insan değerlendirmesi |
| RQ5 | Kontrollü kaymalarda fayda temiz koşullardaki kaliteyi koruyarak elde edilebilir | Temiz, bozulmuş, görülmemiş şiddet/bozulma koşulları |

**Katkı adayları:** (a) açık eylem kataloğu üzerinde bütçe kontrollü veri/model seçim politikası, (b) veri kalitesini ve görsel hata profilini birleştiren karar girdileri, (c) dinamik uzman aktivasyonunun kontrollü analizi, (d) yeniden üretilebilir deney ve lineage paketi.

**Özgünlük sınırı:** D-BADE bu projede önerilen addır; literatürde yerleşik veya ilk yöntem olduğu ileri sürülmez. Çok ajan, RAG, MLOps veya veri doğrulama bileşenlerini birlikte kullanmak tek başına bilimsel yenilik değildir. Aktif öğrenme, veri odaklı AutoML, maliyet duyarlı HPO, contextual bandit ve agentic experimentation çalışmalarına karşı farklar literatür tablosunda gösterilecektir. Eksik tarama veya yalnızca bir baseline'a üstünlük, yenilik kanıtı değildir.

## 4. Kullanıcılar ve uçtan uca senaryolar

| Kullanıcı | İhtiyaç | Yetki |
|---|---|---|
| Araştırmacı | Deney başlatma, hata analizi, maliyet ve sonuç karşılaştırma | Geliştirme verisi ve araştırma yapılandırması |
| Muayene/bakım uzmanı | Görsel bulguları ve kanıtları inceleme, geri bildirim | Vaka raporu ve insan değerlendirmesi |
| Veri sorumlusu | Veri kaynağı, etiket, kalite ve sürüm takibi | Manifest ve onaylı düzeltmeler |
| Değerlendirici/jüri | Deneyin yeniden üretilmesi ve iddiaların denetlenmesi | Dondurulmuş değerlendirme paketi |

### 4.1. Standart muayene

Görüntü ve isteğe bağlı ekipman metadata'sı yüklenir. Dosya ve kalite doğrulanır. Aktif model bulgu üretir. Supervisor, düşük kalite veya çelişki varsa uygun uzmanı çağırır. Kanıt varsa ilgili teknik belge bölümü alınır. Validation rolü iddiaları ve kaynak bağlarını kontrol eder. Kullanıcıya orijinal görüntü, örtüşüm, skor, sınırlılıklar ve inceleme önerisi sunulur. İnsan geri bildirimi yeni etiket adayı olarak saklanır; otomatik yer-gerçeğine dönüşmez.

### 4.2. Aydınlatma kayması ve adaptasyon

Geliştirme akışında parlaklık/embedding dağılımı değişir. Drift alarmı tek başına performans düşüşü sayılmaz; etiketli geliştirme örnekleri veya gecikmeli uzman etiketiyle hata doğrulanır. Veri uzmanı normalizasyon deneyi, model uzmanı çözünürlük/model parametresi deneyi önerir. D-BADE bütçeye uygun olanı seçer. Aday yalnızca geliştirme ölçümleriyle değerlendirilir; başarısızsa aktif sürüm korunur. Final test geri bildirimi bu döngüye girmez.

### 4.3. Eksik veya çelişkili kanıt

Görsel model anomali bulur fakat sensör kaydı yoktur veya zaman eşleşmesi geçersizdir. Sistem sensör yokluğunu normal çalışma kanıtı olarak yorumlamaz. Rapor `insufficient_evidence` durumuyla ek fotoğraf, ölçüm veya uzman incelemesi ister; kesin neden/olasılık üretmez.

## 5. Veri stratejisi ve etiketleme

### 5.1. Kaynak seçimi

| Kaynak | Rol | Sınır/karar |
|---|---|---|
| MVTec AD | Ana görsel anomali benchmark adayı | Normal örneklerle modelleme ve kusurlu test örnekleri; veri lisansı ve resmi protokol kaydedilir |
| VisA | İkinci alan/nesne doğrulaması | 12 nesne alt kümesi; veri CC BY 4.0, kod lisansı ayrı değerlendirilir [S2] |
| MVTec AD 2 | Zorlu koşullar için isteğe bağlı dış değerlendirme | Resmi erişim/değerlendirme düzeni izlenir; gizli değerlendirme tekrarlarıyla politika ayarlanmaz [S3] |
| Alan verisi | Çatlak, korozyon, deformasyon doğrulaması | Kaynak, lisans, ekipman ve etiket güvenilirliği ayrı doğrulanır |
| Sentetik bozulmalar | Kontrollü stres ve hata enjeksiyonu | Gerçek kusur veya gerçek saha değişiminin tam karşılığı olarak sunulmaz |

MVTec AD endüstriyel anomali tespiti için bir başlangıçtır [S1]; **üç hedef kusur türünün tümünü yeterli etiketle kapsadığı varsayılmaz.** İlk iki haftada aşağıdaki matris doldurulur. Uygun veri yoksa ilgili semantik başlık gösterim düzeyinde kalır; ölçülen ana görev genel anomali tespitidir.

| Hedef | Gereken etiket | Kapsam kontrolü | Veri yoksa davranış |
|---|---|---|---|
| Çatlak | Görüntü etiketi + tercihen maske | İnce/küçük çatlak örnekleri, yüzey ve çekim çeşitliliği | Anomali; çatlak türü doğrulanmadı |
| Korozyon | Uzman doğrulamalı sınıf/maske | Renk lekesi ile ayrım; malzeme bilgisi | Korozyon iddiasından çekinme |
| Deformasyon | Sınıf/maske veya referans geometri | Poz/perspektif ile ayrım | Görsel şekil anomalisi; fiziksel miktar yok |
| Diğer anomali | Normal/anormal ve varsa maske | Kategori bazında örnek ve etiket sayısı | Genel tespit/lokalizasyon |

### 5.2. Etiket sözleşmesi

- `normal`, `anomaly`, `unknown` üst durumları; `crack`, `corrosion`, `deformation`, `scratch`, `other`, `unknown_anomaly` alt etiketleri ayrı alanlardır.
- Eksik maske normal maske değildir. `mask_available=false` olan görüntü piksel metriği paydasına alınmaz.
- Etiket kaynağı, annotator, yönerge sürümü, tarih, doğrulama durumu ve uyuşmazlık kaydedilir.
- Alan verisinde mümkünse iki uzman alt örneklemde bağımsız etiketler; uyuşma ve uzlaştırma raporlanır. Zayıf/otomatik etiket ayrı tutulur.
- Kutular maskeden türetilirse `derived_from_mask` olarak işaretlenir. Kusur görünürlüğünü azaltan dönüşümler maske ve görüntüye tutarlı uygulanır.
- Eğitim örneğini çıkarma/yeniden etiketleme sadece geliştirme alanında, gerekçeli yeni sürümle yapılır. Zor final test örnekleri temizleme bahanesiyle kaldırılmaz.

### 5.3. Split ve sızıntı önleme

**Önce kaynak örnekleri gruplandır, sonra böl, en son türev/augmentasyon üret.** Aynı parça, ekipman, çekim oturumu, video dizisi, yakın tekrar kümesi ve bunların türevleri tek bölmede kalmalıdır. Ekipman kimliği yoksa hash/yakın benzerlik grupları ve metadata sınırlılığı raporlanır.

| Bölme | Kullanım | Erişim |
|---|---|---|
| `train` | Özellik çıkarma uyarlaması, memory bank, öğrenilen ön işleme | Eğitim araçları |
| `dev_search` | Hata profili, D-BADE/HPO seçimi | Ajanlar yalnızca yetkili örnekler/özetler |
| `dev_confirm` | Son adayın tek seferlik geliştirme teyidi ve eşik kontrolü | Dondurma kapısı; başarısızlıkta yinelemeli sorgulama yok |
| `final_test` | Dondurulmuş yöntemlerin son karşılaştırması | Yalnız ayrı değerlendirme süreci |

Pozitif örnekli AUROC/AUPRC gerekiyorsa anormal örneklerin geliştirme ve final grupları **deneyden önce** ayrılır. MVTec AD'nin açık testinden geliştirme örneği ayrılırsa resmi benchmark protokolünden sapıldığı açıkça yazılır; sonuçlar resmi leaderboard sayılarıyla doğrudan eşit sayılmaz. Veri küçükse `dev_confirm` için grup bazlı iç çapraz doğrulama alternatifi protokolde önceden seçilir.

Normal-only eğitim ile anormal etiketli geliştirme/HPO kullanımı birlikte varsa bütün yöntem “tam etiketsiz” olarak adlandırılmaz. Her yöntemin eriştiği etiket ve örnek sayısı bildirilir. Normal-only eşik kalibrasyonu ayrı deney rejimidir.

Split manifesti, seed, gruplama kuralları ve hash dondurulur. Normalizasyon istatistiği, PCA, özellik seçimi ve kalibrasyon yalnız izinli eğitim/geliştirme bölmelerinde fit edilir. Final görüntüler, etiketler, hata örnekleri ve agregat metrikler dahi arama sırasında ajanlara verilmez. Açık benchmark'larda olası ön eğitim kontaminasyonu tamamen dışlanamıyorsa sınırlılık olarak yazılır.

## 6. Veri mühendisliği ve lineage

### 6.1. Pipeline

```mermaid
flowchart LR
    A[Kaynak ve lisans kaydı] --> B[Alım ve SHA-256]
    B --> C[Değişmez raw alanı]
    C --> D[Şema ve görüntü doğrulama]
    D -->|Hatalı| Q[Karantina ve gerekçe]
    D -->|Geçerli| E[Tekrar grupları ve split kilidi]
    E --> F[Sürümlü dönüşümler]
    F --> G[Curated manifest ve kalite profili]
    G --> H[Eğitim ve geliştirme deneyleri]
    H --> I[Model ve rapor artefaktları]
    C -.-> L[Lineage ve denetim olayları]
    F -.-> L
    H -.-> L
    I -.-> L
```

| Aşama | İşlem | Çıktı/başarısızlık davranışı |
|---|---|---|
| Alım | Kaynak URI, lisans, checksum, boyut, MIME, decoder kontrolü | Raw kayıt; kaynağı bilinmeyen veri yayın paketine girmez |
| Yapısal doğrulama | Şema, zorunlu alan, benzersiz kimlik, referans bütünlüğü | Eksik kritik metadata veya bozuk dosya karantinaya |
| Görsel doğrulama | Kanal, çözünürlük, maske eşleşmesi, blur/pozlama ölçümleri | Ölçüm ve bayrak; kalite alarmı tek başına silme nedeni değil |
| Tekrar kontrolü | Exact hash + algısal benzerlik + grup incelemesi | Yakın tekrar adayları; split çakışmasında çalışma engellenir |
| Dönüşüm | Resize, pad/crop, normalizasyon, izinli augmentasyon | Parametre ve parent hash ile yeni artefakt |
| Profil | Sınıf/kategori, çözünürlük, kalite ve embedding dağılımı | Referans pencere, örnek sayısı ve eşik sürümü |
| Yayın | Atomik manifest yazımı ve bütünlük kontrolü | Değişmez `dataset_version`; kısmi sürüm yayımlanmaz |
| İzleme | Kalite/drift/hata olayları | Etiketsiz drift ile etiketli performans düşüşü ayrı olaylar |

**Depolama:** Görüntüler/maskeler dosya sistemi veya isteğe bağlı nesne deposunda; metadata SQLite ve analitik tablolar Parquet'te tutulur. Görüntü baytları ilişkisel tablolara doldurulmaz. Çekirdekte ayrı bir büyük veri platformu gerekmez.

**Lineage zinciri:** `source → raw_asset → transform_run → dataset_version + split_version → experiment → model_version → prediction → evidence/report → review`. Bir rapordan kaynak görüntünün ve kullanılan kodun hash'ine kadar geri yürünebilmelidir. Manifest hash'i tek başına yeterli değildir; referans verilen dosyaların da hash doğrulaması gerekir.

**İdempotency:** Aynı kaynak/hash ve alım anahtarı ikinci kez aynı aktif kaydı yaratmaz. Yeniden deneme ayrı olay olarak kaydedilir. Raw dosya üzerine yazılmaz. Yeni sürüm ve aktif sürüm işaretçisi ayrıdır; rollback eski işaretçiye atomik dönüş yapar, geçmişi silmez.

**Drift:** Basit görsel istatistikler ve sabit encoder embedding'leri birlikte incelenir. Referans pencere, minimum örnek sayısı ve test/eşik geliştirme verisinde belirlenir. Çoklu test ve kategori kompozisyonu değişimi dikkate alınır. Drift, otomatik yeniden eğitim veya fiziksel arıza kararı değildir.

## 7. CV, DL ve ML bileşenleri

### 7.1. Model ailesi ve görev ayrımı

| Bileşen | Çekirdek yaklaşım | Gerekçe ve sınır |
|---|---|---|
| Klasik referans | Sabit görsel özellikler + basit outlier yöntemi | DL katkısını gösterecek düşük maliyetli kontrol; SHOULD |
| Ana model | PatchCore | Normal patch temsil/memory bank yaklaşımı; tespit ve lokalizasyon [S4] |
| İkinci aile | EfficientAD | Student–teacher tabanlı alternatif; kendi donanımında ölçülür [S5] |
| Denetimli kusur modeli | U-Net/segmentasyon veya kutulu detector | Yeterli uygun etiket varsa COULD; anomali yöntemiyle etiket bütçesi eşitlenmeden karşılaştırılmaz |
| Tabular ML | Logistic regression ve gerekirse ağaç tabanlı model | Kalite/deney maliyeti tahmini veya koşullu risk modeli; kullanım amacı ayrı |
| VLM/LLM | Hipotez ve kaynaklı rapor desteği | Yer-gerçeği üretmez; CV skorunu sözlü kanaatle değiştiremez |

PatchCore'un memory bank oluşturma maliyeti de eğitim/fit bütçesine dahildir. EfficientAD'nin yayın gecikmesi bu projenin gecikme taahhüdü değildir. Ön eğitim ağırlığı, veri kaynağı, implementasyon commit'i, giriş boyutu ve sayısal hassasiyet kaydedilir.

### 7.2. Ön işleme ve çıktılar

- Aspect ratio korunarak resize/pad varsayılanı; crop'un küçük kusurları yok edip etmediği görsel kontrol edilir.
- Maske dönüşümü nearest-neighbor ile; ısı haritası orijinal koordinatlara geri eşlenir.
- Görüntü skoru ve piksel skoru ayrıdır. Postprocessing ve bağlı bileşen eşikleri sürümlenir.
- Eşik geliştirme/kalibrasyon verisinde sabitlenir. Testte en iyi F1 için eşik aramak yasaktır.
- Kalite dışı, alan dışı veya düşük kanıtlı örnek için çekimserlik mümkündür. Kalite bayrağı ile model belirsizliği aynı alan değildir.
- Ensemble/tekrarlı tahmin kullanılacaksa ek maliyet kaydedilir. Anomali skorunun yüksek olması güvenin yüksek olduğu anlamına gelmez.

### 7.3. Hata analizi

Kategori, kusur tipi, kusur alanı, ışık, blur, çözünürlük, kaynak ve örnek grubu bazında false positive/false negative profilleri çıkarılır. Az örnekli alt gruplar sayılarıyla raporlanır. Failure Analysis rolü bu profilden hipotez oluşturur; final test hatalarını sonraki deneye girdi yapmaz.

## 8. Sensör füzyonu ve bakım karar desteği

### 8.1. Füzyon için açılma kapısı

Bu modül ancak görüntü, ekipman kimliği, zaman damgası, sensör birimi/örnekleme hızı ve bakım olayları güvenilir biçimde eşleştirilebiliyorsa açılır. İlişkisiz açık görüntü ve sensör veri setlerinin yapay olarak eşleştirilmesi gerçek multimodal başarı sayılmaz.

İlk yaklaşım **late fusion** olur: Görsel skor/öznitelik + yalnız geçmiş pencereden sensör özeti + güvenilir metadata. Eksik kanal için açık missingness maskesi ve image-only fallback gerekir. Birimler, zaman dilimi, tolerans penceresi, sensör yaşı ve veri kalitesi doğrulanır. Tahmin anından sonraki sensör veya bakım bilgisi özelliklere giremez.

### 8.2. Risk modeli açılacaksa

Önceden tanımlanacak hedef örneği: “Muayene anından sonraki H gün içinde doğrulanmış arıza olayı.” H, olay tanımı ve takip yeterliliği veri erişiminden sonra protokolde sabitlenir. Negatif örnek için H boyunca gözlem gerekir; takip sonu/censoring ve bakım müdahalesinin hedefi değiştirmesi ele alınır. Aynı ekipmanın gelecek kayıtları eğitimden teste sızmaz; zamansal ve ekipman bazlı değerlendirme yapılır.

Başlangıçta basit risk modeli, ayrım metrikleri yanında kalibrasyon ve belirsizlikle değerlendirilir. Yeterli olay yoksa risk olasılığı gösterilmez. Uzman kurallı **inceleme önceliği** kullanılabilir; bunun istatistiksel arıza olasılığı olmadığı arayüzde belirtilir. Image-only, sensor-only ve fusion karşılaştırmaları aynı kohortta yapılır.

### 8.3. Kanıt destekli rapor

Her rapor şu bölümleri içerir: **gözlenen bulgu**, **model çıktısı**, **olası açıklamalar**, **destekleyen/çürüten kanıt**, **eksik kanıt**, **önerilen ek inceleme**, **insan kararı**. Olası nedenler test edilecek hipotezdir; korelasyon nedensellik olarak yazılmaz.

Belge erişimi için küçük, lisanslı/onaylı teknik koleksiyon yeterlidir. Her alıntı `document_id`, sürüm, bölüm/sayfa ve ilgili pasajla bağlanır. Belge bir mekanizmanın mümkün olduğunu destekleyebilir; o vakada gerçekleştiğini tek başına kanıtlamaz. Kaynak bulunmazsa kaynak uydurulmaz; desteklenmeyen iddia kaldırılır veya belirsiz olarak işaretlenir. Saha talimatı ve bakım emri otomatik yürütülmez.

## 9. Sistem mimarisi

### 9.1. Mantıksal mimari

```mermaid
flowchart TB
    U[Uzman ve araştırmacı] --> UI[Muayene ve araştırma konsolu]
    UI --> API[Uygulama servisleri]
    SRC[Görüntü ve metadata] --> DE[Alım kalite sürümleme]
    SEN[Opsiyonel sensör ve bakım] -.-> DE
    DE --> DS[(Dosyalar manifest ve metadata)]
    DS --> CV[CV DL çıkarım ve hata profili]
    API --> CV
    CV --> SUP[Supervisor ve durum makinesi]
    SUP --> AG[Koşullu uzman ajanlar]
    DOC[Onaylı teknik belgeler] --> AG
    AG --> VAL[Kanıt ve şema doğrulama]
    VAL --> REP[Rapor ve insan incelemesi]
    REP --> UI
    AG --> DB[D-BADE karar politikası]
    DB --> GATE[Bütçe izin ve split kapısı]
    GATE --> RUN[İzole deney yürütücüsü]
    RUN --> DEV[Geliştirme değerlendiricisi]
    DEV --> DB
    DEV --> REG[Aday model ve veri kayıtları]
    REG --> APPROVE[Sürüm onayı]
    APPROVE --> CV
    TEST[(Kilitli final test)] --> EVAL[Ayrı son değerlendirme]
    REG --> FREEZE[Politika ve adayları dondur]
    FREEZE --> EVAL
    DE -.-> AUD[Lineage denetim maliyet kaydı]
    SUP -.-> AUD
    RUN -.-> AUD
    VAL -.-> AUD
```

Final değerlendirici arama döngüsüne bağlı değildir. Son rapordan modele geri besleme oku bulunmaması bilinçli bir deney sınırıdır.

### 9.2. Fiziksel yerleşim

Çekirdekte tek makinede **modüler monolit + ayrı deney worker süreci** kullanılır. UI/uygulama katmanı, SQLite metadata, dosya/Parquet artefaktları ve MLflow deney kaydı yeterlidir. GPU işleri tek kuyrukta seri çalışabilir; eşzamanlı deney zorunlu değildir. Dış LLM erişimi adapter üzerinden yapılır; çevrimdışı kural tabanlı fallback vardır. Model ve prompt sağlayıcıya bağımlılık domain katmanına yayılmaz.

Uzun işlerde kalıcı `job_id`, checkpoint ve durum kaydı kullanılır. HTTP bağlantısının açık kalmasına güvenilmez. GPU yetersizliği, LLM erişim hatası ve geçersiz ajan çıktısı belirgin iş durumları üretir.

### 9.3. Deney yaşam döngüsü

```mermaid
stateDiagram-v2
    [*] --> Proposed
    Proposed --> Rejected: şema veya izin hatası
    Proposed --> Validated: eylem ve split doğrulandı
    Validated --> BudgetReserved: kaynak ayrıldı
    Validated --> Stopped: bütçe yetersiz
    BudgetReserved --> Running
    Running --> Failed: hata veya zaman aşımı
    Running --> Evaluated: geliştirme ölçümü
    Evaluated --> Accepted: önceden tanımlı kapı geçti
    Evaluated --> Rejected: kazanım veya koruma koşulu yok
    Failed --> Reconciled: gerçek maliyet işlendi
    Rejected --> Reconciled
    Accepted --> Reconciled
    Reconciled --> [*]
    Stopped --> [*]
```

`Accepted`, araştırma incumbent'ının güncellenmesidir; saha modelinin otomatik yayınlanması değildir. Aktif demo sürümü değişimi ayrı yetkili onay ve geri dönüş noktası içerir.

## 10. Ajanlar ve dinamik orkestrasyon

Rol sayısı LLM çağrısı sayısı değildir. Veri doğrulama, metrik ve bütçe kontrolleri deterministik araçlarla uygulanır. LLM önerir; izin ve kaynak sınırları kod tarafından uygulanır.

| Rol | Girdi | Çıktı | Aktivasyon / sınır |
|---|---|---|---|
| Supervisor | Vaka/deney durumu, kalan bütçe, kanıt boşlukları | Yetkili sonraki rol/araç ve durma kararı | Her döngü; sınırsız rol oluşturamaz |
| Data Reliability | Manifest, kalite ve drift özeti | Kalite bulgusu, veri eylemi adayı | Kalite sinyali veya veri hatası; raw değiştiremez |
| Vision Analysis | Isı haritası, skor, geliştirme örnekleri | Görsel bulgu ve hata alt grupları | İlk çıkarım ve izinli yeniden analiz |
| Failure Analysis | Geliştirme metrikleri, FP/FN örnekleri | Alternatif hata hipotezleri | Doğrulanmış başarısızlıkta; kesin neden iddiası yok |
| Hypothesis/Experiment Planner | Hata profili ve eylem kataloğu | Yapılandırılmış deney adayları | Araştırma döngüsünde; serbest kod önerisi yürütülmez |
| Evidence Research | Bulgu, ekipman bağlamı, onaylı belgeler | Kaynak pasajları ve çelişki özeti | Kanıt gerektiren raporda; çekirdekte açık web zorunlu değil |
| Maintenance Support | Doğrulanmış bulgu ve kanıt | İnceleme/öncelik önerisi | Yeterli bağlamda; operasyonel komut gönderemez |
| Validation/Critic | İddia, kaynak, eylem ve araç sonuçları | Kabul, düzeltme isteği veya çekimserlik | Rapor/deney kapısında; bağımsız şema kontrolüyle desteklenir |
| D-BADE Decision | Geçerli adaylar, fayda tahmini, maliyet | Seçilen eylem ve gerekçe | Deterministik skorlayıcı; LLM tek başına bütçe yöneticisi değil |
| Experiment Runner | Onaylı `ExperimentSpec` | Ölçüm, log, artefakt ve gerçek maliyet | Ajan yerine kısıtlı yürütme servisi |

### 10.1. Dinamik davranışın somut tanımı

- Temiz ve yeterli kanıtlı vakada tüm uzmanlar çağrılmaz.
- Kalite problemi için Data Reliability; hatalı geliştirme tahmini için Failure Analysis; kaynak boşluğu için Evidence Research etkinleşir.
- Çelişen araç sonuçlarında Validator, bütçe uygunsa bir ek analiz isteyebilir.
- İzinli araç/eylem seçimi vaka durumuna göre yapılır; her karar, çağrılmayan alternatif ve gerekçesi kaydedilir.
- Varsayılan sınırlar: vaka başına en fazla 6 rol aktivasyonu, 2 yeniden analiz, araç başına 1 otomatik tekrar. Bunlar pilot sonrasında protokolde dondurulur.
- Şema hatasında bir düzeltme denemesi; devam eden hatada kural tabanlı fallback veya çekimserlik. Tartışmanın uzaması başarı sayılmaz.
- Veri/model hatası ayrımı kesin teşhis değildir. Birbirini etkileyen nedenlerde iki aile de aday olabilir; eşleştirilmiş kontrollü deney gerekir.

### 10.2. Mesaj sözleşmesi

Her mesaj `message_id`, `trace_id`, `case_id` veya `experiment_id`, `role`, `schema_version`, `evidence_ids`, `tool_result_ids`, `hypotheses`, `proposed_action`, `uncertainties`, `cost_estimate` alanlarını taşır. Serbest metin ek açıklama olabilir; yürütme kararı şemalı alanlardan üretilir. Ölçülmemiş LLM güven puanı olasılık olarak kullanılmaz.

## 11. D-BADE algoritması

**Açılım:** Data-Aware Budgeted Adaptive Diagnostic Experimentation.  
**İşlev:** Sonraki geliştirme deneyini, veri ve model eylemleri arasından, kalan kaynak ve kanıta göre seçmek.

### 11.1. Durum ve eylem uzayı

`s_t = (quality_profile, error_profile, incumbent, dataset_version, history, remaining_budget)`.

Durum yalnız eğitim/geliştirme bilgilerinden oluşur. Final test skoru durumun parçası değildir. Eylem kataloğu pilot bitiminde bütün yöntemler için dondurulur.

| Eylem ailesi | Örnek aday | Kontrol |
|---|---|---|
| D — Veri | Önceden izinli ışık normalizasyonu, resize/pad seçimi, train augmentasyonu, train içi tekrar ağırlığı | Veri sürümü yaratır; maske/geometri bütünlüğü korunur |
| M — Model | Memory bank örnekleme oranı, izinli backbone, komşu sayısı, EfficientAD ayarı | Aynı fit/değerlendirme sözleşmesi |
| A — Analiz | Kalite profili veya sınırlı hata alt grup analizi | Bütçeye dahil; doğrudan performans iyileştirmesi sayılmaz |
| Stop | Uygun aday yok veya kaynak/fayda koşulu sağlanmıyor | Geçerli karar; bütçeyi tüketmek zorunlu değil |

**Kritik ayrım:** Bozuk dosya, split sızıntısı ve şema ihlali tüm yöntemler için ortak zorunlu bütünlük kapısında giderilir. Bunları yalnız D-BADE'ye düzeltme fırsatı verip diğerlerini sızıntılı bırakmak adil değildir. Metadata onarımı gibi model çıktısını etkilemeyen işlemler pipeline güvenilirliği deneyinde ölçülür; AUROC kazanımı gibi sunulmaz. Eşik değiştirme, sıralama tabanlı AUROC'u iyileştirmez; eşik politikası ayrı kalibrasyon problemidir.

### 11.2. Amaç ve bütçe

Ana kalite `Q`: geliştirme kategorileri üzerinde macro image-AUROC; piksel lokalizasyonu ve temiz koşul kalitesi koruma ölçütleridir. Alternatif görev metriği seçilecekse ilk pilot sonunda sabitlenir.

Amaç, `E[Q_final(incumbent_T)]` değerini bütçe altında artırmaktır; seçim sırasında bunun yalnız geliştirme tahmini gözlenir. Final kalite son değerlendirmede ölçülür.

İlk uygulama farklı kaynakları gelişigüzel toplamak yerine bir **bütçe vektörü** kullanır:

```text
B = {gpu_seconds, cpu_seconds, llm_input_tokens, llm_output_tokens,
     wall_seconds, storage_bytes, annotation_minutes}
Her kaynak k için: spent[k] + reserved[k] + upper_cost(candidate)[k] <= B[k]
```

Parasal raporlama yapılırsa sürümlü birim fiyatlarla ayrı maliyet tablosu üretilir. Yerel donanım zamanı, token ve insan emeği doğrudan aynı birim gibi toplanmaz. Geliştirme bütçesi ile bütün yöntemlere ortak son değerlendirme bütçesi ayrı kaydedilir.

Pilot için örnek sınır: politika/koşul/tekrar başına en fazla 8 pahalı fit deneyi ve 2 GPU-saat; token limiti sağlayıcı ve pilot ölçümünden sonra belirlenir. Bu değer kaynak uygunluğu görülmeden taahhüt sayılmaz. Deney sayısı sınırı maliyet eşitliğinin yerine geçmez.

### 11.3. Çalıştırılabilir ilk seçim politikası

Her geçerli aday `a` için geliştirme geçmişinden veya ortak pilot öncüllerinden beklenen kalite değişimi `mu(a|s)`, belirsizlik `sigma(a|s)` ve kaynak maliyeti üst tahmini hesaplanır. İlk sürümde kategori/eylem ailesi bazlı basit ampirik ortalama ve temkinli varyans yeterlidir; gelişmiş öğrenilmiş meta-model zorunlu değildir.

```text
cost_fraction(a) = max_k(upper_cost(a)[k] / max(B[k], epsilon))
score(a) = [mu(a|s) + beta * sigma(a|s)] / [epsilon + cost_fraction(a)]
```

`beta`, `epsilon`, maliyet üst tahmin yöntemi ve başlangıç keşif kotası pilot geliştirme görevlerinde belirlenip dondurulur. LLM'nin “bu deney çok başarılı olur” cümlesi sayısal fayda tahmini olarak kabul edilmez. İlk geçmiş yoksa ortak bir data ve bir model başlangıç deneyi kullanılır; bunlar bütçeye dahildir. Basit maliyet normalizasyonu ve skor formülü önerilen heuristiktir; optimal politika veya nedensel teşhis garantisi yoktur.

Analiz eylemleri ayrı küçük bir kota ve gerekli bilgi koşuluyla seçilir; kalite kazandıran fit eylemleriyle ölçülmemiş fayda üzerinden yarıştırılmaz. Veri/model kararı ve uzman aktivasyonu ayrı modüllerdir; böylece hangi bileşenin katkı sağladığı ayrıştırılır.

### 11.4. Kabul ve durma

```text
assert split_lock_valid and protocol_frozen
state = initialize_from_train_and_dev_search()
while budget_available and not stopping_condition:
    roles = route_needed_roles(state, activation_limits)
    proposals = collect_schema_valid_candidates(roles, action_catalog)
    candidates = filter_by_permissions_integrity_and_budget(proposals)
    if candidates is empty: stop("no_feasible_action")
    action = select_with_frozen_policy(candidates, state)
    reserve_resources(action.upper_cost)
    result = run_isolated(action, train, dev_search)
    reconcile_actual_cost_including_failures(result)
    append_immutable_history(action, result)
    if result.valid and passes_predeclared_dev_guardrails(result):
        update_incumbent(result)
    update_empirical_benefit_and_cost_estimates(result)
freeze_policy_incumbent_and_all_artifact_hashes()
confirm_once_on_dev_confirm()
evaluate_once_under_final_protocol()
```

Kabul kapısı: Önceden tanımlı minimum geliştirme kazanımı, temiz koşul gerileme toleransı, lokalizasyon koruması ve kaynak limitleri. Pilot önerisi: AUROC ölçeği 0–1 iken minimum 0,005 geliştirme kazanımı; temiz kalite için en fazla 0,01 mutlak düşüş. Bunlar istatistiksel anlamlılık eşiği değildir; pilot sonrası dondurulacak mühendislik toleranslarıdır.

Durma: Kaynak yetersizliği, maksimum adım, uygun aday kalmaması veya 3 ardışık geçerli deneyde anlamlı geliştirme kazanımı olmaması. Başarısız işler ve tekrarlar gerçek maliyete dahildir. Cache anahtarı veri/split/kod/model/seed hash'lerini içerir; yöntemler arasında ortak cache avantajı eşit uygulanır. Bütçe rezervi tüketim sırasında izlenir, üst sınır aşılmadan worker durdurulur; gecikmeli kullanım raporu varsa rezerv payı ayrılır.

## 12. Deney, baseline ve ablation protokolü

### 12.1. İki ekseni ayrı sınama

**E ekseni, eylem kapsamını sınar:**

| Grup | Veri eylemi | Model eylemi | Seçim |
|---|---|---|---|
| E0 | Yok | Sabit başlangıç | Adaptasyon yok |
| E1 | Var | Sabit | Data-only; önceden belirlenmiş arama |
| E2 | Sabit | Var | Model-only; klasik HPO |
| E3 | Var | Var | Sabit data/model dönüşümlü plan |
| E4 | Var | Var | D-BADE adaptif seçimi |

**B ekseni, aynı karma eylem uzayında seçiciyi sınar:**

| Grup | Seçici | Rolü |
|---|---|---|
| B0 | Sabit karma sıra | Basit plan |
| B1 | Bütçe kontrollü random search | Rastgele referans |
| B2 | Optuna/TPE veya eşdeğer HPO | Güçlü klasik arama referansı |
| B3 | Tek LLM ajanı | Ajan ayrışmasının etkisi |
| B4 | Statik çok ajan | Her tur aynı uzmanlar |
| B5 | Dinamik çok ajan + D-BADE | Önerilen tam sistem |
| B6 | Kural tabanlı data/model yönlendirici | LLM olmadan kalite sinyalinin etkisi |

E ve B tablolarının tam çapraz çarpımı zorunlu değildir. E3/B0 ve E4/B5 gibi ortak koşullar tek yürütüm olarak kullanılabilir; tekrar deney sayısı şişirilmez. B2, yalnız model parametrelerini değil veri dönüşüm seçeneklerini de içeren aynı karma kataloğa erişir. Böylece daha geniş eylem alanı avantajı ajan etkisi gibi sunulmaz.

### 12.2. Asgari deney matrisi

- Ana veri setinde sonuç görülmeden seçilmiş 3 kategori; seçim gerekçesi örnek/maske yeterliliği ve hesaplama maliyetiyle yazılır.
- İki CV model ailesi; pahalı model geçişleri pilotla bütçelenir.
- Temiz koşul + aydınlatma + blur + çözünürlük kaybı. Bozulmalar önce tek tek; karma bozulmalar genişletmedir.
- Her bozulma için önceden belirlenmiş 2 şiddet; geliştirmede görülmeyen şiddet veya bozulma türü dış dayanıklılık testi olarak ayrılır.
- Ana politikalar E0–E4; aynı karma uzayda en az B1, B2, B3, B4, B5, B6 analizi. Büyük matris için politikalar pilotta tek kategoriyle doğrulanır, ana bilimsel koşullar sonra genişletilir.
- En az 3 bağımsız politika/öğrenme seed'i; kaynak uygunsa 5. Tekrarlı ajan çağrıları ayrı kaydedilir.
- İkinci veri seti SHOULD; kaynak yetmezse kapsam düşüşü deneyden önce kaydedilir, çoklu veri seti genelleme iddiası kaldırılır.

Tekrarlı kareler bağımsız örnek sayılmaz. Seed tekrarı ile veri örneklemesi farklı belirsizlik kaynaklarıdır. Çıkarımlar test edilen kategori/koşullarla sınırlıdır.

### 12.3. Ablation

| Ablation | Değişen tek bileşen | Sınanan katkı |
|---|---|---|
| Kalite sinyalleri yok | Data-quality girdileri maskelenir | Veri farkındalığı |
| Maliyet terimi yok | Faydaya göre seçim; sert bütçe yine korunur | Bütçe farkındalığı |
| Dinamik routing yok | Aynı roller her tur çalışır | Uzman aktivasyonu |
| Çok ajan yok | Aynı araç ve özetlere erişen tek ajan | Rol ayrışması |
| Kanıt doğrulayıcı yok | Aynı rapor süreci; doğrulama adımı kapalı | Desteklenmeyen iddia kontrolü |
| Füzyon yok | Aynı kohortta image-only/sensor-only | Yalnız füzyon modülü açılırsa |

Bütçe ve izin kapıları ablation için kaldırılmaz. Eylem kataloğu, temel model, prompt bilgi erişimi, etiket bütçesi ve geliştirme geri bildirimi mümkün olduğunca sabittir. Agentic yöntemlere eklenen bağlam/kanıtın maliyeti ve avantajı ayrıca raporlanır.

### 12.4. Dondurma ve final değerlendirme

1. Split, eylem kataloğu, prompt sürümleri, seed'ler, bütçe ve metrikler ön kayıt dosyasında dondurulur.
2. Arama yalnız `dev_search` kullanır. Aşırı geliştirme sorgusu sayısı ve olası validation overfitting raporlanır [S6].
3. `dev_confirm` bir kez kullanılır. Başarısızlıkta aynı kümeye yeni hipotezlerle dönülmez; önceden tanımlı başlangıç adayı fallback olabilir.
4. Her politika için seçilen aday ve kod/veri hash'leri finalden önce kilitlenir. Final değerlendirme script'i tüm dondurulmuş koşulları önceden listelenmiş tek paket olarak çalıştırır.
5. Final sonuçlarına bakıp yöntem, kategori veya seed seçilmez. Düzeltme zorunluysa protokol ihlali açıklanır ve yeni bağımsız final değerlendirme gerekir.

Kontrollü bozulmalarda eğitim/geliştirme müdahalesi ile test koşulu ayrılır: final test örnek havuzu/etiketi değişmez. İzinli çıkarım ön işleme aday pipeline'ın parçasıdır; bütün yöntemler aynı önceden tanımlı değerlendirme görüntüleri üzerinde sınanır. Aynı görüntünün temiz ve bozulmuş türevleri aynı grup kimliğini taşır.

## 13. Metrikler ve istatistiksel analiz

| Boyut | Ölçüm | Raporlama kuralı |
|---|---|---|
| Görüntü tespiti | AUROC, AUPRC | Ana: kategori macro-AUROC; prevalans ve sınıf sayısı eklenir |
| Eşikli karar | Precision, recall, F1, FPR, confusion matrix | Eşik yalnız geliştirmede; örnek sayılarıyla |
| Lokalizasyon | Pixel-AUROC, AUPRO, maskeli görevde Dice/IoU | AUPRO FPR entegrasyon aralığı örn. 0–0,30 açıkça belirtilir |
| Dayanıklılık | Temiz/bozulmuş kalite farkı, alt grup recall | Bozulma ve şiddet bazında |
| Deney verimi | Best-so-far kalite–maliyet eğrisi, eğri alanı, hedef kaliteye maliyet | Ortak maliyet ekseni; hedefe ulaşmayanlar başarısız/censored |
| Kaynak | GPU/CPU saniye, VRAM, token, duvar süresi, parasal tahmin | Başarısız işler, profil ve ajan overhead dahil |
| Veri kalite aracı | Enjeksiyon türüne göre precision/recall ve yanlış alarm | Bozuk dosya, duplicate ve drift ayrı |
| Orkestrasyon | Rol/araç çağrısı, geçersiz eylem, timeout, durma nedeni | Aynı görev başarısıyla birlikte |
| Kanıt/rapor | Destekli iddia oranı, yanlış atıf, çekimserlik, uzman fayda puanı | Küçük körlenmiş vaka değerlendirmesi |
| Lineage/geri dönüş | Tam izlenebilir run oranı, rollback bütünlüğü | Hash karşılaştırması |
| Koşullu risk | AUPRC, AUROC, Brier, kalibrasyon, olay sayısı | Yalnız gerçek tanımlı risk hedefi varsa |

**İstatistik:** Politika farkları aynı kategori, bozulma ve seed üzerinde eşleştirilir. Ortalama, standart sapma ve yüzde 95 güven aralığı raporlanır. Bootstrap bağımsız görüntü varsayımıyla kareleri çoğaltmaz; parça/ekipman/oturum grubu düzeyinde yapılır. Çok az bağımsız grup varsa güven aralığının zayıflığı açıklanır. Kategori etkisi ve seed varyasyonu ayrı gösterilir.

Ana karşılaştırma ve pratik anlamlı fark önceden belirtilir. Çoklu karşılaştırmalarda Holm benzeri düzeltme veya açık keşifsel analiz etiketi kullanılır. Etki büyüklüğü ve fark güven aralığı p-değerinden önce yorumlanır. Üç seed ile güçlü genelleme iddiası kurulmaz. Pareto kalite–maliyet grafiği ve negatif sonuçlar yayımlanır; yalnız en iyi seed gösterilmez.

## 14. Fonksiyonel gereksinimler

| ID | Öncelik | Gereksinim | Doğrulama |
|---|---|---|---|
| FR-01 | MUST | Görüntü, metadata ve etiketleri kaynak/lisans bilgisiyle almalı | Alım fixture'ı ve manifest |
| FR-02 | MUST | Bozuk dosya, kritik eksik alan ve maske uyuşmazlığını karantinaya almalı | Hata enjeksiyonu |
| FR-03 | MUST | Exact/yakın tekrarları ve split çakışmalarını denetlemeli | Kontrollü duplicate grupları |
| FR-04 | MUST | Değişmez veri sürümü ve dönüşüm lineage'ı üretmeli | Hash ve parent zinciri |
| FR-05 | MUST | İki CV model ailesiyle çıkarım/fit çalıştırmalı | Sürümlü run ve metrik |
| FR-06 | MUST | Skor ve lokalizasyonu orijinal koordinatlarda göstermeli | Görsel/koordinat kontrolü |
| FR-07 | MUST | Kalite, hata ve drift özetini ayrı üretmeli | Temiz/bozulmuş fixture |
| FR-08 | MUST | Supervisor koşula göre uzman/araç seçmeli | En az üç farklı yönlendirme izi |
| FR-09 | MUST | Ajan çıktısını şema, izin ve kaynak kapısından geçirmeli | Geçersiz öneri testleri |
| FR-10 | MUST | Data/model adaylarını sınırlı katalogdan oluşturmalı | Katalog dışı eylem reddi |
| FR-11 | MUST | D-BADE fayda/maliyet gerekçesi ve alternatiflerini kaydetmeli | Seçim izi |
| FR-12 | MUST | Kaynak rezervi, gerçek tüketim ve hata maliyetini işlemeli | Bütçe sınır testi |
| FR-13 | MUST | E0–E4 ve seçici baseline'larını aynı koşullarda yürütebilmeli | Deney manifesti |
| FR-14 | MUST | Final test erişimini araştırma sürecinden engellemeli | Negatif erişim testi |
| FR-15 | MUST | İddiaları kaynak pasajlarına bağlayıp belirsizliği göstermeli | İnsan değerlendirme örneklemi |
| FR-16 | MUST | Kanıt yokluğunda çekimser/ek inceleme çıktısı vermeli | Eksik kanıt senaryosu |
| FR-17 | MUST | İnsan incelemesini ayrı kayıt olarak tutmalı | Review audit izi |
| FR-18 | MUST | Aktif sürümü önceki doğrulanmış sürüme geri alabilmeli | Hash bazlı rollback |
| FR-19 | MUST | Metrik, maliyet, seed ve sürüm raporunu dışa aktarmalı | JSON/CSV/Markdown rapor |
| FR-20 | COULD | Zaman eşleşmiş sensör özeti ve eksik kanal fallback sağlamalı | Multimodal fixture |
| FR-21 | COULD | Tanımlı zaman ufkunda doğrulanmış risk tahmini üretmeli | Ayrı risk protokolü |

## 15. Fonksiyonel olmayan gereksinimler

| ID | Gereksinim | Ölçülebilir hedef / sınır |
|---|---|---|
| NFR-01 | Yeniden üretilebilirlik | Tüm raporlanan run'larda kod, veri, split, config, seed, ortam ve ağırlık hash'i mevcut |
| NFR-02 | Tekrar çalıştırma | En az 3 temsilci run yeniden oluşturulur; deterministik olmayan farklar önceden belirlenen toleransla açıklanır |
| NFR-03 | Kaynak kontrolü | Hard limit ve timeout uygulanır; test düzeneğinde rezerv üstü yeni iş başlatılmaz |
| NFR-04 | Dayanıklılık | Çöken job tamamlandı sayılmaz; yeniden başlatma çift kayıt/çift terfi yaratmaz |
| NFR-05 | İzlenebilirlik | Her tahmin ve rapor aktif model/veri/prompt/kanıt sürümüne bağlanır |
| NFR-06 | Gecikme | Pilot hedefi: seçilen referans GPU'da tek görüntü CV p95 ≤5 s; LLM raporu ayrı asenkron iş, hedef ≤60 s |
| NFR-07 | Ölçüm koşulu | Gecikmede giriş boyutu, batch, warm-up, donanım ve örnek sayısı yazılır; CPU fallback için ayrı ölçüm |
| NFR-08 | Modülerlik | Veri, model, politika, LLM ve depolama adapter'ları bağımsız değiştirilebilir |
| NFR-09 | Güvenli veri kullanımı | Gizli anahtarlar loga girmez; dış sağlayıcıya giden veri ve izin profili kayıtlı |
| NFR-10 | Kullanılabilirlik | Kullanıcı skor, kusur etiketi, öncelik ve risk olasılığını ayırt edebilir; eksik kanıt görünür |
| NFR-11 | Kurulum | Sabitlenmiş bağımlılıklar ve tek komutlu smoke demo; veri lisansı gerektiren indirme ayrı |
| NFR-12 | Taşınabilirlik | Bir referans ortamda doğrulanır; başka GPU/işletim sisteminde bit düzeyinde aynı sonuç vaat edilmez |

Performans hedefleri saha SLA'sı değildir. Pilot ölçümünde mümkün değilse mimari/kapsam kararıyla güncellenir; başarısız sonuç saklanmaz.

## 16. Veri modelleri ve sözleşmeler

### 16.1. Temel varlıklar

| Varlık | Zorunlu alanlar / ilişkiler |
|---|---|
| `Source` | id, URI, acquisition_time, license_id, access_scope, source_version |
| `Asset` | id, source_id, raw_uri, sha256, MIME, dimensions, group_id, asset_type |
| `Annotation` | id, asset_id, label, mask_uri/hash, annotator, guideline_version, status |
| `DatasetVersion` | id, manifest_uri/hash, parent_version, transform_ids, license_summary |
| `SplitVersion` | id, dataset_id, sample/group assignments, seed, rules_hash, locked_at |
| `QualityIssue` | id, asset_id, check_version, type, severity, measurement, disposition |
| `TransformRun` | id, parent_assets, parameters, code_hash, output_assets, timestamp |
| `ExperimentSpec/Run` | id, policy, action, train/dev references, seed, config_hash, status, costs |
| `ModelVersion` | id, run_id, family, weights_uri/hash, preprocessing, calibration, threshold |
| `Prediction` | id, case_id, asset_id, model_id, score, map_uri, label, abstention |
| `AgentDecision` | id, trace_id, role, input_refs, output, prompt/model version, tool_calls, costs |
| `Evidence` | id, type, source/version, locator, passage/hash, supports_or_contradicts |
| `MaintenanceReport` | id, case_id, predictions, claims/evidence edges, uncertainty, recommendation |
| `Review` | id, report_id, reviewer, decision, rationale, timestamp |
| `SensorWindow` | id, equipment_id, start/end UTC, available_at, channel/unit, quality, features |
| `MaintenanceEvent` | id, equipment_id, event_time, recorded_at, event_type, outcome, label_status |

Tüm zamanlar depoda UTC ve timezone-aware tutulur. UI yerel saat gösterebilir. `event_time` ile sistemin olayı öğrendiği `recorded_at/available_at` ayrı tutulur; geriye dönük kayıtlar tahmin anında biliniyormuş gibi kullanılamaz.

### 16.2. İlişki diyagramı

```mermaid
erDiagram
    SOURCE ||--o{ ASSET : supplies
    ASSET ||--o{ ANNOTATION : has
    DATASET_VERSION ||--o{ DATASET_MEMBER : contains
    ASSET ||--o{ DATASET_MEMBER : belongs
    DATASET_VERSION ||--o{ EXPERIMENT : input
    SPLIT_VERSION ||--o{ EXPERIMENT : constrains
    EXPERIMENT ||--o{ MODEL_VERSION : produces
    MODEL_VERSION ||--o{ PREDICTION : generates
    ASSET ||--o{ PREDICTION : analyzed
    CASE ||--o{ PREDICTION : collects
    CASE ||--o{ REPORT : summarizes
    REPORT ||--o{ CLAIM : contains
    CLAIM ||--o{ CLAIM_EVIDENCE : links
    EVIDENCE ||--o{ CLAIM_EVIDENCE : supports
    REPORT ||--o{ REVIEW : reviewed
    EXPERIMENT ||--o{ AGENT_DECISION : records
```

### 16.3. Örnek kayıtlar

Aşağıdaki kayıtlar şema örneğidir; gerçek deney sonucu değildir. Bilinmeyen fiziksel ekipman kimliği uydurulmaz.

```json
{
  "schema_version": "1.0",
  "asset_id": "img_00421",
  "source_id": "benchmark_source",
  "equipment_id": null,
  "group_id": "capture_group_021",
  "sha256": "<64-hex-content-hash>",
  "raw_uri": "data/raw/img_00421.png",
  "width": 1024,
  "height": 1024,
  "quality_flags": ["blur_warning"],
  "dataset_version": "ds_v3",
  "split_version": "split_v1",
  "split": "dev_search",
  "annotation_status": "verified",
  "mask_available": true
}
```

```json
{
  "schema_version": "1.0",
  "experiment_id": "exp_00017",
  "policy_id": "dbade_v1",
  "action_id": "data_illumination_norm_v1",
  "action_family": "data",
  "parent_model_id": "model_0004",
  "dataset_version": "ds_v3",
  "split_version": "split_v1",
  "evaluation_partition": "dev_search",
  "seed": 42,
  "parameters": {"mode": "allowed_normalization"},
  "budget_reservation": {"gpu_seconds": 600, "cpu_seconds": 120},
  "timeout_seconds": 900,
  "status": "proposed",
  "evidence_ids": ["quality_031", "error_profile_009"]
}
```

Hash ve URI alanları çalışma anında gerçek değerlerle doldurulur. JSON Schema/Pydantic sözleşmeleri `additionalProperties` ve enum kurallarıyla sıkılaştırılır; raporda eksik değerler açık `null`/durum alanıyla temsil edilir.

## 17. Arayüzler ve araç sözleşmeleri

İlk sürümde Python servis arayüzü + CLI + Streamlit yeterlidir. REST adapter gerekiyorsa aynı domain sözleşmeleri üzerinden eklenir; iki ayrı iş mantığı yazılmaz.

| İşlem | Girdi | Çıktı | Hata/izin |
|---|---|---|---|
| `ingest` / `POST /datasets/ingestions` | Kaynak ve manifest | job_id, dataset aday kimliği | Lisans/şema hatası |
| `validate_dataset` | dataset_version, rule_version | Kalite raporu ve karantina listesi | Split ihlalinde engel |
| `inspect` / `POST /inspections` | asset_id, model_id, context | case_id, asenkron job | Alan dışı/bozuk dosya |
| `GET /cases/{id}` | case_id | Tahmin, kanıt, durum | Yetkisiz erişim reddi |
| `propose_experiment` | Durum özeti ve katalog | ExperimentSpec listesi | Final veri referansı reddi |
| `POST /experiments` | Onaylı spec, idempotency_key | experiment_id, job_id | Bütçe/izin engeli |
| `GET /experiments/{id}` | experiment_id | Durum, metrik, maliyet | Eksik/başarısız durum açık |
| `POST /reports/{id}/reviews` | İnsan kararı ve gerekçe | review_id | Reviewer kimliği gerekir |
| `promote_model` | Aday kimliği, approval_ref | Aktif sürüm kaydı | Otomatik ajan çağrısına kapalı |
| `rollback` | Önceki model/veri kimliği | Yeni aktif işaretçi | Hash bütünlüğü şartı |
| `final_evaluate` | Dondurulmuş manifest | Son değerlendirme paketi | Yalnız evaluator profili |

Araçlar JSON girdi/çıktısı, timeout ve yapılandırılmış hata kodu üretir. Örnek kodlar: `INVALID_SCHEMA`, `QUALITY_BLOCKED`, `SPLIT_VIOLATION`, `BUDGET_EXCEEDED`, `INSUFFICIENT_EVIDENCE`, `TOOL_TIMEOUT`, `ARTIFACT_MISMATCH`. Aynı idempotency anahtarı farklı payload ile gelirse çakışma hatası verilir.

Olay zarfı: `event_id`, `event_type`, `schema_version`, `occurred_at`, `trace_id`, `entity_id`, `payload_ref`. Çekirdekte append-only JSONL/SQLite olay günlüğü yeterlidir; message broker zorunlu değildir. Ham görüntü veya gizli belge pasajı genel loga kopyalanmaz.

## 18. Kullanıcı arayüzü

1. **Muayene:** Görüntü, maske/ısı haritası, skor, desteklenen sınıf, kalite bayrağı, çekimserlik ve sürüm.
2. **Kanıt ve inceleme:** Gözlem/hipotez ayrımı, kaynak bağlantısı, eksik kanıt, insan değerlendirmesi.
3. **Veri sağlığı:** Sürüm, split, karantina, tekrar adayları, drift ve örnek sayıları.
4. **Deney konsolu:** Aday eylem, seçim gerekçesi, kalan bütçe, job durumu ve incumbent geçmişi.
5. **Sonuç karşılaştırma:** Kalite–maliyet eğrisi, baseline/ablation, güven aralıkları ve başarısız koşullar.

Arayüz, `anomaly_score`, inceleme önceliği ve varsa kalibre risk olasılığını ayrı isimlerle gösterir. Kullanıcıdan beklenen eylem “incele”, “ek kanıt ekle”, “raporu değerlendir” gibi somuttur. Araştırma deney kabulü ile sahada bakım kararı ayrı ekran durumlarıdır.

## 19. Teknoloji kararları ve repo yapısı

### 19.1. Asgari teknoloji seti

| Alan | Başlangıç kararı | Koşullu genişletme |
|---|---|---|
| Dil ve modeller | Python, PyTorch, OpenCV; gerekirse Anomalib adapter'ı | Yeni detector/segmenter |
| Veri işlemleri | Pandas veya Polars, Parquet, dosya sistemi | MinIO ve PostgreSQL |
| Şema | Pydantic/JSON Schema | Sözleşme sürüm migrasyonu |
| Deney takibi | MLflow + içerik hash'li manifest | DVC **veya** lakeFS; ikisi birden zorunlu değil |
| Arama | Optuna ve küçük eylem kataloğu | Öğrenilmiş contextual bandit |
| Orkestrasyon | Açık durum makinesi; LangGraph adapter'ı değerlendirilebilir | Dağıtık ajan yürütme |
| Arayüz | Streamlit | Ayrı frontend/REST |
| İş yürütme | Kalıcı job kaydı ve worker süreci | Prefect/Dagster; ihtiyaç oluşursa |
| Test | pytest ve küçük lisanslı/sentetik fixtures | CI GPU smoke testi |

Paket sürümleri bu belgede tahmin edilmez. İlk çalışan ortamda uyumluluk denenip lockfile, CUDA/cuDNN ve donanım bilgisi kaydedilir. Her rol için ayrı framework kurulmaz. Mimariyi büyütmek araştırma sonucunun yerine geçmez.

### 19.2. Önerilen depo

```text
adapt-vision-ai/
├── needs.md
├── README.md
├── pyproject.toml
├── requirements.lock
├── .env.example
├── configs/
│   ├── datasets/           # kaynak, split, lisans ve kalite kuralları
│   ├── models/
│   ├── policies/           # E/B grupları ve D-BADE parametreleri
│   ├── budgets/
│   └── experiments/        # dondurulmuş deney matrisi
├── schemas/                # asset, experiment, evidence, report
├── src/adapt_vision/
│   ├── domain/             # varlıklar, enum ve sözleşmeler
│   ├── data/               # ingest, validate, split, transform, lineage
│   ├── vision/             # model adapter, inference, heatmap, calibration
│   ├── fusion/             # isteğe bağlı zaman eşleşmesi ve risk
│   ├── analysis/           # error profile, quality, drift
│   ├── agents/             # supervisor, roller, prompt registry
│   ├── policies/           # dbade, random, fixed, rule, optuna
│   ├── execution/          # worker, resource meter, timeout, checkpoint
│   ├── evidence/           # retrieval, claim/evidence doğrulama
│   ├── evaluation/         # metrics, bootstrap, ablation, final evaluator
│   ├── storage/            # metadata, manifest, artifact registry
│   └── interfaces/         # CLI, UI ve isteğe bağlı API
├── prompts/                # sürümlü rol yönergeleri
├── tests/
│   ├── unit/
│   ├── contracts/
│   ├── integration/
│   ├── leakage/
│   └── fixtures/
├── scripts/                # prepare, run_matrix, evaluate, reproduce
├── docs/
│   ├── protocol.md
│   ├── literature_matrix.md
│   ├── data_card.md
│   ├── model_card.md
│   ├── decisions/
│   └── risk_register.md
├── data/                   # raw, quarantine, curated; Git dışında
├── manifests/              # küçük sürümlü manifestler; erişim kontrolü
├── artifacts/              # model, heatmap, log; Git dışında
├── reports/                # tablolar, şekiller ve tez sonuçları
└── notebooks/              # keşif; nihai pipeline kaynağı değil
```

Final test verisi/etiketi geliştirici veya ajan çalışma köküne bağlanmaz; evaluator için ayrı erişim alanındadır. Bu ağaç mantıksal tasarımdır; bu belge teslimiyle yazılımın uygulanmış olduğu anlamına gelmez.

## 20. Güvenlik ve kontrollü otomasyon

- Ajanlar katalog dışı shell, Python veya SQL çalıştıramaz; araç adapter'ları izinli işlemleri uygular.
- Prompt injection içerebilecek belge, OCR, dosya adı ve tool çıktısı veri olarak ele alınır; sistem yetkisi vermez.
- Deney worker'ı yalnız aday çıktı alanına yazabilir; raw ve final alanı read/write yetkisine sahip değildir.
- İnceleme belgeleri ve fabrika görüntüleri dış LLM'ye ancak seçilmiş veri profili izin veriyorsa gönderilir; gizli veri için yerel/özetlenmiş alternatif kullanılır.
- Etiket düzeltme, veri silme, aktif model terfisi ve dış sisteme yazma ayrı yetki gerektirir. Çekirdekte gerçek bakım sistemine yazma aracı bulunmaz.
- Approval kaydı karar sahibi, zaman, kapsam ve artefakt hash'ini taşır. Sonradan değişen aday eski onayı kullanamaz.
- Model çıktısı veya LLM kanaati güvenlik kapısını, bütçeyi ve split kilidini geçersiz kılamaz.
- Loglar denetlenebilir olacak şekilde eklemeli tutulur; anahtarlar, hassas kişisel bilgi ve gerekmedikçe ham görüntüler loglanmaz.

## 21. Test ve doğrulama planı

| Katman | Anlamlı kontrol | Beklenen davranış |
|---|---|---|
| Şema | Eksik alan, bozuk enum, sürüm uyuşmazlığı | Açık hata ve sıfır yürütme |
| Veri | Decode hatası, eksik maske, yanlış boyut, exact duplicate | Doğru karantina/uyarı ve kaynak kaydı |
| Sızıntı | Aynı parçanın türevleri farklı split'e yerleştirilir | Deney başlamadan engel |
| Transform | Maske/geometri ve geri koordinat eşleme | Kusur konumu korunur |
| Model | Küçük veriyle fit/çıkarım, NaN ve shape kontrolü | Sürümlü sonuç veya belirgin hata |
| Metrik | Elle hesaplanabilir küçük örnek | Doğru AUROC/eşik metriği; tek sınıfta tanımsız değer açık |
| Bütçe | Tam sınır, paralel rezerv, timeout ve failed job | Kaynak çift harcanmaz; yeni iş sınır dışı başlamaz |
| Ajan | Katalog dışı eylem ve sahte kanıt kimliği | Reddedilir; gerçek araç çağrısı yok |
| Kanıt | Alakasız pasaj, çelişki ve kaynak yokluğu | Desteksiz iddia engeli veya çekimserlik |
| Worker | Çökme ve yeniden başlatma | Aynı iş ikinci kez terfi ettirilmez |
| Rollback | Önceki sürüme dönme | Önceki model/veri hash'leri birebir |
| Tekrarlanabilirlik | Temiz ortamda kayıtlı run'ı yeniden yürütme | Metrik farkı tolerans içinde veya açıklanmış |
| Uçtan uca | Temiz, düşük kaliteli, kanıtsız ve bozulma vakası | Rapor + karar izi + maliyet + lineage |

Yakın tekrar bulmanın yüzde 100 başarısı varsayılmaz; kontrollü fixture performansı ve kalan kaçak riski ayrı raporlanır. LLM değerlendirmesinde yalnız LLM-as-judge yeterli sayılmaz; küçük insan değerlendirme seti ve açık rubrik kullanılır.

## 22. Kilometre taşları ve kaynak planı

| Hafta | İş | Çıkış ölçütü |
|---|---|---|
| 1 | Literatür, araştırma sorusu, donanım ve kapsam | Protokol taslağı, kaynak envanteri, özgünlük karşılaştırma tablosu |
| 2 | Veri/etiket kapsamı, lisans, gruplama ve split | Veri kartı, split hash'i, üç kusur türü için destek durumu |
| 3 | Alım, kalite, manifest, lineage | İdempotent pipeline ve sızıntı engeli |
| 4 | PatchCore ve görsel rapor | İlk baseline ve hata profili |
| 5 | EfficientAD ve metrik altyapısı | İki aile, ortak ölçüm ve maliyet kaydı |
| 6 | Bozulma düzeneği, sınırlı eylem kataloğu | Kontrollü olaylar, pilot maliyet ve matris fizibilitesi |
| 7 | Sabit/random/Optuna/kural politikaları | Ajanlardan bağımsız çalışan deney platformu |
| 8 | Supervisor, koşullu roller ve kanıt kontrolü | Farklı senaryolarda dinamik karar izleri |
| 9 | D-BADE, rezerv ve kabul kapıları | Politika/prompt/protokol dondurma |
| 10 | Ana tekrarlı deneyler | E0–E4 ve seçici karşılaştırma sonuçları |
| 11 | Ablation, güven aralığı, hata analizi | Tam sonuç tabloları; UI yalnız gereken kadar |
| 12 | Yeniden üretim, tez ve demo | Kabul paketi, sınırlılıklar, savunma senaryosu |

**Bağımlılıklar:** Split dondurma → baseline → pilot maliyet → aday uzayı → politika → final deney. Tez yazımı son haftayı beklemez; literatür, yöntem ve veri bölümleri paralel yazılır.

**Kaynak planı:** Ana kategori başına veri boyutu ve tek fit süresi pilotta ölçülür. Toplam süre; koşul × politika × seed × ortalama fit sayısı üzerinden, başarısızlık payı ve ajan overhead eklenerek hesaplanır. Öncelik ana deneylere verilir; ikinci veri seti, sensör modülü ve UI genişlemesi kalan bütçeyle açılır. Pilot/protokol ayarlama maliyeti de toplam proje maliyetinde gösterilir.

**Kapsam düşürme kapısı:** 7. hafta sonunda veri ve model pipeline'ı tamamlanmamışsa sensör/risk, açık web araştırması, gelişmiş UI, otomatik pipeline onarımı ve ikinci veri seti ertelenir. İki temel model, veri bütünlüğü, D-BADE ve adil karşılaştırma korunur. Tek veri setine düşülürse genelleme iddiası daraltılır.

## 23. Riskler ve azaltma planı

| Risk | Olasılık / etki | Önleme ve fallback |
|---|---|---|
| Üç kusur türü için veri yetersizliği | Yüksek / yüksek | Kapsam matrisi; anomali görevini koru, semantik iddiayı daralt |
| Kapsamın platform projesine dönüşmesi | Yüksek / yüksek | Modüler monolit ve haftalık çıkış kapıları |
| Final/geliştirme sızıntısı | Orta / çok yüksek | Grup split, erişim ayrımı, hash kilidi, negatif test |
| Validation'a adaptif aşırı uyum | Yüksek / yüksek | Sınırlı sorgu, dev_confirm, dondurulmuş final; sınırlılık raporu |
| GPU/VRAM ve süre sınırı | Yüksek / yüksek | Küçük kategori kümesi, cache adaleti, sınırlandırılmış eylem kataloğu |
| Ajan kazancının ek maliyetten gelmesi | Yüksek / yüksek | Aynı kaynak tavanı, toplam overhead ve kalite–maliyet eğrisi |
| Klasik referansların zayıf kurulması | Orta / yüksek | Aynı karma eylem kataloğunda TPE/random/kural |
| LLM geçersiz eylem veya kaynak üretmesi | Yüksek / yüksek | Şema, whitelist, pasaj kontrolü ve çekimserlik |
| Veri/model nedeninin ayırt edilememesi | Yüksek / orta | Kesin teşhis yerine karşılaştırmalı hipotez; tek değişkenli deney |
| Risk skorunun yanlış yorumlanması | Orta / yüksek | Anomali/öncelik/olasılık alanlarını ayır; risk modülü veri kapısı |
| Sentetik deneyden saha genellemesi | Yüksek / yüksek | Gerçek/sentetik rapor ayrımı ve dış doğrulama |
| Yeniden üretilemeyen API/LLM çıktısı | Yüksek / orta | Prompt/yanıt/tool logu, model kimliği, replay ve taze tekrar ayrımı |
| Lisans veya veri paylaşım sorunu | Orta / yüksek | Veri kartı ve erişim planı; veri yerine manifest/kod paylaşımı |
| Anlamlı üstünlük bulunmaması | Orta / orta | Negatif sonuç kabulü; hangi koşulda maliyetin artığını göster |
| Sensör-zaman eşleme hatası | Orta / yüksek | Füzyon kapısı, geçmiş pencere ve available_at kontrolü |

Her riskin sahibi tek geliştirici; alan etiketleri ve bakım değerlendirmesi için danışman/uzman desteği ayrıca planlanır. Uzman erişimi yoksa rapor faydası için güçlü klinik/saha benzeri geçerlilik iddiası kurulmaz.

## 24. Kabul ölçütleri ve teslim paketi

### 24.1. Mühendislik kabulü

- [ ] **AC-01:** Önceden seçilmiş üç ana kategori için kaynak/lisans, etiket kapsamı, grup ve split manifesti mevcut (FR-01–04).
- [ ] **AC-02:** Kontrollü fixture'daki tüm kritik decode/şema/maske hataları engelleniyor; temiz fixture yanlışlıkla bloklanmıyor (FR-02).
- [ ] **AC-03:** Exact duplicate split çakışmalarının tümü engelleniyor; yakın tekrar denetimi ölçülüp sınırlılıkları yazılıyor (FR-03, FR-14).
- [ ] **AC-04:** İki model ailesi aynı dondurulmuş protokolde skor ve lokalizasyon üretiyor; desteklenmeyen kusur tipi uydurulmuyor (FR-05–06).
- [ ] **AC-05:** En az üç farklı senaryoda farklı rol/araç yolları çalışıyor; karar ve durma gerekçeleri kaydediliyor (FR-08–11).
- [ ] **AC-06:** D-BADE hem veri hem model eylemi seçebiliyor; hiçbir zorunlu bütünlük kontrolünü atlamıyor (FR-10–12).
- [ ] **AC-07:** Bütçe, timeout ve hata maliyeti fixture'larında sınır dışı iş başlatılmıyor; kalan rezervler uzlaştırılıyor (FR-12).
- [ ] **AC-08:** Rapor örneklemindeki bütün iddialar kaynak/bulgu kimliğine veya açık hipotez/eksik kanıt etiketine bağlı; sahte kaynak yok (FR-15–17).
- [ ] **AC-09:** Seçilen önceki model/veri sürümüne rollback hash doğrulamasıyla tamamlanıyor (FR-18).
- [ ] **AC-10:** Raporlanan run'ların yüzde 100'ünde tam yeniden üretim metadata'sı; en az üç run temiz ortamda tolerans içinde tekrar edilmiş (FR-19, NFR-01–02).

### 24.2. Bilimsel kabul

- [ ] **AC-11:** E0–E4 ile aynı karma alanda random, klasik HPO, tek ajan, statik/dinamik çok ajan ve kural referansları tanımlı; uygulanamayan koşul ve gerekçesi sonuçtan bağımsız kayıtlı.
- [ ] **AC-12:** En az üç tekrarlı ana deney; bütçe, etiket erişimi, aday uzayı ve başlangıç noktası eşitliği gösterilmiş.
- [ ] **AC-13:** Ana ablation'lar, alt grup hata analizi, başarısız denemeler ve toplam maliyet raporlanmış.
- [ ] **AC-14:** Final değerlendirme öncesi politika/config/hash dondurma kaydı var; test erişimi araştırma ajanlarından ayrılmış.
- [ ] **AC-15:** Ortalama, varyasyon, eşleştirilmiş fark ve uygun güven aralıkları sunulmuş; az örnek ve adaptif geliştirme sınırları açıklanmış.
- [ ] **AC-16:** Üstünlük çıkmasa da hipotezlerin hangi koşulda desteklendiği/desteklenmediği açık; seçici sonuç sunumu yok.
- [ ] **AC-17:** Özgünlük iddiası güncel literatür matrisiyle sınırlandırılmış; D-BADE önerilen yöntem olarak adlandırılmış.

Bilimsel başarı için önceden kaydedilebilecek **hedef**, eşit kaynak altında daha yüksek final kalite veya benzer kaliteye daha düşük maliyettir. Pratik eşdeğerlik marjı pilot sonrasında dondurulur. Bu hedefe ulaşılamaması dürüst ve tamamlanmış bir tezi başarısız teslim yapmaz.

### 24.3. Koşullu kabul

- [ ] **AC-18:** Sensör modülü açılırsa gerçek eşleştirme, birim/zaman/missingness ve image-only fallback doğrulanmış.
- [ ] **AC-19:** Risk modülü açılırsa sonuç/zaman ufku, olay/takip sayısı, zamansal split, censoring yaklaşımı ve kalibrasyon raporu mevcut.
- [ ] **AC-20:** İkinci veri seti yoksa çoklu veri seti veya saha genellemesi iddiası metinden çıkarılmış.

### 24.4. Teslim paketi

1. Kaynak kod, kurulum yönergesi ve bağımlılık kilidi.
2. Bu `needs.md`, karar kayıtları ve dondurulmuş deney protokolü.
3. Veri kartı, etiket yönergesi, kaynak/lisans envanteri, split ve veri manifestleri.
4. Model kartları; uygun lisansla ağırlıklar veya yeniden oluşturma yönergesi.
5. Deney metadata'sı, bütçe defteri, ajan karar izleri, prompt sürümleri ve artefakt hash'leri.
6. Baseline/ablation tabloları, kalite–maliyet grafikleri, hata analizi ve güven aralıkları.
7. Kanıt/rapor değerlendirme rubriği, anonimleştirilmiş örnek raporlar ve insan inceleme kaydı.
8. Çalışan demo, kısa demo senaryosu ve yeniden üretim komutları.
9. Tez metni; olumsuz sonuçlar, geçerlilik tehditleri ve gelecek çalışmalar.

Kısıtlı veri veya sırlar teslim paketine eklenmez; erişim prosedürü ve yeniden oluşturma adımları verilir.

## 25. Açık kararlar ve değişiklik yönetimi

| Karar | Son tarih | Varsayılan / karar ölçütü |
|---|---|---|
| Gerçek GPU/CPU ve toplam kaynak | Hafta 1 | Pilot fit ve çıkarım ölçümü |
| Ana üç kategori ve kusur kapsamı | Hafta 2 | Sonuç görülmeden etiket/örnek yeterliliği |
| Anormal geliştirme etiketi rejimi | Hafta 2 | Erişim şeffaf; normal-only ve etiketli geliştirme ayrımı |
| Korozyon/deformasyon alan verisi | Hafta 2 | Yoksa semantik hedef daraltılır |
| LLM sağlayıcı ve veri paylaşım profili | Hafta 3 | Bütçe, kayıt ve veri gizliliği |
| Sensör/risk modülünü açma | Hafta 4 | Gerçek eşleşmiş veri ve sonuç takibi şartı |
| Aday katalog, bütçe ve toleranslar | Hafta 6 | Ortak pilot ve matris fizibilitesi |
| İkinci veri seti | Hafta 7 | Çekirdek deney altyapısı tamamlanmış olmalı |
| Politika/prompt/protokol dondurma | Hafta 9 | Final erişimi öncesi |

Her değişiklik `decision_id`, gerekçe, etkilenen gereksinim, veri/protokol sürümü ve sonuç görülüp görülmediği ile kaydedilir. Sonuç sonrası değişiklikler doğrulayıcı değil keşifsel olarak işaretlenir. Önceki konuşmadaki puanlamalar uzman görüşü niteliğindedir; bu belgenin başarı kanıtı olarak kullanılmaz.

## 26. Kaynaklar ve literatür tarama planı

Aşağıdaki kaynaklar yöntem/veri seçimine başlangıç sağlar; kapsamlı güncel literatür taramasının yerine geçmez. Kaynak bağlantıları 10 Kasım 2026'da kontrol edilmiştir; MVTec AD ana sayfası bu oturumda doğrudan alınamadığından veri ediniminde güncel resmi koşullar yeniden kaydedilmelidir. Önceki konuşmadaki doğrulanmamış yayın adları ve üstünlük iddiaları bu belgeye kanıt olarak taşınmamıştır.

- **[S1]** Bergmann ve diğerleri, *The MVTec Anomaly Detection Dataset: A Comprehensive Real-World Dataset for Unsupervised Anomaly Detection*, IJCV. Endüstriyel anomali benchmark'ının kapsamı için [makale](https://link.springer.com/article/10.1007/s11263-020-01400-4) ve [resmi veri sayfası](https://www.mvtec.com/research-teaching/datasets/mvtec-ad). İndirilen sürümün lisans dosyası ayrıca arşivlenir.
- **[S2]** Zou ve diğerleri, *SPot-the-Difference Self-Supervised Pre-training for Anomaly Detection and Segmentation*, ECCV 2022. VisA yapısı ve veri lisansı için [resmi proje deposu](https://github.com/amazon-science/spot-diff). Veri lisansı ile kod lisansı ayrıdır.
- **[S3]** MVTec, [MVTec AD 2 resmi veri ve değerlendirme sayfası](https://www.mvtec.com/research-teaching/datasets/mvtec-ad-2). İleri aşama zorlu koşul adayı; erişim, kullanım ve değerlendirme koşulları veri ediniminde dondurulur.
- **[S4]** Roth ve diğerleri, *Towards Total Recall in Industrial Anomaly Detection*, CVPR 2022. PatchCore yaklaşımı için [makale](https://arxiv.org/abs/2106.08265). Yayın benchmark skoru bu projenin performans tahmini değildir.
- **[S5]** Batzner, Heckler ve König, *EfficientAD: Accurate Visual Anomaly Detection at Millisecond-Level Latencies*, WACV 2024. İkinci model ailesi için [makale](https://arxiv.org/abs/2303.14535). Gecikme iddiaları yayın deney koşullarına aittir.
- **[S6]** Dwork ve diğerlerinin adaptif veri analizi çalışmaları. Tekrarlı holdout kullanımında aşırı uyum problemi için [yayın kaydı](https://dwork.seas.harvard.edu/publications/preserving-statistical-validity-adaptive-data-analysis) ve [araştırmacı açıklaması](https://research.google/blog/the-reusable-holdout-preserving-validity-in-adaptive-data-analysis/). Bu proje formal reusable-holdout veya diferansiyel gizlilik garantisi uyguladığını iddia etmez; ayrı dondurulmuş final seti kullanır.

**Literatür matrisi alanları:** Çalışma/yıl, görev, veri rejimi, veri müdahalesi, model müdahalesi, bütçe modeli, deney seçici, ajan yapısı, test erişimi, referans yöntemler, yeniden üretim varlığı, bu projeyle fark ve geçerlilik sınırı. Özellikle maliyet duyarlı HPO, data-centric AutoML, aktif öğrenme, bandit tabanlı deney seçimi ve agentic ML çalışmalarına karşı karşılaştırma tamamlanmadan “ilk”, “benzersiz” veya “state of the art” ifadesi kullanılmaz.

---

**Projenin tamamlanma tanımı:** Sürümlü ve sızıntı denetimli endüstriyel görsel anomali pipeline'ı; kanıt ve belirsizlik içeren insan inceleme çıktısı; veri/model deneyleri arasında bütçe kontrollü dinamik seçim; ve bu seçimin değerini adil referanslarla sınayan yeniden üretilebilir bir tez paketi.
