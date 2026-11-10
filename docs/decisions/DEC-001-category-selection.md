# DEC-001 — Ana deney kategorilerinin seçimi

- **decision_id:** DEC-001 · **Tarih:** 2026-11-10 · **Durum:** Kabul edildi (danışman gözden geçirmesine açık)
- **Sonuç görüldü mü?** **Hayır.** Hiçbir model fit/çıkarımı yapılmadı; yalnız dizin sayımı kullanıldı.
- **Etkilenen gereksinimler:** AC-01, needs §5.1, §12.2; protokol §5; veri kartı §3–4
- **Girdi:** `docs/data_coverage_mvtec.md` (`adapt scan-mvtec`, MVTec AD arşiv SHA-256 `cf4313b13603bec67abb49ca959488f7eedce2a9f7795ec54446c649ac98cd3d`)

## Karar

Ana deney kategorileri: **`tile`**, **`capsule`**, **`metal_nut`**.

## Önceden kayıtlı kuralın uygulanması (veri kartı §4)

| Kural | Uygulama |
|---|---|
| 1. Maske kapsamı ≥ 0,95 | 15 kategorinin tümü 1,0 → eleme yok |
| 2. Dev/final ayrımına yetecek anormal örnek | toothbrush (30 örnek, tek tür) ve transistor (40) zayıf aday; seçilenler: tile 84, capsule 109, metal_nut 93 |
| 3. Ontoloji ilişkisi | `crack` adayı: capsule, hazelnut, pill, tile · `deformation` adayı: capsule, metal_nut (+ cable, grid, leather, transistor, zipper) |
| 4. Çeşitlilik (≥1 nesne, ≥1 doku) | `crack` içeren tek doku kategorisi **tile** → doku temsilcisi |
| 5. Hesaplama maliyeti | Nesne tarafında capsule (crack + squeeze + scratch: en geniş ontoloji) ve metal_nut (bent + scratch; 700 px ile en düşük çözünürlük). hazelnut 391 eğitim görüntüsüyle daha maliyetli; pill capsule ile aynı ontolojiyi daha dar deformasyon kapsamıyla sağlıyor |

## Kapsam sonucu (veri kartı §3 güncellemesi)

| Hedef | Durum |
|---|---|
| Çatlak | **Aday mevcut:** tile/crack, capsule/crack (adlandırma düzeyinde; semantik doğrulama yok) |
| Deformasyon | **Aday mevcut:** capsule/squeeze, metal_nut/bent (görsel şekil anomalisi; fiziksel miktar yok) |
| Çizik | **Aday mevcut:** capsule/scratch, metal_nut/scratch |
| Korozyon | **Mevcut değil.** Risk R01 gerçekleşti → korozyon semantik iddiasından çekinilir; `metal_nut/color` korozyon sayılmaz |

## Sınırlılıklar
- Ontoloji eşleşmesi kusur klasör adına dayalıdır; uzman doğrulaması yoktur. Tezde "MVTec AD'nin `crack` etiketli kusur tipi" ifadesi kullanılır, malzeme çatlağı iddiası kurulmaz.
- Sonuçlar seçilen 3 kategoriyle sınırlıdır (needs §12.2).
