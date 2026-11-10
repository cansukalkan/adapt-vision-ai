# ADR-001 — PatchCore ve EfficientAD için Anomalib, kendi adapter arayüzümüzün arkasında

- **Durum:** Kabul edildi · 2026-11-10
- **İlgili gereksinimler:** FR-05, FR-06, NFR-08, AC-04; needs §7.1

## Bağlam
Tez iki görsel anomali model ailesi gerektirir (PatchCore [S4], EfficientAD [S5]). Tek geliştirici ve 12 hafta varken implementasyon hatası, deney sonuçlarının geçerliliğini doğrudan tehdit eder.

## Karar
Modeller açık kaynak Anomalib kütüphanesinden kullanılır; `src/adapt_vision/vision/` içinde tanımlanacak `AnomalyModel` protokolü (fit / predict → skor + ısı haritası) arkasına sarılır. Domain ve politika katmanları Anomalib'i doğrudan import etmez. Kullanılan sürüm, commit, ön eğitim ağırlığı, giriş boyutu ve hassasiyet her run'da kaydedilir (needs §7.1).

## Sonuçlar
- (+) Topluluk tarafından test edilmiş implementasyon; jüri karşısında savunulabilir.
- (+) Model ailesi değişse bile politika/ajan kodu etkilenmez.
- (−) Kütüphane sürüm uyumluluğu (torch/lightning) Colab'da denenip kilitlenmeli (S2).
- (−) Yayın skorları bizim ölçümümüz değildir; kendi donanımımızda ölçülür.

## Reddedilen alternatifler
Sıfırdan implementasyon (hata riski ve süre); her model için farklı resmi depo (heterojen arayüzler).
