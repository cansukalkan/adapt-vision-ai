# ADAPT-Vision AI — Proje Gereksinimleri ve Tez Mimarisi

**Türkçe tez başlığı:** Veri Farkındalıklı Çok Ajanlı Yapay Zekâ ile Endüstriyel Görsel Anomali Tespitinde Adaptif Deney Planlama ve Güvenilir Veri Yönetimi  
**İngilizce tez başlığı:** Data-Aware Multi-Agent Adaptive Experimentation and Reliable Data Management for Industrial Visual Anomaly Detection  
**Belge:** `needs.md` · **Sürüm:** 3.0 — Sprint Demoları / PostgreSQL / Docker / 3D Ofis · **Tarih:** 15 Kasım 2026  
**Durum:** Uygulama ve deney planı; doğrulanmış araştırma sonucu değildir.  
**Donanım ve oturum sınırı:** Kullanıcının bildirdiği Intel Core Ultra 7, 32 GB RAM (yaklaşık 31 GB kullanılabilir), “Intel 128” grafik bilgisi; tam CPU/GPU modeli ve GPU belleği doğrulanmadı. CPU ile çalışan yerel sürüm zorunlu; T4, CUDA ve bulut GPU zorunlu değil. Tek oturum en fazla **60 dakika**; kapatıp daha sonra devam edebilme zorunlu.

> **V3.0 teslim kararı:** Yaklaşık 12 haftalık plan **6 adet iki haftalık sprint** olarak yürütülür. Her sprint sonunda önceki özellikleri koruyan, kurulup çalıştırılabilen bir demo ürün zorunludur; yalnız rapor veya sunum sprint teslimi sayılmaz. Ana veri tabanı PostgreSQL, paketleme Docker Compose; Supabase aynı PostgreSQL tabanının isteğe bağlı yönetilen alternatifidir. Tam Supabase servis kümesini yerelde sürekli çalıştırmak zorunlu değildir. Bu belge gereksinimleri tanımlar; bu revizyonda çalışan yazılım, veritabanı veya container kurulmamıştır.

> **Yerel kapsam kararı:** Uzun EfficientAD eğitimi ve tam PatchCore deneyleri çekirdekten çıkarıldı. Hazır ve dondurulmuş küçük görsel ağ + disk üzerinde özellik önbelleği + sınırlı anomali modeli kullanılacak. 3D ajan ofisi zorunlu arayüzdür. 16–20 saat kesintisiz çalışma gerektiren işler bu kapsamda kabul edilmez. Toplam araştırma süresinin 60 dakika olması vaat edilmez; işler ayrı kısa oturumlara bölünür. Ayrıntılar Bölüm 27–28’dedir.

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
27. [Yerel çalışma ve 60 dakikalık oturum sözleşmesi](#27-yerel-çalışma-ve-60-dakikalık-oturum-sözleşmesi)
28. [3D ajan ofisi gereksinimleri](#28-3d-ajan-ofisi-gereksinimleri)
29. [Sprint sonunda demo ürün sözleşmesi](#29-sprint-sonunda-demo-ürün-sözleşmesi)
30. [PostgreSQL, Supabase ve Docker gereksinimleri](#30-postgresql-supabase-ve-docker-gereksinimleri)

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
| Görsel anomali tespiti ve lokalizasyon | MUST | Bir ana veri setinde önce 1 kategori; hafif DL özellikleri + yerel patch-NN ve klasik özellik referansı. 2–3 kategori pilot uygunsa |
| Çatlak/korozyon/deformasyon alan tanımı | MUST | Etiket ontolojisi ve veri kapsamı matrisi; mevcut olmayan sınıflar açıkça belirtilir |
| Üç kusur türünde doğrulanmış semantik sınıflandırma | COULD | Her tür için uygun gerçek etiket ve bağımsız değerlendirme bulunursa |
| Veri alımı, kalite kontrolü, sürümleme ve lineage | MUST | Manifest, hash, split kilidi, dönüşüm geçmişi ve karantina |
| Kontrollü veri/model deneyleri | MUST | Sınırlı, önceden tanımlı aday eylem kataloğu |
| D-BADE ve dinamik çok ajanlı koordinasyon | MUST | Bütçe kontrollü araç seçimi, koşullu uzman çağırma ve karar izi |
| Kural, rastgele ve klasik optimizasyon referansları | MUST | Ajan yaklaşımının katkısını sınamak için |
| Kanıta dayalı bakım inceleme raporu | MUST | Küçük, onaylı belge koleksiyonu veya yapılandırılmış uzman kuralları |
| 3D ajan ofisi | MUST | Gerçek ajan olaylarıyla güncellenen düşük ayrıntılı ofis, avatarlar, görev/kanıt paneli ve kayıt oynatma |
| Kısa oturum ve devam etme | MUST | 60 dakika sınırı, disk checkpoint, parça bazlı kuyruk ve güvenli durdurma |
| Her sprint sonunda demo ürün | MUST | 6 sprint, her birinde çalışır ürün, sürüm, demo senaryosu ve kabul kanıtı |
| PostgreSQL | MUST | Vaka, deney, ajan olayları, oturum, review ve iş durumlarının kalıcı ana kaydı |
| Docker Compose | MUST | Tekrarlanabilir hafif altyapı profili ve paketlenmiş demo profili |
| Yönetilen Supabase | COULD | Alternatif PostgreSQL bağlantısı; Auth/Storage/Realtime yalnız gerekirse |
| İkinci veri setiyle doğrulama | COULD | Protokol dondurulduktan sonra; yeni alan sonucu olarak raporlanır |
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

**Depolama:** Görüntüler/maskeler dosya sistemi veya isteğe bağlı nesne deposunda; metadata ana uygulamada PostgreSQL’de; isteğe bağlı analitik dışa aktarımlar Parquet’te tutulur. SQLite yalnız bağımsız küçük test fixture’larında kullanılabilir, demo/üretim eşdeğeri sayılmaz. Görüntü baytları ilişkisel tablolara doldurulmaz. Çekirdekte ayrı bir büyük veri platformu gerekmez.

**Lineage zinciri:** `source → raw_asset → transform_run → dataset_version + split_version → experiment → model_version → prediction → evidence/report → review`. Bir rapordan kaynak görüntünün ve kullanılan kodun hash'ine kadar geri yürünebilmelidir. Manifest hash'i tek başına yeterli değildir; referans verilen dosyaların da hash doğrulaması gerekir.

**İdempotency:** Aynı kaynak/hash ve alım anahtarı ikinci kez aynı aktif kaydı yaratmaz. Yeniden deneme ayrı olay olarak kaydedilir. Raw dosya üzerine yazılmaz. Yeni sürüm ve aktif sürüm işaretçisi ayrıdır; rollback eski işaretçiye atomik dönüş yapar, geçmişi silmez.

**Drift:** Basit görsel istatistikler ve sabit encoder embedding'leri birlikte incelenir. Referans pencere, minimum örnek sayısı ve test/eşik geliştirme verisinde belirlenir. Çoklu test ve kategori kompozisyonu değişimi dikkate alınır. Drift, otomatik yeniden eğitim veya fiziksel arıza kararı değildir.

## 7. CV, DL ve ML bileşenleri

### 7.1. Yerel model ailesi ve görev ayrımı

| Bileşen | Yerel çekirdek | Sınır |
|---|---|---|
| Klasik referans | Sabit ızgarada yerel renk/doku veya HOG özellikleri + en yakın komşu | Öğrenilmiş derin özellik olmadan karşılaştırma; aynı görüntü/split |
| Ana DL bileşeni | Ön eğitimli **MobileNetV3-Small** dondurulmuş özellik çıkarıcı [S7] | Fine-tuning/backprop yok; ilk ağırlık indirmesi ve lisans kaydı ayrı |
| Anomali modeli | Uzamsal özellik haritasındaki patch'ler için sınırlı normal referans bankası ve CPU nearest-neighbor [S8] | Mesafe skoru ve interpolasyonla ısı haritası; maske varsa lokalizasyon değerlendirmesi |
| İkinci hafif seçenek | Aynı özellikler üzerinde diagonal normal dağılım/mesafe referansı | İsteğe bağlı; yeni büyük DL eğitimi gerektirmez |
| Tam PatchCore | Genişletme; küçük alt kümede pilot geçerse | MobileNet patch-NN prototipi özgün PatchCore implementasyonu diye adlandırılmaz |
| EfficientAD / YOLO / U-Net eğitimi | Çekirdek dışı | Eğitim süreleri nedeniyle zorunlu değil; ayrıca kaynak sağlanırsa |
| Tabular ML | Basit maliyet/fayda kestirimi; koşullu risk modülü ayrı | Hafif modeller, küçük veri ve CPU |
| LLM/VLM | Gerekliyse sınırlandırılmış metinsel planner/rapor çağrısı | Yerel büyük LLM/VLM eğitimi veya sürekli çalışması zorunlu değil |

Bu yaklaşımda **derin öğrenme kullanılır fakat derin ağ yeniden eğitilmez**. Normal patch bankasının fit edilmesi, özellik çıkarımı, veri dönüşümü ve kalibrasyon maliyeti yine ölçülür. MobileNetV3-Small seçimi bir hız/kalite mühendislik kararıdır; bu donanımda ölçüm yapılmadan süre garantisi verilmez. Düşük çözünürlük ince çatlakları kaybettirebilir; sonuçlarda özellikle incelenir.

Yerel patch-NN: `train` görüntülerinden uzamsal haritalar çıkar → deterministik örneklemeyle bankayı sınırla → geliştirme patch'lerine en yakın normal patch mesafesini hesapla → orijinal koordinatlara ısı haritası geri taşı. Global ortalama havuzlanmış tek vektörden piksel lokalizasyonu üretildiği iddia edilmez. Özellik katmanı, stride, mesafe ve interpolasyon sürümlenir.

Başlangıç profili: 224×224 giriş, batch=1, ilk pilotta 20 normal görüntü, en fazla 5.000 referans patch. Sonrasında en fazla 100 normal train görüntüsüyle başlanır; gerekirse 200'e çıkılır. Bunlar doğruluk garantisi değil kaynak sınırlarıdır. Train alt örneklemi seed ve manifestle sabitlenir; geliştirme/final örnekleri sonuca bakarak çıkarılmaz.

Özellikler görüntü ve dönüşüm sürümü başına diske parçalı yazılır. Katalogdaki dönüşüm/çözünürlük/encoder değişirse yeni cache gerekir. Aynı özellikler üzerinden komşu sayısı veya banka örneklemi değiştirmek için ağı yeniden çalıştırmak gerekmez. Tüm dönüşüm seçeneklerinin özelliklerini önceden ücretsiz hesaplamak D-BADE'ye haksız bütçe avantajı yaratmaz; gerçek üretim maliyetleri ayrıca sayılır.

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
    UI --> API[Yerel FastAPI ve oturum servisi]
    API --> PG[(PostgreSQL iş vaka olay ve oturum)]
    SRC[Görüntü ve metadata] --> DE[Alım kalite sürümleme]
    SEN[Opsiyonel sensör ve bakım] -.-> DE
    DE --> DS[(Dosyalar manifest ve metadata)]
    DS --> CACHE[Parçalı özellik cache ve checkpoint]
    CACHE --> CV[CPU küçük encoder ve patch-NN]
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

Çekirdekte tek makinede **Python/FastAPI uygulama servisi + tek CPU worker + tarayıcıda Three.js 3D ofis** kullanılır. PostgreSQL metadata/iş kuyruğu/olay kaydı ve yerel dosya/NumPy artefaktları kullanılır. JSONL olay dışa aktarımıdır; ikinci bir ana durum kaynağı değildir. Docker Compose ile önce yalnız PostgreSQL açılabilir; API/worker yerel süreç olarak çalışabilir. Tam paket demo profilinde API/UI ve CPU worker da container olarak sunulur (Bölüm 30). MLflow/Parquet/Optuna isteğe bağlıdır. Bir anda yalnız bir hesaplama işi çalışır. 3D istemci olayları gösterir; model/ajan işlerini render döngüsünde çalıştırmaz. Dış LLM adapter’ı isteğe bağlıdır; yerel büyük dil modeli zorunlu değildir. API kullanılacaksa ayrıca sağlayıcı, anahtar ve harcama tavanı seçilir. Çevrimdışı kural/araç politikası çalışabilir; bunun LLM tabanlı çok ajan sonucu olmadığı açıkça belirtilir.

Bütün hesaplama işleri kalıcı `job_id`, parça bazlı checkpoint ve durum kaydı kullanır. Kullanıcı 60 dakika dolmadan duraklatıp bilgisayarı kapatabilir; tamamlanan parçalar sonraki açılışta yeniden hesaplanmaz. İşletim sisteminin uyuması/kapanması sırasında hesaplama devam etmez. Beklenmeyen kapanmada en fazla son atomik yazımı tamamlanmamış parça yeniden yapılır. Kesintisiz uzun iş başlatmak yerine kuyruk sonraki oturumda sürdürülür (Bölüm 27).

### 9.3. Deney yaşam döngüsü

```mermaid
stateDiagram-v2
    [*] --> Proposed
    Proposed --> Rejected: şema veya izin hatası
    Proposed --> Validated: eylem ve split doğrulandı
    Validated --> BudgetReserved: kaynak ayrıldı
    Validated --> Stopped: bütçe yetersiz
    BudgetReserved --> Running
    Running --> Paused: oturum sonu veya kullanıcı duraklatması
    Paused --> Running: yeni oturum ve hash doğrulama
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
| M — Model | Referans banka boyutu/örneklemi, komşu sayısı, izinli özellik katmanı; backbone değişimi yalnız genişletmede | Aynı fit/değerlendirme sözleşmesi |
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

Yerel pilotta politika/koşul/tekrar başına **en fazla 4 aday deney** ve oturum başına **60 dakika duvar saati** sınırı kullanılır. Yeni işe başlama kesimi 55. dakika, son 5 dakika kaydetme/durdurma payıdır. Tek parça hedefi 1–5 dakika; daha uzun ölçülen işler parçalanır veya yapılandırma küçültülür. Geliştirme bütçesi birden fazla oturuma yayılabilir; günlük açık kalma zorunluluğu yoktur. Token ve toplam kampanya limitleri donanım pilotu/sağlayıcı kararıyla ayrıca dondurulur. Sınırlar ölçülmüş hız vaadi değildir.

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
state = resume_checkpoint_or_initialize_from_train_and_dev_search()
while budget_available and not campaign_stopping_condition:
    if user_paused or session_remaining_seconds <= 300:
        persist_policy_budget_and_completed_shards()
        return session_paused  # Final test açılmaz; kampanya daha sonra sürer.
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
assert campaign_complete  # Oturum bitmesi tek başına kampanyanın bitmesi değildir.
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

### 12.2. Yerel asgari deney matrisi

- İlk pilot **1 kategori**, tek dondurulmuş küçük encoder ve yerel patch-NN ile yapılır. Klasik yerel özellik referansı aynı split üzerinde değerlendirilir. İki ağır DL modelinin eğitilmesi zorunlu değildir.
- Yerel tez çekirdeği: temiz + aydınlatma + blur, her bozulmada önce 1 şiddet; toplam 3 koşul. Çözünürlük kaybı/ikinci şiddet, 2–3 kategori ve ikinci veri seti yalnız kaynak pilotu uygunsa eklenir.
- E0–E4 eylem kapsamı korunur. İlk seçici karşılaştırmasında B0 sabit, B1 random, B6 kural ve B5 dinamik D-BADE zorunludur. Klasik TPE (B2), tek LLM ajan (B3), statik çok LLM ajan (B4) aynı 1 kategori üzerinde sınırlı ikincil deney olarak hedeflenir; LLM erişimi/bütçesi yoksa bu iddialar sınanmış gibi yazılmaz.
- Ana politikalar için en az **3 seçim/örnekleme seed'i**; her politika/koşul/seed için en fazla 4 aday. Fit sayısını artırmak yerine mevcut özellikler tekrar kullanılır. Deterministik model çıktısını üç kez kopyalamak bağımsız tekrar sayılmaz.
- E0 adaptasyon çalıştırmaz. E1–E4 için 4 politika × 3 koşul × 3 seed × 4 aday = **en fazla 144 hafif aday değerlendirmesi**; bu sayı 144 derin ağ eğitimi değildir. Ortak koşullar çift sayılmaz; ikinci seçici matrisi bu sayıya otomatik dahil değildir ve ayrı bütçelenir.
- Pilot sonuçları kaynak açısından uygun değilse 144 işi arka arkaya başlatmak yerine aday sayısı/koşullar protokol dondurulmadan azaltılır. Az örnekli çalışma pilot tez olarak sınırlandırılır; büyük benchmark genellemesi yapılmaz.
- Tam deney kampanyası birkaç kısa oturum sürebilir. Süre tahmini ilk ölçümlerden türetilir; tek oturum veya toplam 60 dakikada bitme sözü verilmez.

Her oturum tamamlanan run kimliklerini ve sıradaki işi kaydeder. Cache tekrarının bilimsel anlamı açık tutulur: ortak veri/encoder cache maliyeti tüm yöntemlere eşit dağıtılır; yöntem-özel dönüşüm maliyeti ilgili yönteme yazılır. Politikaların karar zamanında görmediği sonuçlar ön hesaplama tablosundan sızdırılmaz. Seed tekrarı ile veri belirsizliği ayrı raporlanır.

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
| FR-05 | MUST | Küçük dondurulmuş DL encoder + yerel patch-NN ve klasik özellik referansıyla çıkarım/fit çalıştırmalı | CPU pilotu, sürümlü run ve metrik |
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
| FR-22 | MUST | 60 dakikalık oturum limiti ve kullanıcı duraklatmasıyla kalıcı kaydetme/yeniden başlatma sağlamalı | Kapat/aç ve kesinti testi |
| FR-23 | MUST | 3D ofiste avatar/görev durumunu gerçek ajan olaylarından göstermeli | Olay–görsel durum eşleştirme testi |
| FR-24 | MUST | Canlı, kayıt oynatma ve sentetik demo modlarını ayırt etmeli | Görünür mod rozeti ve veri kaynağı |
| FR-25 | MUST | Avatar seçimiyle görev, araç, kanıt, maliyet ve hata panelini açmalı | Uçtan uca ofis senaryosu |
| FR-26 | MUST | 3D görünüm kapalıyken worker devam edebilmeli; tekrar bağlantıda durum yenilenmeli | İstemci kapanma/yeniden bağlanma testi |
| FR-27 | MUST | Her sprint sonunda kurulabilir, çalışır ve önceki akışları koruyan demo sürümü vermeli | S1–S6 demo senaryosu ve kabul kaydı |
| FR-28 | MUST | Kalıcı domain/iş/olay kayıtlarını PostgreSQL’de migration ile yönetmeli | Gerçek PostgreSQL entegrasyon testi |
| FR-29 | MUST | Compose hafif altyapı ve tam demo profilleri sunmalı | Kurulum, healthcheck, kapat/aç ve veri koruma testi |
| FR-30 | COULD | Aynı uygulamayı yönetilen Supabase PostgreSQL bağlantısıyla çalıştırabilmeli | Seçilirse ayrı bağlantı/migration testi |
| FR-31 | MUST | Metadata yedeği ve dosya artefaktlarıyla tutarlı geri yükleme sağlamalı | Geçici boş PostgreSQL’e restore ve hash testi |

## 15. Fonksiyonel olmayan gereksinimler

| ID | Gereksinim | Ölçülebilir hedef / sınır |
|---|---|---|
| NFR-01 | Yeniden üretilebilirlik | Tüm raporlanan run'larda kod, veri, split, config, seed, ortam ve ağırlık hash'i mevcut |
| NFR-02 | Tekrar çalıştırma | En az 3 temsilci run yeniden oluşturulur; deterministik olmayan farklar önceden belirlenen toleransla açıklanır |
| NFR-03 | Kaynak kontrolü | Hard limit ve timeout uygulanır; test düzeneğinde rezerv üstü yeni iş başlatılmaz |
| NFR-04 | Dayanıklılık | Çöken job tamamlandı sayılmaz; yeniden başlatma çift kayıt/çift terfi yaratmaz |
| NFR-05 | İzlenebilirlik | Her tahmin ve rapor aktif model/veri/prompt/kanıt sürümüne bağlanır |
| NFR-06 | Gecikme | CPU pilotunda tek görüntü için hedef p95 ≤10 s, garanti değil; aşılırsa giriş/banka boyutu azaltılır, kalite etkisi raporlanır. LLM işi ayrı timeout ile |
| NFR-07 | Ölçüm koşulu | Gecikmede giriş boyutu, batch, warm-up, donanım ve örnek sayısı yazılır; CPU fallback için ayrı ölçüm |
| NFR-08 | Modülerlik | Veri, model, politika, LLM ve depolama adapter'ları bağımsız değiştirilebilir |
| NFR-09 | Güvenli veri kullanımı | Gizli anahtarlar loga girmez; dış sağlayıcıya giden veri ve izin profili kayıtlı |
| NFR-10 | Kullanılabilirlik | Kullanıcı skor, kusur etiketi, öncelik ve risk olasılığını ayırt edebilir; eksik kanıt görünür |
| NFR-11 | Kurulum | Sabitlenmiş bağımlılıklar ve tek komutlu smoke demo; veri lisansı gerektiren indirme ayrı |
| NFR-12 | Taşınabilirlik | CPU-only referans ortam zorunlu; GPU hızlandırma isteğe bağlı, bit düzeyinde evrensel sonuç vaat edilmez |
| NFR-13 | Oturum süresi | 55. dakikada yeni iş yok; 60 dakika dolmadan checkpoint/pause veya son parçanın güvenli iptali |
| NFR-14 | Bellek | Uygulama+worker+tarayıcı toplam pilot hedefi ≤8 GB RAM; ölçülerek küçültülür, 32 GB’ın tamamı ayrılmaz |
| NFR-15 | 3D performansı | İlk hedef 720p, DPR=1, en fazla 30 FPS; eğitimde düşük güç/2D panel, görünmez sekmede render durur |
| NFR-16 | Devam bütünlüğü | Tamamlanan parça yeniden hesaplanmaz; en fazla aktif parça tekrar edilir; bozuk cache kabul edilmez |
| NFR-17 | Sprint demosu | Her sprintte 5–10 dakikalık kullanıcı akışı; ilk kurulum/ağırlık indirme ayrı; uzun deney demo sırasında zorunlu değil |
| NFR-18 | Kalıcılık | Container yeniden oluşturulduğunda named volume/bind mount verisi korunmalı; yedek geri yükleme ayrıca sınanmalı |
| NFR-19 | Altyapı yükü | Docker/WSL ve PostgreSQL dahil RAM/CPU ölçülür; mevcut ≤8 GB toplam hedefi garanti değildir, aşılırsa profil küçültülür |
| NFR-20 | Demo sürümü | Her sprint sürümünün kod/config/migration/model ve fixture kimlikleri kayıtlı; gizli anahtar içermez |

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

Yerel sürümde Python servis arayüzü + CLI + FastAPI ve tarayıcıda Three.js kullanılır. Backend `localhost` üzerinde dinler; dış yayın zorunlu değildir. Basit REST istekleri ve başlangıçta 1–2 saniyelik cursor tabanlı olay polling yeterlidir; WebSocket/SSE yalnız ihtiyaç halinde eklenir. Streamlit zorunlu değildir; 3D ofis ayrı tarayıcı arayüzüdür. Domain iş mantığı UI içine taşınmaz.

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
| `POST /sessions/{id}/pause` | session_id | checkpoint ve pause durumu | Aktif parça güvenle kapanır |
| `POST /sessions/{id}/resume` | checkpoint_id, yeni süre limiti | Yeni oturum kimliği | Hash/ortam uyumu şartı |
| `GET /office/state` | trace_id | Roller, işler, durum ve son sequence | Yetkili geliştirme/demo olayları |
| `GET /office/events?after_seq=N` | cursor ve limit | Sıralı kalıcı olaylar | Duplicate/gap kontrolü |

Araçlar JSON girdi/çıktısı, timeout ve yapılandırılmış hata kodu üretir. Örnek kodlar: `INVALID_SCHEMA`, `QUALITY_BLOCKED`, `SPLIT_VIOLATION`, `BUDGET_EXCEEDED`, `INSUFFICIENT_EVIDENCE`, `TOOL_TIMEOUT`, `ARTIFACT_MISMATCH`. Aynı idempotency anahtarı farklı payload ile gelirse çakışma hatası verilir.

Olay zarfı: `event_id`, `event_type`, `schema_version`, `occurred_at`, `trace_id`, `entity_id`, `payload_ref`. Çekirdekte append-only PostgreSQL olay tablosu ve JSONL dışa aktarımı kullanılır; message broker zorunlu değildir. İş durumu ile ilgili olay aynı veritabanı transaction’ında yazılır. Ham görüntü veya gizli belge pasajı genel loga kopyalanmaz.

## 18. Kullanıcı arayüzü

**Ana arayüz 3D ajan ofisidir (MUST).** Tek, düşük ayrıntılı bir oda; supervisor masası, veri masası, görsel analiz masası, deney masası ve ortak kanıt/sonuç ekranı içerir. Avatarlar gerçek rollerle eşlenir; aynı model sağlayıcısı birden fazla rolü yürütüyorsa arayüz ayrı eğitilmiş modeller varmış izlenimi vermez.

Kullanıcı bir vaka açar; görev Supervisor'a düşer, iş ilgili avatar/masaya aktarılır. Avatarın “çalışıyor” durumu backend olayıyla açılır. Araç sonucu gelince kanıt/sonuç paneli güncellenir. İş tamamlanınca kısa animasyon gösterilebilir; yapay animasyon süresi ölçülen hesaplama süresine eklenmez.

Ofis yanında şu paneller bulunur:

1. **Muayene:** Orijinal görüntü, ısı haritası, skor, kalite, çekimserlik ve sürüm.
2. **Ajan/görev:** Seçilen rolün yaptığı işlem, kullanılan araç, kısa karar gerekçesi, süre, kanıt ve hata. Gizli iç muhakeme istenmez/gösterilmez.
3. **Deney ve oturum:** Kalan dakika, kalan aday bütçesi, sıradaki iş, duraklat/devam et, checkpoint zamanı.
4. **Veri/sonuç:** Manifest, kalite sorunu, baseline farkı, maliyet ve insan incelemesi.
5. **Sunum:** Canlı çalışma, gerçek kayıt oynatma veya sentetik demo; görünür ve kalıcı mod rozeti.

3D avatarlar sonuçların yerine geçmez. Ayrı erişilebilir 2D görev listesi aynı bilgileri verir. 3D kapatılınca hesaplama durmaz; “tüm sistemi duraklat” ayrı düğmedir. Ayrıntılı sahne, olay sözleşmesi, durumlar ve kabul ölçütleri Bölüm 28’de tanımlıdır.

Skor, semantik kusur, inceleme önceliği ve risk olasılığı ayrı alanlardır. Final test çalışırken ofis yalnız yetkili iş durumu/süreyi gösterebilir; final görüntü, hata veya skorlar geliştirme ajanlarına aktarılmaz.

## 19. Teknoloji kararları ve repo yapısı

### 19.1. Yerel asgari teknoloji seti

| Alan | Zorunlu başlangıç | Çekirdek dışı / isteğe bağlı |
|---|---|---|
| Görsel özellikler | Python, CPU PyTorch/torchvision, MobileNetV3-Small [S7] | GPU, Anomalib, ağır yeniden eğitim |
| Hafif analiz | NumPy, scikit-learn nearest-neighbor [S8], Pillow/OpenCV'den gerekli olan | Büyük encoder, VLM, tam coreset araması |
| Veri/iş kaydı | PostgreSQL, SQLAlchemy/psycopg, Alembic migration, JSONL dışa aktarım, parçalı NumPy/hash manifest | Yönetilen Supabase bağlantısı; MLflow/Parquet isteğe bağlı |
| Deney seçimi | Küçük katalog; fixed/random/rule/D-BADE | Optuna pilot uygun olursa |
| Ajan yürütme | Python durum makinesi, şemalı araçlar | LangGraph ve ayrı ajan servisleri zorunlu değil |
| Dil modeli | Adapter sözleşmesi; LLM yok modu açık | İsteğe bağlı sınırlı API; yerel küçük LLM ancak CPU pilotu geçerse |
| Yerel API | FastAPI + tek worker [S10] | Redis/Celery zorunlu değil |
| Paketleme | Docker Compose: hafif PostgreSQL profili + paketlenmiş demo [S11] | Tam Supabase self-host kümesi çekirdek dışı |
| 3D ofis | TypeScript, Vite, Three.js, basit HTML/CSS panel [S9] | React/React Three Fiber isteğe bağlı; Unity/Unreal zorunlu değil |
| Varlıklar | Basit geometriler veya lisanslı düşük poligonlu GLB | Büyük ofis paketleri, gerçekçi avatar/animasyon üretimi |
| Test | pytest ve küçük fixtures; tarayıcı olay/reconnect kontrolü | Sürekli GPU/CI servisi |

32 GB RAM, bütün bileşenlerin aynı anda ağır sürümlerini çalıştırma gerekçesi değildir. Tek backend, tek worker ve tek tarayıcı sekmesi başlangıç sınırıdır. 3D oluşturma için yalnız gereksinim planlanmaktadır; bu revizyonda çalışan sahne veya uygulama teslim edildiği iddia edilmez.

**Agentic AI çalışma profilleri:** (1) İnternetsiz araç/kural politikası: gerçek koşullu araç seçimi vardır; LLM tabanlı sonuç diye etiketlenmez. (2) İsteğe bağlı API profili: aynı küçük dil modeli farklı rol prompt'larıyla seri çağrılabilir; rol başına ayrı model indirilmez. (3) Tam yerel LLM profili: yalnız kısa CPU pilotundan sonra eklenir; büyük 7B/13B/VLM zorunlu değil. API profili seçilmedikçe harici çağrı veya ücret yoktur. LLM karşılaştırması yapılmazsa “çok LLM ajan daha başarılı” sonucu çıkarılmaz.

Paket sürümleri kurulum pilotunda kilitlenir. Model ağırlığı önceden indirilir, hash'i doğrulanır. İlk indirme, kurulum ve shader ısınması deney maliyetinden ayrı ama toplam proje zamanında gösterilir. Three.js seçimi, ek bir oyun motoru/editör bağımlılığı kurmadan tarayıcı ofisi oluşturmak içindir; Intel grafik üzerinde performans ayrıca ölçülür.

### 19.2. Önerilen depo

```text
adapt-vision-ai/
├── needs.md
├── README.md
├── pyproject.toml
├── requirements.lock
├── .env.example
├── compose.yaml            # altyapı ve demo profilleri
├── docker/                 # API/worker Dockerfile ve healthcheck
├── migrations/             # PostgreSQL şema sürümleri
├── demo/                   # sprint senaryoları ve lisanslı küçük fixture
├── releases/               # sprint sürüm notları ve kabul kayıtları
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
├── frontend/
│   ├── package.json
│   ├── src/office/         # sahne, avatar, animasyon, raycast
│   ├── src/events/         # sıralı olay reducer ve reconnect
│   ├── src/panels/         # görev, kanıt, oturum ve 2D görünüm
│   └── public/assets/     # küçük GLB; lisans envanteri
├── checkpoints/            # oturum/run/shard ve bütçe durumu; Git dışında
├── cache/                  # hash anahtarlı özellik parçaları; Git dışında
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

**Sprint ritmi:** Varsayılan 2 hafta/sprint, toplam 6 sprint. Bir sprint birden fazla en fazla 60 dakikalık çalışma oturumundan oluşur; iki hafta kesintisiz çalışmak veya her oturumda tam deney kampanyası yürütmek gerekmez. Tarihler başlangıç günü seçildiğinde takvime bağlanır.

| Sprint / hafta | Sprint sonunda çalışan demo ürün | Kullanıcıya gösterilecek akış | Çıkış kapısı |
|---|---|---|---|
| S1 / 1–2 | **Ofis ve vaka kayıt ürün iskeleti** | Tarayıcıda temel 3D oda/4 avatar → lisanslı örnek görüntü/vaka ekle → PostgreSQL’e kaydet → sayfayı/uygulamayı açıp kaydı geri gör | Compose PostgreSQL + migration/seed, yerel API/UI, CPU 20 görüntü pilotu, split taslağı. ML sonucu yoksa açıkça “henüz analiz edilmedi” |
| S2 / 3–4 | **Yerel görsel muayene MVP** | Görüntü seç → CPU özellik çıkarımı → skor/ısı haritası → vaka geçmişi → duraklat/kapat/devam | Dondurulmuş küçük encoder + patch-NN, klasik referans, hash cache, kalıcı job/checkpoint; tam Compose demo profili |
| S3 / 5–6 | **Veri sağlığı ve deney masası** | Bulanık/bozuk/tekrarlı geliştirme örneği → kalite olayı → izinli veri/model adayını seç → sonuç/maliyet karşılaştır | Fixed/random/rule kuyrukları, 1–5 dk parça, 60 dk oturum kapısı, migration/backup-restore testi |
| S4 / 7–8 | **Gerçek ajanlarla çalışan 3D ofis** | Supervisor görevi dağıtır → veri/görsel/deney rolleri gerçek araçları çağırır → avatar durumları/kanıt paneli güncellenir → reconnect | Olay tablosu, sıralı cursor, gerçek handoff, 2D/düşük güç, canlı/replay ayrımı. LLM modu ayrıca etiketli |
| S5 / 9–10 | **D-BADE araştırma konsolu** | Veri/model adaylarını bütçeyle seç → kısa adayları çalıştır → incumbent/karar gerekçesi/maliyet grafiği → pause/resume | Protokol dondurma, E0–E4 ve zorunlu seçiciler. Demo küçük geliştirme örneğinde; final test geri bildirimi aramaya verilmez |
| S6 / 11–12 | **Tez ve sunuma hazır bütünleşik ürün** | Gerçek kısa canlı vaka → kayıtlı gerçek deney replay → sonuç/ablation raporu → insan incelemesi ve sürüm geri dönüş | Dondurulmuş final değerlendirme, güven aralıkları/sınırlılıklar, yeniden üretim, paket demo, performans ve kabul raporu |

Literatür/tez yazımı her sprintte güncellenir. S1’den itibaren kullanıcıya görünür ürün vardır; 3D sahnenin gerçek ajanlara bağlanması S4’te tamamlanır. Önceki sprintte çalışan özellikler sonraki demo sürümünde korunur. Her sprintin ayrıntılı demo ve teslim sözleşmesi Bölüm 29’dadır.

**Kaynak kapısı:** İlk 20 görüntüde encoder zamanı/görüntü, cache yazma, patch-NN zamanı, RAM ve tarayıcı maliyeti ölçülür. İşler 1–5 dakikalık parçalar halinde düzenlenir. Ölçüm hedefi aşarsa daha az train görüntüsü, daha küçük banka, daha seyrek uzamsal örnekleme veya daha küçük girdi denenir. Girdi küçültmenin ince kusur kalitesine etkisi raporlanır. Bir gecelik eğitim fallback değildir.

**Süre hesabı:** Toplam kampanya = ortak cache üretimi + yöntem-özel dönüşümler + aday değerlendirmeleri + ajan overhead + final değerlendirme. Tahmin yalnız pilot ölçümünden çıkarılır. Kampanya birkaç güne/oturuma bölünebilir; kullanıcıdan 16–20 saat kesintisiz açık tutma beklenmez. Yeni oturum kullanıcı başlatınca açılır; otomatik gece programı yoktur.

**Kapsam düşürme:** İlk etap 1 kategori ve hafif modeldir. Önce ikinci veri seti, ek DL aileleri, tam PatchCore/EfficientAD, sensör/risk ve ayrıntılı ofis dekoru ertelenir. Veri bütünlüğü, adil D-BADE karşılaştırması, kısa oturum/resume ve temel gerçek olay bağlı 3D ofis korunur. 3D arayüz tez araştırma katkısından ayrı mühendislik teslimidir.

## 23. Riskler ve azaltma planı

| Risk | Olasılık / etki | Önleme ve fallback |
|---|---|---|
| Üç kusur türü için veri yetersizliği | Yüksek / yüksek | Kapsam matrisi; anomali görevini koru, semantik iddiayı daralt |
| Kapsamın platform projesine dönüşmesi | Yüksek / yüksek | Modüler monolit ve haftalık çıkış kapıları |
| Final/geliştirme sızıntısı | Orta / çok yüksek | Grup split, erişim ayrımı, hash kilidi, negatif test |
| Validation'a adaptif aşırı uyum | Yüksek / yüksek | Sınırlı sorgu, dev_confirm, dondurulmuş final; sınırlılık raporu |
| Yerel CPU süresi/RAM ve oturum kesintisi | Yüksek / yüksek | Dondurulmuş küçük encoder, disk cache, patch sınırı, 1–5 dk parçalar, 60 dk oturum |
| 3D ofis ile çıkarımın aynı kaynakları tüketmesi | Orta / yüksek | Düşük ayrıntı, 30 FPS sınırı, çıkarımda düşük güç, 3D kapatma ve ayrı worker |
| Animasyonun gerçek ajan çalışması sanılması | Orta / yüksek | Canlı/replay/demo rozeti; durum yalnız backend olayından |
| Docker/WSL veya tam Supabase yükünün süreyi artırması | Orta / yüksek | Hafif DB profili, tek worker, tam Supabase self-host kümesi yok; toplam kaynak ölçümü |
| Migration/veri kaybı veya uzak DB kesintisi | Orta / yüksek | Sürümlü migration, ayrı yedek/restore, tek aktif DB, bağlantı hatasında yeni iş başlatmama |
| Sprint sonunda yalnız yarım modül kalması | Orta / yüksek | Her sprintte küçük uçtan uca ürün dilimi, son oturum demo/onarım payı, önceki sürümü koruma |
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

- [ ] **AC-01:** Önceden seçilmiş en az bir ana kategori için kaynak/lisans, etiket kapsamı, grup ve split manifesti mevcut (FR-01–04).
- [ ] **AC-02:** Kontrollü fixture'daki tüm kritik decode/şema/maske hataları engelleniyor; temiz fixture yanlışlıkla bloklanmıyor (FR-02).
- [ ] **AC-03:** Exact duplicate split çakışmalarının tümü engelleniyor; yakın tekrar denetimi ölçülüp sınırlılıkları yazılıyor (FR-03, FR-14).
- [ ] **AC-04:** Küçük DL özellikleri + patch-NN ve klasik özellik referansı aynı dondurulmuş CPU protokolünde skor ve lokalizasyon üretiyor; desteklenmeyen kusur tipi uydurulmuyor (FR-05–06).
- [ ] **AC-05:** En az üç farklı senaryoda farklı rol/araç yolları çalışıyor; karar ve durma gerekçeleri kaydediliyor (FR-08–11).
- [ ] **AC-06:** D-BADE hem veri hem model eylemi seçebiliyor; hiçbir zorunlu bütünlük kontrolünü atlamıyor (FR-10–12).
- [ ] **AC-07:** Bütçe, timeout ve hata maliyeti fixture'larında sınır dışı iş başlatılmıyor; kalan rezervler uzlaştırılıyor (FR-12).
- [ ] **AC-08:** Rapor örneklemindeki bütün iddialar kaynak/bulgu kimliğine veya açık hipotez/eksik kanıt etiketine bağlı; sahte kaynak yok (FR-15–17).
- [ ] **AC-09:** Seçilen önceki model/veri sürümüne rollback hash doğrulamasıyla tamamlanıyor (FR-18).
- [ ] **AC-10:** Raporlanan run'ların yüzde 100'ünde tam yeniden üretim metadata'sı; en az üç run temiz ortamda tolerans içinde tekrar edilmiş (FR-19, NFR-01–02).

### 24.2. Bilimsel kabul

- [ ] **AC-11:** E0–E4 ve aynı karma alanda fixed/random/rule/dinamik D-BADE referansları uygulanmış. TPE/tek LLM/statik çok LLM ikincil koşullarının yapılma durumu açık; yapılmayan karşılaştırmada üstünlük iddiası yok.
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

### 24.4. Yerel çalışma ve 3D ofis kabulü

- [ ] **AC-21:** CPU-only modda kurulum/çıkarım/araştırma akışı çalışıyor; T4/CUDA hesabı gerekmiyor.
- [ ] **AC-22:** Oturum 60 dakikayı geçmiyor; 55. dakikada yeni iş kabul edilmiyor ve checkpoint/durdurma tamamlanıyor. Bu ölçüt tam gerçek süreyle en az bir kez test ediliyor; kısa süreli test tek başına yeterli değil.
- [ ] **AC-23:** Kullanıcı duraklatıp uygulamayı kapattıktan sonra tamamlanan parçalar yeniden çalışmadan devam ediyor. Ani worker sonlandırmada yalnız son tamamlanmamış parça tekrarlanıyor.
- [ ] **AC-24:** Referans bilgisayarda RAM/CPU ve gecikme pilotu mevcut; sonuçlar 32 GB bellek var diye varsayılmamış. Hedef tutmazsa küçültme kararı kayıtlı.
- [ ] **AC-25:** 3D ofiste supervisor + en az 3 uzman avatarı, masa, görev aktarımı ve seçilebilir ayrıntı paneli var; tüm görev durumları gerçek olayla eşleşiyor.
- [ ] **AC-26:** Canlı/replay/sentetik demo modları görünür biçimde ayrılıyor. Gerçek ajan yokken sürekli “çalışıyor” animasyonu gösterilmiyor.
- [ ] **AC-27:** Tarayıcı kapanması backend worker'ını düşürmüyor; reconnect sonrası snapshot/cursor ile tutarlı durum kuruluyor; final test bilgisi sızmıyor.
- [ ] **AC-28:** 720p düşük kalite profilinde 30 FPS hedefi, worker açık/kapalı ayrı ölçülüyor. Hedef tutmazsa düşük güç/2D fallback çalışıyor; temel 3D sahne teslimden çıkarılmıyor.
- [ ] **AC-29:** Kayıtlı gerçek bir iş akışı bilgisayar yeniden açıldığında oynatılabiliyor; bu oynatma yeni çıkarım veya LLM çağrısı başlatmıyor.
- [ ] **AC-30:** S1–S6’nın her birinde çalışır demo, 5–10 dk senaryo, sürüm notu ve kabul sonucu var; sadece ekran görüntüsü teslim sayılmıyor.
- [ ] **AC-31:** Gerçek PostgreSQL üzerinde migration, job/event transaction, kayıt tekrarını önleme ve restart kalıcılığı test edilmiş.
- [ ] **AC-32:** Hafif Compose profili S1, tam paket demo profili S2 sonunda çalışıyor; S6’da temiz kurulum/durdur/devam akışı doğrulanmış.
- [ ] **AC-33:** Metadata backup ve dosya hash manifestiyle geçici boş veri tabanına restore sınanmış; named volume tek başına yedek sayılmamış.
- [ ] **AC-34:** Supabase seçilirse yalnız bir aktif ana veri tabanı kullanılıyor; backend secret’ları tarayıcıya gitmiyor, uzak kullanım/bütçe/erişim durumu belgelenmiş. Seçilmezse Supabase başarı iddiası yok.

### 24.5. Teslim paketi

1. Kaynak kod, kurulum yönergesi ve bağımlılık kilidi.
2. Bu `needs.md`, karar kayıtları ve dondurulmuş deney protokolü.
3. Veri kartı, etiket yönergesi, kaynak/lisans envanteri, split ve veri manifestleri.
4. Model kartları; uygun lisansla ağırlıklar veya yeniden oluşturma yönergesi.
5. Deney metadata'sı, bütçe defteri, ajan karar izleri, prompt sürümleri ve artefakt hash'leri.
6. Baseline/ablation tabloları, kalite–maliyet grafikleri, hata analizi ve güven aralıkları.
7. Kanıt/rapor değerlendirme rubriği, anonimleştirilmiş örnek raporlar ve insan inceleme kaydı.
8. Çalışan yerel demo ve 3D ofis; gerçek olay kaydı/replay, varlık lisansları ve düşük güç profili.
9. Oturum/checkpoint formatı, duraklat/devam yönergesi, donanım pilot raporu ve yeniden üretim komutları.
10. Tez metni; olumsuz sonuçlar, geçerlilik tehditleri ve gelecek çalışmalar.
11. Altı sprint demo paketi/sürüm notu, migration geçmişi, Compose profilleri, örnek ortam dosyası ve backup/restore yönergesi.

Kısıtlı veri veya sırlar teslim paketine eklenmez; erişim prosedürü ve yeniden oluşturma adımları verilir.

## 25. Açık kararlar ve değişiklik yönetimi

| Karar | Son tarih | Varsayılan / karar ölçütü |
|---|---|---|
| Tam Ultra 7/Intel grafik modeli ve yerel ölçüm | Hafta 1 | CPU-only varsayılan; “Intel 128” GPU/VRAM kimliği kabul edilmez |
| Sprint ritmi ve demo takvimi | S1 başı | 6 × 2 hafta; her sprint sonunda kullanıcı akışı zorunlu |
| Veri tabanı yerleşimi | S1 | Yerel PostgreSQL varsayılan; yönetilen Supabase opsiyonu ayrıca kararlaştırılır |
| Docker çalışma profili | S1 | Önce yalnız DB container; tam demo profili S2, ölçülmüş kaynak sınırı |
| İlk kategori ve kusur kapsamı | Hafta 2 | Sonuç görülmeden etiket/örnek yeterliliği; 2–3 kategori kaynak uygunsa |
| Anormal geliştirme etiketi rejimi | Hafta 2 | Erişim şeffaf; normal-only ve etiketli geliştirme ayrımı |
| Korozyon/deformasyon alan verisi | Hafta 2 | Yoksa semantik hedef daraltılır |
| LLM modu ve veri paylaşım profili | Hafta 3 | LLM yok / isteğe bağlı API / kısa pilotu geçen yerel küçük model |
| Ofis görünümü ve varlık lisansı | Hafta 2 | Düşük poligon, 4 ana avatar, tek oda; gerçek olay bağlı durum |
| Sensör/risk modülünü açma | Hafta 4 | Gerçek eşleşmiş veri ve sonuç takibi şartı |
| Aday katalog, bütçe ve toleranslar | Hafta 6 | Ortak pilot ve matris fizibilitesi |
| İkinci veri seti | Hafta 7 | Çekirdek deney altyapısı tamamlanmış olmalı |
| Politika/prompt/protokol dondurma | Hafta 9 | Final erişimi öncesi |

Her değişiklik `decision_id`, gerekçe, etkilenen gereksinim, veri/protokol sürümü ve sonuç görülüp görülmediği ile kaydedilir. Sonuç sonrası değişiklikler doğrulayıcı değil keşifsel olarak işaretlenir. Önceki konuşmadaki puanlamalar uzman görüşü niteliğindedir; bu belgenin başarı kanıtı olarak kullanılmaz.

## 26. Kaynaklar ve literatür tarama planı

Aşağıdaki kaynaklar yöntem/veri seçimine başlangıç sağlar; kapsamlı güncel literatür taramasının yerine geçmez. S1–S6 başlangıç kaynakları 10 Kasım 2026’da; yerel/3D revizyon kaynakları S7–S13 15 Kasım 2026’da kontrol edilmiştir; MVTec AD ana sayfası bu oturumda doğrudan alınamadığından veri ediniminde güncel resmi koşullar yeniden kaydedilmelidir. Önceki konuşmadaki doğrulanmamış yayın adları ve üstünlük iddiaları bu belgeye kanıt olarak taşınmamıştır.

- **[S1]** Bergmann ve diğerleri, *The MVTec Anomaly Detection Dataset: A Comprehensive Real-World Dataset for Unsupervised Anomaly Detection*, IJCV. Endüstriyel anomali benchmark'ının kapsamı için [makale](https://link.springer.com/article/10.1007/s11263-020-01400-4) ve [resmi veri sayfası](https://www.mvtec.com/research-teaching/datasets/mvtec-ad). İndirilen sürümün lisans dosyası ayrıca arşivlenir.
- **[S2]** Zou ve diğerleri, *SPot-the-Difference Self-Supervised Pre-training for Anomaly Detection and Segmentation*, ECCV 2022. VisA yapısı ve veri lisansı için [resmi proje deposu](https://github.com/amazon-science/spot-diff). Veri lisansı ile kod lisansı ayrıdır.
- **[S3]** MVTec, [MVTec AD 2 resmi veri ve değerlendirme sayfası](https://www.mvtec.com/research-teaching/datasets/mvtec-ad-2). İleri aşama zorlu koşul adayı; erişim, kullanım ve değerlendirme koşulları veri ediniminde dondurulur.
- **[S4]** Roth ve diğerleri, *Towards Total Recall in Industrial Anomaly Detection*, CVPR 2022. PatchCore yaklaşımı için [makale](https://arxiv.org/abs/2106.08265). Yayın benchmark skoru bu projenin performans tahmini değildir.
- **[S5]** Batzner, Heckler ve König, *EfficientAD: Accurate Visual Anomaly Detection at Millisecond-Level Latencies*, WACV 2024. Çekirdek dışına alınmış eğitimli alternatif için [makale](https://arxiv.org/abs/2303.14535). Gecikme iddiaları yayın deney koşullarına aittir.
- **[S6]** Dwork ve diğerlerinin adaptif veri analizi çalışmaları. Tekrarlı holdout kullanımında aşırı uyum problemi için [yayın kaydı](https://dwork.seas.harvard.edu/publications/preserving-statistical-validity-adaptive-data-analysis) ve [araştırmacı açıklaması](https://research.google/blog/the-reusable-holdout-preserving-validity-in-adaptive-data-analysis/). Bu proje formal reusable-holdout veya diferansiyel gizlilik garantisi uyguladığını iddia etmez; ayrı dondurulmuş final seti kullanır.

- **[S7]** Torchvision, [MobileNetV3-Small resmi model belgeleri](https://docs.pytorch.org/vision/stable/models/generated/torchvision.models.mobilenet_v3_small.html). Ön eğitimli ağırlık seçimi ve model kurucusu; CPU süreleri bu projede ayrıca ölçülür.
- **[S8]** scikit-learn, [NearestNeighbors resmi belgeleri](https://scikit-learn.org/stable/modules/generated/sklearn.neighbors.NearestNeighbors.html). Yerel sınırlı patch bankası için komşu arama aracı; algoritma/memory seçimi pilotta ölçülür.
- **[S9]** Three.js, [resmi API belgeleri](https://threejs.org/docs/). Sahne, geometri, kamera ve animasyon araçları; ofis durum eşleme ve performans sınırları bu projenin tasarımıdır.
- **[S10]** FastAPI, [uygulama yaşam döngüsü belgeleri](https://fastapi.tiangolo.com/advanced/events/). Ortak model/kaynak yükleme için; kalıcı iş kuyruğu ve yeniden başlatma ayrıca uygulama tarafından sağlanır.

- **[S11]** Docker, [Compose resmi belgeleri](https://docs.docker.com/compose/). Birden fazla servisin yapılandırma ve yaşam döngüsü; bu projenin hafif/tam demo profilleri ayrı tasarım kararıdır.
- **[S12]** Supabase, [yerel geliştirme](https://supabase.com/docs/guides/local-development) ve [Docker ile self-hosting](https://supabase.com/docs/guides/self-hosting/docker). Yönetilen bağlantı ile tam yerel servis kümesi ayrı seçeneklerdir; Supabase bu projede otomatik kurulmaz.
- **[S13]** PostgreSQL, [SQL dump ve restore belgeleri](https://www.postgresql.org/docs/current/backup-dump.html). Metadata yedeği; model/görüntü dosyalarının ayrıca korunması gerekir.

**Literatür matrisi alanları:** Çalışma/yıl, görev, veri rejimi, veri müdahalesi, model müdahalesi, bütçe modeli, deney seçici, ajan yapısı, test erişimi, referans yöntemler, yeniden üretim varlığı, bu projeyle fark ve geçerlilik sınırı. Özellikle maliyet duyarlı HPO, data-centric AutoML, aktif öğrenme, bandit tabanlı deney seçimi ve agentic ML çalışmalarına karşı karşılaştırma tamamlanmadan “ilk”, “benzersiz” veya “state of the art” ifadesi kullanılmaz.


## 27. Yerel çalışma ve 60 dakikalık oturum sözleşmesi

### 27.1. Donanıma göre çalışma profili

| Bilinen bilgi | Tasarım kararı | Bilinmeyen / sınırlılık |
|---|---|---|
| Intel Core Ultra 7 | CPU çıkarımı ve tek worker | Tam model, güç/ısı sınırları ve ölçülmüş hız bilinmiyor |
| 32 GB RAM, yaklaşık 31 GB kullanılabilir | Başlangıç toplam uygulama hedefi ≤8 GB | İşletim sistemi ve diğer uygulamalar için alan bırakılır |
| “Intel 128” grafik bilgisi | GPU/CUDA zorunlu değil; tarayıcı düşük kalite profili | Bu bilgi 128 GB VRAM veya belirli GPU modeli olarak yorumlanmaz |
| Tek oturum en fazla 60 dk | 55 dk iş başlatma sınırı + 5 dk kaydetme payı | Toplam tez kampanyasının bir saatte bitmesi beklenmez |

Intel NPU/OpenVINO/ONNX hızlandırması ilk sürüm için zorunlu değildir. Ancak CPU akışı tamamlandıktan sonra ayrı pilot ve sayısal eşdeğerlik kontrolüyle eklenebilir. Donanım özelliği varsayımıyla yeni bağımlılık kurulmaz.

### 27.2. İlk ölçüm ve küçültme kuralları

1. Kurulum/indirme ayrı adım; model bir kez yüklenir. 5 görüntü warm-up, ardından 20 farklı görüntüde ölçüm yapılır.
2. 224×224, batch=1, sınırlı patch bankası ile encoder, veri okuma/yazma ve komşu arama ayrı zamanlanır. CPU thread sayısı başlangıçta 2–4 ile sınırlandırılıp arayüz yanıtı gözlenir.
3. İlk cache işi küçük shard'lara ayrılır; her shard en fazla birkaç görüntü içerir. En yavaş parça 5 dakikayı aşıyorsa parça büyüklüğü azaltılır.
4. Fazla RAM: patch sayısını azalt, cache'i memory-map/parçalı oku, batch'i büyütme. Aynı anda iki encoder veya yerel LLM yükleme.
5. Fazla süre: train alt örneklemini küçült, banka patch sayısını azalt, uzamsal örneklemeyi seyrekleştir. Daha düşük çözünürlüğün küçük kusur başarısına etkisini yaz.
6. Pilot süresi yetersizse ağır işi geceye bırakma; planı küçült. Sonucu görüp zor test görüntülerini çıkarma.

Kaynak zamanlaması model doğruluğundan ayrı raporlanır. Küçük ön eğitimli ağ kullanmak gerekli kanıtı sağlamadan yüksek kusur yakalama oranı vaat etmez.

### 27.3. Kalıcı iş ve checkpoint

Checkpoint: `session_id`, `run_id`, `protocol_hash`, `dataset/split/code/config/weights_hash`, `completed_shard_ids`, `next_job`, `policy_state`, `incumbent_id`, RNG durumu, harcanan/ayrılan bütçe, `last_event_seq`, timestamp ve checksum.

- Tamamlanan shard geçici dosyaya yazılır, hash doğrulanır ve atomik rename ile yayınlanır. Checkpoint yalnız tamamlanmış artefakta referans verir.
- Worker bir işi tamamladıktan sonra aynı transaction/uzlaştırma adımıyla durum ve maliyeti kalıcılaştırır. Yarım yazım tamamlandı sayılmaz.
- Kullanıcı `pause` dediğinde yeni iş alınmaz; aktif parça checkpoint sınırına kadar bitirilir. Kalan süre yetmiyorsa alt süreç timeout ile sonlandırılır; tamamlanan shard'lar korunur.
- Her görüntü ve NN query kümesi sınırlı alt süreçte yürütülebilir; tek uzun C/BLAS çağrısının Python tarafından kolay kesilebildiği varsayılmaz.
- Beklenmeyen kapanmada `running` iş `interrupted` olarak uzlaştırılır. Tamamlanmış shard yeniden hesaplanmaz; yarım shard yeniden yapılır. Kesinti maliyeti unutulmaz.
- Resume öncesi hash ve ortam kontrolü yapılır. Veri/config değişmişse eski cache sessizce kullanılmaz; yeni run veya açık migrasyon gerekir.
- Uygulama kapalıyken/PC uykudayken iş çalışmaz. Açılışta yalnız “devam etmek ister misin” iş durumu sunulur; otomatik uzun iş başlamaz.

### 27.4. Örnek bir saatlik oturum

| Zaman | İş |
|---|---|
| 0–5 dk | Resume/doğrulama ve model yükleme |
| 5–45 dk | Kısa shard veya birkaç hafif aday; her adım sonunda kayıt |
| 45–55 dk | Kalan süre uygunsa küçük iş, aksi halde sonuç inceleme |
| En geç 55 dk | Yeni iş başlatmayı kes |
| 55–60 dk | Son parça bitirme/iptal, maliyet uzlaştırma ve checkpoint |

Bu dağılım bir oturum örneğidir; her aşamanın mutlaka bu kadar süreceği iddia edilmez. Kullanıcı daha erken duraklatabilir. Sonraki oturum aynı sıradan devam eder.

### 27.5. Bilimsel kapsamın korunması

Ana araştırma sorusu artık büyük model eğitiminin otomasyonu değil, **yerel kaynak altında veri dönüşümü ve hafif anomali modeli ayarları arasında adaptif seçim**dir. Raporlanan uygulama alanı ve yenilik iddiası buna göre daraltılır. Deep-learning kısmı ön eğitimli temsil çıkarımıdır; özgün encoder eğitildiği söylenmez. Semantik çatlak/korozyon/deformasyon için gerçek etiket gerekliliği sürer.

Cache kullanan bir deney hem gerçek elapsed CPU maliyetini hem ortak özellik üretiminin adil payını raporlar. “Cache var diye sıfır maliyet” ile “baştan bütün ağları yeniden çalıştırma” karşılaştırması ajan üstünlüğü sayılmaz. Görsel 3D animasyon süresi araştırma politikasının hesaplama süresine karıştırılmaz; UI overhead ayrı ölçülür.

## 28. 3D ajan ofisi gereksinimleri

### 28.1. Amaç, sahne ve kapsam

Amaç; ajanların bir ofiste birlikte çalışıyormuş gibi görünmesini sağlarken **gerçek görev akışını anlaşılır kılmak**tır. Bu bir fabrika dijital ikizi, oyun veya fiziksel ekipman simülasyonu değildir. Araştırma katkısı D-BADE değerlendirmesi; 3D ofis etkileşimli mühendislik/sunum katmanıdır.

Zorunlu sahne: tek düşük poligonlu oda, 4 ana avatar, 4 masa/ekran, ortak görev/kanıt panosu; sabit açılı veya sınırlı döndürülebilir kamera. Masa, zemin ve sandalye basit geometrilerle yapılabilir. Gerçekçi insan, yüz animasyonu, sesli konuşma, serbest dolaşım, fizik motoru ve çok katlı ofis çekirdek kapsam dışıdır.

| Avatar / masa | Backend rolü | Görünecek iş |
|---|---|---|
| Koordinatör | Supervisor | Vaka kabulü, görev atama ve durdurma |
| Veri uzmanı | Data Reliability | Dosya/kalite/split incelemesi ve veri adayı |
| Görsel analiz uzmanı | Vision + Failure Analysis | Skor/ısı haritası ve hata profili |
| Deney uzmanı | Experiment Planner + D-BADE + Runner görünümü | Aday seçimi, kısa iş, bütçe ve sonuç |
| Ortak inceleme panosu | Evidence/Validation/Maintenance rolleri | Kanıt, çelişki ve insan onayı; ek avatar COULD |

Birleştirilmiş roller panelde tek tek gösterilir. Runner bir LLM ajanı değil araç servisidir; avatarın farklı araçlara eriştiği açıklanır. Ajanlar seri çalışsa da ofis bunu doğru yansıtır; yapay eşzamanlı çalışma üretilmez.

### 28.2. Durum ve animasyon eşlemesi

| Gerçek durum | Görsel karşılık | Gösterilen bilgi |
|---|---|---|
| `idle` | Masada bekleme; ağır sürekli animasyon yok | Boşta |
| `queued` | Görev kartı/rozet | Sırada ve önündeki iş |
| `assigned` | Kart/ince çizgiyle görev aktarımı | Atayan rol ve görev |
| `running` | Kısa yazma/ekrana bakma döngüsü | Araç adı, aşama, geçen süre |
| `waiting_tool` | Bekleme simgesi | CPU işi / API sonucu bekleniyor |
| `waiting_human` | Onay rozeti | Kullanıcıdan beklenen karar |
| `paused` | Durağan avatar ve duraklatıldı etiketi | Checkpoint zamanı |
| `completed` | Kısa tamamlandı hareketi | Sonuç/kanıt bağlantısı |
| `failed` | Hata rozeti; başarı hareketi yok | Hata kodu ve tekrar seçeneği |
| `cancelled` | İptal rozeti | İptal nedeni; tamamlandı sayılmaz |
| `offline/disconnected` | Soluk görünüm | Son bilinen durum; canlı değil |

“Düşünüyor” gibi serbest animasyon yalnız gerçek `running` aralığında kullanılabilir. İlerleme sayısı bilinmiyorsa yüzde uydurulmaz; aşama adı veya tamamlanan shard sayısı gösterilir. Avatarlar arası belge aktarımı backend `handoff` olayıyla tetiklenir; gerçek animasyon bitişi işin tamamlandığını belirlemez.

### 28.3. Olay akışı ve state modeli

```mermaid
flowchart LR
    A[Supervisor ve gerçek araçlar] --> B[Kalıcı PostgreSQL olay kaydı]
    B --> C[Yerel API snapshot ve cursor]
    C --> D[Tarayıcı olay reducer]
    D --> E[Avatar ve ofis durumu]
    D --> F[Görev kanıt bütçe paneli]
    B --> R[Gerçek kayıt replay]
    R --> D
    U[Kullanıcı duraklat devam] --> G[API izin ve oturum kapısı]
    G --> A
```

Olay sözleşmesi: `event_id`, `seq`, `schema_version`, `trace_id`, `session_id`, `run_id`, `task_id`, `role_id`, `event_type`, `status`, `occurred_at`, `summary`, `progress`, `artifact_refs`, `cost_delta`, `error_code`, `mode`. `progress` bilinmiyorsa null olabilir. İç muhakeme zinciri değil kısa görev açıklaması taşınır.

```json
{
  "schema_version": "1.0",
  "event_id": "evt_0042",
  "seq": 42,
  "trace_id": "case_demo_01",
  "session_id": "session_03",
  "run_id": "run_017",
  "task_id": "task_vision_05",
  "role_id": "vision_analyst",
  "event_type": "tool_started",
  "status": "running",
  "occurred_at": "2026-11-15T09:00:00Z",
  "summary": "Yerel özellik çıkarımı: parça 2/5",
  "progress": {"completed_shards": 1, "total_shards": 5},
  "artifact_refs": [],
  "cost_delta": null,
  "error_code": null,
  "mode": "live"
}
```

Bu kayıt örnektir, gerçekleştirilmiş iş değildir. UI durumun tek kaynağı olmaz: backend snapshot yetkilidir; `seq` sırası ve `event_id` ile tekrar olaylar elenir. Bağlantı koparsa son cursor'dan devam edilir; eksik aralık varsa snapshot alınır. Eski bir run'ın gecikmiş `completed` olayı yeni görevin durumunu ezemez. Tarayıcı yenileme yeni deney/LLM çağrısı başlatmaz.

### 28.4. Canlı, kayıt ve demo ayrımı

- **CANLI:** Gerçek backend olayı; son bağlantı zamanı gösterilir.
- **GERÇEK KAYIT:** Daha önce tamamlanan gerçek oturum oynatılır. Oynatma hızı ve özgün olay zamanı ayrı; sonuçlar yeniden üretilmiş sayılmaz. Yeni hesaplama ve API maliyeti doğurmaz.
- **SENTETİK DEMO:** UI geliştirmek için fixture olayları. Kalıcı rozet; tez performans tablosuna veya gerçek saha sonucu örneğine girmez.

Sunumda kısa canlı vaka + gerçek kayıt oynatma kullanılabilir; her iki mod açıkça etiketlenir. Bilgisayarı uzun süre açık tutma gerektirmez. Gerçek kayıt yoksa sentetik animasyon gerçek ajan çalışması gibi sunulmaz.

### 28.5. Etkileşim ve erişilebilirlik

- Avatar/masa seçimiyle role/task paneli; araç sonucu, kaynak, durum, elapsed süre ve kısa karar gerekçesi görünür.
- Kanıt panosu görüntü/ısı haritasını HTML panelde açabilir; bütün resimleri 3D texture olarak yüklemek zorunlu değildir.
- Görev aktarım çizgileri ve durum rozetleri; renk yanında metin/simge de kullanılır.
- Duraklat/devam butonu backend onayı gelmeden “durdu” demez. Yalnız animasyonu durdurma ile işi duraklatma ayrıdır.
- 2D görev listesi, klavye ile seçim, azaltılmış hareket ve kamera sıfırlama bulunur.
- Final evaluator profilinde hassas içerik ve sonuç görünürlüğü kısıtlıdır; ofis ek bir veri sızıntısı kanalı yaratmaz.

### 28.6. Intel grafik için düşük yük profili

Başlangıç hedefleri ölçüme tabidir: 1280×720 veya pencere boyutu, device pixel ratio=1, 30 FPS tavanı, tek basit ışık/ambient ışık, gerçek zamanlı gölge/postprocess yok. Dört avatar; temel idle/work/complete/hata animasyonu yeterlidir. Ağır iskeletli karakter yerine basit geometrik veya küçük düşük poligonlu karakter kabul edilir.

Toplam ilk sahne asset hedefi sıkıştırılmış ≤10 MB; düşük poligon bütçesi ve küçük texture'lar. Aynı model/material yeniden kullanılır; kullanılmayan geometry/texture dispose edilir. Görünmeyen sekmede render durur. Hareketsiz sahnede olay/kamera değişiminde çizim, animasyon sırasında FPS sınırı uygulanır.

Worker aktifken kullanıcı seçimiyle 10–15 FPS/durağan düşük güç veya 2D panel kullanılabilir. Arayüzü kapatmak worker'ı durdurmaz. Ofis ve çıkarım aynı anda çalıştırılarak CPU/RAM/frame-time ölçülür; kaynak sıkışmasında model hesaplamasına öncelik verilir. 3D performans için harici ekran kartı satın alma zorunluluğu getirilmez.

### 28.7. Varlıklar, testler ve teslim

Her GLB, texture ve animasyon için kaynak/üretici, lisans, attribution ve dosya hash'i kaydedilir. Çekirdek için basit kendi geometrileri yeterlidir; ücretli asset veya AI görsel üretimi şart değildir. GLB'deki animasyon adları ve role eşleme konfigürasyondadır.

Testler: Gerçek `assigned → running → completed` akışı; hata/timeout; kullanıcı onayı bekleme; pause/resume; duplicate/out-of-order olay; tarayıcı kapanması ve reconnect; canlı/replay ayrımı; 3D kapalı worker; düşük kalite FPS/RAM ölçümü; final erişim filtresi. UI fixture'ı ile gerçek backend uçtan uca testi ayrı raporlanır.

Teslim: Tek odalı çalışır sahne, 4 ana avatar, role/task eşleme dosyası, olay şeması ve reducer, görev/kanıt/oturum panelleri, gerçek kayıt replay, 2D fallback, varlık lisans listesi ve referans bilgisayar performans raporu. Fotogerçekçilik veya kapsamlı oyun mekaniği kabul şartı değildir.


## 29. Sprint sonunda demo ürün sözleşmesi

### 29.1. Sprintin tamamlanma tanımı

Her iki haftalık sprint, kullanıcı açısından yeni bir **çalışır ürün dilimi** teslim eder. “Backend hazır ama ekran yok”, “sahne güzel ama veriye bağlı değil” veya yalnız notebook çıktısı tamamlanmış sprint sayılmaz. Sprintteki yeni kabiliyet sınırlı olabilir; sınır arayüzde ve demo notunda açıkça gösterilir.

**Her sprintin zorunlu paketi:**

1. Açılabilir uygulama ve son sürüme ait kod etiketi, örneğin `sprint-01-demo`. Kod deposu/paket teslimi kapsamındadır; otomatik dış yayın zorunlu değildir.
2. Kurulum, başlatma, duraklatma ve devam adımları; gerekli ortam değişkenleri için gizli değer içermeyen `.env.example`.
3. Küçük, lisanslı demo fixture'ı; seed işlemi tekrarlı çalıştırıldığında aynı kayıtları çoğaltmamalı.
4. **5–10 dakikalık demo senaryosu:** Ön koşul → kullanıcı eylemi → görülen sonuç → kalıcılık/hata kontrolü. İlk kurulum, image build ve ağırlık indirme önceden yapılabilir; süreleri ayrıca belgelenir.
5. Sprint kabul listesi, smoke test sonucu, bilinen eksikler ve bir sonraki sprintte taşınan işler.
6. İlgili kod/config/migration/model/fixture kimlikleri; çalıştırma ortamı ve ölçülmüş kaynak kullanımı.
7. İsteğe bağlı kısa video/ekran görüntüsü; **çalışır uygulamanın yerine geçmez**.

Her demo önceki demo akışlarını korur. Sprint kabulü başarısızsa son çalışan sürüm erişilebilir kalır, eksik açıkça işaretlenir; yarım sürüme tamamlandı etiketi verilmez. Kullanıcı gösterimi için zaman ayarlamak ayrı iştir; bu belge otomatik toplantı veya hatırlatıcı oluşturmaz.

### 29.2. Sprint bazında somut gösterim ve kabul

| Sprint | Demo senaryosu | Minimum kabul kanıtı |
|---|---|---|
| S1 | Ofisi aç → örnek vaka oluştur → listeden seç → API/DB yeniden başlat → vaka duruyor | Gerçek PostgreSQL kaydı ve temel 3D sahne; boşta avatar, analiz sonucu henüz yok |
| S2 | Lisanslı görüntüyü seç → gerçek CPU analizi → skor/ısı haritasını aç → tamamlanan shard sonrası duraklat/yeniden başlat | Gerçek model çıktısı, kaynak/hash, cache isabeti ve veri kalıcılığı; paket demo başlatılabilir |
| S3 | Kontrollü düşük kalite/bozuk dosya → kalite bayrağı/karantina → izinli aday → maliyetli sonuç karşılaştırması | Geliştirme split'i ve hata senaryosu; queue/checkpoint; boş DB’ye backup restore |
| S4 | Vakayı Supervisor'a ver → araç çalışırken doğru avatar etkinleşsin → kanıt/hata paneli → tarayıcı yenile | Gerçek event kimlikleri, reconnect/cursor, bekleyen insan kararı; replay ayrı rozetli |
| S5 | Aynı küçük geliştirme koşulunda sabit ve D-BADE seçimini göster → bütçeyi tüketmeden durdur → devam et | Eylem seçimi ve maliyeti; aday kabul/red; final test erişimi yok; sonuç uydurulmaz |
| S6 | Yeni kısa canlı vaka → gerçek kayıt replay → ablation/sonuç raporu → insan review → sürüm geri dönüş | Final protokol kilidi, tutarlı rapor, yeniden üretim ve restore; kaynak/iddia sınırları |

İlk sprintlerdeki seeded veri veya sentetik olay, gerçek muayene/ajan çalışması diye sunulmaz. S2’den itibaren model sonucu gerçek çıkarımdan; S4’ten itibaren canlı avatar görevi gerçek backend olayından gelmelidir. Gösterimde büyük deney kampanyası yeniden başlatılmaz; yalnız kısa gerçek örnek ve etiketli önceki kayıt kullanılır.

### 29.3. Sprint içi ritim ve kapsam koruması

Sprint başında kullanıcıya görünür hedef, demo akışı ve kabul ölçütü seçilir. Ara oturumlarda iş 1–5 dakikalık hesaplama parçalarıyla ilerler. Sprintin son çalışma oturumu yeni büyük özellik yerine entegrasyon, smoke test, demo ve sürüm notuna ayrılır. Her oturum ≤60 dakika; sprintin tamamı 60 dakika olmak zorunda değildir.

Teknoloji eklemek ancak demo akışına katkısıyla yapılır. PostgreSQL kalıcılığı, Docker tekrarlanabilir kurulum, 3D ofis görev görünürlüğü içindir. Büyük servis listesi veya daha çok framework sprint başarı ölçütü değildir. Yetişmeyen isteğe bağlı işler ertelenir; kullanıcıya gösterilebilir ürün dilimi korunur.

### 29.4. Demo ile bilimsel sonuçların ayrılması

Demo dataset'i geliştirme/fixture alanındadır; final test veya sonradan başarıya göre seçilmiş “kolay” örnekler bilimsel kanıt sayılmaz. Bir örnekte başarılı demo, benchmark üstünlüğü veya arıza güvenilirliği kanıtı değildir. Replay, güncel model çıkarımı yerine tarihsel kayıt olarak etiketlenir. S6’daki sonuç ekranı dondurulmuş raporu sunar; bu rapordan ajanların yeni deney seçmesine izin verilmez.

## 30. PostgreSQL, Supabase ve Docker gereksinimleri

### 30.1. Teknoloji yerleşimi ve seçim

**Varsayılan:** Yerelde tek PostgreSQL; FastAPI, tek CPU worker ve 3D tarayıcı istemcisi. PostgreSQL kaydı deneyleri hızlandırmak için değil, güvenilir kalıcılık, ilişkiler, transaction ve demo geçmişi için kullanılır.

**Alternatif:** Yönetilen Supabase’in PostgreSQL bağlantısı. Supabase ayrı bir ikinci veri tabanı olarak paralel tutulmaz. Seçilirse uygulama aynı domain/migration sözleşmesiyle tek aktif DB bağlantısına yönelir. Yönetilen DB, model çıkarımını buluta taşımış olmaz; CPU worker yine kullanıcının bilgisayarındadır. İnternet, erişim ve olası servis maliyeti ayrıca değerlendirilir; ücretsiz/sınırsız kullanım varsayılmaz.

**Çekirdek dışı:** Bütün Supabase servis kümesini yerelde self-host etmek; Auth, Storage, Realtime, gateway ve diğer servisleri sırf teknoloji kullanmış olmak için birlikte çalıştırmak. İhtiyaç oluşursa seçili Supabase kabiliyeti ayrı kapsam/ölçüm kararıyla açılır [S12]. Bu tercih, 32 GB RAM ve kısa oturum hedefini korur.

| Profil | Çalışan bileşenler | Kullanım |
|---|---|---|
| `local-light` | Docker’da yalnız PostgreSQL; API/CPU worker yerel Python, UI yerel veya API’den statik | Günlük geliştirme ve düşük kaynaklı deney |
| `demo` | Compose: PostgreSQL + API/statik UI + ayrı tek CPU worker | S2’den itibaren tekrar kurulabilir sprint demosu |
| `supabase-managed` | Yönetilen PostgreSQL + aynı API/UI/yerel worker | Yalnız ayrıca seçilirse; yerel DB aynı anda ana kayıt değildir |

Tarayıcıda 3D render container içinde GPU simülasyonu olarak çalışmaz; sayfayı kullanıcının tarayıcısı çizer. Node/Vite üretim build aşamasında kullanılabilir; demo çalışırken ayrı bir Node sunucusu zorunlu değildir. Docker Desktop/WSL2 uygunluğu ve kaynak tüketimi S1 pilotunda doğrulanır; Docker hız kazandırma garantisi değildir.

### 30.2. PostgreSQL kayıt ve transaction kuralları

- Bölüm 16’daki case/asset/experiment/model/prediction/report/review/session/job/agent-decision/evidence varlıkları sürümlü PostgreSQL şemasında tutulur.
- Büyük görüntü, model, cache ve ısı haritaları yerel dosya/volume alanında; DB’de URI/hash/boyut ve erişim durumu bulunur. Model dosyaları için ayrı Supabase Storage zorunlu değildir.
- Olaylar `event_id` benzersizliği ve sıralama cursor’uyla saklanır. İş durumu değişimi ve ona ait olay aynı transaction’da yazılır; UI commit edilmemiş sonucu görmez.
- Tek worker başlangıçta yeterlidir. İş sahiplenme transaction/lock ve süreli lease ile yapılır. Yeniden başlatmada eski lease uzlaştırılır; idempotent çıktı anahtarı ve sahiplik kontrolü tekrarlı yan etkileri engeller. Tam olarak bir kez yürütme garantisi varsayılmaz.
- Checkpoint dosyası önce atomik yayınlanır, DB referansı sonra commit edilir. Çökme sonrası sahipsiz dosya/eksik referans kontrolü yapılır; dosya sistemi ile DB’nin tek atomik transaction olduğu iddia edilmez.
- Unique constraint, foreign key, non-null ve check kuralları kullanılır. `trace_id/seq`, job durumu ve temel sorgu alanları için gerekli indeksler eklenir; gereksiz erken indeks/JSONB karmaşıklığı kurulmaz.
- SQLAlchemy/psycopg ve Alembic veya eşdeğer sürümlü migration kullanılır. Demo açılışında şema uyumu kontrol edilir; uyumsuz DB ile worker iş almaz.
- SQLite küçük birim fixture’ında kullanılabilse de SQL/transaction/locking kabul testleri **gerçek PostgreSQL** üzerinde yapılır.

### 30.3. Docker Compose teslimi ve kalıcı veriler

Compose; servis, ağ ve volume tanımlarını tek konfigürasyonda yönetmek için kullanılır [S11]. Projede şu gereksinimler sağlanır:

1. `compose.yaml`, sabitlenmiş uyumlu image sürümleri, healthcheck ve gizli değer içermeyen `.env.example`.
2. Ana servisler `db`, `api` ve `worker`; CPU worker ayrı süreç/container, API’yi bloke etmez. Tek worker/tek job sınırı korunur.
3. PostgreSQL için named volume; artefakt/cache/checkpoint için açık bind mount veya volume. Container silinmesi ile verinin silinmesi birbirine bağlanmaz.
4. Backend ve DB portları geliştirmede yalnız localhost’a açılır; dış yayın yapılmaz. UI doğrudan DB’ye bağlanmaz.
5. Başlatmada DB readiness → migration → API/worker readiness sırası. Healthcheck, başarılı deney sonucu anlamına gelmez.
6. İlk image build/model indirme süreleri belgelenir. Her sprint demosunda tüm ağırlıkların yeniden indirilmesi veya ağır image rebuild gerekmez.
7. Normal kapatma önce yeni job kabulünü durdurur, checkpoint ve bütçe uzlaştırır, sonra container’ları durdurur. Normal kapatma yönergesi verileri silen volume temizleme adımı içermez.
8. Kaynak sınırları ölçülür: başlangıçta DB için yaklaşık 0,5–1 GB, API/statik UI için yaklaşık 0,5–1 GB, CPU worker için yaklaşık 4 GB tavanı pilot önerisidir. Docker/WSL ve tarayıcı dahil toplam kullanım ayrıca ölçülür; bunlar doğrulanmış ihtiyaç değerleri değildir.

60 dakika oturum limiti Compose açık kalma zorunluluğu oluşturmaz. Worker 55. dakikada yeni iş almaz; kullanıcı checkpoint sonrası uygulama/container’ları kapatabilir. DB’deki kalıcı kayıt, bilgisayar kapalıyken deneyin çalıştığı anlamına gelmez.

### 30.4. Supabase açılırsa güvenlik ve sınırlar

Yönetilen profil ayrıca seçilmeden proje oluşturulmaz, veri aktarılmaz veya ücretli servis açılmaz. Demo, Supabase hesabı gerektirmeden yerel PostgreSQL’de tamamlanabilir.

Varsayılan erişim yolu tarayıcı → FastAPI → PostgreSQL’dir. DB parolası ve yükseltilmiş servis anahtarları backend ortamında tutulur; frontend build’e/loga girmez. Supabase Auth/istemci Data API kullanılacaksa yetki, RLS ve kullanıcı ayrımı ayrı kabul testleriyle eklenir. RLS test edilmeden doğrudan istemci tablo erişimi açılmaz. Uzak bağlantıda sağlayıcının bağlantı/TLS kuralları izlenir; doğrudan bağlantı veya pooler seçimi driver/migration uyumuyla sınanır.

Bağlantı kesilirse yeni iş güvenilir biçimde sahiplenilmeden çalıştırılmaz. Aktif parçanın yerel artefaktı korunur ve durum `awaiting_reconcile` olur; bağlantı dönünce idempotent biçimde uzlaştırılır. Aynı anda sessiz SQLite fallback veya çift yazma yapılmaz. Tam çevrimdışı demo gereksinimi varsa yerel PostgreSQL profili kullanılır.

### 30.5. Migration, yedek ve geri dönüş

Her sprint şema değişikliği migration numarasıyla sürümlenir; küçük idempotent demo seed'i ayrı tutulur. Önceki demodan gelen örnek veri üzerinde yükseltme testi yapılır. Veri kaybettiren migration, varsayılan başlangıç işlemi değildir. Şema downgrade her zaman güvenli varsayılmaz; eski sürüm demosu gerektiğinde ayrı DB veya doğrulanmış yedek kullanılır.

PostgreSQL metadata’sı için `pg_dump`/uygun restore akışı kullanılır [S13]. Model/görüntü/cache dosyaları bu dump’ın parçası değildir. Tutarlı bir yerel snapshot için worker duraklatılır, yeni yazılar engellenir, metadata dump ve dosya/hash manifesti birlikte alınır. Named volume kalıcılığı yedek değildir.

S3’te en az bir kez geçici boş PostgreSQL instance’ına restore yapılır: kayıt sayıları/ilişkiler, dosya hash’leri, checkpoint, son olay cursor’u ve örnek vaka açılışı kontrol edilir. S6’da tekrar edilir. Yalnız “backup dosyası oluştu” başarılı yedekleme kabulü değildir. Gizli bilgiler demo yedeğine gömülmez; yedek erişimi ve saklama yolu belgelenir.

### 30.6. Altyapı kabulünün sınırı

Bu revizyon PostgreSQL/Supabase/Docker’ı **proje planına ve kabul ölçütlerine** ekler. Gerçek migration dosyaları, container image’ları, servis hesabı veya çalışan demo bu Markdown revizyonuyla oluşturulmuş sayılmaz. Uygulama geliştirmesinde her sprint sonunda Bölüm 29’daki çalışır ürün ve kanıtlar ayrıca teslim edilir.

---

**Projenin tamamlanma tanımı:** Kısa yerel oturumlarda devam edebilen görsel anomali ve D-BADE prototipi; gerçek ajan olaylarına bağlı 3D ofis; PostgreSQL kalıcılığı ve Docker ile tekrarlanabilir kurulum; her biri çalışır ürün içeren altı sprint teslimi; adil ve yeniden üretilebilir tez değerlendirmesi.
