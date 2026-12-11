# Ön İşleme, Girdi Boyutu ve Veri Artırma

Güncelleme: 2026-12-11T11:47:12+00:00. Üreten: `scripts/preprocessing_ablation.py`; ön işleme kodu `src/adapt_vision/vision/preprocessing.py`, ayarlar `configs/preprocessing/`.

## 1. Veri hazır mı geldi?

MVTec AD **ham görüntüler** olarak gelir: 700–1024 piksel kare PNG dosyaları (çoğu RGB; ızgara, vida, fermuar gri). Hazır bir ön işleme hattı içermez. Hazır gelen yalnız resmî **train/test ayrımı** ve kusurlu test görüntülerinin **piksel maskeleridir**. Geri kalan her adım bu projede eklendi.

| Adım | Hazır mı geldi? | Kim ekledi | Neden | Etkin modelde (v3.2) |
|---|---|---|---|---|
| Train / test ayrımı | ✅ Hazır (MVTec) | — | Veri setinin resmî bölümü | Kullanıldı |
| Kusur maskeleri | ✅ Hazır (MVTec) | — | Piksel metrikleri ve ısı haritası doğrulaması | Kullanıldı |
| Train / dev_search / dev_confirm / final_test bölmesi, grup kilidi | ❌ | Bu proje (DEC-003, `split_v1`) | Eşik seçimi, rapor ve final ayrı olsun; sızıntı olmasın (SHA-256 grup) | Açık |
| Veri sağlığı (bozuk dosya, boyut, tekrar, çakışma) | ❌ | Bu proje (`data/health.py`) | Bozuk veya yinelenen görüntü deneye girmesin | Açık |
| RGB'ye çevirme | ❌ | Bu proje | Gri görüntüler 3 kanala çoğaltılır; omurga 3 kanal ister | Açık (her zaman) |
| Kenar doldurma (kareye tamamlama) | ❌ | Bu proje | Kare olmayan görüntüde en-boy oranını korur | Kapalı: MVTec zaten kare |
| Merkez kırpma | ❌ | Bu proje | Arka plan kenarını atar | Kapalı: kenardaki kusurları kesebilir (ör. ızgara kenarında yapışkan) |
| Yeniden boyutlandırma | ❌ | Bu proje | Sabit girdi boyutu; çözünürlük–hız dengesi (§2) | Açık: 256 × 256 bilineer |
| ImageNet normalizasyonu | ❌ | Bu proje | Omurga (WideResNet-50-2) ImageNet istatistikleriyle eğitildi | Açık |
| Veri artırma (yalnız bellek bankası) | ❌ | Bu proje | Az sağlam örnekle bankanın çeşitliliğini artırma (§3) | Kapalı (ablasyon) |
| Isı haritası yumuşatma (σ = 4) ve büyütme | ❌ | Bu proje | Gösterim ve piksel metrikleri; skoru etkilemez | Açık |

Her adım `configs/preprocessing/patchcore_v3.json` içinde `enabled` ile açılıp kapanır. Varsayılan ayar, etkin modelin ön işlemesini **bit bit** üretir (test: `tests/unit/test_preprocessing.py`); bu yüzden önceki bütün sonuçlar ve önbellekteki bankalar geçerlidir.

![Ön işleme: önce ve sonra](figures/preprocessing_steps.png)

## 2. Girdi boyutu ablasyonu: 224 / 256 / 320 / 448

dev_confirm (ayarlamada kullanılmadı) üzerinde AUROC ve F1 (eşik dev_search'te Youden); ms/görüntü özellik çıkarma + en yakın komşu araması, işlemci (Intel Core Ultra 7 155H), önbelleksiz ilk ölçüm. Ürünler: DEC-010'un 6 ürünü. 224–320 DEC-010 aday aramasından (aynı ölçüm kodu), 448 bu ablasyonda ölçüldü.

| Boyut | Kapsül | Fayans | Fermuar | Vida | Hap | Ahşap | **Ort. AUROC** | **Ort. F1** | **ms/görüntü** |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| **224** | 0,962 / 0,955 | 1,000 / 1,000 | 1,000 / 1,000 | 0,950 / 0,917 | 0,907 / 0,926 | 1,000 / 1,000 | **0,970** | **0,966** | **194** |
| **256** (etkin) | 0,971 / 0,977 | 1,000 / 1,000 | 1,000 / 1,000 | 0,985 / 0,960 | 0,914 / 0,926 | 0,979 / 0,957 | **0,975** | **0,970** | **250** |
| **320** | 1,000 / 0,977 | 1,000 / 1,000 | 1,000 / 1,000 | 0,995 / 0,980 | 0,979 / 0,926 | 0,979 / 0,917 | **0,992** | **0,967** | **336** |
| **448** | 1,000 / 0,977 | 1,000 / 1,000 | 1,000 / 1,000 | 1,000 / 0,962 | 0,936 / 0,926 | 0,979 / 0,917 | **0,986** | **0,963** | **653** |

Hücreler: AUROC / F1 (dev_confirm).

- **448, 256'ya göre:** ortalama AUROC +0,011, F1 -0,006, süre 2,6×.
- **En yüksek ortalama AUROC 320'de** (0,992, süre 256'nın 1,3 katı); 448 ondan iyi değil. Çözünürlük ince kusurlu ürünlerde (vida, kapsül) AUROC'u belirgin artırıyor; hapta 448, 320'nin altında kalıyor. Yani 'büyük her zaman iyi' değil, ürüne bağlı ve tekdüze olmayan bir etki var.
- **F1 neredeyse sabit** (0,963–0,970): AUROC sıralama gücünü ölçer, F1 ise dev_search'te seçilen tek eşiğe bağlıdır; az sağlam örnekli geliştirme setinde eşik seçimi, çözünürlüğün kazandırdığını F1'e tam yansıtmıyor.
- Literatür (PatchCore'un az örnekli rejim için optimizasyonu) 448 × 448 girdi, görüntü başına 8 artırma ve 12.544'lük çekirdek kümeyi en iyi ayar buldu. Bu tablo aynı soruya kendi verimizle cevaptır; çekirdek küme kuralı (%10, en fazla 20.000) bütün boyutlarda aynı tutuldu.
- Etkin model 256'da kalıyor: DEC-010'un ön kayıtlı kuralı (en yüksek ortalamaya 0,005'ten yakın en hızlı aday) dev_search ile seçti; bu ablasyon modeli değiştirmez. Daha büyük boyuta geçmek yeni bir ön kayıt ve yeni bir test bölmesi gerektirir.

## 3. Veri artırma: yalnız bellek bankası, yalnız yönü önemsiz ürünler

Döndürme / çevirme yalnız **bellek bankasına** (sağlam train görüntülerine) eklenir; skorlanan görüntüye ve eşik referansına uygulanmaz. Kural: dönüşümden geçmiş sağlam görüntü hâlâ gerçekçi bir sağlam görüntü olmalı ve hiçbir kusur türünü normal göstermemeli.

| Ürün | Dönüşümler | Gerekçe |
|---|---|---|
| Ahşap | hflip, vflip, rot180 | Ahşabın lifi dikey: çevirme ve 180° lif yönünü korur; 90° yatay lif üretir, gerçek veride yok. |
| Deri | hflip, vflip, rot90 | Deri gözenek dokusu yönsüz. |
| Fayans | hflip, vflip, rot90 | Fayans benek deseni yönsüz. |
| Fındık | rot90, rot180, rot270 | Fındık her yönde duruyor (veride zaten döner); çevirme ayna görüntüsü üretir, eklenmez. |
| Halı | hflip, vflip, rot90 | Dokuma halı dokusu yönsüz; döndürülmüş / çevrilmiş halı hâlâ sağlam halıdır. |
| Izgara | hflip, vflip, rot180 | Izgara çapraz desenli: çevirme ve 180° desenin kendisini verir; 90° desen yönünü değiştirebileceği için eklenmez. |
| Şişe | hflip, vflip, rot90 | Şişe ağzı tepeden çekilmiş, dönel simetrik. |
| Diş fırçası | **yok** | Fırça hep dikey ve sap aşağıda çekilmiş; dönmüş fırça gerçek veride yok. Artırma yok. |
| Fermuar | **yok** | Fermuar hep dikey çekilmiş; dönmüş fermuar gerçek veride yok. Artırma yok. |
| Hap | **yok** | 'FF' baskısı yönlü; 'faulty_imprint' ve 'pill_type' baskı / görünüşe bağlı. Artırma yok. |
| Kablo | **yok** | Üç telin renk sırası sabit; döndürme 'cable_swap' kusurunu taklit eder. Artırma yok. |
| Kapsül | **yok** | Kapsülün '500' baskısı ve renk yarıları yönlü; 'faulty_imprint' kusuru baskıya bağlı. Artırma yok. |
| Metal somun | **yok** | Kusur türlerinden biri 'flip' (ters dönmüş somun): çevirme bu kusuru normal gösterir. Artırma yok. |
| Transistör | **yok** | Bacak yönü anlamlı; 'misplaced' (yanlış yerleşim / dönmüş) bir kusur türü. Artırma yok. |
| Vida | **yok** | Vida yönlü bir nesne (baş, boyun, diş sırası); kusurlar konuma bağlı (üst diş, yan diş). Artırma yok. |

**Vida ve transistör neden yok?** İkisi de yönlü nesne: vidanın baş–boyun–diş sırası, transistörün bacak yönü anlamlıdır ve kusur türleri konuma bağlıdır (vida: üst diş / yan diş; transistör: yanlış yerleşim). Döndürülmüş bir transistör 'misplaced' kusurunun kendisidir; bunu bankaya 'normal' diye koymak modele o kusuru normal saymayı öğretir. Aynı nedenle metal somunda (kusur türü 'flip'), kabloda (renk sırası, 'cable_swap') ve baskılı ürünlerde (kapsül, hap) artırma yoktur.

### Etkisi (dev_confirm, pc256)

| Ürün | Dönüşümler | Banka görüntüsü × | AUROC artırmasız → artırmalı | F1 artırmasız → artırmalı |
|---|---|---:|---|---|
| Ahşap | hflip, vflip, rot180 | 4 | 0,979 → 1,000 (+0,021) | 0,957 → 1,000 (+0,043) |
| Deri | hflip, vflip, rot90 | 4 | 1,000 → 1,000 (=) | 1,000 → 1,000 (=) |
| Fayans | hflip, vflip, rot90 | 4 | 1,000 → 1,000 (=) | 1,000 → 1,000 (=) |
| Fındık | rot90, rot180, rot270 | 4 | 1,000 → 1,000 (=) | 1,000 → 1,000 (=) |
| Halı | hflip, vflip, rot90 | 4 | 1,000 → 1,000 (=) | 0,971 → 1,000 (+0,029) |
| Izgara | hflip, vflip, rot180 | 4 | 0,975 → 0,950 (-0,025) | 0,947 → 0,947 (=) |
| Şişe | hflip, vflip, rot90 | 4 | 1,000 → 1,000 (=) | 1,000 → 1,000 (=) |

Ortalama değişim (7 ürün): AUROC -0,001, F1 +0,010. dev_confirm küçük bir bölmedir (ürün başına 8–33 görüntü); küçük farklar gürültü sınırındadır.

- **Yardım ettiği yer:** ahşap (AUROC +0,021, F1 +0,043) ve halı (F1 +0,029). Lif yönünü koruyan çevirmeler ve yönsüz dokunun döndürülmesi, az sayıdaki sağlam örneğin göstermediği ama gerçekte normal olan varyasyonları bankaya ekliyor; sınırdaki sağlam görüntüler artık 'normalden farklı' görünmüyor.
- **Zarar verdiği yer:** ızgara (AUROC −0,025). Olası açıklama (ölçülmedi, görsel incelemeye dayanır): ızgara görüntülerinde perspektif ve ışık gradyanı var; çevirme / 180° bu gradyanı ters çevirerek gerçek veride olmayan 'sağlam' örnekler üretiyor ve bazı kusurların mesafesi küçülüyor. Kuralımız ('dönüşümden geçmiş sağlam görüntü hâlâ gerçekçi olmalı') ızgarada tam sağlanmıyor: desen simetrik ama aydınlatma değil.
- **Etkisiz olduğu yer:** şişe, deri, fayans, fındık zaten 1,000'de; artırmanın kazandıracağı bir şey yok.
- **Bedel:** banka 4 kat görüntüyle kuruluyor; kurulum süresi ürün başına ~6–12 dakika (artırmasız ~1,5–3).
- **Karar:** Artırma etkin modele eklenmedi. Fayda ürüne bağlı ve dev_confirm küçük; etkin modele almak yeni bir ön kayıt ve yeni bir test bölmesi gerektirir. Gelecek çalışma için aday: ahşap ve halıda artırma, ızgarada yok.
