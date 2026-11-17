# DEC-011: Mimari Bileşenler (LLM'siz) — MCP, A2A, RAG, CAG, Sözleşme, Güvenlik, TAG, Bağlantı, Judge

- **Tarih:** 17 Kasım 2026
- **Durum:** Kabul edildi.
- **Karar veren:** Ürün sahibi. LLM bileşeni (3) kapsam dışı: "bunu yapmasak da olur, diğerleri olsun". [DEC-005](DEC-005-conditional-routing-and-messages.md)'teki "yalnız kural" kararı sürer.

## İlkeler

1. **Son söz kodda kalır.** Her bileşen deterministiktir; aynı girdi aynı çıktıyı verir. Dondurulmuş sonuçlar (DEC-007, DEC-008, DEC-010) etkilenmez.
2. **Her bileşen gerçek işte kullanılır ve testlidir.** "Var" demek için çalışan kod, test ve arayüzde ya da komutta görünür bir iz gerekir.
3. **Gereksiz karmaşa yok.** Gerekçesi yazılmadan ağır bir altyapı eklenmez. Örnek: tek makinede gRPC ya da mTLS.

## Bileşenler

| # | Bileşen | Bu projedeki karşılığı |
|---|---|---|
| 1 | **MCP** | `adapt mcp` (stdio) resmî MCP SDK'sıyla proje araçlarını açar. Araçlar: görüntü listesi, vaka aç, vaka durumu, kanıt ara, model başarısı, proje özeti, ajan kartları. Yazma aracı da İzin Kapısı kurallarına uyar |
| 2 | **A2A** | Ajan kartları (`/api/a2a/agents`): kimlik, departman, yetenek etiketleri, izinli eylemler, açık anahtar parmak izi. Görev yaşam döngüsü: `submitted → working → completed / failed / rejected`. Geçişler durum makinesiyle denetlenir; her vaka adımı bir A2A görevi olarak izlenir (`/api/a2a/tasks`) |
| 4 | **RAG** | Kanıt araması karma hale gelir: BM25 + TF-IDF vektör benzerliği, ters sıra birleştirme (RRF). Dizinin sürüm özeti tutulur ve konu terimi kuralı korunur. Üretim (LLM) yoktur: getirilen pasaj olduğu gibi gösterilir |
| 5 | **CAG** | Bağlam önbelleği: kanıt sorgularının sonuçları (dizin sürümü + sorgu anahtarıyla). Süreç içi LRU ve veri tabanında ikinci düzey (`context_cache`) tutulur; isabet ve ıska sayıları gösterilir. Dizin sürümü değişince eski kayıt kullanılmaz |
| 6 | **Sözleşmeler** | Bütün ajan mesajı ve API şemaları `contracts/` altında JSON Schema olarak dışa aktarılır. Sözleşme testleri kodla dosyanın aynı olduğunu ve örneklerin doğrulandığını denetler. Şema değişikliği sürüm artırmadan geçemez |
| 7 | **Güvenlik** | Her ajan rolünün Ed25519 anahtar çifti olur; anahtarlar git dışında tutulur. Her mesaj imzalanır; Şema Kapısı imzayı ve rolün açık anahtarını doğrular. Kurcalanmış ya da imzasız mesaj reddedilir. API yazma uçları `ADAPT_API_TOKEN` tanımlıysa jeton ister. mTLS: süreçler arası bağlantı yalnız yerel PostgreSQL üzerindendir; gerekçesi belgede |
| 8 | **TAG** | Yetenek etiketleri (`configs/agents/capabilities.json`) ve görev dağıtım grafı: her adımın gerektirdiği etiket → o etiketi taşıyan rol. Grafın tutarlılığı test edilir; graf arayüzde gösterilir |
| 9 | **Bağlantı** | Mevcut PostgreSQL iş kuyruğu (`SKIP LOCKED`, LISTEN/NOTIFY) ve SSE akışına **WebSocket** kanalı eklenir (`/api/office/ws`); yeniden bağlanınca son sıra numarasından devam edilir. gRPC eklenmez: tüm süreçler aynı makinede ve aynı veri tabanında buluşur |
| 10 | **Judge** | Kural tabanlı bağımsız Hakem (Kabul Hakemi rolü). Her vakanın sonunda tamamlanma kriterlerini (DoD) denetler: zorunlu adımlar, imzalar, şema, iddia dayanağı, eser özetleri, karar-eşik tutarlılığı, notlar. Puan ve kontrol listesi üretir; geçmeyen vaka "insan onayına hazır" sayılmaz |

## Kapsam dışı

- **LLM, model yönlendirme, prompt yönetimi:** ürün sahibi kararıyla dışarıda.
- **Harici sertifika otoritesi ve ağ üzerinden mTLS:** tek makinelik prototip için gerekçesiz.
