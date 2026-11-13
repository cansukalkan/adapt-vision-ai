# DEC-005 — Protokol dondurma: D-BADE, ajan baseline'ları (B3/B4/B5), token bütçesi ve deney matrisi

- **Durum:** Kabul edildi · 2026-11-13 · PB-30, PB-31, PB-32
- **İlgili:** needs §11.3–§11.4, §12.1–§12.2, §22 H9; DEC-003 (katalog, bütçe, toleranslar); DEC-004 (politika koşusu protokolü); ADR-011; ADR-012
- **Manifest:** [`configs/freeze/protocol_freeze_v1.json`](../../configs/freeze/protocol_freeze_v1.json) (`scripts/freeze_protocol.py`). Testler manifestin güncelliğini denetler: donmuş bir dosya ya da deney kodu değişirse test düşer. Değişiklik yeni DEC ve `protocol_freeze_v2` gerektirir.

## Görülmüş sonuçlar (şeffaflık)

Bu karar alınırken şunlar görülmüştü:
- S3 pilotu ve ana sonuçları;
- S5.0 doğrulama tablosu (capsule, seed 0, 25/28 satır, dev_search; [validation_and_token_pilot.md](../scrum/sprint-5/validation_and_token_pilot.md)).

**D-BADE öncülleri yalnız S3 pilotundan türetildi.** β, ε ve keşif kotası doğrulama tablosuna bakılarak ayarlanmadı; aşağıdaki gerekçelerle a priori seçildi. Doğrulama koşuları ana matrisin bir parçası değildir. Ortak önbellek yalnız deney sonuçlarını paylaşır; politika kararlarını paylaşmaz.

## 1. Politikalar (B ekseni, aynı karma katalog)

| Politika | Aday kaynağı | Seçim | Ajan düzeni |
|---|---|---|---|
| B3 | Tek LLM ajanının planı | Plan sırası | `single_agent`: 3 araç + 1 LLM çağrısı. Uzman ve Judge yok |
| B4 | Statik çok ajan planı | Plan sırası | Veri, görsel, hata ve plan rolleri her turda çalışır + Judge |
| B5 ≡ E4 | Dinamik çok ajan planı | **D-BADE skoru** | TAG grafına göre gerekli roller + Judge |

**Ortak kurallar** (`policies/agentic.py`):
- İlk adım `a_quality_profile` analizidir. B6 ile aynı biçimde bütçeye yazılır.
- Ajan danışması (`run_case`) **incumbent değiştiğinde** yapılır. Incumbent aynı kaldıkça aynı plan kullanılır.
- Aday kümesi = plan ∩ uygulanabilir komşular (DEC-004 §3). Plan dışı ya da o an uygulanamaz eylem yürütülmez (needs §10).
- Aday kalmazsa `policy_stop` olur.

**Ayrıştırma:**
- B3 → B4 farkı ajan ayrışmasının etkisini ölçer.
- B4 → B5 farkı dinamik routing ile D-BADE'nin birlikte etkisini ölçer.
- B5 ↔ B6 farkı, LLM'li ajanların kural tabanlı kalite yönlendiricisine katkısını ölçer.

B4'teki sabit kümede Kanıt Araştırması yoktur; bu rol plan üretmez ve rapor istendiğinde gerekir. Böylece TAG rol sınırı (6) aşılmaz.

## 2. D-BADE (`policies/dbade.py`, `configs/policies/dbade_v1.json`)

```text
cost_fraction(a) = max_k upper_cost(a)[k] / max(B[k], ε)     (a = incumbent + eylem, DEC-004 §3)
pay(a)           = mu(aile) + β·sigma(aile)
score(a)         = pay / (ε + cost_fraction)        pay ≥ 0
                 = pay × (ε + cost_fraction)        pay < 0
```

| Parametre | Değer | Gerekçe |
|---|---|---|
| β | 1,0 | Standart tek-sigma iyimserlik (UCB); ayarlanmadı |
| ε | 0,05 | En ucuz fit ~0,016, en pahalı ~0,21 bütçe payı. ε, ucuz adayın skor üstünlüğünü en fazla ~4 katla sınırlar |
| n0 | 2 | Öncül 2 sahte gözlem ağırlığındadır. İlk 1–2 gerçek gözlemden sonra koşu verisi baskın olur |
| Keşif kotası | 1 D + 1 M | needs §11.3: "bir veri ve bir model başlangıç deneyi". Her aileden en yüksek skorlu aday; bütçeye dahildir |
| Öncül D | mu +0,0477 · sigma 0,0236 · n 4 | S3 pilotu: eylem başına ortalama dev AUROC farkı (capsule, PatchCore, seed 0) |
| Öncül M | mu −0,0369 · sigma 0,0311 · n 3 | Aynı kaynak |

**Güncelleme:**
- Gözlenen kazanım `q_target − incumbent_q`'dur (adımdan önceki incumbent).
- Aile başına ampirik ortalama, öncülle birleştirilir: `(n0·mu0 + Σg)/(n0+n)`.
- sigma birleşik saçılımın karekökü bölü `√(1+n)`'dir.
- Başarısız ya da geçersiz deney, ailenin `mu0 − sigma0` değerinde bir gözlem sayılır.

**Negatif pay kuralı:** Olduğu gibi bölmek, pahalı ve kötü bir adayı ucuz ve kötü bir adaydan yüksek skorlardı. Kural sonuç görülmeden, birim testte bulunan bu kusur üzerine eklendi.

**Durma:** Kota bittikten sonra en iyi iyimser pay `< min_gain` (0,005) ise `policy_stop` olur. Bütçe, `max_fits`, patience ve aday yokluğu runner'da bütün politikalar için aynı kalır (DEC-004).

**LLM sınırı:** LLM'in sözel değerlendirmesi sayısal faydaya girmez. LLM yalnız aday kümesini daraltır ve sıralar; eşit skorda plan sırası korunur.

**Sınırlılık:** Öncüller tek kategoriden (capsule) ve tek seed'den gelir; aile düzeyindedir, eylem ve hedef düzeyinde değildir. Capsule seed 0, ana matriste de vardır. Bu örtüşme raporda belirtilir. Duyarlılık analizi olarak öncülsüz (`mu0 = 0`) B5 yeniden oynatması, önbellekten ek GPU maliyeti olmadan yapılabilir.

## 3. Token bütçesi ve LLM

**Bütçe vektörü bütün politikalar için aynıdır:** `gpu_seconds 7200`, `llm_input_tokens 60 000`, `llm_output_tokens 60 000`, `max_fits 8`. LLM kullanmayan politikalar token harcamaz; eşit bütçe adil karşılaştırmanın koşuludur.

**Türetme** (S5.0 token pilotu, girdi tarafı, Qwen tokenizer'ı):
- Vaka başına en kötü durumda 2 × (2 828 + 3 × 1 024) ≈ 5,7 bin girdi ve 6,1 bin çıktı tokenı.
- En fazla 9 danışma (8 fit + başlangıç) ≈ 51 bin girdi ve 55 bin çıktı. Sınır 60 bin olarak yuvarlandı.
- Bütçe yetmezse geçit kural fallback'ine düşer (ADR-011 §3) ve bu kaydedilir.

**Model:** `Qwen/Qwen2.5-7B-Instruct@a09a35458c702b33eeacc393d103063234e8bc28`. `models_local.json` → `revisions` alanında; Colab T4'te nf4, açgözlü çözümleme (ADR-012).

**Overhead:** LLM'in GPU süresi deney bütçesine yazılmaz, ajan overhead'i olarak ayrı raporlanır (needs §13): `LLMCallRecord.latency_seconds` ve tokenlar. Gerçek çıktı uzunluğu ve şemaya uyma oranı ilk ana koşuda ölçülür.

## 4. Deney matrisi (PB-33)

| Boyut | Değer |
|---|---|
| Kategori | tile, capsule, metal_nut (DEC-001) |
| Hedef | clean, lighting, blur, resolution; şiddet 1–2 (dev_search) |
| Seed | 0, 1, 2 (needs §12.2: en az 3) |
| Aile | PatchCore (katalog, DEC-003). EfficientAD yalnız E0 referansı; seed 1–2 eklenir |
| E ekseni | e0, e1, e2, b0 ≡ e3, b5 ≡ e4: **bütün kategoriler** × 4 hedef × 3 seed |
| B ekseni | b1, b2, b3, b4, b6 (+ b0, b5 ortak): **capsule** × 4 hedef × 3 seed |

**Yürütme sırası:** seed 0'da bütün kategoriler, sonra seed 1, sonra seed 2. Her seed içinde politika ve hedef sırası sabittir; ortak önbellek tekrarları ücretsiz yapar.

**B ekseni neden yalnız capsule (kaynak kararı, PO, 2026-11-13; ana sonuç görülmeden):**
- Tam çapraz matris yaklaşık 30–45 T4 GPU-saati tutuyordu; Colab kaynağına sığmadı.
- needs §12.2 E0–E4'ü ana politikalar olarak bütün koşullarda ister. B ekseninin ise "aynı karma uzayda analizini" ister ve büyük matrisin tek kategoriyle sınanmasına izin verir.
- Capsule seçildi, çünkü S3'te bozulma düşüşü en büyük kategori capsule'dur (blur s2 −0,40, çözünürlük s2 −0,62). tile ve metal_nut'ta PatchCore bozulmalara büyük ölçüde dayanıklıdır (düşüş ≤ 0,11); seçici farkı orada ölçülemeyecek kadar küçük olurdu.
- Çıkarım sınırı: B ekseni bulguları capsule ile sınırlıdır ve raporda öyle yazılır.

**Ek düşürme** (yine yetmezse, önceden kayıtlı): temiz hedef, seed 1–2'de yalnız e0 ve b5 ile koşar.

**Süre tahmini:**
- capsule (B ve E): seed başına ~35 benzersiz deney. Seed 0'ın 38'i hazırdır; seed 1–2 için ~70 deney.
- tile ve metal_nut (E): patience erken durdurur; (kategori, seed) başına ~12 deney, toplam ~72.
- Yaklaşık 150 deney × ~350 s ≈ **15 T4 GPU-saati**. B3–B5 LLM overhead'i (~36 koşu) ≈ 2–3 saat.
- Notebook 6–8 saatlik oturumlara bölünür: oturum 1 seed 0, oturum 2 seed 1, oturum 3 seed 2. Kopmada Run all kaldığı yerden sürer.
