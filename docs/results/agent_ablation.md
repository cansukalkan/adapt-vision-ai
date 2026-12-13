# Ajan ablasyonu ve hata enjeksiyonu (DEC-019 §1)

Ölçüm: 2026-12-13T10:20:38+00:00 · tohum 20261214 · ürünler: şişe, fındık, vida, fayans, fermuar · model: etkin v3.2 (PatchCore) · final test açılmadı.

**Düz hat:** görüntü → skor → eşik → karar (kontrol ve yönlendirme yok). **Ajan zinciri:** ürünün vaka zinciri, ayrı veri tabanında (`adapt_ablation`). Aynı 90 dosya, aynı model, aynı eşik. R1 = DEC-018 kuralı; R1b = DEC-019 §1.5 güvenlik eki (kalite uyarısı ve yakın tekrar da insana gider).

## Özet

| Ölçü | Düz hat | Ajan zinciri, R1 (önceki kural) | Ajan zinciri, R1b (ürün kuralı) |
|---|---|---|---|
| Temiz vakalarda doğruluk (40 vaka) | %97,5 (39/40) | %97,5 (39/40) — modelin kararı | %97,5 (39/40) — modelin kararı |
| Temiz vakalarda otomatik karar | 40/40 | 22/40 (doğruluk %100,0) | 22/40 (doğruluk %100,0) |
| Hatalı vakalarda yakalanan (50 vaka) | 0 (çöken: 5) | **34/50** (durduran: 25) | **41/50** (durduran: 25) |
| Hatalı vakada uyarısız karar | 45/50 | 16/50 | 9/50 |
| Skor üreten hatalı vakalarda doğruluk | %88,0 (22/25) | %88,0 (22/25) — modelin kararı | %88,0 (22/25) — modelin kararı |
| İnsana giden vaka | 0/90 | 27/90 | 34/90 |
| Vaka başına süre (ortanca) | 0,10 sn | 2,61 sn | 1,03 sn |

## Hata enjeksiyonu: hangi ajan neyi yakaladı

| Hata türü | Düz hat | R1: yakalanan | R1b: yakalanan | İlk yakalayan rol (R1b) | Nasıl (R1b) |
|---|---|---|---|---|---|
| Bozuk dosya (sonu kesik) | 5/5 çöktü | 5/5 | **5/5** | Bütünlük Denetçisi (5) | zinciri durdurdu (QUALITY_BLOCKED) (5) |
| Kayıttan sonra değiştirilmiş dosya | 5/5 uyarısız karar | 5/5 | **5/5** | Bütünlük Denetçisi (5) | zinciri durdurdu (ARTIFACT_MISMATCH) (5) |
| Kayıttan sonra küçültülmüş dosya | 5/5 uyarısız karar | 5/5 | **5/5** | Bütünlük Denetçisi (5) | zinciri durdurdu (ARTIFACT_MISMATCH) (5) |
| Final test kaynağı (sızıntı) | 5/5 uyarısız karar | 5/5 | **5/5** | Split Bekçisi (5) | zinciri durdurdu (SPLIT_VIOLATION) (5) |
| Split'te olmayan kaynak | 5/5 uyarısız karar | 5/5 | **5/5** | Split Bekçisi (5) | zinciri durdurdu (SPLIT_VIOLATION) (5) |
| Aşırı karanlık | 5/5 uyarısız karar | 1/5 | **3/5** | Kalite Ölçümcüsü (3) | otomatik geçti (2); uyarı + insana yönlendirdi (3) |
| Aşırı parlak | 5/5 uyarısız karar | 0/5 | **2/5** | Kalite Ölçümcüsü (2) | otomatik geçti (3); uyarı + insana yönlendirdi (2) |
| Düşük kontrast | 5/5 uyarısız karar | 0/5 | **3/5** | Kalite Ölçümcüsü (3) | otomatik geçti (2); uyarı + insana yönlendirdi (3) |
| Bulanık | 5/5 uyarısız karar | 5/5 | **5/5** | Kalite Ölçümcüsü (5) | uyarı + insana yönlendirdi (5) |
| Eğitim görüntüsünün yakın kopyası | 5/5 uyarısız karar | 3/5 | **3/5** | Denetçi (1), Tekrar Avcısı (2) | insana yönlendirdi (1); otomatik geçti (2); uyarı + insana yönlendirdi (2) |

Yakalanmayan vakalar (R1b): bottle_dark, screw_dark, bottle_overexposed, hazelnut_overexposed, zipper_overexposed, bottle_low_contrast, zipper_low_contrast, hazelnut_near_duplicate, screw_near_duplicate.

## Yorum

- **Doğruluk farkı yok:** iki kol aynı modeli ve aynı eşiği kullanır; temiz vakalarda modelin kararı birebir aynıdır. Ön kayıttaki kurala göre ajanların katkısı **doğruluk olarak değil, denetlenebilirlik ve güvenlik olarak** yazılır.
- **Güvenlik:** düz hat 50 hatalı vakanın 45'inde uyarısız karar verdi, 5'inde çöktü. Ajan zinciri 41'ini yakaladı (25'ini hata koduyla kontrollü durdurarak); 9 hatalı vaka uyarısız otomatik karar aldı.
- **R1b'nin katkısı:** R1'de 34/50 hatalı vaka yakalanıyordu; kalite uyarısı ve yakın tekrar da insana gidince 41/50. Temiz vakalarda otomatik karar 22 → 22/40.
- **Kalan açık:** aşırı karanlık, aşırı parlak, düşük kontrast, eğitim görüntüsünün yakın kopyası türlerinde yakalanmayan vakalar var: bu görüntülerde kalite ölçüsü uyarı eşiğine ulaşmadı ya da yakın tekrar ölçüsü o üründe güvenilir değil (denetim yapılmıyor). Eşikler bu ölçüme bakılarak değiştirilmedi; tezde sınırlılık olarak yazılır.
- Süre karşılaştırması R1b koşusuyladır; R1 koşusu sırasında makinede başka işler (arayüz testleri) çalıştığı için onun süresi şişkindir.
- **Bedel:** vaka başına ortanca süre 0,10 sn → 1,03 sn; temiz vakaların 18/40'i insana gitti. Düz hatta insan hiç çağrılmaz, ama hatalı girdiler de görülmez.

## Rol etkinliği (DEC-019 §4, R1b koşusu)

| Rol | Adım | Durdurdu | Uyarı | İnsana yönlendirdi | Yetersiz kanıt |
|---|---|---|---|---|---|
| acceptance_judge | 65 | 0 | 0 | 0 | 0 |
| bank_keeper | 65 | 0 | 0 | 0 | 0 |
| budget_keeper | 22 | 0 | 0 | 0 | 0 |
| data_reliability | 65 | 0 | 13 | 0 | 0 |
| duplicate_detector | 65 | 0 | 2 | 0 | 0 |
| evidence_researcher | 65 | 0 | 0 | 0 | 0 |
| failure_analyst | 15 | 0 | 0 | 0 | 0 |
| feature_extractor | 73 | 0 | 0 | 0 | 0 |
| heatmap_artist | 65 | 0 | 0 | 0 | 0 |
| integrity_checker | 90 | 15 | 0 | 0 | 0 |
| lineage_keeper | 65 | 0 | 0 | 0 | 0 |
| maintenance_advisor | 65 | 0 | 0 | 0 | 0 |
| patch_matcher | 73 | 0 | 0 | 0 | 0 |
| permission_gatekeeper | 65 | 0 | 0 | 0 | 0 |
| quality_inspector | 65 | 0 | 13 | 0 | 0 |
| queue_manager | 90 | 0 | 0 | 0 | 0 |
| reporter | 65 | 0 | 0 | 0 | 7 |
| router | 220 | 0 | 0 | 34 | 0 |
| schema_gatekeeper | 65 | 0 | 0 | 0 | 0 |
| split_guardian | 75 | 10 | 0 | 0 | 0 |
| supervisor | 155 | 0 | 0 | 0 | 0 |
| validator | 130 | 0 | 0 | 0 | 7 |
| vision_analyst | 73 | 0 | 0 | 0 | 0 |
