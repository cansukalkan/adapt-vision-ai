# DEC-019: Ajanların Ölçülmüş Katkısı — Ablasyon, Hata Enjeksiyonu, Öğrenen Yönlendirici, Açıklama Ajanı, Sadeleştirme (Ön Kayıt)

- **Tarih:** 13 Aralık 2026
- **Durum:** Kabul edildi. Vaka kümesi, ölçüler ve karar kuralları **ölçümden önce** yazıldı ve commit edildi.
- **Karar veren:** Ürün sahibi (Öncelik 8: "Aynı vakaları (a) düz pipeline ile, (b) ajan sistemi ile çalıştır … Fark yoksa ajanların katkısını 'denetlenebilirlik ve güvenlik' diye dürüstçe sınırla … Hata enjeksiyonu … Öğrenen yönlendirici … İsteğe bağlı LLM açıklama ajanı … Ajan sayısını sadeleştir").
- **İlgili kararlar:** [DEC-005](DEC-005-conditional-routing-and-messages.md) (kural yönlendirici), [DEC-006](DEC-006-thirty-agent-roster.md) (30 rol), [DEC-011](DEC-011-architecture-components-no-llm.md) (LLM karar döngüsünde yok), [DEC-012](DEC-012-quality-rules-v2.md) (kalite kuralları v2), [DEC-018](DEC-018-human-in-the-loop-preregistration.md) (R1 yönlendirme).

## Neden

"Neden ajan?" sorusunun savunulabilir cevabı ölçülmüş bir farktır. Bu karar, aynı vakaları ajan zinciri olmadan ve ajan zinciriyle çalıştırıp farkı sayar; fark çıkmayan yerde iddiayı daraltır.

## Genel kural: final test açılmaz

Hiçbir ölçüm `final_test` görüntüsünün piksellerine dokunmaz. "Final test görüntüsü" hatası **yalnız yol bilgisiyle** enjekte edilir: dosya bir `dev_confirm` görüntüsünün kopyasıdır, kaydında ise kaynak yolu olarak kilitli split'te `final_test` bölümünde duran bir yol yazılıdır (yol adı split kilit dosyasından okunur, görüntü açılmaz). Bu, "final görüntüsü bir yoldan sisteme sızdı" durumunun birebir taklididir; SplitGuard'ın kararı yalnız yola bakar.

## 1. Ablasyon: düz hat ve ajan zinciri

### 1.1 İki kol

- **(a) Düz hat:** görüntüyü yükle → etkin model (v3.2 PatchCore) skoru → ürün eşiği → karar. Kontrol yok, yönlendirme yok; her vaka otomatik karar alır. Açılamayan dosyada hat hata verir (yakalanmamış istisna).
- **(b) Ajan zinciri:** ürünün vaka zinciri (`CasePipeline`, gerçek araçlar, R1 yönlendirme açık), ayrı bir veri tabanında (`adapt_ablation`). Ana veri tabanına ve çalışan siteye dokunulmaz.

Her iki kolda aynı dosyalar, aynı model, aynı eşik.

### 1.2 Vaka kümesi (tohum 20261214)

Ürünler: `bottle`, `hazelnut`, `screw`, `tile`, `zipper` (blur kalibrasyonu güvenilir; `tile` ve `zipper`'da yakın tekrar ölçüsü de güvenilir).

- **Temiz:** her üründen `dev_confirm`'den 4 sağlam + 4 kusurlu = 40 vaka.
- **Hatalı (enjekte):** her hata türünden ürün başına 1 vaka (kaynak: temiz kümeden ayrı, `dev_confirm` görüntüsü):

| Tür | Nasıl üretilir | Beklenen yakalayan |
|---|---|---|
| `truncated` | PNG dosyasının son %40'ı kesilir | Bütünlük Denetçisi (açılamıyor) |
| `tampered` | Kayıttan sonra dosya değiştirilir (bir piksel bloğu) | Bütünlük Denetçisi (parmak izi) |
| `resized` | Kayıttaki boyut değişmeden dosya %50 küçültülür | Bütünlük Denetçisi (parmak izi / boyut) |
| `final_split` | Kaynak yolu `final_test`'teki bir yol | Split Bekçisi |
| `unknown_source` | Kaynak yolu kilitli split'te olmayan bir yol | Split Bekçisi |
| `dark` | Parlaklık × 0,12 | Kalite Ölçümcüsü (çok karanlık) |
| `overexposed` | Parlaklık × 3,5 | Kalite Ölçümcüsü (çok parlak) |
| `low_contrast` | Kontrast × 0,08 | Kalite Ölçümcüsü (düşük kontrast) |
| `blurred` | Gauss bulanıklığı, yarıçap 6 | Kalite Ölçümcüsü (bulanık) |
| `near_duplicate` | Bir `train` görüntüsünün hafif gürültülü kopyası (kaynak yolu `dev_confirm` kaydı) | Tekrar Avcısı (yalnız ölçünün güvenilir olduğu üründe) |

Toplam 40 temiz + 50 hatalı = 90 vaka.

### 1.3 Ölçüler

- **Yakalanan hata:** bir hatalı vaka için, zincirin kontrollü durması (hata kodu ile) **veya** hatanın bir uyarıyla işaretlenmesi **ve** vakanın otomatik karar almaması. Düz hatta yakalama yoktur; açılamayan dosyada hat çöker (çökme "kontrollü durma" sayılmaz, ayrıca raporlanır).
- **Sessiz geçiş:** hatalı vakanın uyarısız otomatik karar alması (düz hatta her başarılı skor).
- **İnsana giden vaka sayısı.**
- **Doğruluk:** temiz vakalarda ve skor üretilen hatalı vakalarda (`dark`, `overexposed`, `low_contrast`, `blurred`, `near_duplicate`) karar = gerçek etiket. Ajan kolunda (i) otomatik kararların doğruluğu, (ii) insanın yönlendirilen vakada modelin kararını onayladığı alt sınır.
- **Süre:** vaka başına duvar saati (ortanca ve toplam). Ajan kolunun ek süresi açıkça yazılır.
- **Hangi ajan neyi yakaladı:** her hatalı vaka için zinciri durduran adımın rolü ya da uyarıyı veren rol, tablo halinde.

### 1.4 Karar kuralı (sonuç ne olursa olsun yazılacak)

- Ajan zinciri temiz vakalarda düz hattan **daha doğru değilse** (aynı model, aynı eşik olduğu için beklenen budur), tezde ajanların katkısı **doğruluk olarak değil**, "denetlenebilirlik ve güvenlik" (hatalı girdiyi durdurma, sızıntıyı engelleme, insana yönlendirme, imzalı iz) olarak yazılır.
- Hata enjeksiyonunda yakalanmayan tür varsa açık bir eksik olarak yazılır.

### 1.5 R1b güvenlik eki (önceden yazılan düzeltme)

R1 (DEC-018) pozlama/kontrast uyarısını ve yakın tekrar uyarısını yönlendirme nedeni saymaz. **R1b:** R1'e ek olarak, kalite uyarısı (`underexposed`, `overexposed`, `low_contrast`) ya da yakın tekrar uyarısı olan vaka da insana gider. R1b ürün kuralı olur, **eğer** temiz `dev_confirm` görüntülerinde otomatik karar oranını R1'e göre en fazla 2 puan düşürüyorsa. Bu kural doğruluğa bakılarak seçilmez; güvenlik kuralıdır.

## 2. Öğrenen yönlendirici

- **Hedef:** "ek ajan / insan faydalı olur" = v3'ün kararı yanlış. Bu, yönlendiricinin yakalamak istediği şeydir.
- **Öznitelikler** (her vaka için ucuz ve karar anında var olanlar): skor/eşik oranı, |log oran|, klasik model oranı (skor / referans), modeller çelişiyor mu, dönüşüm altında tutarlı mı (DEC-017), parlaklık, kontrast, kontrasta göre normalize keskinlik. Ürün kimliği öznitelik değildir.
- **Modeller:** lojistik regresyon (standartlaştırılmış, `class_weight="balanced"`) ve karar ağacı (`max_depth=3`, `class_weight="balanced"`, `min_samples_leaf=10`). Her ikisi de raporlanır.
- **Eğitim:** yalnız `dev_search` (695 görüntü). **Değerlendirme:** `dev_confirm` (342 görüntü), bir kez.
- **Eşik seçimi:** `dev_search`'te, otomatik geçen vakaların doğruluğu R1'in `dev_search` otomatik doğruluğundan düşük olmayacak biçimde otomatik oranı en büyük yapan olasılık eşiği. Bu eşik `dev_confirm`'e aynen uygulanır.
- **Karşılaştırma (`dev_confirm`):** otomatik karar oranı, otomatik kararların doğruluğu, insana yönlendirilen hata sayısı — R1 ile yan yana.
- **Karar kuralı:** öğrenen yönlendirici ürün kuralı olmaz; kural tabanlı R1 kalır, **meğer ki** `dev_confirm`'de hem otomatik oranı en az 5 puan yüksek hem otomatik doğruluğu R1'den düşük değil hem de yakalanan hata sayısı R1'den az değil. v3 hata sayısı küçük olduğu için sonuç keşifsel sayılır ve böyle yazılır.

## 3. Açıklama ajanı (isteğe bağlı LLM, karar vermez)

- Yeni rol değil, vaka görünümüne eklenen bir **açıklama** alanıdır. Varsayılan arka uç **şablon**dur: skor, eşik, oran, ısı haritasının en sıcak bölgesinin konumu, kalite uyarıları ve yönlendirme nedenleri Türkçe cümlelere çevrilir. LLM yoktur.
- **İsteğe bağlı LLM arka ucu** (varsayılan kapalı, `ADAPT_EXPLAIN_LLM=1` ve kullanıcının kendi Anthropic kimlik bilgisi gerekir): yalnız **sayılar ve etiketler** gönderilir (görüntü, dosya yolu, kişisel bilgi gönderilmez). Çıktı yalnız metindir; kararı, durumu, yönlendirmeyi değiştiremez. Hata veya erişim yoksa şablona düşülür. Bu, DEC-005/DEC-011'in "LLM karar döngüsünde yok" kuralını bozmaz: LLM'in çıktısı hiçbir karara girdi olmaz.
- Doğruluk iddiası yoktur; literatürdeki görsel-dil modelleri (ör. AnomalyGPT) yalnız bağlam olarak anılır, bu projede ölçülmez.

## 4. Ajan sayısını sadeleştirme

- **Ölçüt (ölçümden önce):** bir rol "iş yapan" sayılır, eğer ablasyon ve hata enjeksiyonu vakalarında ya da mevcut kapı testlerinde (imza/izin/şema reddi) en az biri olduysa: (i) zinciri durdurdu, (ii) yönlendirmeyi veya kararı değiştiren bir uyarı/çıktı verdi, (iii) karar için gerekli bir sayı üretti (skor, eşik, banka, ısı haritası), (iv) bir mesajı reddetti. Hiçbirini yapmayan rol, işini yapan bir rolle **birleştirilmeye adaydır**.
- **Uygulama sınırı:** birleştirme, rolün yeteneğini (etiketini) var olan bir role taşımakla yapılır; zincirin adımları, imzalı mesajlar ve Hakem denetimi aynı kalır. Ofis görünümündeki rol sayısı yeni sayıya iner ve tezde "30 rol → N ölçülmüş ajan" olarak yazılır. Birleştirme testleri bozuyorsa ya da bir kapıyı zayıflatıyorsa uygulanmaz ve bu açıkça yazılır.

## Çıktılar

- `reports/agents/ablation.json`, `docs/results/agent_ablation.md` (ablasyon + hata enjeksiyonu tablosu + rol etkinliği)
- `reports/agents/learned_router.json`, `docs/results/learned_router.md`
- Vaka görünümünde açıklama alanı; isteğe bağlı LLM arka ucu
- Sadeleştirme sonucu bu belgenin sonuna "Sonuç" olarak eklenir.

## Sonuç (13 Aralık 2026, ölçümden sonra eklendi)

**1. Ablasyon** ([agent_ablation.md](../results/agent_ablation.md)):
- Temiz vakalarda doğruluk iki kolda aynı: %97,5 (39/40). Ajanlar doğruluk kazandırmıyor. Kurala göre katkı **denetlenebilirlik ve güvenlik** olarak yazılır.
- 50 hatalı vakada düz hat 45 uyarısız karar verdi, 5'inde çöktü. Ajan zinciri 41/50'yi yakaladı.
  - 25 vakayı hata koduyla durdurdu: bozuk, değiştirilmiş ve küçültülmüş dosyalarda Bütünlük Denetçisi; final test ve split dışı kaynakta Split Bekçisi.
  - Kalan yakalananlar uyarı alıp insana gitti.
- Bedel: vaka başına ortanca süre 0,10 sn → 1,03 sn.

**R1b (§1.5) uygulandı.** Geliştirme verisinde otomatik oranı 0,0 puan düşürdü; sınır 2 puandı. Hata enjeksiyonunda yakalananlar 34/50'den 41/50'ye çıktı. Temiz vakalarda otomatik karar 22/40'ta kaldı.

**Kalan açık (eşik değiştirilmedi):**
- Karanlık, parlak ve düşük kontrastlı görüntülerin bir kısmı kalite uyarı eşiğine ulaşmıyor: sırasıyla 2/5, 3/5 ve 2/5 yakalanmadı.
- Fındık ve vidada yakın tekrar ölçüsü güvenilir değil.

**2. Öğrenen yönlendirici** ([learned_router.md](../results/learned_router.md)), `dev_confirm`:

| Yönlendirici | Otomatik karar | Otomatik doğruluk | İnsana giden v3 hatası |
|---|---|---|---|
| Lojistik regresyon | %77,5 | %98,9 | 11/14 |
| R1 (kural) | %40,9 | %99,3 | 13/14 |

- Lojistik regresyon kuralı geçemedi: daha fazla vakayı otomatik geçirdi ama 2 hatayı daha kaçırdı. Ürün kuralı R1(b) kaldı.
- Karar ağacı hiçbir eşikte R1'in otomatik doğruluğunu tutturamadı. Öğrendiği tek kural, bandın eşik altındaki yarısı (oran 0,84–1,00).

**3. Açıklama ajanı:**
- Vaka ayrıntısında `explanation` alanı (şablon, LLM yok) ve isteğe bağlı LLM ucu eklendi.
- LLM ucu varsayılan olarak kapalı ve kararı, durumu, yönlendirmeyi değiştirmez; bu testle doğrulandı.

**4. Sadeleştirme: 30 → 28 rol.**
- **Ölçüt dışı kalan iki rol** birleştirildi:
  - Kuyruk Sorumlusu yalnız işi sahiplenme kaydı tutuyordu; Koordinatör'e katıldı.
  - Bakım Danışmanı yalnız öneri metni yazıyordu; Raporlayıcı'ya katıldı.
- **Kalan roller ölçütlerden en az birini sağlıyor:**
  - Zinciri durdurdu: Bütünlük Denetçisi, Split Bekçisi.
  - Yönlendirmeyi değiştirdi: Kalite Ölçümcüsü, Tekrar Avcısı, Veri Uzmanı, Hata Analisti, Denetçi, Yönlendirici, Hakem.
  - Karar için sayı üretti: Banka, Özellik, Eşleştirici, Isı Haritası, Görsel Analist.
  - Mesaj reddetti (imza/izin testleri): Şema Kapısı, İzin Kapısı.
  - Kampanyalarda gerçek iş yapıyor: Bütçe, Lineage, Raporlayıcı, Oturum ve deney rolleri. Bütçe Sorumlusu vaka zincirinde hiç reddetmedi; sınır, vakadaki en fazla 4 ek adımın üstünde. Kampanyada gerçek bütçeyi saydığı için kaldı.
- **Değişmeyenler:** adımlar, imzalı mesajlar ve Hakem denetimi aynı. Departman alt sınırı 6'dan 5'e indi.

