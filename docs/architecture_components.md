# Mimari Bileşenler: Ne Var, Nasıl Çalışır, Nasıl Denetlenir?

Karar kaydı: [DEC-011](decisions/DEC-011-architecture-components-no-llm.md). Sistem LLM kullanmaz; her karar koddaki kurallarla verilir. Bileşenlerin canlı durumu **Proje** sekmesindeki "Mimari" kartında görünür (`/api/project/architecture`). Oradaki her satır sunucunun o anda yaptığı gerçek bir ölçüm ya da denetimdir.

## Bir vaka sistemde nasıl yol alır?

1. **Açılış:** Bir fotoğraf seçilir ve vaka açılır. Bu, arayüzden ya da bir MCP istemcisinden yapılabilir.
2. **Kuyruk:** İş, veri tabanındaki kuyruğa girer. Bağlantı katmanı devreye girer.
3. **Devir:** Ajanlar işi adım adım birbirine devreder (A2A). Her adımı, o adımın istediği yeteneğe sahip tek rol alır (TAG).
4. **Mesajlar:** Her ajan mesajını kendi anahtarıyla imzalar (Güvenlik). Mesaj sözleşmeye uymak zorundadır (Sözleşmeler).
5. **Kanıt:** Kanıt araması yapılır (RAG); daha önce sorulmuş soruların cevabı önbellekten gelir (CAG).
6. **Hakem:** En sonda Hakem, vakanın tamamlanma kriterlerini (DoD) kaynak kayıtlardan bağımsız olarak denetler (Judge).
7. **Karar:** Son kararı insan verir.

## Bileşenler

| # | Bileşen | Sade anlatım | Nerede | Nasıl denetlenir |
|---|---|---|---|---|
| 1 | **MCP** | Başka programların (ör. Claude Desktop) sistemi standart bir protokolle kullanabilmesi | `adapt mcp` · `interfaces/mcp_server.py` | 8 araç; yazma aracı onay ister; uçtan uca deneme `releases/sprint-06/mcp_smoke.log` |
| 2 | **A2A** | Ajanların birbirine iş devretmesi ve her görevin "gönderildi → çalışıyor → bitti" yolunu izlemesi | `/api/a2a/agents`, `/api/a2a/tasks` · `domain/a2a.py` | Gerçek olaylardan kurulur; kuraldışı geçiş raporlanır (gerçek vakalarda 0) |
| 3 | LLM | — | — | Kapsam dışı (ürün sahibi kararı) |
| 4 | **RAG** | Kanıt aramasının kelime eşleşmesine (BM25) ek olarak anlam yakınlığına (TF-IDF vektörleri) de bakması | `evidence/search.py` | Konu terimi kuralı korunur; kaynak uydurulmaz; gerçek iddia sorgularında gerileme yok |
| 5 | **CAG** | Daha önce aranmış bir sorunun cevabının yeniden hesaplanmadan gelmesi | `evidence/cache.py`, `context_cache` tablosu | İsabet sonucu ıskayla birebir aynı; koleksiyon değişince eski kayıt kullanılmaz |
| 6 | **Sözleşmeler** | Ajanların ve API'nin veri yapısının yazılı ve değişmez bir şablonu olması | `contracts/*.schema.json` · `adapt contracts check` | Şema değişip sürümü artmazsa test başarısız olur; gerçek mesajlar şemaya karşı doğrulanır |
| 7 | **Güvenlik** | Her ajanın imzası: mesaj sonradan değiştirilirse ya da başka biri adına yazılırsa anlaşılır | `domain/security.py` · `adapt keys init/list/rotate` | Kurcalanmış, imzasız ve yanlış rol adına mesaj reddedilir; Hakem saklanan imzaları yeniden doğrular |
| 8 | **TAG** | Görevlerin yetenek etiketine göre doğru ajana verilmesi | `configs/agents/capabilities.json` · `domain/tags.py` | Her etiketi tam bir rol taşımalı; vaka zinciri rol atamasını buradan yapar |
| 9 | **Bağlantı** | Ajanların ve arayüzün kesintisiz haberleşmesi | PostgreSQL kuyruğu + `/api/office/ws` (WebSocket), SSE, yoklama | Kopup yeniden bağlanınca olay tekrarı ya da kaybı yok (testli) |
| 10 | **Judge** | Her vakanın "gerçekten tamam mı?" sorusunu bağımsız denetleyen Hakem | `agents/judge.py` | Değiştirilmiş mesaj ve değiştirilmiş dosya yakalanır (testli); geçmeyen vaka "ek kanıt gerekli" olur |

## Hakem neleri denetler?

| Kriter | Kritik mi? | Ne bakılır |
|---|---|---|
| Adımlar | evet | Planlanan bütün adımlar tamamlandı mı |
| Kapılar | evet | Her mesaj şema ve izin kapısından geçti mi |
| İmzalar | evet | Veri tabanında saklanan her mesajın imzası **şimdi** yeniden doğrulanıyor mu |
| Eserler | evet | Isı haritası dosyalarının özeti kayıttakiyle aynı mı |
| Karar | evet | Skor ve karar eşiği ilişkisi Denetçi'nin kararıyla tutarlı mı |
| Ölçülen iddia | evet | Skor iddiası bir araç sonucuna dayanıyor mu |
| Literatür | hayır (uyarı) | Literatür iddialarının kaynağı var mı |
| Notlar | evet | Sınırlılık notları eşik türüne uygun mu |
| A2A | evet | Görev devirleri yaşam döngüsü kurallarına uyuyor mu |

## Bilinçli olarak yapılmayanlar

- **gRPC:** Bütün süreçler aynı makinede ve aynı veri tabanında buluşuyor. Ek bir RPC katmanı yalnız karmaşıklık ekler.
- **mTLS ve sertifika otoritesi:** Süreçler arasında ağ bağlantısı yok; sunucu yalnız `127.0.0.1`'de. Ajan kimliği mesaj imzasıyla sağlanıyor.
- **Sınır:** 28 ajan tek bir worker sürecinde çalışıyor; kimlik ayrımı mantıksal. İmza, gönderimden sonra (veri tabanında ya da yolda) yapılan değişikliği yakalar.

## MCP'yi bir istemciye bağlamak

API açıkken (`uv run adapt serve`), MCP istemcisinin ayar dosyasına şu girilir:

```json
{
  "mcpServers": {
    "adapt-vision": {
      "command": "C:/Users/<kullanıcı>/.venvs/adapt-vision-v3/Scripts/adapt.exe",
      "args": ["mcp", "--api", "http://127.0.0.1:8000"]
    }
  }
}
```

Araçlar:

| Araç | Ne yapar |
|---|---|
| `list_assets` | Görüntüleri listeler |
| `create_case` | Vaka açar; `confirm: true` ister |
| `case_status` | Vakanın durumunu getirir |
| `search_evidence` | Kanıt arar |
| `model_quality` | Modelin ölçülmüş başarısını getirir |
| `project_summary` | Proje özetini getirir |
| `agent_cards` | Ajan kartlarını getirir |
| `case_tasks` | Vakanın A2A görevlerini getirir |
