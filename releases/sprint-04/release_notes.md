# Sürüm Notu: Sprint 4 (`sprint-04-demo`)

**Gerçek ajanlarla çalışan 30 ajanlık 3D ofis, koşullu yönlendirme, insan kararı ve yeniden bağlanma** · 15 Kasım 2026

![30 ajanlık ofis, gerçek vaka](screenshots/05-yeniden-baglanma-2-tamamlandi.png)

## Bu sürümde neler var?

- **30 ajan:** Her departmanda 6 ajan (ürün sahibinin isteği, DEC-006). 27'si gerçek işte. D-BADE, Kanıt Araştırmacısı ve Bakım Danışmanı Sprint 5'te bağlanacak.
- **Her ajanın gerçek bir işi var.** Görsel analiz aşamalara bölündü: Banka Sorumlusu, Özellik Çıkarıcı, Patch Eşleştirici ve Isı Haritası Uzmanı ayrı adımlardır. Veri tarafında Bütünlük Denetçisi, Split Bekçisi, Kalite Ölçümcüsü ve Tekrar Avcısı çalışır.
- **Yönlendirici duruma göre uzman çağırır:**
  - temiz vakada ek uzman yok;
  - karanlık görüntüde ışık normalizasyonuyla yeniden analiz;
  - sınıra yakın skorda Hata Analisti'nin klasik modelle ikinci görüşü;
  - modeller çelişirse **yetersiz kanıt** (kesin karar yok).
- **Şema ve İzin Kapısı:** Her ajan mesajı şemalı yazılır ve denetlenir. Rolün izinli listesinde olmayan eylem reddedilir ve yürütülmez.
- **İnsan Onay Masası:** Muayene ekranında onayla / reddet / ek kanıt iste düğmeleri. Karar notuyla ve zamanıyla kaydedilir.
- **Ofis:**
  - seçili ajanın kanıt paneli;
  - 3D / düşük güç (12 FPS) / 2D liste görünümleri;
  - FPS sayacı.
- **Yeniden bağlanma:** Bağlantı koparsa kaçırılan olaylar tamamlanır. Bu, otomatik tarayıcı testiyle doğrulandı.

## Ekran görüntüleri

| Görüntü | Ne gösteriyor? |
|---|---|
| [01-ofis-30-ajan-sentetik-25s](screenshots/01-ofis-30-ajan-sentetik-25s.png) | Sentetik demo: 30 ajanın hepsi (turuncu rozet) |
| [02-canli-vaka-14s](screenshots/02-canli-vaka-14s.png) | CANLI: kapsül vakasında Tekrar Avcısı çalışıyor |
| [03-muayene-yetersiz-kanit](screenshots/03-muayene-yetersiz-kanit.png) | Muayene: yetersiz kanıt uyarısı, karar düğmeleri, rota gerekçesi, 22 adımlık ajan izi |
| [04-2d-pano-06s](screenshots/04-2d-pano-06s.png) | 2D görev panosu ve Tekrar Avcısı'nın kanıt paneli |
| [05-yeniden-baglanma-1](screenshots/05-yeniden-baglanma-1-baglanti-yok.png) · [05-…-2](screenshots/05-yeniden-baglanma-2-tamamlandi.png) | Sunucu kapalıyken "BAĞLANTI YOK"; açılınca kaçırılan olaylar oynatılıyor |
| [06-dusuk-guc](screenshots/06-dusuk-guc.png) | Düşük güç modu |
| [07-docker-kampanya-25s](screenshots/07-docker-kampanya-25s.png) | Docker'da gerçek kampanya: Araştırma & Deney departmanı yakından |

## Yenilikler (Sprint 3'e göre)

| Alan | Yenilik |
|---|---|
| Ajanlar | `agents/router.py` (`rule_router_v2`), `agents/case_tools.py` (aşamalı araçlar), yeni `agents/pipeline.py`; kampanya zinciri yeni rollerle |
| Mesajlar | `domain/messages.py` (`AgentMessage`, şema ve izin kapıları), `configs/agents/permissions.json` |
| Veri tabanı | Migration 0005: `agent_messages`, `human_reviews`; vaka durumları `approved` / `rejected` / `needs_evidence` |
| API | `POST /api/cases/{id}/review`; vaka ayrıntısında `route`, `verdict`, `reviews` |
| Ofis | 30 ajanlık yerleşim (`scripts/build_office_layout.py`), iki sıralı masa ve koridor yolları, küçük etiket, kanıt paneli, 2D / düşük güç, FPS |
| Araçlar | `adapt db dark-copy` (kontrollü karanlık kopya), `scripts/browser_reconnect_test.ps1` |

## Sürüm kimlikleri

| | |
|---|---|
| Git etiketi | `sprint-04-demo` |
| Şema | Alembic `0005` |
| Yönlendirici | `rule_router_v2` (belirsizlik bandı 0,85–1,15; 6 ek aktivasyon, 2 yeniden analiz, 1 tekrar) |
| Mesaj şeması | `1.0` |
| Yerleşim | `2.0` (30 ajan, `current_sprint` 4) |

## Bilinen sınırlar

- LLM yok (ürün sahibinin kararı).
- Docker imajı 3,47 GB; API ve worker imajlarını ayırmak (PB-49) ertelendi.
- Worker ağır yük altındayken ofis performansı ölçülmedi; Sprint 6 performans raporunda ölçülecek.
- Karanlık görüntü bulanıklık uyarısı da alıyor (PB-48).
