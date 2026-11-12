# Deney Protokolü — v0 (TASLAK, dondurulmadı)

**Sürüm:** 0.1 · **Tarih:** 2026-11-10 · **Dondurma hedefi:** Sprint 5 başı (Hafta 9; needs §25)
**Kural:** Bu belgedeki her değişiklik `docs/decisions/` altında `decision_id`, gerekçe, etkilenen gereksinim ve **sonuç görülüp görülmediği** bilgisiyle kaydedilir. Sonuç görüldükten sonra yapılan değişiklikler *keşifsel* olarak etiketlenir (needs §25).

## 1. Araştırma soruları ve hipotezler (needs §3)

| Soru | Hipotez (H1) | Karşılaştırma | Ana ölçüt |
|---|---|---|---|
| RQ1 | Eşit kaynak bütçesinde veri+model eylemlerinin adaptif seçimi (D-BADE) model-only ve sabit karma plana göre daha iyi kalite–maliyet dengesi sağlar | E1, E2, E3, E4 | Final macro image-AUROC; best-so-far kalite–maliyet eğrisi alanı |
| RQ2 | Dinamik uzman aktivasyonu, tüm ajanları her tur çalıştırmaya göre benzer kalitede daha düşük maliyet sağlar | B3, B4, B5, B6 | Toplam maliyet (token + GPU-s) ve kalite farkı |
| RQ3 | Veri kalite sinyalleri karar politikasına yararlı bilgi sağlar | B5 vs. “kalite sinyali yok” ablation | Kalite–maliyet eğrisi alanı |
| RQ4 | Kanıt doğrulayıcı, desteklenmeyen bakım iddialarını azaltır | Doğrulayıcı açık/kapalı | Desteklenmeyen iddia oranı (insan değerlendirmesi) |
| RQ5 | Kontrollü kaymalarda kazanım temiz koşul kalitesi korunarak elde edilir | Temiz / bozulmuş / görülmemiş şiddet | Temiz gerileme ≤ tolerans; bozulmuş koşulda AUROC farkı |

**H0 her soru için:** fark yok veya pratik eşdeğerlik marjı içinde. Olumsuz veya eşit sonuç geçerli tez sonucudur (needs §2.1/7).

## 2. Veri rejimi ve bölme kuralları (needs §5.3)

1. Önce kaynak örnekler gruplanır (parça/oturum/yakın tekrar), sonra bölünür, en son türev üretilir.
2. Bölmeler: `train` (yalnız normal), `dev_search`, `dev_confirm`, `final_test`. Bir grup tek bölmededir; `SplitVersion` doğrulayıcısı ve `SplitGuard` bunu zorunlu kılar (FR-14).
3. MVTec AD resmi test kümesinden geliştirme örneği ayrıldığı için **resmi benchmark protokolünden sapılır**; sonuçlar leaderboard sayılarıyla doğrudan karşılaştırılmaz.
4. Anormal örneklerin geliştirme/final ayrımı deneyden **önce** yapılır; oranlar: **[karar: S2, PB-13]**.
5. Her yöntemin eriştiği etiket ve örnek sayısı raporlanır; anormal etiketli geliştirme kullanıldığı için yöntemler “tam etiketsiz” olarak adlandırılmaz.
6. Normalizasyon, PCA, kalibrasyon yalnız izinli bölmelerde fit edilir.

## 3. Metrikler (needs §11.2, §13)

- **Ana kalite (Q):** geliştirme kategorileri üzerinde macro image-AUROC.
- **Koruma ölçütleri:** pixel-AUROC, AUPRO (FPR ∈ [0, 0,30]), temiz koşul AUROC.
- **Uygulama ayrıntıları (Sprint 3):**
  - Piksel metrikleri, uzun kenarı 256 olan değerlendirme çözünürlüğünde hesaplanır (`evaluation/pixel.py`, `EVAL_SIDE`). Harita bilinear, maske nearest ile küçültülür.
  - AUPRO'da kusur bölgeleri 8-komşulukla belirlenir. Eğri FPR 0,30'a kadar integre edilir ve 0,30'a bölünür.
  - Maskesi olmayan kusurlu görüntüler piksel metriklerine girmez; sayıları raporlanır.
- **AUPRC:** adım fonksiyonlu ortalama kesinlik. Prevalans (pozitif/negatif sayısı) yanında verilir.
- **Güven aralığı:** `group_bootstrap_v1`. Tekrar grubu düzeyinde 2000 yeniden örneklem alınır; yüzdelik %95 aralık raporlanır. Tek sınıflı yeniden örneklemler atlanır ve sayısı raporlanır.
- **Eşikli metrikler:** eşik yalnız `dev_confirm`/kalibrasyon verisinde sabitlenir; testte eşik araması yasaktır.
- **Maliyet vektörü:** `gpu_seconds, cpu_seconds, llm_input_tokens, llm_output_tokens, wall_seconds, storage_bytes, annotation_minutes`; başarısız işler dahil.

## 4. D-BADE kabul ve durma (needs §11.4) — S3 değerleri [DEC-003](decisions/DEC-003-catalog-budget-tolerances.md)

| Parametre | Değer | Karar |
|---|---|---|
| Minimum geliştirme kazanımı | 0,005 AUROC | DEC-003 |
| Temiz koşul gerileme toleransı | ≤ 0,01 mutlak | DEC-003 |
| Lokalizasyon koruması | AUPRO düşüşü ≤ 0,02 | DEC-003 |
| Ardışık kazanımsız deney ile durma | 3 | DEC-003 |
| Politika koşusu (politika × kategori × hedef koşul × seed) başına pahalı fit sınırı | 8 | DEC-003 |
| GPU bütçesi (politika koşusu başına, önbelleksiz sanal maliyet) | 2 GPU-saat | DEC-003 |
| Eylem kataloğu | `actions_v1`, SHA-256 `b5df7964…e8ea`, `configs/action_catalog_v1.json` | DEC-003 |
| EfficientAD eğitim adımı | 10 000 | DEC-003 |
| Kalite sinyali | Göreli drift (hedef ↔ temiz dev) | DEC-004 §1 |
| Hedef skoru Q | Q(clean) temiz AUROC; Q(tür) s1–s2 ortalaması | DEC-004 §2 |
| Token bütçesi | S4 ajan pilotunda ölçülür, S5 dondurmasından önce | DEC-003 §6 (ertelendi) |
| `beta`, `epsilon`, keşif kotası | pilot geliştirme görevinde | S5 başı |
| Rol aktivasyon sınırları | ≤6 rol, ≤2 yeniden analiz, araç başına 1 tekrar | S4 sonu |

## 5. Deney matrisi (needs §12)

- **E ekseni:** E0 (adaptasyon yok), E1 (data-only), E2 (model-only HPO), E3 (sabit karma), E4 (D-BADE).
- **B ekseni (aynı karma katalog):** B0 sabit sıra, B1 random, B2 Optuna/TPE, B3 tek LLM ajanı, B4 statik çok ajan, B5 dinamik çok ajan + D-BADE, B6 kural tabanlı.
- **Kategoriler:** `tile`, `capsule`, `metal_nut` — sonuç görülmeden, veri kartı §4 kuralıyla seçildi ([DEC-001](decisions/DEC-001-category-selection.md)).
- **Modeller:** PatchCore (arama ailesi: E1–E4, B0–B6) ve EfficientAD (E0 referansı + final; arama bütçesine sığmaz). Ayrıntı: DEC-003 §4.
- **Politika koşusu ve baseline politikaları:** E0 ortak başlangıç, aday ve rezerv kuralı, kabul/durma, yeniden oynatma; E0, E1, E2, B0, B1, B2, B6 tanımları: [DEC-004](decisions/DEC-004-policy-run-protocol.md).
- **Koşullar:** temiz; aydınlatma, blur, çözünürlük kaybı × 2 şiddet; görülmemiş şiddet dış dayanıklılık testi.
- **Bozulma kataloğu `corruptions_v1`** (`data/corruptions.py`; sonuç görülmeden sabitlendi; şiddetler model giriş ölçeği 256 px'e göredir):

  | Tür | Şiddet 1 (dev) | Şiddet 2 (dev) | Şiddet 3 (görülmemiş, dış test) |
  |---|---|---|---|
  | Aydınlatma (soldan sağa kazanç rampası) | 0,65→1,00 | 0,45→0,85 | 0,30→0,70 |
  | Blur (Gauss σ, 256 px ölçeğinde) | 1,0 | 2,0 | 3,5 |
  | Çözünürlük kaybı (efektif uzun kenar) | 128 px | 64 px | 40 px |

  Bozulmalar yalnız değerlendirme görüntülerine uygulanır ve geometriyi değiştirmez; maskeler aynen kullanılır. Türev görüntü `TransformRun` ile parent'a bağlanır ve aynı grup kimliğini taşır. Şiddet 3, `require_dev` ile geliştirmede engellenir.
- **Seed:** ≥3 (kaynak uygunsa 5).
- Ortak koşullar tek yürütüm (E3≡B0, E4≡B5); deney sayısı şişirilmez.

## 6. Ablation (needs §12.3)

Kalite sinyalleri yok · maliyet terimi yok (sert bütçe korunur) · dinamik routing yok · çok ajan yok · kanıt doğrulayıcı yok. Bütçe ve izin kapıları hiçbir ablation'da kaldırılmaz.

## 7. İstatistik planı (needs §13)

- Politika farkları kategori × bozulma × seed üzerinde **eşleştirilmiş** hesaplanır.
- Ortalama, standart sapma, %95 güven aralığı; bootstrap **grup düzeyinde** (parça/oturum).
- Çoklu karşılaştırma: Holm düzeltmesi; önceden belirtilmemiş analizler “keşifsel”.
- Etki büyüklüğü ve fark CI'ı p-değerinden önce yorumlanır; 3 seed ile güçlü genelleme iddiası kurulmaz.
- Pratik eşdeğerlik marjı: **0,01 AUROC** (DEC-003 §5).

## 8. Dondurma ve final değerlendirme (needs §12.4)

1. Split, katalog, prompt sürümleri, seed'ler, bütçe ve metrikler bu dosyanın v1.0'ında dondurulur; dosya hash'i kaydedilir.
2. Arama yalnız `dev_search` kullanır; geliştirme sorgu sayısı raporlanır [S6].
3. `dev_confirm` bir kez kullanılır.
4. Seçilen adaylar ve kod/veri hash'leri finalden önce kilitlenir; final değerlendirme tek paket script'tir ve yalnız evaluator profiliyle çalışır.
5. Final sonuçlarına bakılarak yöntem, kategori veya seed seçilmez.
