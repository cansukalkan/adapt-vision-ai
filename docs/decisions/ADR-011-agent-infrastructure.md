# ADR-011 — Ajan altyapısı: MCP, A2A, LLM yönlendirme, RAG, CAG, sözleşme, güvenlik, TAG, bağlantı, Judge

- **Durum:** Kabul edildi · 2026-11-12 · Uygulama S4–S5 (PB-45…PB-53)
- **Tetikleyen:** PO'nun eklediği 10 bileşen gereksinimi (2026-11-12). Sonuç görülmeden alınmış mimari karardır (needs §25).
- **İlgili gereksinimler:** needs §9, §10, §11.2, §11.4, §17, §20, §21; FR-08/09/15/16; NFR-08/09; ADR-002, ADR-005, ADR-006, ADR-009

## Bağlam

Ajan katmanı S4'te kurulacak. PO, ajan altyapısının 10 bileşeni açıkça içermesini istedi. Bunların bir kısmının needs.md'de karşılığı zaten var (mesaj sözleşmesi §10.2, LLM adapter ve fallback ADR-005/009, kanıt araştırması §10, Validation/Critic rolü, araç sözleşmeleri §17). Bu karar mevcut gereksinimleri genişletir; çelişen noktalarda gerekçeli bir seçim yapar.

Bağlayıcı sınırlar değişmez:
- LLM önerir; izin, bütçe ve split kapıları deterministik koddadır (ADR-002).
- Final test verisi ve metrikleri hiçbir bileşen üzerinden LLM'e gitmez (ADR-009).
- Bu bileşenler mühendislik altyapısıdır, bilimsel katkı iddiası taşımaz (needs §3, özgünlük sınırı).
- Altyapı B3/B4/B5 ve D-BADE için aynıdır; LLM'siz politikalar (B0/B1/B2/B6) etkilenmez. Karşılaştırma adaleti korunur.

**Tehdit modeli:** Sistem tek makinede, modüler monolit olarak çalışır (needs §9.2). Ağ dinleme gerçekçi tehdit değildir. Gerçek riskler şunlardır: prompt injection, ajanın yetkisini aşması (katalog dışı araç, final veri, bütçe aşımı) ve sahte veya değiştirilmiş mesaj. Güvenlik önlemleri bu sıraya göre önceliklendirilir.

## Karar

### 1. MCP (Model Context Protocol)
- Araçlar tek yerde tanımlanır: `agents/tools.py` içinde `ToolSpec` (ad, girdi/çıktı şeması, timeout, gerekli yetki). İş mantığı bir kez yazılır (needs §17).
- `interfaces/mcp_server.py`, needs §17 araç kataloğunu resmi `mcp` Python SDK'sı ile sunar.
- Ajanlar araçlara `ToolGateway` üzerinden, MCP istemci oturumuyla erişir. Deneylerde bellek içi (in-memory) aktarım, dış istemcilerde (ör. Claude Desktop ile demo) stdio kullanılır.
- `promote_model`, `final_evaluate` ve `rollback` MCP'de **sunulmaz**; yalnız yetkili CLI'dadır (needs §17, §20).
- Kaynaklar (resources): eylem kataloğu, protokol, veri kartı yalnız okunur.

### 2. A2A (ajanlar arası iletişim)
- **AgentCard:** id, rol, sürüm, yetenek etiketleri (§8), girdi/çıktı şema kimlikleri, açık anahtar (§7).
- **Zarf:** needs §10.2 alanları, ayrıca `sender`, `recipient`, `task_id`, `parent_task_id`, `state_version` ve `signature`.
- **Görev yaşam döngüsü:** `submitted → working → (input_required) → completed | failed | rejected | canceled`.
- **Görev aktarımı:** üst göreve bağlı yeni bir görevdir (`parent_task_id`).
- **Doğrudan mesajlaşma:** yalnız TAG grafında (§8) izinli kenarlarda yapılabilir. Veri yolu (bus) izinsiz kenarı `PERMISSION_DENIED` ile reddeder.
- **Durum senkronizasyonu:** Supervisor'ın sahibi olduğu sürümlü `CaseState` (blackboard) üzerinden yapılır. Ajanlar durumu doğrudan değiştirmez; öneri gönderir. Supervisor öneriyi `state_version` eşleşirse uygular (iyimser eşzamanlılık); eşleşmezse öneri bayattır, yeniden istenir.
- Her mesaj append-only olay günlüğüne yazılır (ADR-006). Karar izi ekranı bu günlükten beslenir.

### 3. LLM orkestrasyonu
- **ModelRouter:** rol kademesine göre sıralı bir zincir kurar (ADR-009): `[birincil model, yedek model, kural tabanlı, çekimserlik]`. Seçimde girdi boyutu ve kalan token bütçesi de dikkate alınır.
- **Fallback sırası:**
  1. Geçici hata (zaman aşımı, 429, 5xx): bir tekrar.
  2. Şema hatası: bir düzeltme denemesi (needs §10.1).
  3. Sonraki model.
  4. Kural tabanlı uygulama.
  5. Çekimserlik.
  Dondurulmuş deneyde yedek modele geçiş **protokol sapması** olarak kaydedilir ve raporlanır.
- **Prompt registry:** `configs/prompts/<rol>/<sürüm>.yaml`, içerik hash'i ile. Protokol dondurmada sürümler kilitlenir (needs §12.4).
- **Token optimizasyonu:**
  - Ajana ham tablo yerine şemalı ve sıkıştırılmış durum özeti verilir.
  - Rol başına `max_tokens` sınırı uygulanır.
  - Çağrıdan önce token sayımı ve bütçe kapısı çalışır (`BUDGET_EXCEEDED`).
  - Giriş ve çıkış tokenları ayrı bütçe kalemidir (needs §11.2).

### 4. RAG
- `evidence/` altında onaylı belge koleksiyonu: protokol, veri kartı, MVTec kategori/kusur açıklamaları, literatür notları, teknik belgeler. Her belge lisans/kaynak kaydı ve SHA-256 ile alınır.
- Bölütleme (chunking) sürümlüdür. Erişim hibrittir: SQLite FTS5 (BM25) ve yerel gömme modeliyle yoğun vektör benzerliği, puanların birleştirilmesiyle (reciprocal rank fusion).
- **Vektör deposu:** SQLite + NumPy (yerel, sunucusuz; korpus küçük). FAISS yalnız ölçülmüş ihtiyaçta eklenir.
- Erişim sonucu `passage_id` ve kaynak taşır. Claim–evidence doğrulayıcı bu kimlikleri denetler (FR-15/16).
- Pasajlar **veri** olarak işlenir, talimat değildir (prompt injection, needs §20). Korpus final test görüntüsü, kimliği veya metriği içermez; alımda negatif testle denetlenir.

### 5. CAG (önbellek destekli üretim)
- **Ön yüklenmiş bağlam:** Küçük ve kararlı belgeler (protokol özeti, eylem kataloğu, rol talimatları, araç şemaları) her çağrıda erişimle getirilmez. Sağlayıcının prompt önbelleklemesiyle (Anthropic prompt caching) sabit önek olarak yüklenir. Büyük veya değişken korpus RAG'de kalır. Sınır, token ölçümüyle S4'te belirlenir.
- **Yanıt önbelleği:** içerik adresli, anahtar `hash(model_id, prompt_sürümü, girdi, araç_sonuçları)`. Replay istemcisiyle aynı depoyu kullanır (ADR-005). Gömme önbelleği de aynı ilkeyle çalışır.
- **Adalet kuralı (needs §11.4):** Önbellek tüm yöntemlere eşit uygulanır. Bütçeden **önbelleksiz sanal maliyet** düşülür; gerçek ve sanal token ayrı kaydedilir. Önbellek bir yönteme bütçe avantajı sağlamaz.

### 6. Sözleşmeler
- Mevcut desen sürer: Pydantic v2 (`frozen`, `extra="forbid"`) modellerinden üretilen JSON Schema dosyaları `schemas/` altında tutulur, `tests/contracts` ile denetlenir.
- **Yeni şemalar:** `AgentCard`, `A2AEnvelope`, `AgentTask`, `ToolCall`/`ToolResult`, `LLMCallRecord`, `RetrievalResult`, `JudgeVerdict`, `CapabilityToken`.
- **Sürümleme:** semver kullanılır. Kırıcı değişiklik yeni `schema_version` gerektirir; okuyucu bilinmeyen sürümü `INVALID_SCHEMA` ile reddeder.
- **Protobuf kullanılmaz.** gRPC seçilmediği için (§9) ikinci bir şema dili gereksizdir.

### 7. Sertifika ve güvenlik (Zero-Trust)
- **Kimlik:** Her ajanın bir Ed25519 anahtar çifti vardır. Anahtarlar repo dışında, `ADAPT_DATA_ROOT/keys/` altında tutulur ve loga girmez (NFR-09).
- **İmzalı mesaj:** Kanonik JSON üzerinden ayrık imza atılır. Bus imzasız veya geçersiz imzalı mesajı reddeder.
- **Yetki tokenı:** Supervisor, kısa ömürlü EdDSA imzalı JWT (PyJWT + `cryptography`) üretir. Kapsam: izinli araç adları, `case_id`/`experiment_id` ve token/GPU üst sınırı. `ToolGateway` her çağrıda tokenı doğrular. Süreç içinde olmak örtük güven vermez (zero trust).
- **Onay kayıtları** imzalıdır ve artefakt hash'ini taşır (needs §20).
- **mTLS:** Bir aktarım süreç dışına çıktığında zorunludur (MCP Streamable HTTP, WebSocket). TLS 1.3 kullanılır; yerel geliştirme CA'sı ve istemci sertifikaları `cryptography` ile üretilir. Varsayılan dağıtım (in-memory/stdio) ağ açmadığı için mTLS gerektirmez; HTTP profili mTLS'siz başlatılamaz.

### 8. TAG (görev dağıtım grafı ve yetenek etiketleme)
- **Etiketler kontrollü sözlükten gelir;** serbest metin veya gömme tabanlı değildir. Böylece deterministik ve denetlenebilirdir. Örnekler: `quality.drift`, `vision.heatmap`, `failure.fp_fn`, `evidence.retrieval`, `plan.experiment`, `validate.claim`, `maintenance.priority`.
- **Graf:** `configs/agents/tag_graph_v1.yaml`. Düğümler:
  - durum sinyalleri (`quality_flag`, `dev_failure`, `evidence_gap`, `tool_conflict`, `clean_case`);
  - gereken etiketler;
  - bu etiketlere sahip ajanlar.
  Kenarlar izinli görev aktarımlarıdır.
- **Sinyallerin üretimi:** Sinyaller vaka durumundan kodla çıkarılır. Supervisor, aktive edilecek rol kümesini graftan hesaplar (needs §10.1). Çağrılmayan alternatifler ve gerekçe karar izine yazılır. Rol aktivasyon sınırları geçerlidir (vaka başına en fazla 6 rol).
- Graf protokolle birlikte dondurulur. "Dinamik routing yok" ablation'ı tüm düğümleri aktif sayan aynı grafla koşulur (needs §12.3).

### 9. Bağlantı ve aktarım
- `Transport` arayüzünün dört uygulaması vardır:
  - **InProcess (asyncio kuyruk):** deneylerde varsayılan; en düşük gecikme, ölçülebilir.
  - **Kalıcı iş kuyruğu (SQLite):** GPU işleri için (PB-24). En az bir kez teslim, idempotency anahtarı, ack/yeniden deneme ve ölü mektup (dead-letter) durumu vardır.
  - **MCP stdio / Streamable HTTP:** dış istemciler için. HTTP'de mTLS, heartbeat ve yeniden bağlanma vardır.
  - **WebSocket (salt-okunur olay akışı):** Streamlit karar izi ekranının canlı güncellenmesi için. Polling yedeği vardır.
- **Reddedilenler:**
  - gRPC: çok dilli ve yüksek hacimli servis yok; Protobuf araç zinciri ek maliyet.
  - Harici broker (RabbitMQ/Redis/Kafka): needs §17 broker zorunlu değil; ADR-006.
  Ölçülmüş bir ihtiyaç doğarsa ek transport, aynı arayüzün yeni uygulaması olarak eklenir.

### 10. Judge (değerlendirme ve doğrulama ajanı)
- Validation/Critic rolü bağımsız **Judge** ajanı olarak tanımlanır. İki aşamalıdır:
  1. **Deterministik denetim:**
     - şema;
     - split, bütçe ve izin kuralları;
     - atıf yapılan `evidence_ids`/`tool_result_ids`'in varlığı;
     - iddiadaki sayıların araç sonuçlarıyla eşleşmesi;
     - DoD kontrol listesi.
     Bu aşamada başarısız olan çıktı LLM'e gitmeden reddedilir.
  2. **LLM-as-a-Judge:** sürümlü rubrikle ölçüt başına puan verir: kanıta dayanma, olgusal tutarlılık, güvenlik kuralları, eksiksizlik, belirsizliğin açıkça yazılması. Sonuç `accept | revise | abstain` olur ve gerekçe, kanıt kimliğiyle yazılır.
- **Bağımsızlık:**
  - Judge, üreten ajandan farklı prompt ve mümkünse farklı model kullanır.
  - Üreticinin ara akıl yürütmesini görmez; yalnız iddia ve kanıtı görür.
  - En fazla bir `revise` döngüsü vardır.
- **Yetki sınırı:** Judge hiçbir kapıyı geçersiz kılamaz. Yalnız reddedebilir veya düzeltme isteyebilir.
- **Kalibrasyon (needs §21):** Yalnız LLM-as-judge yeterli sayılmaz. İnsan etiketli bir doğrulama seti (≥50 öğe, açık rubrik) ile Judge–insan uyumu (Cohen κ) raporlanır.
- Judge'ın token maliyeti ajan overhead'i olarak bütçeye dahildir (needs §13).

## Yerleşim

| Bileşen | Modül | Backlog | Sprint |
|---|---|---|---|
| Sözleşmeler | `domain/agents.py`, `schemas/` | PB-45 | S4 |
| A2A bus, AgentCard, CaseState | `agents/bus.py`, `agents/state.py` | PB-46 | S4 |
| TAG grafı | `agents/routing.py`, `configs/agents/` | PB-47 | S4 |
| LLM router, prompt registry, fallback | `agents/llm.py`, `configs/prompts/` | PB-26 (genişletildi) | S4 |
| MCP sunucu ve ToolGateway | `agents/tools.py`, `interfaces/mcp_server.py` | PB-48 | S4 |
| Kimlik, imza, yetki tokenı | `agents/security.py` | PB-49 | S4 |
| Judge | `agents/judge.py` | PB-50 | S4 |
| RAG | `evidence/` | PB-28 (genişletildi) | S4 |
| CAG | `agents/cache.py` | PB-51 | S5 (dondurmadan önce) |
| Transport: kalıcı kuyruk, HTTP + mTLS, WebSocket | `execution/queue.py`, `interfaces/transport.py` | PB-52 | S5 |
| Judge kalibrasyon seti ve κ raporu | `evaluation/judge_agreement.py` | PB-53 | S5 |

## Sonuçlar
- (+) 10 bileşen tek tutarlı tasarımda yer alır. Her biri needs'in mevcut kapılarına bağlıdır; hiçbiri LLM'e kapı yetkisi vermez.
- (+) Varsayılan dağıtım tek makinede ek sunucu gerektirmez. Ağ profilleri isteğe bağlıdır ama güvenli varsayılanla gelir (mTLS'siz HTTP yok).
- (−) S4 kapsamı büyür (yaklaşık +30 SP). Ölçülen hız yaklaşık 34 SP/sprint olduğundan, S4 planlamasında kapsam düşürme kapısı uygulanır (needs §22). Önce PB-52'nin ağ profilleri (HTTP + mTLS, WebSocket), ardından PB-53'ün genişletilmesi ertelenir. Sözleşme, A2A, TAG, LLM fallback, MCP, güvenlik çekirdeği ve Judge korunur.
- (−) Bağımlılık eklenir: `mcp`, `PyJWT`, `cryptography`, yerel gömme modeli. S4'te uv kilidine eklenir (ADR-007).
- (−) Prompt önbelleği ve yedek model, yeniden üretimi karmaşıklaştırır. Azaltma: sanal maliyet kaydı, sapma kaydı, replay istemcisi.

## Uygulama notu (S4B1, 2026-11-12)
- Yapılandırma dosyaları YAML yerine JSON'dur (`configs/agents/models.json`, `configs/agents/tag_graph_v1.json`). Yeni bağımlılık gerekmedi.
- Süreç içi iletim `deque` ile eşzamanlıdır; deneyler tek iş parçacığında koştuğu için asyncio gerekmedi (§9).
- Geçici hatadaki "bir tekrar", SDK'nın geri çekilmeli tekrarıdır (`max_retries=1`). Geçit ardından sonraki modele geçer (§3).
- Sunucu tarafı red yedeği (`fallbacks="default"`, beta `server-side-fallback-2026-07-01`) açıktır. Yanıtı veren model `LLMCallRecord.model_used` alanına yazılır; birincil modelden farklıysa durum `fallback` olarak kaydedilir.
- Yeni hata kodları: `PERMISSION_DENIED` (izinsiz kenar, rol uyuşmazlığı, imza) ve `STALE_STATE` (bayat öneri).

## Uygulama notu (S4B2, 2026-11-12)
- **MCP yolu (§1'den sapma):** Ajanlar araçları MCP istemci oturumu yerine doğrudan aynı `ToolGateway` ile çağırır. Gerekçe: MCP 2.x istemcisi asenkrondur; deney döngüsü eşzamanlı ve deterministiktir. İş mantığı, izin ve şema denetimi tek yerdedir. MCP sunucusu (`interfaces/mcp_server.py`) aynı geçidi sarar; iki yolun aynı sonucu verdiği `tests/integration/test_mcp_server.py` ile kanıtlanır.
- **MCP 2.x:** `FastMCP` yerine `MCPServer` kullanılır. Her araç tek bir `arguments` nesnesi alır; girdi şeması açıklamadadır. Yalnız salt okur üç araç sunulur: `quality_signal`, `experiment_summary`, `action_catalog`.
- **TAG:** `quality_flag` sinyali artık `plan.experiment` yeteneğini de gerektirir; kalite kaymasında Planner veri eylemi önerir.
- **Roller:** S4'te dört rol vardır: Data Reliability, Vision Analysis, Failure Analysis, Planner. Evidence Research, Maintenance Support ve Judge S5'te gelecek (PB-28/50).
- **Planner sınırı:** Planner'ın LLM şemasındaki eylem kimliği katalogdan üretilen `enum`'dur. Ayrıca kodla süzülür. Uydurma kimlik kural fallback'ine düşer.

## Uygulama notu (S5A, 2026-11-13)
- **RAG (§4'ten sapma):** Yoğun anlamsal gömme yerine TF-IDF kosinüs kullanılır; korpus küçük ve Türkçe, ek bağımlılık gerekmiyor. Hibrit erişim BM25 (FTS5) + TF-IDF + RRF (k=60) şeklindedir. Korpus `adapt evidence-index` ile protokol, veri kartı ve karar kayıtlarından kurulur. Final kökü altındaki belgeler reddedilir.
- **İddia–kanıt denetimi:** sözcükseldir (`min_overlap` 0,2). Anlamsal tutarlılık Judge'ın LLM aşamasındadır. Kanıtı olmayan iddia çekimserliğe (`abstain`) gider.
- **Judge:** TAG'de `always` rolüdür, yani her döngüde açık kapıdır. Deterministik aşama şunları denetler: katalog, hedef koşul, belirsizlik, final/heldout atfı ve kanıt desteği. Başarısız çıktı LLM'e gitmez. `revise` ve `abstain` planı düşürür (`judge_revise` / `judge_abstain`); yeniden planlama döngüsü açılmaz ve S6'da değerlendirilecek. "Kanıt doğrulayıcı yok" ablation'ı `agent-case --no-judge` ile koşulur.
- **Güvenlik:** Vaka başına isteğe bağlıdır (`agent-case --keys-dir`). Etkin olduğunda:
  - kartlar Ed25519 açık anahtarı taşır;
  - bütün mesajlar imzalanır ve veri yolunda doğrulanır;
  - her role izinli araçlarıyla sınırlı 10 dakikalık EdDSA JWT verilir;
  - araç geçidi her çağrıda tokenı denetler.
  Anahtarlar repo dışında tutulur.
- **CAG:** yanıt önbelleği içerik adresli `ReplayClient`'tır. Sabit sistem öneki sağlayıcı önbelleğine (Anthropic) işaretlenir. Yerel modelde KV önek önbelleği ölçülmüş bir ihtiyaç doğmadıkça uygulanmaz. Önbellek isabetinde de sanal maliyet düşülür; bu davranış `tests/unit/test_cag.py` ile sabittir.
