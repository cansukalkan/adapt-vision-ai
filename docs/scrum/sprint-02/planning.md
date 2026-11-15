# Sprint 2 Planning: Ajanlar Bölümü + Gerçek Ajan Zinciri + CPU Görsel Muayene

- **Takvim:** 30 Kasım–13 Aralık 2026 (hafta 3–4). Çalışmaya 15 Kasım'da, takvimin önünde başlandı.
- **Kapsam değişikliği:** [DEC-002](../../decisions/DEC-002-agents-section-departments.md). Ürün sahibi ajanların ayrı bir bölümde, departmanlı bir 3D ofiste anlık çalışmasını istedi. Bu yüzden S4'ün gerçek ajan zinciri kısmı öne çekildi.

## Sprint hedefi

Vaka açılınca gerçek, kural tabanlı ajanlar sırayla çalışır; sonuç gerçek CPU görsel modelinden gelir. Ajanlar sekmesinde bu iş, departmanlara ayrılmış 3D ofiste yürüyen ve çalışan avatarlarla anlık görünür.

## Sprint backlog

| ID | Madde | SP | Durum |
|---|---|---|---|
| PB-40 | Şema 0002/0003: adım sonuçları, tahminler, NOTIFY trigger, worker kalp atışı | 3 | ✅ |
| PB-15 | Kalıcı iş kuyruğu (lease, uzlaştırma, düzgün kapanış) | 5 | ✅ |
| PB-41 | Veri Uzmanı ve Denetçi araçları | 3 | ✅ |
| PB-12/13 | MobileNetV3 özellikleri, önbellekli normal banka, patch-NN, ısı haritası | 8 | ✅ |
| PB-42 | Koordinatör zinciri ve worker | 5 | ✅ |
| PB-43 | API: SSE akışı, analiz başlatma, ısı haritası, vaka ayrıntısında ajan izi | 5 | ✅ |
| PB-16 | Muayene sekmesi: ısı haritası, skor, kalite, ajan izi | 3 | ✅ |
| PB-44 | Ajanlar sekmesi: 5 departman, 9 ajan, yürüme/çalışma, yönetmen, 3 mod | 8 | ✅ |
| PB-11 | Split kilidi; final test ayrı köke | 3 | ✅ |
| PB-14 | Klasik özellik referansı | 3 | ✅ |
| PB-17 | `demo` Compose profili | 3 | ✅ |
| PB-18 | AUROC / AUPRC / pixel-AUROC | 3 | ✅ |

Uygulama planı: [docs/superpowers/plans/2026-11-15-sprint-02-agents-and-vision.md](../../superpowers/plans/2026-11-15-sprint-02-agents-and-vision.md). Ara teslim raporu: [progress.md](../../../releases/sprint-02/progress.md) · Kabul: [acceptance.md](../../../releases/sprint-02/acceptance.md) · Review: [review.md](review.md)
