# Sprint 4 Planning: Gerçek Ajanlarla Çalışan 3D Ofis

- **Takvim:** 28 Aralık–10 Ocak (hafta 7–8). Çalışmaya 15 Kasım'da, takvimin önünde başlandı.
- **Plan:** [2026-11-15-sprint-04-real-agents-office.md](../../superpowers/plans/2026-11-15-sprint-04-real-agents-office.md)
- **Kararlar:**
  - [DEC-005](../../decisions/DEC-005-conditional-routing-and-messages.md): ürün sahibi yönlendirme için LLM istemedi; yalnız kural.
  - [DEC-006](../../decisions/DEC-006-thirty-agent-roster.md): ürün sahibinin sprint içindeki isteği; departman başına 6 ajan.

## Sprint hedefi

Vaka Supervisor'a verilir. Duruma göre doğru uzmanlar gerçek araçları çağırır ve doğru avatar etkinleşir. Kanıt paneli güncellenir. Tarayıcı yenilenince olay imlecinden kaldığı yerden bağlanır. İnsan kararı bekletilir ve kaydedilir.

## Sprint backlog

| ID | Madde | SP |
|---|---|---|
| PB-50 | 30 ajanlık kadro (sprint içinde eklendi) | 8 |
| PB-25 | Koşullu uzman çağırma | 8 |
| PB-26 | Mesaj sözleşmesi, şema ve izin kapıları | 5 |
| PB-30 | İnsan kararı | 3 |
| PB-28 | Yeniden bağlanma tarayıcı testi | 3 |
| PB-29 | 2D / düşük güç, FPS | 2 |
| PB-49 | İmaj bölme (gerekirse) | 2 |

## Kapsam değişikliği

Ürün sahibinin 30 ajan isteği sprint içinde geldi. Kadro, yönlendirici ve mesaj işiyle aynı kodu değiştirdiği için bu sprinte alındı. İmaj bölme (PB-49) kapasite nedeniyle bırakıldı.
