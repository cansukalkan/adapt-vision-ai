# DEC-015: D-BADE'in Genişletilmiş Matrisle Yeniden Sınanması ve Bozulma Şiddeti Eğrisi (Ön Kayıt)

- **Tarih:** 11 Aralık 2026
- **Durum:** Kabul edildi. D-BADE matrisinin **hiçbir kampanyası çalıştırılmadan önce** yazıldı ve commit edildi.
- **Karar veren:** Ürün sahibi (Öncelik 4: "Her deneyi 5 farklı seed ile çalıştır… koşulları çoğalt… D-BADE'i daha çok kampanyada test et… sonuç yine anlamlı çıkmazsa bunu dürüstçe yaz").
- **İlgili kararlar:**
  - [DEC-004](DEC-004-action-catalog-and-guardrails.md): eylem kataloğu;
  - [DEC-007](DEC-007-dbade-protocol-preregistration.md): ilk ön kayıtlı matris (`protocol_v1`); bu karar onun yöntemini aynen korur ve yalnız kapsamı büyütür;
  - [DEC-010](DEC-010-inspection-model-v3-preregistration.md): sağlamlık eğrisinde kullanılan dondurulmuş v3 modeli.

## Neden yeni bir ön kayıt

`protocol_v1` tek üründe (kapsül), 3 koşul ve 3 seed ile 9 hücrede çalıştı. Ana karşılaştırmada (D-BADE − sabit sıra, AUC_norm) fark sıfırdı ve p = 1,00 çıktı. 9 hücre ile küçük bir farkı görmek zaten mümkün değildi; sonuç "D-BADE işe yaramaz" değil, "bu deney bir şey söyleyemeyecek kadar küçük" demektir.

`protocol_v1` dondurulmuştur ve değiştirilmez. Kapsamı büyütmek için **yeni bir protokol** (`protocol_v2`) gerekir. Bu belge, ölçümden önce neyin, nasıl test edileceğini ve sonucun nasıl yorumlanacağını sabitler.

## Bölüm A: D-BADE genişletilmiş matrisi (`protocol_v2`)

### Kapsam

| Öğe | v1 (DEC-007) | v2 (bu karar) |
|---|---|---|
| Ürünler | kapsül | **kapsül, vida, hap, ahşap** |
| Koşullar | 3 (temiz, aydınlatma s1, bulanıklık s1) | **16** (aşağıda) |
| Seed | 11, 12, 13 | **11, 12, 13, 14, 15** |
| Seçiciler | 8 | aynı 8 |
| Hücre (ürün × koşul × seed) | 9 | **320** |
| Kampanya | 72 | **2.560** |

**Ürün seçimi.** Prior tablosu (`priors_v1`) fayans ve fermuardan ölçüldü; bu iki ürün sızıntı olmasın diye dışarıda kalır. Kapsül v1 ile süreklilik için kalır. Vida ve hap nesne, ahşap doku örneğidir; böylece farklı ürün türleri kapsanır. Ürünler sonuç görülmeden seçildi.

**Koşullar (`catalog_v2`, 16 koşul).** Her bozulma türü için üç şiddet; s1 en hafif.

| Tür | s1 | s2 | s3 |
|---|---|---|---|
| Aydınlatma (parlaklık × / gama) | 0,55 / 1,4 | 0,40 / 1,7 | 0,28 / 2,0 |
| Bulanıklık (Gauss σ, piksel) | 2 | 3,5 | 5 |
| Gauss gürültüsü (σ, 0–255 ölçeği) | 8 | 16 | 32 |
| JPEG sıkıştırma (kalite) | 40 | 20 | 10 |
| Kontrast düşürme (× ortalama etrafında) | 0,6 | 0,4 | 0,25 |

Artı bozulmasız `clean`. `illumination_s1` ve `blur_s1`, v1'deki koşullarla aynı parametrelerdir. Gürültü, görüntünün kendisinden türetilen sabit bir tohumla üretilir; aynı görüntü her seferinde aynı gürültüyü alır (tekrarlanabilirlik).

### Değişmeyenler (v1 ile birebir)

- Eylem kataloğu: aynı 6 eylem, aynı başlangıç yapılandırması (`catalog_v2`, `catalog_v1`'in yalnız koşul listesi genişletilmiş kopyasıdır).
- Bütçe: en çok 4 aday, sabır 3, nominal bütçe **22,1 sn**.
- Kabul kapısı: en az kazanç 0,005; temiz koşulda en çok 0,01 düşüş.
- D-BADE parametreleri (β 0,5 · ε 0,05 · aile güncelleme ağırlığı 0,5 · σ tabanı 0,005 · durma eşiği 0,005 · kova eşikleri).
- Prior tablosu `priors_v1.json` ve maliyet kalibrasyonu `cost_calibration.json`: **aynı dosyalar**, yeniden ölçülmez ve ayarlanmaz.
- Arama yalnız `dev_search`; doğrulama `dev_confirm` üzerinde bir kez; **final test kapalıdır**, bu karar final açmaz.

### Hipotez ve test

- **Ana metrik:** AUC_norm (nominal maliyete karşı "o ana kadarki en iyi AUROC" eğrisinin bütçeye bölünmüş alanı), v1 ile aynı tanım.
- **Ana karşılaştırma:** D-BADE − sabit sıra (B0).
- **İkincil karşılaştırmalar:** D-BADE − rastgele (B1), D-BADE − kural (B6).
- **Çoklu karşılaştırma:** üç karşılaştırmaya Holm düzeltmesi; α = 0,05 (iki yönlü).
- **Pratik anlamlı fark:** 0,005 AUC_norm (v1 ile aynı).
- **Çıkarım birimi: (ürün, koşul) kümesi.** Seed'ler bağımsız veri tekrarı değildir; deterministik seçicilerde seed yalnız banka örneklemesini değiştirir. Bu yüzden her (ürün, koşul) kümesinde 5 seed'in ortalama farkı tek gözlem sayılır: **64 küme**. Bu, hücre düzeyinden daha temkinli bir testtir.
- **Test:** eşleştirilmiş işaret çevirme (sign-flip) permütasyon testi. 64 kümede tam sayım mümkün olmadığından sabit tohumlu (20261211) Monte Carlo, 200.000 çekiliş, p = (k + 1) / (N + 1).
- **Güven aralığı:** kümeler üzerinde bootstrap, 10.000 yeniden örnekleme, %95.
- **Duyarlılık analizi (karar vermez):** aynı testler 320 hücre ayrı gözlem sayılarak da raporlanır.
- **Keşifsel (hipotez üretir, kanıt değil):** ablasyonlar (kalite sinyalsiz, maliyet terimsiz, yalnız veri, yalnız model), son kazanç karşılaştırmaları, ürün ve koşul kırılımları.

### Yorum kuralları (sonuç görülmeden yazıldı)

1. Holm düzeltmeli p < 0,05 **ve** ortalama fark ≥ 0,005 ise: "D-BADE bu kapsamda sabit sıradan anlamlı ve pratik olarak daha iyi."
2. p < 0,05 ama fark < 0,005 ise: "istatistiksel olarak ayırt edilebilir ama pratikte önemsiz."
3. p ≥ 0,05 ise: "**anlamlı fark bulunamadı**." Güven aralığı ile hangi büyüklükte bir farkın dışlanabildiği yazılır. Bu olumsuz sonuç raporda saklanmaz ve yumuşatılmaz.
4. D-BADE daha kötü çıkarsa bu da aynı açıklıkla yazılır.
5. **İsteğe bağlı durdurma yok:** sonuç görüldükten sonra ürün, seed ya da koşul eklenerek test tekrarlanmaz. Ek bir genişletme gerekirse yeni bir ön kayıt (DEC) yazılır ve bu sonuç da ayrıca raporlanır.
6. Matris yarım kalırsa (ör. teknik arıza) analiz yalnız tamamlanan hücrelerle **"eksik"** etiketiyle raporlanır; eksik hücreler seçilerek atılmaz.

### Uygulama notları

- Kampanyalar ayrı bir veri tabanında (`adapt_exp`, aynı PostgreSQL sunucusu) yürütülür. Neden: çalışan Docker ajanı eski kodla `adapt` kuyruğunu dinliyor; yeni koşulları tanımadığı için v2 işlerini alırsa hata verir. Ayrı veri tabanı demo ve v1 kayıtlarına dokunmaz.
- Veri sağlığı taraması dört ürün için bu veri tabanında yapılır (kalite sinyali referansı).
- 55 dakikalık oturum kuralı korunur; oturum bitince kampanya duraklar, yeni oturumda kaldığı yerden sürer.
- Kod genellemesi (çok ürün, protokol seçimi) v1 analizini bit bit aynı üretir; bu, commit öncesi doğrulandı (`s5_matrix.md` birebir aynı).
- Çıktılar: `docs/results/dbade_v2.md` ve `.json` (`adapt experiment analyze --protocol protocol_v2`).

## Bölüm B: Bozulma şiddeti eğrisi (betimsel)

- **Soru:** Bozulma şiddeti arttıkça dondurulmuş v3 modelinin başarısı nasıl düşüyor?
- **Model:** v3 (PatchCore 256), değişiklik yok; eşikler DEC-010 `dev_search` Youden eşikleri.
- **Veri:** 15 ürünün `dev_confirm` bölümü; final test kullanılmaz.
- **Koşullar:** yukarıdaki 16 koşul.
- **Metrikler:** AUROC ve F1 (sabit eşikte).
- **Seed:** gürültü koşullarında 5 farklı gürültü tohumu (11–15), sonuç **ortalama ± standart sapma**. Öteki koşullar deterministiktir ve model dondurulmuştur; 5 seed aynı sonucu verir, bu yüzden bir kez ölçülür (standart sapma 0).
- Bu bölüm bir hipotez testi değildir; model seçimi ya da ayarı için kullanılmaz. Ölçüm betiği (`scripts/robustness_curve.py`) bu belge commit edilmeden önce başlatıldı; dondurulmuş modelin betimsel ölçümü olduğu için sonuç bir karara geri beslenmez.
- Çıktılar: `docs/results/robustness.md`, `reports/robustness/v3_robustness.json`, `docs/results/figures/robustness_curve.png`.
