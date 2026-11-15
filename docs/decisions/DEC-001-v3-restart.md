# DEC-001 — Projeyi needs.md v3.0'a göre sıfırdan yazma

- **Durum:** Kabul edildi · 15 Kasım 2026
- **Karar veren:** Ürün sahibi (tez öğrencisi)
- **Sonuç görülmeden mi?** Evet. Bu karar hiçbir model veya deney sonucuna dayanmıyor.
- **Etkilenen gereksinimler:** needs §19 (teknoloji), §22 (sprintler), §29 (sprint demoları), §30 (PostgreSQL/Docker)

## Bağlam

`needs.md` 3.0 sürümüyle kapsam köklü biçimde değişti:
- CPU ile çalışan yerel sürüm zorunlu hâle geldi.
- PostgreSQL, Docker Compose ve 3D ajan ofisi eklendi.
- Uzun EfficientAD ve PatchCore eğitimleri çekirdekten çıkarıldı.
- Her sprintin sonunda çalışan bir demo ürün istendi.

Önceki (v2) kod tabanı Streamlit, Colab GPU ve anomalib üzerine kuruluydu.

## Karar

1. **Kod sıfırdan yazılır.** Eski kod kopyalanmaz. Eski depo arşiv olarak dokunulmadan kalır.
2. **Yeni ve ayrı bir GitHub deposu** kullanılır. Eski deponun geçmişi ve etiketleri bozulmaz.
3. **Veri seti proje içindedir:** MVTec AD'nin tamamı `data/raw/mvtec_ad/` klasöründedir (6.644 dosya, 4,9 GB). Git dışındadır ve OneDrive tarafından eşitlenir. Git'e yalnız SHA-256 manifesti, lisans, veri kartı ve küçük demo örnekleri girer.
4. **Sanal ortam OneDrive dışındadır** (`%USERPROFILE%\.venvs\adapt-vision-v3`). OneDrive, binlerce küçük ortam dosyasını eşitlemeye çalışıp kilitler.
5. Sprint takvimi: 6 × 2 hafta, başlangıç 16 Kasım 2026.

## Gerekçe

- v3.0 mimarisi (FastAPI + PostgreSQL + Three.js) eski yapıyla örtüşmüyor. Eski kodu uyarlamak, sıfırdan temiz yazmaktan daha fazla risk taşıyor.
- Ürün sahibi projenin "herkesin anlayacağı şekilde" olmasını istedi. Temiz bir başlangıç, belgeleri ve kodu baştan sade tutmayı sağlıyor.

## Sonuçlar

- Eski sprintlerde üretilen ölçümler ve sonuçlar bu tezin kanıtı olarak **kullanılmaz**. Bütün sonuçlar yeni platformda yeniden üretilir.
- Kategori seçimi (needs §25, hafta 2) yeniden yapılır. Demo fixture'ı için `capsule`, `metal_nut` ve `tile` kullanıldı; bu, ana deney kategorisi kararı değildir.
