# Sprint 4 Kabul Kaydı

- **Tarih:** 15 Kasım 2026
- **Ortam:** Intel Core Ultra 7 155H, 31,4 GB RAM, Windows 11, Docker Desktop (WSL2), PostgreSQL 16.6, Python 3.12, torch 2.15.0+cpu, Microsoft Edge (headless, Direct3D 11)
- **Kapsam:** [Sprint 4 planı](../../docs/superpowers/plans/2026-11-15-sprint-04-real-agents-office.md) · [DEC-005](../../docs/decisions/DEC-005-conditional-routing-and-messages.md) (yalnız kural tabanlı yönlendirme) · [DEC-006](../../docs/decisions/DEC-006-thirty-agent-roster.md) (departman başına 6 ajan)

## Çıkış kapısı (needs §22 S4, §29.2)

| Ölçüt | Durum | Kanıt |
|---|---|---|
| Supervisor görevi dağıtır; roller gerçek araçları çağırır | ✅ | Vaka zinciri 20–24 gerçek adım; her adım `agent_results` + olay |
| Araç çalışırken doğru avatar etkinleşir | ✅ | Ekran 02, 05, 07; her olayın rolü yerleşimde var (test) |
| 30 ajan, departman başına 6 (ürün sahibi isteği) | ✅ | Yerleşim doğrulaması (en az 6/departman); **27/30 ajan gerçek olayda görüldü**; 3'ü Sprint 5 rolü |
| Koşullu uzman çağırma, en az 3 iz (PB-25) | ✅ | 3 farklı gerçek rota (aşağıda) |
| Şemalı mesaj, izin/şema kapısı, katalog dışı eylem reddi (PB-26) | ✅ | Gerçek vakalarda 314 mesaj, hepsi geçerli; izin reddi testte `PERMISSION_DENIED` |
| Kanıt/hata paneli | ✅ | Ekran 04 (seçili ajanın son sonuçları, süre, Muayene bağlantısı) |
| Reconnect / cursor, yenileme (PB-28) | ✅ | Otomatik tarayıcı testi (aşağıda) |
| Bekleyen insan kararı ve kaydı (PB-30) | ✅ | Ekran 03; API testi (onayla / ek kanıt / reddet, 409 ve 422 kontrolleri) |
| Canlı / kayıt / sentetik ayrımı | ✅ | Sprint 2'den korunuyor; sentetik demo 30 ajana genişletildi (ekran 01) |
| 2D / düşük güç, FPS ölçümü (PB-29) | ✅ | Aşağıda |
| LLM modu ayrıca etiketli | — | Ürün sahibi LLM istemedi (DEC-005); LLM kullanılmıyor |

## Üç gerçek yönlendirme izi

| Vaka | Kalite | Skor / referans | Rota | Çağrılan ek uzman | Sonuç |
|---|---|---|---|---|---|
| Karo çatlağı (`case_c672278eae7b`) | Normal | 16,25 / 7,18 (2,26) | **standart** | — | Açık; ek uzman çağrılmadı, gerekçe kayıtlı |
| Karo çatlağı, karanlık kopya (`case_75ef5b284ffd`) | Çok karanlık (+ bulanıklık uyarısı) | 10,29 / 7,18 (1,43) | **kalite** | Bütçe Sorumlusu → Özellik Çıkarıcı → Patch Eşleştirici → Görsel Analist | Işık normalizasyonuyla skor 14,51; iki skor kayıtlı |
| Kapsül çatlağı (`case_00d9cc5a7aa2`) | Normal | 7,44 / 7,92 (0,94) | **belirsiz** | Bütçe Sorumlusu → Hata Analisti (klasik model) | **Yetersiz kanıt:** MobileNetV3 referans içinde, klasik model üstünde. Kesin karar yok; ek fotoğraf istendi |

Üçüncü iz dürüst bir başarısızlığı gösteriyor: gerçek bir kusur, ana modelde referans aralığının içinde kaldı. Sistem bunu "normal" diye kapatmadı, çelişkiyi insan kararına taşıdı.

## Otomatik tarayıcı testi

Betik: [scripts/browser_reconnect_test.ps1](../../scripts/browser_reconnect_test.ps1) · Rapor: [browser_reconnect_report.json](browser_reconnect_report.json)

| Kontrol | Sonuç |
|---|---|
| API kapatılınca "BAĞLANTI YOK · son bilinen durum" rozeti | ✅ (ekran 05-1) |
| API kapalıyken 82 olay oluştu (worker vaka işledi); sunucu açılınca hepsi tamamlandı | ✅ #17289 → #17371 |
| Tekrar eden olay | ✅ 0 |
| Yenileme sonrası imleç veri tabanındakiyle aynı | ✅ #17371 |
| 3D'de 30 FPS tavanı | ✅ ölçülen 11–22 FPS |
| Düşük güçte 12 FPS tavanı | ✅ ölçülen 7–11 FPS |
| 2D'de 3D çizimi yok | ✅ 0 FPS |
| Tarayıcı CPU'su (sn/sn) | 3D 0,38 · düşük güç 0,34 · 2D 0,29 |

**Sınır:** Worker CPU ölçümü 0 çıktı. Önbellek sıcakken vaka ~0,3 sn'de bittiği için ölçüm penceresinde worker'a yük binmedi. "Ofis ve ağır çıkarım aynı anda" ölçümü yapılmış sayılmaz; Sprint 6 performans raporuna taşındı.

Test sırasında bulunan hata: 2D panonun CSS'i (`display: grid`) `hidden` özniteliğini ezdiği için 3D modda sahne boş bir katmanla örtülüyordu. Ekran görüntüsünde fark edildi ve düzeltildi.

## Docker demo kabulü

| # | Test | Sonuç |
|---|---|---|
| 1 | `docker compose --profile demo up -d --build` | ✅ 2.057 sn (ağ ve önbellek yüzünden S2'deki 331 sn'den uzun); imaj 3,47 GB |
| 2 | Şema | ✅ 0005, API sağlıklı |
| 3 | Container'daki worker'la vaka | ✅ Skor 16,2505, yerelle aynı; standart rota, 20 adım |
| 4 | Container'daki worker'la kampanya | ✅ `camp_1fdd11ac07`: B6 · aydınlatma · seed 1; 0,679 → 0,862; kampanya rollerinin hepsi gerçek işte |
| 5 | Ham veri salt-okunur | ✅ `Read-only file system` |
| 6 | Bellek | API 152 MB · worker 399 MB · DB 182 MB |
| 7 | İmajı torch'suz API + worker olarak bölmek (PB-49) | ⏳ Yapılmadı, S6'ya taşındı |

## Testler

- Python: **177 geçti** (unit + gerçek PostgreSQL), `ruff` temiz
- Arayüz: **26 geçti** (vitest; gerçek 30 ajanlık yerleşimde bütün rol çiftleri için "yol masa üstünden geçmez" testi dahil), `tsc` temiz

## Bilinen sınırlar

- Ajanlar kural tabanlı; LLM yok.
- Karanlık görüntü bulanıklık uyarısı da alıyor (PB-48, bilinen sınır).
- Gerçek kayıtlarda insan kararı verilmedi: karar ürün sahibinindir. Akış testle doğrulandı.
- Headless tarayıcıda ölçülen FPS gerçek ekrandaki değerin alt sınırıdır.
