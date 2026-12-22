# D-BADE ile Klasik Optimizasyon Yöntemleri: Neden Rastgele Arama Doğru Karşılaştırma Noktası?

Dış değerlendirme, D-BADE'in "güçlü klasik optimizasyon yöntemleriyle" (ör. Optuna/TPE, Bayesçi
optimizasyon) karşılaştırılmasını önerdi. İhtiyaç belgesi de bunu planlamıştı (B2: Optuna/TPE,
"sınırlı ikincil deney"). Bu belge, mevcut deney düzeninde bu yöntemlerin neden **rastgele
aramaya (B1) eşit** davrandığını sayılarla gösterir ve D-BADE'in B1'e karşı ölçülmüş sonucunu
özetler. Yeni deney koşulmadı; sayılar [dbade_v2.md](dbade_v2.md) ve `dbade_v2.json`'dandır
(DEC-015, 2560 kampanya, yalnız `dev_search`).

## 1. Deney düzeninin iki sınırı

| Sınır | Değer | Kaynak |
|---|---|---|
| Eylem kataloğu | **6 ayrık eylem** (3 veri, 3 model) | `configs/actions/catalog_v2.json` |
| Kampanya başına denenebilen aday | **en fazla 4** (bütçe 22,1 nominal sn) | `dbade_v2.json`, 2560 kampanya |

Rastgele seçicide (B1) kampanyaların 116'sında 2, 165'inde 3, 39'unda 4 aday denendi; hiçbir
kampanya 4'ü geçmedi.

## 2. Klasik yöntemler bu bütçede ne yapar?

| Yöntem | Öğrenmeye başlamadan önce gereken deneme | Bu bütçede (≤ 4 deneme) davranışı |
|---|---|---|
| Optuna TPE (varsayılan) | 10 rastgele deneme (`n_startup_trials=10`) | **Bütün denemeler rastgele**: B1 ile aynı dağılım |
| Gauss süreçli Bayesçi optimizasyon | Başlangıç tasarımı (tipik olarak ≥ boyut + 1) | Kategorik 6 seçenekte başlangıç tasarımı bütçeyi tüketir |
| Bandit (UCB1) | Her kolu bir kez (6 deneme) | Önce sabit/rastgele sırayla dener: B0 veya B1 ile aynı |
| Izgara (grid) arama | Bütün kombinasyonlar | Bütçeye sığmaz; sabit sıra (B0) gibi davranır |

Yani bu bütçede klasik yöntemlerin "akıllı" kısmı hiç devreye girmez; ölçülen davranışları
rastgele arama (B1) ya da sabit sıradır (B0). İkisi de ön kayıtlı deneyde zaten ölçülmüştür.
TPE'yi `n_startup_trials=1` ile zorlamak, tek gözlemden yoğunluk kestirmek demektir; bu,
yöntemin kendi önerdiği kullanımın dışındadır ve adil bir "güçlü" karşılaştırma sayılmaz.

D-BADE'in farkı tam buradadır: kampanyaya **önceki kampanyalardan öğrenilmiş öncüllerle**
(priors) ve **görüntünün kalite sinyaliyle** başlar; yani ilk denemeden itibaren bilgiyle seçer.
Klasik yöntemler her kampanyaya sıfırdan başlar.

## 3. D-BADE ile rastgele arama (B1): ölçülmüş sonuç

| Karşılaştırma | Fark (D-BADE − B1) | %95 güven aralığı | Kazanç / eşit / kayıp | p |
|---|---:|---|---|---:|
| Arama verimliliği (AUC_norm, ikincil, 64 küme) | **+0,0130** | [+0,0096; +0,0166] | 56 / 1 / 7 | < 0,001 |
| Aynı, dev_confirm'de doğrulama (keşifsel) | +0,0101 | [+0,0015; +0,0187] | 36 / 8 / 20 | 0,027 |
| Bütçe sonundaki AUROC kazancı (keşifsel) | +0,0012 | [−0,0030; +0,0053] | 30 / 3 / 31 | 0,585 |

| Seçici | Ortalama nominal harcama | Ortalama aday |
|---|---:|---:|
| B1 rastgele | 18,3 sn | 2,8 |
| B5 D-BADE | **9,8 sn** | 2,3 |

**Okuma.** D-BADE, rastgele aramayla **aynı son başarıya** (fark anlamlı değil) **yaklaşık yarı
maliyetle** ulaşıyor ve iyi adayı daha erken buluyor (AUC_norm farkı anlamlı ve dev_confirm'de
tekrar ediyor). Bu yüzden D-BADE'in katkısı "daha yüksek doğruluk" olarak değil, **arama
verimliliği** olarak savunulur.

## 4. Klasik yöntemlerin anlamlı olacağı durum (ileri çalışma)

- Eylem kataloğu büyüdüğünde (ör. sürekli parametreler: eşik, çekirdek küme oranı, girdi boyutu)
  ve kampanya bütçesi 10+ denemeye çıktığında TPE/Bayesçi optimizasyon öğrenme aşamasına geçer.
  O düzende D-BADE ile TPE'nin aynı bütçeyle ön kayıtlı karşılaştırması yapılmalıdır.
- TPE'ye önceki kampanyalardan sıcak başlangıç (warm start) verilirse karşılaştırma D-BADE'in
  öncülleriyle daha adil olur; bu da ileri çalışmadır.
