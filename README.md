# ADAPT-Vision AI

[![CI](https://github.com/cansukalkan/adapt-vision-ai/actions/workflows/ci.yml/badge.svg)](https://github.com/cansukalkan/adapt-vision-ai/actions/workflows/ci.yml)

**Veri Farkındalıklı Çok Ajanlı Yapay Zekâ ile Endüstriyel Görsel Anomali Tespitinde Adaptif Deney Planlama ve Güvenilir Veri Yönetimi**
*Data-Aware Multi-Agent Adaptive Experimentation and Reliable Data Management for Industrial Visual Anomaly Detection*

Bu depo bir bitirme tezi prototipidir.

![Ajanlar: 5 departman × 6 ajan; gerçek bir vakada ajanlar sırayla çalışıyor](releases/sprint-04/screenshots/05-yeniden-baglanma-2-tamamlandi.png)

![Deneyler: kampanya sonuçları, kalite–maliyet eğrisi, veri sağlığı ve 60 dakikalık oturum](releases/sprint-03/screenshots/01-deneyler.png)

## Bu proje ne yapıyor? (kısaca)

1. **Fotoğrafa bakar:** Fabrika parçalarının fotoğraflarında olağan dışı izleri (çatlak, büküntü, çizik gibi **anomalileri**) bulur ve nerede olduklarını bir ısı haritasıyla gösterir.
2. **Kararı insana bırakır:** Sistem "bu parça bozuk" demez; "şurası incelenmeli" der. Son kararı yetkili kişi verir.
3. **Kendi deneylerini akıllıca seçer:** Sistemin kalitesi iki yoldan artırılabilir: veriyi düzeltmek (ör. bulanık görüntüleri temizlemek) ya da modeli ayarlamak. Bilgisayar zamanı sınırlıdır. Tezin önerdiği **D-BADE** yöntemi, bu bütçe içinde bir sonraki deneyin hangisi olacağını seçer.
4. **Ne yaptığını gösterir:** **Ajanlar** sekmesinde, sistemin içindeki rolleri (**ajanları**) departmanlara ayrılmış bir **3D ofiste** çalışırken görürsün: biri işini bitirince dosyayı yürüyerek bir sonrakine götürür. Her hareket, backend'in kaydettiği gerçek bir olaydan gelir.

> **Önemli sınırlar:** Anomali skoru bir arıza olasılığı değildir. Görüntüdeki çatlak benzeri bir iz, parçanın arızalanacağını kanıtlamaz. Sistem bakım emri vermez, yalnız inceleme önerir (needs §2.1).

## Şu an ne çalışıyor? (Sprint 6 — proje tamamlandı)

Uygulamanın dört bölümü (sekmesi) var:

| Bölüm | Adres | Ne yapılır? |
|---|---|---|
| **Muayene** | http://127.0.0.1:8000 | 112 görüntülük galeriden (15 ürün, her üründe 7–9 görüntü; ilk 4 üründe her kusur türü, diğerlerinde 2 sağlam + 5 kusurlu; ürün/durum filtresiyle) görüntü seç, vaka aç. Sonuç gelince büyük orijinal görüntü ve ısı haritası, altında model kararı + skor ve İnsan Onay Masası; sonra ölçülmüş başarı, kanıt, hakem, rota, kalite ve ajan izi kartları |
| **Ajanlar** | http://127.0.0.1:8000/ajanlar/ | 5 departman × 6 ajanlık 3D modern açık ofiste (beton zemin, şehir manzaralı pencereler, saksı bitkileri, siyah ayaklı ahşap masalarda oturan ajanlar ve bilgisayarları) hangi ajanın çalıştığını ve kime iş devrettiğini canlı izle (3D / düşük güç / 2D liste); kontroller sahnenin üstünde ayrı çubukta |
| **Deneyler** | http://127.0.0.1:8000/deneyler/ | Üstte matris özeti (kampanya, seçici × koşul × seed, D-BADE harcaması, ana sonuç). Çalışma oturumu aç, deney kampanyası başlat, veri sağlığını ve denenen adayları (kalite–maliyet eğrisiyle) gör |
| **Proje** | http://127.0.0.1:8000/proje/ | Bütün çalışma tek sayfada: üstte ana sonuç kutuları, 12 ürünün final dengeli doğruluk grafiği, D-BADE cevabı, mimari, veri bölümleri, 28 ajan, model sürümleri, kararlar |

**Arayüz teması** (Muayene, Deneyler, Proje): siyah #222222 zemin, powder blue #B0E0E6 ana etkileşim, kırmızı #FF2E2E vurgu; Poppins yazı tipi. Renkler tek dosyada değişken olarak tanımlı ([frontend/src/shared/theme.css](frontend/src/shared/theme.css)); metin/zemin çiftleri WCAG AA kontrastını sağlar. Ajanlar sayfası kendi aydınlık ofis temasında kalır.

| Özellik | Durum |
|---|---|
| Vaka açılınca 20'den fazla gerçek ajan adımı çalışır; Yönlendirici duruma göre ek uzman çağırır (standart / kalite / belirsiz / yetersiz kanıt) | ✅ (Sprint 4) |
| Ajan ofisi: 30 rolle başladı, ölçümle 28 role sadeleşti; her rolün ölçülmüş bir işi var ([DEC-006](docs/decisions/DEC-006-thirty-agent-roster.md), [DEC-019](docs/decisions/DEC-019-agent-ablation-preregistration.md)) | ✅ (Sprint 5) |
| Her ajan mesajı şema ve izin kapısından geçer; katalog dışı eylem reddedilir | ✅ (Sprint 4) |
| İnsan Onay Masası: onayla / reddet / ek kanıt iste; karar notuyla kaydedilir | ✅ (Sprint 4) |
| Tarayıcı bağlantısı koparsa kaçırılan olaylar tamamlanır (otomatik testli) | ✅ (Sprint 4) |
| CPU görsel model: MobileNetV3-Small + patch-NN, ısı haritası ve skor | ✅ |
| Ajanlar sekmesi: yürüyerek görev devri, kanıt paneli, anlık olay akışı | ✅ |
| Canlı / gerçek kayıt / sentetik demo modları (rozetlerle ayrılır) | ✅ |
| Ajan süreci çökse bile iş kaldığı yerden sürer; bitmiş adımlar tekrar yapılmaz | ✅ |
| Vakaların PostgreSQL'de kalıcı saklanması, veri setinin parmak izi manifestiyle doğrulanması | ✅ (Sprint 1) |
| Split kilitli; final test görüntülerine araştırma kodu erişemez | ✅ |
| Ölçülmüş başarı (capsule AUROC 0,852; klasik referans 0,706), Muayene ekranında gösterilir | ✅ |
| Tek komutla Docker demosu | ✅ |
| Veri sağlığı taraması: bozuk/yanlış boyutlu/karanlık/bulanık görüntü, yakın tekrar, bölümler arası çakışma, karantina | ✅ (Sprint 3) |
| Deney kampanyası: 3 seçici (sabit / rastgele / kural), 6 eylemlik katalog, önceden yazılmış kabul kapısı ve bütçe | ✅ (Sprint 3) |
| 60 dakikalık çalışma oturumu: 55. dakikadan sonra yeni deney yok, yarım kalan kampanya sonraki oturumda sürer | ✅ (Sprint 3) |
| Yedek alma ve boş veri tabanına geri yükleme doğrulaması | ✅ (Sprint 3) |
| D-BADE deney seçimi, ön kayıtlı 72 kampanyalık matris, karar gerekçesi paneli (sonuç: belirsiz, [bulgular](docs/results/s5_findings.md)) | ✅ (Sprint 5) |
| Final değerlendirme bir kez yapıldı ([final bulgular](docs/results/final_findings.md)): muayene modeli capsule 0,842 · tile 0,909 · zipper 0,784 AUROC; D-BADE final testte de sabit sıradan iyi değil | ✅ (Sprint 6) |
| Hash doğrulamalı model geri dönüşü, boş önbellekle yeniden üretim, temiz Docker kurulumu | ✅ (Sprint 6) |
| Muayene modeli v3 (PatchCore 256): vida / hap / ahşap final dengeli doğruluk %91,7 / %90,6 / %97,8; vaka ekranında model kararı ve ölçülmüş başarı ([final_v3](docs/results/final_v3.md), [DEC-010](docs/decisions/DEC-010-inspection-model-v3-preregistration.md)) | ✅ |
| Mimari bileşenler, LLM'siz ([rehber](docs/architecture_components.md), [DEC-011](docs/decisions/DEC-011-architecture-components-no-llm.md)): MCP sunucusu (`adapt mcp`), A2A ajan kartları ve görev yaşam döngüsü, karma RAG (BM25 + TF-IDF), bağlam önbelleği, JSON Schema sözleşmeleri, Ed25519 imzalı ajan mesajları, görev dağıtım grafı, WebSocket, bağımsız Hakem (DoD) | ✅ |
| **v3 final, 15 ürün (her biri v3 ile bir kez): ortalama AUROC 0,979 · dengeli doğruluk %94,0 · doğruluk %93,6** (final görüntüleri ilk kez açılan 12 ürün: 0,976 / %93,3; kapsül, fayans, fermuar DEC-014 ikinci değerlendirme) ([final_v3_all](docs/results/final_v3_all.md), [model kartı](docs/model_card.md)) | ✅ |
| Genişletilmiş metrikler ([metrics_extended](docs/results/metrics_extended.md)): final 15 ürün toplamı kesinlik %98,3 · duyarlılık %94,8 · F1 0,966 · AUPR 0,992 (kayıtlı skorlardan, final yeniden açılmadan); piksel düzeyi dev_confirm P-AUROC 0,979 · AUPRO 0,924. Muayene ve Proje sekmelerinde karışıklık matrisi kartı | ✅ |
| Görsel analiz ([visual_analysis](docs/results/visual_analysis.md)): 15 ürünlük sağlam / kusurlu / maske / ısı haritası ızgarası, kusur türüne göre yakalama oranı, en iyi 3 ve en kötü 3 vaka yorumu; Proje sekmesinde | ✅ |
| Ön işleme ([preprocessing](docs/results/preprocessing.md)): veri ham geldi (hazır olan yalnız train/test ayrımı ve maskeler); RGB, yeniden boyutlandırma, ImageNet normalizasyonu, isteğe bağlı kenar doldurma ve merkez kırpma tek modülde, her adım aç/kapa. Boyut ablasyonu 224/256/320/448 (dev_confirm ort. AUROC 0,970 / 0,975 / 0,992 / 0,986; 448 2,6 kat yavaş). Bellek bankası artırması yalnız yönsüz ürünlerde (ahşap, halıda yardım; ızgarada gerileme; etkin modelde yok) | ✅ |
| **D-BADE genişletilmiş deney** ([bulgular](docs/results/dbade_v2_findings.md), [DEC-015](docs/decisions/DEC-015-dbade-expanded-matrix-preregistration.md)): ön kayıtlı, 4 ürün × 16 koşul × 5 seed × 8 seçici = 2.560 kampanya. AUC_norm'da D-BADE sabit sıradan +0,022 [+0,017, +0,027], rastgeleden +0,013, kuraldan +0,010 iyi (Holm p < 0,001); kazanç yarı bütçeyle iyileşmeden geliyor, bütçe sonundaki AUROC farkı anlamlı değil. İlk deneyin (v1, 9 hücre) olumsuz sonucu raporda duruyor | ✅ |
| Bozulma şiddeti eğrisi ([robustness](docs/results/robustness.md)): v3, 15 ürün, 5 bozulma türü × 3 şiddet, gürültüde 5 seed ort. ± ss. En ağır şiddette AUROC: aydınlatma 0,652 · JPEG 0,836 · bulanıklık 0,890 · kontrast 0,916 · gürültü 0,927 (temiz 0,988); sabit eşik ağır aydınlatmada çöker | ✅ |
| Doğruluk araması ([accuracy_search](docs/results/accuracy_search.md), [DEC-016](docs/decisions/DEC-016-inspection-accuracy-search-preregistration.md)): ön kayıtlı, 21 aday × 15 ürün, yalnız geliştirme verisi. Girdi 320/448, coreset ve k-NN ızgarası, 3 omurgalı ensemble v3'ü dev_search'te en çok 0,003 geçti (0,9917'ye karşı 0,9885). Seçilen 320 / %1 doğrulamada AUROC'u artırdı (0,988 → 0,990) ama dengeli doğruluğu düşürdü; **terfi kuralı sağlanmadı, v3 etkin kaldı**. Kategori başına eşik zaten vardı; EfficientAD gelecek çalışma (GPU) | ✅ |
| **Ek kanıt iste → dönüşüm altında tutarlılık** ([tta_consistency](docs/results/tta_consistency.md)): MVTec AD'de her örnek tek fotoğraf; aynı nesnenin başka açısı yok ve bu açıkça yazılıyor. Ek kanıt istenince ajan görüntünün döndürülmüş, aynalanmış ve yakınlaştırılmış 5–8 kopyasını skorlar, ısı haritalarıyla yan yana gösterir; skor ortalaması, yayılımı ve kaç kopyanın aynı kararı verdiği yazılır. dev_confirm'de hatalı kararların %50'sinde, doğru kararların %19'unda kopyalar tutarsız. Gerçek çok açılı kanıt (Real-IAD, lisans CC BY-NC-SA 4.0) gelecek çalışma ([DEC-017](docs/decisions/DEC-017-real-iad-multiview-evidence-plan.md)) | ✅ |
| İnsan incelemesi: 18 vakada model 18/18 doğru, ürün sahibinin onayı ile uyum %83 ([human_review](docs/results/human_review.md), [rubrik](docs/report_rubric.md)) | ✅ |
| **İnsan döngüde** ([DEC-018](docs/decisions/DEC-018-human-in-the-loop-preregistration.md), [HITL haritası](docs/results/hitl_map.md)): net vaka otomatik karar alır, sınıra yakın (0,85–1,15) ya da modellerin çeliştiği vaka insana gider. dev_confirm'de insan iş yükü %40,9 azaldı, otomatik kararların doğruluğu %99,3, v3'ün 14 hatasından 13'ü insana gitti ([hitl_routing](docs/results/hitl_routing.md)). "Reddet: aslında sağlam" → aday kuyruğu → ikinci onay → bankaya ekleme + eşik + güvenlik kapısı; simülasyonda ölçülebilir kazanç çıkmadı ([feedback_loop](docs/results/feedback_loop.md)). 60 vakalık, 2–3 değerlendiricili kappa çalışması hazır, kararlar bekleniyor ([rater_study](docs/results/rater_study.md)) | ✅ |
| **Ajanların ölçülmüş katkısı** ([DEC-019](docs/decisions/DEC-019-agent-ablation-preregistration.md)): aynı 90 vaka düz hatla ve ajan zinciriyle çalıştırıldı. Doğruluk aynı (%97,5); katkı güvenlikte: 50 kasıtlı hatalı vakanın 41'ini ajanlar yakaladı (bozuk/değiştirilmiş dosya, final test sızıntısı, aşırı karanlık/parlak, bulanık, eğitim kopyası), düz hat hiçbirini ([agent_ablation](docs/results/agent_ablation.md)). Öğrenen yönlendirici (lojistik regresyon / karar ağacı) kurallı yönlendiriciyi geçemedi ([learned_router](docs/results/learned_router.md)). Vaka ekranında kararı değiştirmeyen Türkçe açıklama; LLM'li sürüm isteğe bağlı ve kapalı. Ölçümde iş yapmayan 2 rol birleşti: 30 → 28 ajan | ✅ |
| **Garantili yönlendirme ve güvenlik kıyası** ([DEC-020](docs/decisions/DEC-020-certified-routing-and-safety-benchmark-preregistration.md)): otomatik kararların hatası için istatistiksel garanti (Learn then Test). %1 / %95 hedefi bu veriyle verilemedi, sistem güvenli tarafta kalıyor; gereken veri en az 299 hatasız otomatik karar ([certified_router](docs/results/certified_router.md)). Güvenli Muayene Kıyası GMK-1: sessiz hata oranı yalın hatta %90, ajan zincirinde %18 ([safety_benchmark](docs/results/safety_benchmark.md), manifest `benchmarks/gmk1/`) | ✅ |
| **Literatür ve konumlandırma** ([literature_matrix](docs/literature_matrix.md)): PaDiM, PatchCore, SimpleNet, EfficientAD, AnomalyGPT, AutoIAD, IndusAgent ve bu tez tek tabloda (yıl, eğitim, GPU, I-AUROC, P-AUROC, ajan, insan onayı); her sayı makalenin kendisinden. Veri setleri: MVTec AD, VisA, MVTec LOCO, Real-IAD. Doğrulukta en iyi iddiası yok (final %97,9; klasik yöntemler %99 üstü); iddia güvenilirlik, tekrarlanabilirlik ve düşük maliyet (CPU, eğitimsiz, deterministik ajanlar, kilitli final, insan onayı) | ✅ |
| **Görüntü Bekçisi ve Kendini Kanıtlayan Sistem** ([DEC-021](docs/decisions/DEC-021-image-guard-and-self-certifying-system-preregistration.md)): eğitimsiz Mahalanobis bekçisi GMK-1'de sessiz hatayı %18'den %0'a indirdi, ön kayıtlı kuralı küçük farkla geçemedi, ürün sahibi kararıyla ürüne alındı; yönlendirme R1d ([DEC-022](docs/decisions/DEC-022-image-guard-deployment-owner-decision.md), [image_guard](docs/results/image_guard.md)). Rastgele denetim + e-süreci: %1 / %95 garantisine kullanımda ulaşılır; bugün 479 hatasız denetim gerekli, Muayene sayfasında garanti kartı ([self_certification](docs/results/self_certification.md)) | ✅ |
| **Dış değerlendirme sonrası eklemeler** (22 Aralık 2026): güven aralıkları ve MCC ([metrics_ci](docs/results/metrics_ci.md); MCC 0,880 [0,847; 0,915]); ikinci model karşılaştırması, PatchCore PaDiM'den +0,090 [+0,057; +0,125] iyi ([DEC-023](docs/decisions/DEC-023-padim-comparison-preregistration.md), [padim_comparison](docs/results/padim_comparison.md)); D-BADE ile klasik yöntemler ([dbade_vs_classical](docs/results/dbade_vs_classical.md)); ajan başına süre ve hata oranı ([agent_metrics](docs/results/agent_metrics.md)); canlılık/hazırlık uçları, JSON log, isteğe bağlı API anahtarı ve istek sınırı; ölçeklenme planı ([scaling_plan](docs/scaling_plan.md)) | ✅ |
| Testler: 384 Python + 33 arayüz testi geçiyor; satır kapsamı %80; her gönderide GitHub Actions'ta otomatik (CI) | ✅ |
| Kaynaklı kanıt: rapordaki her iddia ya ölçülen sonuca ya da lisanslı bir pasaja dayanır; dayanağı yoksa "kanıt yok" yazar | ✅ (Sprint 5) |

Bütün plan: [Sprint takvimi](#sprint-takvimi).

## En kolay yol: tek komutla Docker demosu

Yalnız [Docker Desktop](https://www.docker.com/products/docker-desktop/) gerekir. Veri seti `data/raw/mvtec_ad/` klasöründe olmalıdır.

```powershell
docker compose --profile demo up -d --build
```

İlk derleme birkaç dakika sürer (bu bilgisayarda 5,5 dk). İki imaj oluşur: torch'suz API imajı (1,1 GB) ve ajan süreci imajı (3,5 GB). Sonra **http://127.0.0.1:8000** adresini aç. Veri tabanı, sunucu ve ajan süreci container'larda çalışır; ham veri container'a salt-okunur bağlanır.

- Kapatmak: `docker compose --profile demo stop` (veriler korunur)
- Yeniden açmak: `docker compose --profile demo start`

> Docker demosu açıkken aşağıdaki yerel `adapt serve` komutunu çalıştırma; ikisi de 8000 portunu kullanır.

## Kurulum (ilk sefer, geliştirme için)

**Gerekenler:** Windows 10/11, [Docker Desktop](https://www.docker.com/products/docker-desktop/), [uv](https://docs.astral.sh/uv/) (Python araç yöneticisi), [Node.js 20+](https://nodejs.org/) ve Git.

PowerShell'de proje klasöründe çalıştır:

```powershell
# 1) Ayar dosyasını oluştur (içindeki parolalar yalnız yerel geliştirme içindir)
Copy-Item .env.example .env

# 2) Python ortamını OneDrive DIŞINDA tut (OneDrive sanal ortam dosyalarını bozabilir)
$env:UV_PROJECT_ENVIRONMENT = "$env:USERPROFILE\.venvs\adapt-vision-v3"
uv sync

# 3) Veri tabanını başlat (Docker Desktop açık olmalı)
docker compose up -d db

# 4) Tabloları oluştur ve demo görüntülerini kaydet
uv run adapt db upgrade
uv run adapt db seed          # 6 demo görüntüsü + 29 galeri görüntüsü

# 5) Arayüzü derle
cd frontend; npm install; npm run build; cd ..
```

**Veri seti:** MVTec AD, `data/raw/mvtec_ad/` klasöründe durur. Boyutu nedeniyle git'e girmez; OneDrive'da yedeklenir. Klasörün sağlam olduğunu kontrol etmek için:

```powershell
uv run adapt data verify
```

Ayrıntılar: [veri kartı](docs/data_card.md).

## Her gün kullanım

Üç parça çalışır: **veri tabanı**, **sunucu** (API + arayüz) ve **ajan süreci** (worker; ajanların asıl işi yaptığı program). İki PowerShell penceresi aç:

```powershell
# 1. pencere
$env:UV_PROJECT_ENVIRONMENT = "$env:USERPROFILE\.venvs\adapt-vision-v3"
docker compose up -d db        # veri tabanı
uv run adapt serve             # API + arayüz
```

```powershell
# 2. pencere
$env:UV_PROJECT_ENVIRONMENT = "$env:USERPROFILE\.venvs\adapt-vision-v3"
uv run adapt worker            # ajan süreci
```

Tarayıcıda **http://127.0.0.1:8000** adresini aç. Ajan süreci kapalıysa sayfanın üstünde sarı bir uyarı çıkar ve vakalar sırada bekler.

Kapatmak için:
1. İki terminalde de `Ctrl+C`. Ajan süreci çalışan adımı bitirir ve işi kuyruğa geri bırakır; bir sonraki açılışta iş kaldığı yerden sürer.
2. `docker compose stop`. Veriler silinmez.

> ⚠️ `docker compose down -v` komutu veri tabanını **siler**. Normal kapatmada kullanma.

Demo akışı adım adım: [demo/sprint-03.md](demo/sprint-03.md).

### Deney ve bakım komutları (Sprint 3)

```powershell
uv run adapt data health --category capsule   # veri sağlığı taraması
uv run adapt session start                    # 60 dakikalık çalışma oturumu aç
uv run adapt experiment start --policy rule --condition blur_s1 --seed 0
uv run adapt experiment report                # pilot raporu → docs/results/
uv run adapt protocol status                  # ön kayıtlı protokol dondurulmuş ve sağlam mı?
uv run adapt experiment analyze               # ön kayıtlı matris analizi → docs/results/s5_matrix.md
# Genişletilmiş matris (DEC-015) ayrı veri tabanında: ADAPT_DATABASE_URL=.../adapt_exp ADAPT_PROTOCOL=protocol_v2
uv run adapt experiment matrix --protocol protocol_v2 && uv run python scripts/run_protocol_matrix.py
uv run adapt experiment confirm --protocol protocol_v2   # dev_confirm, bir kez
uv run adapt experiment analyze --protocol protocol_v2 --out docs/results/dbade_v2
uv run python scripts/robustness_curve.py      # bozulma şiddeti eğrisi → docs/results/robustness.md
uv run adapt experiment reproduce             # boş önbellekle yeniden üretim (3 kampanya)
uv run adapt model list                       # muayene modeli sürümleri; promote / rollback
uv run adapt final report                     # final sonuçları (final test bir kez açıldı)
uv run adapt keys init                        # ajan imza anahtarları (git dışında, secrets/)
uv run adapt contracts check                  # sözleşmeler kodla aynı mı
uv run adapt mcp                              # MCP sunucusu (stdio; API açık olmalı)
powershell -ExecutionPolicy Bypass -File scripts/demo_start.ps1   # sunum demosu (ayrı demo veri tabanı)
uv run adapt backup create                    # yedek → backups/<zaman>/ (git dışı)
uv run adapt backup verify                    # yedeği geçici boş veri tabanına yükleyip karşılaştırır
```

## Testler

```powershell
uv run pytest                  # Python testleri (veri tabanı testleri gerçek PostgreSQL'de koşar)
uv run pytest --cov=adapt_vision   # aynısı, kapsam raporuyla
uv run ruff check .            # kod stili
cd frontend; npm test          # arayüz testleri
```

## Proje yapısı

```text
src/adapt_vision/
├── config.py        # ayarlar (.env / ortam değişkenleri)
├── data/            # veri seti: manifest, tarama, kapsam matrisi, split, veri sağlığı, demo örnekleri
├── storage/         # PostgreSQL tabloları, iş kuyruğu, çalışma oturumu, kampanyalar, yedek
├── domain/          # hata kodları ve API veri şemaları
├── office/          # ofis yerleşimi (departmanlar, ajanlar) ve ajan durumu
├── agents/          # kural tabanlı ajanlar ve vaka zinciri
├── vision/          # MobileNetV3 özellikleri, normal banka, ısı haritası
├── experiments/     # bozulma koşulları, aday değerlendirici, seçiciler, kampanya, rapor
├── execution/       # ajan süreci (worker)
└── interfaces/      # komut satırı (adapt) ve HTTP API (FastAPI)
frontend/            # arayüz: Muayene + Ajanlar + Deneyler + Proje (TypeScript + Three.js)
migrations/          # veri tabanı şema sürümleri (Alembic)
configs/             # roller, veri eşlemeleri
manifests/           # veri parmak izleri ve split taslağı
demo/                # lisanslı küçük demo görüntüleri ve demo senaryoları
docs/                # veri kartı, kararlar, pilot raporları, Scrum kayıtları
releases/            # her sprintin sürüm notu, kabul kaydı ve ekran görüntüleri
scripts/             # ekran görüntüsü (sanal ve gerçek zamanlı) ve CPU pilotu betikleri
tests/               # unit · integration (gerçek PostgreSQL)
```

## Sözlük

| Terim | Anlamı |
|---|---|
| Anomali | Normal görüntülerden belirgin biçimde farklı olan bölge (kusur olabilir) |
| Vaka | İncelenmek üzere açılmış bir görüntü kaydı |
| Ajan | Sistemin içinde belli bir işi yapan yazılım rolü (veri uzmanı, görsel analiz uzmanı…) |
| Split | Görüntülerin eğitim, geliştirme ve final test gruplarına ayrılması |
| Final test | Tezin son karşılaştırması için kilitli tutulan, deney sırasında hiç bakılmayan görüntüler |
| SHA-256 | Bir dosyanın içeriğinden hesaplanan parmak izi; dosya değişirse parmak izi de değişir |
| Migration | Veri tabanı tablolarının sürümlü olarak oluşturulması ve güncellenmesi |
| D-BADE | Tezde önerilen, bütçe içinde veri ya da model deneyi seçen yöntem |
| Ajan süreci (worker) | Ajanların işini yapan, arka planda çalışan program (`uv run adapt worker`) |
| Isı haritası | Görüntünün hangi bölgesinin normal örneklerden ne kadar farklı olduğunu renkle gösteren harita |
| AUROC | Rastgele bir kusurlu görüntünün skorunun rastgele bir normal görüntününkinden yüksek olma olasılığı (1 = kusursuz, 0,5 = yazı tura) |
| Normal referans aralığı | Modelin hiç görmediği 10 normal görüntünün aldığı en yüksek skor; yeni skor bununla karşılaştırılır |
| Seçici (B0 / B1 / B6) | Bir sonraki denenecek deneyi seçen yöntem: B0 sabit sıra, B1 rastgele sıra, B6 veri kalitesine bakan kural |
| Kampanya | Bir seçicinin bir koşulda en fazla 4 aday deneyi sırayla denemesi |
| Yönlendirici | Her adımdan sonra hangi uzmanın çağrılacağına kuralla karar veren ajan; çağırmadıklarını gerekçesiyle yazar |
| Yetersiz kanıt | Analizler birbirini tutmadığında sistemin kesin karar üretmeyip ek fotoğraf veya uzman incelemesi istemesi |
| Kabul kapısı | Adayın kabul edilmesi için önceden yazılmış kural: en az +0,005 AUROC kazanım ve temiz görüntülerde en fazla 0,01 düşüş |
| Incumbent | Şu ana kadar kabul edilmiş en iyi yapılandırma; yeni aday buna göre ölçülür |
| Karantina | Sorunlu görüntünün deneylerden dışlanması için tutulan kayıt (dosyanın kendisi taşınmaz) |
| Görev devri (handoff) | Bir ajanın işini bitirip sonucu bir sonraki ajana vermesi; ofiste dosya taşıyarak yürüme olarak görünür |

## Sprint takvimi

6 sprint, her biri 2 hafta. Her sprint sonunda çalışan bir demo teslim edilir (needs §29).

| Sprint | Tarih | Demo ürün | Durum |
|---|---|---|---|
| S1 | 16–29 Kasım 2026 | 3D ofis iskeleti + vaka kaydı | ✅ [sürüm notu](releases/sprint-01/release_notes.md) |
| S2 | 30 Kasım–13 Aralık | Ajanlar bölümü + gerçek ajan zinciri + CPU görsel muayene ([DEC-002](docs/decisions/DEC-002-agents-section-departments.md)) | ✅ [sürüm notu](releases/sprint-02/release_notes.md) |
| S3 | 14–27 Aralık | Veri sağlığı ve deney masası, 60 dakikalık oturum kuralı, yedekleme | ✅ [sürüm notu](releases/sprint-03/release_notes.md) |
| S4 | 28 Aralık–10 Ocak | Gerçek ajanlarla çalışan 30 ajanlık ofis, koşullu yönlendirme (yalnız kural), insan kararı, yeniden bağlanma testleri | ✅ [sürüm notu](releases/sprint-04/release_notes.md) |
| S5 | 11–24 Ocak 2027 | D-BADE araştırma konsolu, ön kayıtlı matris, kaynaklı kanıt | ✅ [sürüm notu](releases/sprint-05/release_notes.md) |
| S6 | 25 Ocak–7 Şubat | Tez ve sunuma hazır bütünleşik ürün, final değerlendirme | ✅ [sürüm notu](releases/sprint-06/release_notes.md) |

Teslim paketi: [docs/delivery_package.md](docs/delivery_package.md) · Tez hazırlığı: [docs/thesis_outline.md](docs/thesis_outline.md) · Gereksinimler: [needs.md](needs.md) · Tasarım: [docs/superpowers/specs](docs/superpowers/specs/2026-11-15-adapt-vision-v3-design.md) · Kararlar: [docs/decisions](docs/decisions/) · Scrum: [docs/scrum](docs/scrum/)

## Veri seti ve lisans

MVTec AD — Bergmann, Fauser, Sattlegger, Steger, CVPR 2019. Lisans: **CC BY-NC-SA 4.0** (ticari olmayan kullanım), [`data/LICENSE-mvtec_ad.txt`](data/LICENSE-mvtec_ad.txt). Demo görüntüleri bu veri setinden atıfla alınmıştır.
