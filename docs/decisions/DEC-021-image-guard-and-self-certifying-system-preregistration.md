# DEC-021: Görüntü Bekçisi ve Kendini Kanıtlayan Sistem (Ön Kayıt)

- **Tarih:** 15 Aralık 2026
- **Durum:** Kabul edildi. Yöntem, eşik kuralları, ölçüler ve ürüne alma kuralları **ölçümden önce** yazıldı ve commit edildi.
- **Karar veren:** Ürün sahibi. Öncelik 10'un devamı: "kullanılan teknoloji açısından değişiklik yapalım … kendimizden bir şey katalım"; seçim "ikisi: bekçi + kanıtlayan".
- **İlgili kararlar:** [DEC-019](DEC-019-agent-ablation-preregistration.md) (R1b, hata enjeksiyonu), [DEC-020](DEC-020-certified-routing-and-safety-benchmark-preregistration.md) (garanti, GMK-1).

## Neden

DEC-020 iki açık bıraktı:

1. **Sessiz hata %18 (9/50).** Kaçanların hepsi iki türden:
   - kötü çekim (karanlık, parlak, düşük kontrast): sabit kalite eşikleri bunları yakalayamadı;
   - eğitim kopyası: piksel tabanlı yakın tekrar ölçüsü fındık ve vidada güvenilir değil.
2. **%1 / %95 garantisi verilemedi.** En az 299 hatasız otomatik karar gerekiyor; laboratuvar verisi yetmiyor.

Bu karar iki yeni bileşen ekler. İkisi de eğitimsizdir, CPU'da çalışır ve karar döngüsünde LLM kullanmaz.

## Genel kural: final test açılmaz

- Bekçi `train` özellikleriyle kurulur, eşiği `dev_search`te belirlenir, değerlendirmesi `dev_confirm` ve GMK-1'de yapılır.
- `final_test` hiçbir biçimde açılmaz.
- GMK-1 vakaları eşik seçiminde kullanılmaz.

## A. Görüntü Bekçisi

### A.1 Ne ölçer?

Görüntünün **bütünü** için iki istatistik hesaplanır. İkisi de PatchCore'un zaten hesapladığı parça özelliklerinden gelir (1024 parça × 512 boyut, önbellekte):

- **Gömme:** parça özelliklerinin ortalaması ve standart sapması yan yana konur (1.024 boyut).
- **Dağılım dışılık (OOD) skoru:** gömmenin, ürünün `train` gömmelerine Mahalanobis uzaklığı.
  - Kovaryans Ledoit–Wolf büzmesiyle kestirilir; boyut, örnek sayısından büyük olduğu için bu gerekli.
  - Soru: "Bu görüntü bu ürünün normal bir çekimine benziyor mu?"
  - Kötü ışık, düşük kontrast, yanlış ürün ya da bozuk görüntü bu skoru büyütür.
- **Ezber skoru:** gömmenin en yakın `train` gömmesine Öklid uzaklığı.
  - Soru: "Bu görüntü bir eğitim görüntüsünün kopyası mı?"
  - Gerçek yeni bir çekim, eğitim görüntülerinin hiçbirine bu kadar yakın olmaz.

### A.2 Eşikler (`dev_search`, 695 görüntü; önceden sabit kural)

- **Ürün içi normalleştirme:** her ürün için `dev_search` görüntülerinin medyan OOD skoru ve medyan ezber uzaklığı hesaplanır. Bir görüntünün oranları, kendi skorunun bu medyana bölümüdür.
- **OOD eşiği M\*:** 695 `dev_search` görüntüsünün OOD oranlarının %99'luk dilimi. Kusurlu ve sağlam görüntüler birlikte kullanılır, çünkü ikisi de gerçek çekimdir. Oran > M\* ise bayrak `ood` olur.
- **Ezber eşiği N\*:** aynı görüntülerin ezber oranlarının %1'lik dilimi. Oran < N\* ise bayrak `memorized` olur.
- **Beklenen yanlış bayrak:** gerçek çekimlerde her bayrak için yaklaşık %1.

### A.3 Ölçümler

1. **`dev_confirm` (342, bir kez):**
   - bayrak oranı (yanlış bayrak, insana giden ek yük);
   - R1b'ye bekçi eklenince (R1d) otomatik oran ve otomatik doğruluk.
2. **GMK-1 (90 vaka):**
   - Bekçi, DEC-019'un türetilmiş görüntülerinde çalıştırılır.
   - R1d durumu: R1b'nin `decided` ya da `warned` vakası bekçiden bayrak alırsa `human` olur. `stopped` vakalar değişmez.
   - Ana ölçü: **sessiz hata oranı** (R1b: %18) ve temiz vakalarda otomatik oran.
3. Hata türüne göre bayrak tablosu.

### A.4 Ürüne alma kuralı

Bekçi ürünün vaka zincirine girer ve yönlendirme R1d olur, eğer aşağıdakilerin üçü de sağlanırsa:

- GMK-1'de sessiz hata R1b'den **kesin olarak düşük**;
- `dev_confirm`de bekçinin insana gönderdiği ek vaka payı ≤ 5 yüzde puan;
- `dev_confirm`de otomatik doğruluk R1b'den düşük değil.

Aksi halde bekçi yalnız ölçüm olarak raporlanır.

## B. Kendini Kanıtlayan Sistem

### B.1 Fikir

Garanti için eksik olan veri, sistem kullanıldıkça toplanır:

- **Rastgele denetim:** otomatik karar alan her vaka, sabit bir olasılıkla (varsayılan %10) insan denetimine seçilir.
  - Seçim, vaka kimliğinin özetiyle (sha256) yapılır; böylece rastgele, tekrarlanabilir ve önceden bilinemez.
  - Karar yine otomatik verilir; denetim sonradan yapılır.
- **Denetim sonucu:** insan "Onayla" derse model doğru, "Reddet" derse model yanlış sayılır. "Ek kanıt" sonuç sayılmaz, bekliyor kalır.
- **Her an geçerli kanıt (e-süreci):**
  - H₀: otomatik kararların hata oranı ≥ α.
  - Her denetim sonucu Xₜ (1 = hata) için kanıt Eₜ = ∏ (1 + λ(α − Xₜ)) ile çarpılır.
  - H₀ altında bu bir süpermartingaldir. Ville eşitsizliği gereği E ≥ 1/δ olduğu anda garanti verilir, ve bu kanıta **her an bakmak** geçerliliği bozmaz.
  - Sabit örneklemli testlerde (DEC-020) sonuca tekrar tekrar bakmak geçersizdir; e-süreci bu yüzden seçildi.
- **Bahis oranları:** üç bileşenin eşit ağırlıklı karışımı, λ = c / (1 − α), c ∈ {0,5; 0,7; 0,9}. E-süreçlerinin ortalaması da bir e-sürecidir.
- **Hedef:** α = %1, δ = %5 (ürün sahibinin hedefi); bant ürünün bandı (dağıtımdaki yönlendirici).

### B.2 Laboratuvar başlangıcı

- Süreç, `dev_confirm`deki otomatik kararlarla başlar. Kullanılan yönlendirici dağıtımdaki yönlendiricidir: A.4 sağlanırsa R1d, sağlanmazsa R1b.
- Sıra tohumla belirlenir (20261215). Ardından üretim denetimleri, inceleme zamanına göre eklenir.
- `dev_search` kullanılmaz, çünkü eşikler onunla seçildi.
- Laboratuvar ve üretim dağılımlarının aynı olduğu varsayılır. Fark varsa yalnız üretim denetimlerinden ayrı bir kanıt da gösterilir.

### B.3 Ürün özellikleri

- Vaka zinciri, otomatik karar alan vakada denetim seçimini kaydeder.
- Vaka listesinde "Rastgele denetim" rozeti gösterilir.
- `GET /api/certification` şunları döner:
  - hedef (α, δ, bant);
  - laboratuvar ve üretim sayıları;
  - kanıt E ve eşik 1/δ;
  - garanti verildi mi;
  - bekleyen denetim sayısı;
  - **"garanti için gereken hatasız denetim sayısı"**.
- Arayüzde bir garanti kartı bu sayıları sade dille gösterir. Örnek: "Garanti için 568 hatasız denetim daha gerekli".

### B.4 Ölçümler ve sınırlar

- Laboratuvar başlangıcından sonra E değeri ve gereken hatasız denetim sayısı raporlanır.
- Simülasyon: `dev_search` ∪ `dev_confirm` otomatik kararlarından iadeli örneklemeyle 1.000 akış (tohumlu). Raporlananlar:
  - garantiye ulaşılan akışların payı;
  - ulaşmak için gereken ortanca denetim sayısı.
- **Geçerlilik denetimi:** hata oranı tam α = %1 olan yapay akışlarda (1.000 akış, 5.000 adım) yanlış garanti oranı δ'yı aşmamalı.
- **Sınır:** Denetime seçilen her vaka incelenmelidir. İnsan yalnız kolay vakaları incelerse kanıt yanlı olur. Arayüz bekleyen denetimleri gösterir; bu, sistemin zorlayamadığı bir varsayımdır.

## Çıktılar

- `src/adapt_vision/vision/image_guard.py`: bekçi.
- `scripts/image_guard_eval.py` → `configs/models/image_guard.json` (eşikler), `reports/agents/image_guard.json`, `docs/results/image_guard.md`.
- `src/adapt_vision/agents/certification.py`: e-süreci, denetim seçimi, durum.
- `scripts/certification_lab.py` → `configs/certification/lab_evidence.json`, `docs/results/self_certification.md`.
- API ve arayüz: garanti kartı, denetim rozeti.
- Sonuç bu dosyanın sonuna "## Sonuç" olarak eklenir.

## Kaynaklar

- Ledoit, O., Wolf, M. (2004). A well-conditioned estimator for large-dimensional covariance matrices. *Journal of Multivariate Analysis*, 88(2).
- Lee, K., Lee, K., Lee, H., Shin, J. (2018). A Simple Unified Framework for Detecting Out-of-Distribution Samples and Adversarial Attacks (Mahalanobis OOD). NeurIPS.
- Waudby-Smith, I., Ramdas, A. (2024). Estimating means of bounded random variables by betting. *JRSS-B*. arXiv:2010.09686.
- Ramdas, A., Grünwald, P., Vovk, V., Shafer, G. (2023). Game-theoretic statistics and safe anytime-valid inference. *Statistical Science*. arXiv:2210.01948.
