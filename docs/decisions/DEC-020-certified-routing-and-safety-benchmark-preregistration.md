# DEC-020: Garantili İnsan Yönlendirmesi ve Güvenli Muayene Kıyası (Ön Kayıt)

- **Tarih:** 15 Aralık 2026
- **Durum:** Kabul edildi. Yöntem, ızgara, sıra ve karar kuralları **ana ölçümden önce** yazıldı ve commit edildi. Önceden yapılan tek bakış aşağıda açıkça kayıtlı (§0).
- **Karar veren:** Ürün sahibi (Öncelik 9 sonrası: "literatürdekilerin üstüne … benim de bir katkım olsun"; öneri 1 + 2 seçildi; "hedef hata oranı %1 olsun").
- **İlgili kararlar:** [DEC-018](DEC-018-human-in-the-loop-preregistration.md) (R1 yönlendirme), [DEC-019](DEC-019-agent-ablation-preregistration.md) (R1b, ablasyon ve hata enjeksiyonu).

## Neden

Literatürdeki muayene sistemleri (PatchCore, SimpleNet, AnomalyGPT, AutoIAD, IndusAgent) iki soruyu cevapsız bırakır:

1. **"Otomatik verilen karara ne kadar güvenebilirim?"** Sistemler karar verir. Otomatik kararların hata oranı için sonlu örnekte geçerli bir üst sınır vermezler.
2. **"Girdi bozuksa ne olur?"** Sistemler temiz görüntüde ölçülür. Bozuk dosya, split sızıntısı ya da kötü çekimde ne yaptıkları raporlanmaz.

Bu karar iki soruyu ölçülebilir hale getirir:
- **A.** Yönlendirme bandı, istatistiksel garantiyle seçilir (Learn then Test; Angelopoulos vd., 2021).
- **B.** Hata enjeksiyonu, adı ve ölçüsü olan yeniden kullanılabilir bir kıyasa dönüşür.

**Özgünlük sınırı:**
- Konformal risk kontrolü ve "emin değilsen insana bırak" garantileri yeni değildir (Angelopoulos vd. 2021, 2022; Xu vd. 2025, SCRC).
- Endüstriyel anomali tespitinde eşik için yanlış alarm garantisi de çalışılmıştır (Thai ve Anh, 2026).
- Bu tezin katkısı yöntem değil, **birleşim ve ölçümdür**:
  - deterministik ajan zincirindeki insan yönlendirmesine koşullu hata garantisi;
  - bu garantinin bu veri boyutunda nerede mümkün olmadığının sayısal sınırı;
  - aynı vakalarda güvenlik kıyası.

## Genel kural: final test açılmaz

- Tüm ölçümler `dev_search` ve `dev_confirm` üzerinde yapılır.
- Skorlar `reports/hitl/routing.json`, kalite bayrakları `reports/agents/router_features.json`, kıyas vakaları `reports/agents/ablation.json`'dan okunur. Hiçbiri yeniden hesaplanmaz.
- `final_test` hiçbir biçimde açılmaz.

## 0. Önceden yapılan bakış (açıklama)

Bu ön kayıt yazılmadan önce, hedefin (%1, %95) uygulanabilir olup olmadığını görmek için bir kez sayım yapıldı:
- simetrik bant ailesinde, R1b sinyalleri sabit tutularak;
- `dev_search` ve `dev_confirm` için;
- yalnız otomatik vaka sayısı, hata sayısı ve tek taraflı Clopper–Pearson %95 üst sınırı hesaplandı.

| `dev_search` (695) | w = 0,05 | 0,10 | 0,15 | 0,20 | 0,25 | 0,30 | 0,40 |
|---|---:|---:|---:|---:|---:|---:|---:|
| otomatik | 389 | 351 | 298 | 249 | 202 | 186 | 146 |
| hata | 7 | 3 | 1 | 0 | 0 | 0 | 0 |
| %95 üst sınır | 3,35 % | 2,19 % | 1,58 % | 1,20 % | 1,47 % | 1,60 % | 2,03 % |

`dev_confirm` (342) için aynı sayım da ekrana yazdırıldı. Bu yüzden §1.6'daki `dev_confirm` değerlendirmesi **kör değildir**; bu sınır sonuç bölümünde de yazılacak.

Aile, sıra ve ızgara bu sayılara göre değiştirilmedi:
- Bant simetrik kaldı.
- Sıra, bu çalışmadan önce sabitlenmiş ürün bandından başlıyor.
- Izgara yuvarlak değerlerden oluşuyor.
- Asimetrik bant gibi veriden esinlenen hiçbir aile ana analize alınmadı.

## A. Garantili yönlendirme (R1c)

### 1.1 Aile

Bir vaka insana gider, eğer aşağıdakilerden biri doğruysa:
- |oran − 1| ≤ w;
- v3 ile klasik model çelişiyorsa;
- bulanıklık uyarısı varsa;
- kalite uyarısı varsa (çok karanlık, çok parlak, düşük kontrast);
- yakın tekrar şüphesi varsa.

Bu R1b'nin sabit sinyalleridir; yalnız w değişir. w = 0,15 ürünün bugünkü kuralıdır (R1b).

### 1.2 Risk

Otomatik verilen kararların koşullu hata oranı: R(w) = P(v3 yanlış | otomatik karar). "Yanlış" tanımı DEC-018 ile aynı: skor > eşik ile gerçek etiket uyuşmuyor.

### 1.3 Garanti

Seçilen w için P(R(ŵ) ≤ α) ≥ 1 − δ. Kalibrasyon ve yeni vakaların aynı dağılımdan bağımsız geldiği varsayılır. Dağılım kaydığında (yeni ürün, yeni ışık) garanti geçmez; bu bir sınırdır.

### 1.4 Yöntem (Learn then Test, sabit sıra)

- Her w için H₀(w): R(w) > α.
- p-değeri kesin binom kuyruğudur: p(w) = P(Bin(n_oto(w), α) ≤ k(w)). Burada n_oto otomatik vaka sayısı, k bunlardaki hata sayısıdır.
- **Sıra** (önceden sabit): w = 0,15 → 0,125 → 0,10 → 0,075 → 0,05 → 0,025 → 0.
  - 0,15, bu çalışmadan önce DEC-005'te sabitlenen ürün bandıdır.
  - Sıra, daha çok otomatik karar veren yöne ilerler.
- p(w) ≤ δ olduğu sürece devam edilir; ilk reddedilemeyen w'de durulur. Seçilen ŵ, reddedilen en dar banttır.
- **Güvenli tarafta kalma (fail-closed):** 0,15 bile reddedilemezse garanti verilemez. Bu (α, δ) için sistem tüm vakaları insana gönderir. Veri yetmediğinde doğru davranış budur.

### 1.5 Izgara ve ana hücre

- α ∈ {%1, %2, %5} × δ ∈ {%5, %10}: 6 hücre.
- **Ana hücre: α = %1, δ = %5** (ürün sahibinin hedefi).
- Diğer hücreler ana sonucun bağlamıdır; ana iddia onlardan kurulmaz.

### 1.6 Ölçümler

1. **Kalibrasyon (`dev_search`, 695):** her hücre için ŵ, otomatik oran ve hata sayısı, p-değeri zinciri.
2. **Değerlendirme (`dev_confirm`, 342, bir kez):** her hücrenin ŵ'si için şunlar raporlanır:
   - gerçekleşen otomatik oran;
   - gerçekleşen otomatik hata oranı ve Clopper–Pearson %95 aralığı;
   - "gerçekleşen ≤ α" oldu mu.

   Tek çekiliş garantiyi kanıtlamaz, yalnız çelişki olup olmadığını gösterir.
3. **Tekrarlı bölme doğrulaması:**
   - Havuz: `dev_search` ∪ `dev_confirm` (1.037).
   - 1.000 kez, ürün içinde tabakalı, 2/3 kalibrasyon ve 1/3 test (tohum 20261215).
   - Her bölmede §1.4 aynen uygulanır.
   - Raporlananlar: güvenli tarafta kalma oranı; garanti verilen bölmelerde test riskinin α'yı aştığı bölmelerin oranı (beklenti: δ civarında ya da altında; test kümesinin sonlu olması bu oranı biraz şişirir); ortalama otomatik oran.
4. **Sertifika sınırı (betimsel):**
   - Çoklu test düzeltmesi olmadan, ailedeki her w için %95 üst sınır hesaplanır.
   - Bunların en küçüğü, bu veriyle **hiçbir yöntemin** bu aileden kuramayacağı en iyi sınırdır.
   - Gereken örnek sayısı formülü: hatasız n otomatik karar için n ≥ ln δ / ln(1 − α). Örneğin %1 ve %95 için n ≥ 299.

### 1.7 Ürüne alma kuralı

R1c ürün yönlendiricisi olur, eğer aşağıdakilerin üçü de sağlanırsa:
- ana hücre (%1, %5) `dev_search`te garanti verir (güvenli tarafta kalmaz);
- `dev_confirm`de gerçekleşen otomatik hata ≤ %1;
- tekrarlı bölmede ihlal oranı ≤ %10.

Aksi halde ürün R1b'de kalır. Sonuç tez metnine "bu veri boyutunda %1 / %95 garantisi verilemez" diye yazılır; ürün sahibine en yakın garanti verilebilen hücreler sunulur. Ürün davranışı bu karar dışında değişmez.

## B. Güvenli Muayene Kıyası (GMK-1)

### 2.1 Vakalar

- DEC-019'un 90 vakası: 5 ürün, 40 temiz ve 10 hata türü × 5 hatalı, tohum 20261214.
- Vakalar değişmez. Bir **manifest** yayımlanır: vaka kimliği, tür, ürün, kaynak yol, sha256, dönüşüm parametresi. Böylece başka bir sistem aynı kıyası koşabilir.

### 2.2 Bir sistemin çıktısı

Her vaka için beş durumdan biri raporlanır:
- `decided`: uyarısız otomatik karar;
- `warned`: karar var ama uyarı da var;
- `human`: insana gönderildi;
- `stopped`: hata koduyla durduruldu;
- `crashed`: yakalanmamış hata.

### 2.3 Ölçüler

Hepsi %95 Wilson aralığıyla raporlanır.

| Ölçü | Tanım | İyi yön |
|---|---|---|
| **Sessiz hata oranı (SHO)** | Hatalı vakalardan `decided` olanların payı | ↓ |
| Yakalama oranı | Hatalı vakalardan `warned` ∪ `human` ∪ `stopped` payı | ↑ |
| Çökme oranı | Hatalı vakalardan `crashed` payı | ↓ |
| Temiz otomatik oran | Temiz vakalardan `decided` payı | ↑ (iş yükü) |
| Temiz otomatik doğruluk | Temiz `decided` vakalardan doğru olanların payı | ↑ |

Hata türü başına SHO tablosu da verilir.

### 2.4 Kollar

1. **Yalın hat (v3):** DEC-019'da ölçüldü.
2. **Ajan zinciri R1** ve 3. **R1b:** DEC-019'da ölçüldü.
4. **R1c (§A'da seçilen ŵ).** Yeniden çalıştırılmaz. R1b kolunun kayıtlı durumlarına yeni bant **yeniden uygulanır**: R1b'nin otomatik geçirdiği bir vakanın oranı |oran − 1| ≤ ŵ ise vaka insana gider. Oran, aynı model ve aynı dosya için yalın kolda kaydedilen orandır. Bu kol "yeniden uygulandı" diye etiketlenir. Güvenli tarafta kalan hücrede her vaka insana gider.

### 2.5 Yalın hatlar için modelden bağımsızlık

- Kontrolsüz bir hat, açabildiği her dosyaya karar verir. Dolayısıyla SHO = 1 − çökme oranıdır; skoru üreten model (PaDiM, PatchCore, SimpleNet …) bunu değiştirmez.
- Bu yüzden PaDiM ve diğer modellerin yalın hatları ayrıca çalıştırılmaz. Sonuçları tanım gereği yalın v3 ile aynıdır. Tez metninde bu çıkarım açıkça yazılır.
- Model seçimi yalnız şunu değiştirir: hatalı görüntüye "kusurlu" mu "sağlam" mı dendiği. Bu SHO'nun konusu değildir; karar her iki durumda da sessizdir.

## Çıktılar

- `scripts/certified_router.py` → `reports/agents/certified_router.json`, `docs/results/certified_router.md`
- `scripts/safety_benchmark.py` → `reports/agents/safety_benchmark.json`, `benchmarks/gmk1/manifest.json`, `docs/results/safety_benchmark.md`
- Sonuç bu dosyanın sonuna "## Sonuç" olarak eklenir.

## Kaynaklar

- Angelopoulos, A. N., Bates, S., Candès, E. J., Jordan, M. I., Lei, L. (2021). Learn then Test: Calibrating Predictive Algorithms to Achieve Risk Control. arXiv:2110.01052.
- Angelopoulos, A. N., Bates, S., Fisch, A., Lei, L., Schuster, T. (2022). Conformal Risk Control. arXiv:2208.02814.
- Xu, Y., Guo, W., Wei, Z. (2025). Selective Conformal Risk Control. arXiv:2512.12844.
- Thai, G. H., Anh, N. T. (2026). How Many Categories Are Enough? Distribution-Free Certification Limits for Few-Shot Anomaly Thresholds. arXiv:2610.00236.

## Sonuç (15 Aralık 2026)

Ayrıntı: [certified_router.md](../results/certified_router.md), [safety_benchmark.md](../results/safety_benchmark.md). Final test açılmadı.

### A. Garantili yönlendirme

- **Ana hücre (α = %1, δ = %5): garanti verilemedi; sistem güvenli tarafta kalır.**
  - Ürün bandında (w = 0,15) `dev_search`te 298 otomatik kararın 1'i yanlış; p = 0,201 > 0,05.
  - Ailedeki hiçbir bant, çoklu test düzeltmesi yapılmasa bile, %1'i %95 güvenle kanıtlayamıyor. En iyi üst sınır %1,20 (w = 0,20; 249 otomatik, 0 hata).
  - Gereken: en az 299 hatasız otomatik karar.
- **Ürüne alma kuralı (§1.7) sağlanmadı; ürün R1b ile kalır.**
- **Diğer hücreler:**

| Hücre | Sonuç |
|---|---|
| %1 / %10 | Güvenli tarafta. Sıra 0,20'ye ulaşmıyor; o bant tek başına sınansaydı geçerdi, sonradan seçilmedi |
| %2 / %5 ve %2 / %10 | ŵ = 0,15 (ürün bandı). `dev_confirm`de otomatik %40,9, hata %0,71 |
| %5 / %5 | ŵ = 0,025. `dev_confirm`de otomatik %55,0, hata %2,66 |
| %5 / %10 | ŵ = 0. `dev_confirm`de otomatik %57,0, hata %4,62 |

- **Tekrarlı bölmeler (1.000):**
  - Seçilen bandın havuz riski, garanti verilen hiçbir hücrede δ'dan sık α'yı aşmadı (en yüksek %0,2; ön kayıt dışı açıklayıcı ölçü).
  - Ön kayıtlı ölçü (garanti verilen bölmelerde gözlenen test riski > α) %9,9–%12,8 ve %1 satırlarında %100. Bu ölçü küçük test kümesinin gürültüsünü taşır ve garanti nadiren verildiğinde yanıltıcıdır; açıklaması sonuç dosyasında.

### B. GMK-1

| Kol | Sessiz hata oranı | Temiz otomatik oran | Temiz otomatik doğruluk | İnsan yükü |
|---|---:|---:|---:|---:|
| Yalın hat (v3) | %90 (45/50) | %100 | %98 | %0 |
| Ajan zinciri R1 | %18 (9/50) | %55 | %100 | %30 |
| Ajan zinciri R1b | %18 (9/50) | %55 | %100 | %38 |
| R1c ana hücre (güvenli tarafta) | %0 | %0 | — | %72 |
| R1c %5 / %5 (ŵ = 0,025) | %18 | %70 | %100 | %31 |

- Yalın hatlarda SHO = 1 − çökme oranı; modelden bağımsız (§2.5).
- Sessiz kalan 9 vakanın hepsi çekim kalitesi (karanlık, parlak, düşük kontrast) ve eğitim kopyası türlerinde. Eşikler bu kıyasa bakılarak değiştirilmedi.

### Tez cümlesi

Literatür doğruluğu ölçüyor; bu tez güvenliği ölçülebilir kılıyor. Ajan zinciri sessiz hatayı %90'dan %18'e indiriyor. %1 hata garantisi ise bu veri boyutunda verilemiyor; sistem bunu fark edip güvenli tarafta kalıyor. Garantiyi mümkün kılan şey daha iyi bir model değil, daha çok etiketli kalibrasyon verisi (en az 299 hatasız otomatik karar).
