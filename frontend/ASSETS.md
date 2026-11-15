# 3D Ofis — Varlık ve Lisans Envanteri

needs §28.7: Sahnedeki her model, doku ve animasyonun kaynağı ve lisansı burada kayıtlıdır.

| Varlık | Kaynak | Lisans | Dosya |
|---|---|---|---|
| Oda, departman zeminleri, cam bölmeler, koridor | Three.js temel geometrileri ile kodda üretildi (`src/agents/world.ts`) | Proje kodu | — |
| Masalar, ekranlar, sandalyeler, bitkiler, sunucu dolabı, onay masası, durum ekranı | Kodda kutu/silindir/küre geometrileri | Proje kodu | — |
| İnsansı avatarlar (bacak, gövde, kol, baş, saç) ve yürüme/yazma animasyonları | Kodda kutu ve küre; animasyon kodla (`src/agents/avatar.ts`) | Proje kodu | — |
| Durum ekranı yazıları, etiketler, tabelalar | Canvas'a çizilen metin ve HTML etiketler | Proje kodu | — |
| Demo görüntüleri | MVTec AD (sunucudan gelir, bkz. `demo/fixtures/fixtures.json`) | CC BY-NC-SA 4.0 | `demo/fixtures/mvtec_ad/` |

**Harici GLB, doku veya animasyon dosyası kullanılmadı.** Ajanlar sayfasının indirilen toplam boyutu yaklaşık 140 KB'tır (sıkıştırılmış JavaScript); needs §28.6'daki ≤10 MB hedefinin çok altındadır.

| Yazılım kütüphanesi | Sürüm | Lisans |
|---|---|---|
| three | 0.170.0 | MIT |
